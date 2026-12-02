"""Run only via run.py: real SDK, inherited OS guard, synthetic inputs."""
import contextlib
import io
import os
from pathlib import Path
import subprocess
import sys
import threading
import unittest

import budget
from opentelemetry.sdk.metrics.export import Sum


class Acceptance(unittest.TestCase):
    def cli(self, args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = budget.main(args)
        return code, output.getvalue().encode()

    def test_exact_reports_and_exit_codes(self):
        for value, status, code in ((2, "ok", 0), (1, "over_budget", 1)):
            expected = (f'{{"budget":{value},"metric":"requests","series":2,'
                        f'"status":"{status}"}}\n').encode()
            self.assertEqual(self.cli([str(value)]), (code, expected))
            # Also exercise actual CLI process exits under the inherited filter.
            result = subprocess.run(
                [sys.executable, "-S", "-B", "run.py", "--worker",
                 "budget.py", str(value)], capture_output=True)
            self.assertEqual((result.returncode, result.stdout), (code, expected))
            self.assertEqual(result.stderr, b"")

    def test_invalid_budgets(self):
        expected = (2, b'{"error":"invalid_budget","status":"error"}\n')
        for args in ([], ["0"], ["-1"], ["true"], ["1.2"], ["x"], ["2", "3"]):
            self.assertEqual(self.cli(args), expected)
        for value in (None, True, False, 0, -1, 2.0, "2"):
            self.assertEqual(budget.check(value),
                             ({"error": "invalid_budget", "status": "error"}, 2))

    def test_actual_sum_points_and_no_telemetry(self):
        before = set(threading.enumerate())
        data = budget.collect(budget.OBSERVATIONS)
        metrics = [m for r in data.resource_metrics for s in r.scope_metrics
                   for m in s.metrics]
        self.assertEqual([m.name for m in metrics], ["requests"])
        self.assertIsInstance(metrics[0].data, Sum)
        points = metrics[0].data.data_points
        self.assertEqual(sorted(p.value for p in points), [1, 2])
        self.assertEqual(len({frozenset(p.attributes.items()) for p in points}), 2)
        self.assertTrue(all(not p.exemplars for p in points))
        self.assertTrue(all(not r.resource.attributes for r in data.resource_metrics))
        self.assertEqual(set(threading.enumerate()), before)

    def test_order_and_forbidden_marker(self):
        observations = ({"route": "SYNTHETIC_FORBIDDEN_39"}, {"route": "b"},
                        {"route": "SYNTHETIC_FORBIDDEN_39"})
        first = budget.render(budget.check(2, observations)[0]).encode()
        second = budget.render(budget.check(2, reversed(observations))[0]).encode()
        self.assertEqual(first, second)
        self.assertNotIn(b"SYNTHETIC_FORBIDDEN_39", first)
        self.assertEqual(first, self.cli(["2"])[1])
        self.assertEqual(budget.check(2, observations), budget.check(2))

    def test_complete_attribute_sets(self):
        observations = ({"route": "a", "method": "GET"},
                        {"method": "GET", "route": "a"},
                        {"route": "a", "method": "POST"}, {"route": "a"})
        self.assertEqual(budget.check(3, observations)[0]["series"], 3)

    def test_negative_control_measurement_count_is_wrong(self):
        with self.assertRaises(AssertionError):
            self.assertEqual(len(budget.OBSERVATIONS), 2)

    def test_isolation(self):
        self.assertEqual(set(os.environ), {"HOME", "TMPDIR", "TEMP", "TMP",
                         "LANG", "PYTHONDONTWRITEBYTECODE",
                         "OTEL_PYTHON_SDK_INTERNAL_METRICS_ENABLED",
                         "OTEL_METRICS_EXEMPLAR_FILTER", "LC_CTYPE"} & set(os.environ))
        self.assertEqual(os.environ["OTEL_PYTHON_SDK_INTERNAL_METRICS_ENABLED"], "false")
        self.assertEqual(os.environ["OTEL_METRICS_EXEMPLAR_FILTER"], "always_off")
        self.assertEqual(Path(os.environ["HOME"]), Path(os.environ["TMPDIR"]))


if __name__ == "__main__":
    unittest.main()
