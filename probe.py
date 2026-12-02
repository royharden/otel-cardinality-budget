"""Pre-implementation runtime API gate; synthetic data only."""
from pathlib import Path
import os
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import InMemoryMetricReader, Sum
from opentelemetry.sdk.metrics._internal.exemplar import AlwaysOffExemplarFilter
from opentelemetry.sdk.metrics._internal.export._metric_reader_metrics import NoOpMetricReaderMetrics
from opentelemetry.sdk.resources import Resource
import opentelemetry.sdk.metrics

assert Path(opentelemetry.sdk.metrics.__file__).resolve().is_relative_to(
    Path(os.environ["HOME"]) / "pinned")
reader = InMemoryMetricReader()
assert isinstance(reader._metrics, NoOpMetricReaderMetrics)
provider = MeterProvider(metric_readers=[reader], resource=Resource({}),
                         shutdown_on_exit=False)
try:
    assert isinstance(provider._sdk_config.exemplar_filter, AlwaysOffExemplarFilter)
    counter = provider.get_meter("budget-probe").create_counter("requests")
    for route in ("a", "b", "a"):
        counter.add(1, {"route": route})
    data = reader.get_metrics_data()
    metrics = [m for r in data.resource_metrics for s in r.scope_metrics
               for m in s.metrics]
    assert len(metrics) == 1 and metrics[0].name == "requests"
    assert isinstance(metrics[0].data, Sum)
    points = metrics[0].data.data_points
    assert sorted(p.value for p in points) == [1, 2]
    assert len({frozenset(p.attributes.items()) for p in points}) == 2
    assert all(not p.exemplars for p in points)
    assert not provider._sdk_config.resource.attributes
    print("PASS: pinned imports, Sum, two series, no exemplars/resource/internal metrics")
finally:
    provider.shutdown()
