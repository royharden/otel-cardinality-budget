"""Sampled-batch cardinality report over synthetic in-memory counter data."""
import json
import re
import sys

from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import InMemoryMetricReader, Sum
from opentelemetry.sdk.resources import Resource

OBSERVATIONS = ({"route": "a"}, {"route": "b"}, {"route": "a"})


def collect(observations):
    reader = InMemoryMetricReader()
    provider = MeterProvider(metric_readers=[reader], resource=Resource({}),
                             shutdown_on_exit=False)
    try:
        counter = provider.get_meter("cardinality-budget").create_counter("requests")
        for attributes in observations:
            counter.add(1, attributes)
        return reader.get_metrics_data()
    finally:
        provider.shutdown()


def count_series(data):
    combinations = set()
    for resource in data.resource_metrics if data is not None else ():
        for scope in resource.scope_metrics:
            for metric in scope.metrics:
                if metric.name == "requests":
                    if not isinstance(metric.data, Sum):
                        raise ValueError("unexpected metric type")
                    for point in metric.data.data_points:
                        # Inputs here are synthetic dictionaries of string pairs.
                        combinations.add(frozenset(point.attributes.items()))
    return len(combinations)


def check(budget, observations=OBSERVATIONS):
    if type(budget) is not int or budget <= 0:
        return {"error": "invalid_budget", "status": "error"}, 2
    series = count_series(collect(observations))
    over = series > budget
    return {"budget": budget, "metric": "requests", "series": series,
            "status": "over_budget" if over else "ok"}, int(over)


def render(report):
    return json.dumps(report, separators=(",", ":"), sort_keys=True) + "\n"


def main(args):
    budget = None
    if len(args) == 1 and re.fullmatch(r"[+-]?[0-9]{1,100}", args[0]):
        budget = int(args[0])
    report, code = check(budget)
    print(render(report), end="")
    return code


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
