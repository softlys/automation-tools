import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

import har_waterfall as hw


def trace(*entries):
    return {"log": {"entries": list(entries)}}


def entry(ms=50, start="2026-01-01T00:00:00Z", status=200):
    return {"time": ms, "startedDateTime": start, "response": {"status": status}}


class TestWaterfall(unittest.TestCase):
    def test_overlap_with_different_offsets(self):
        report = hw.measure(trace(entry(40, "2026-01-01T01:00:00.030+01:00"), entry(60)))
        self.assertEqual(report["span_ms"], 70)
        self.assertEqual(report["rows"][0]["duration_ms"], 60)

    def test_quantile(self):
        self.assertEqual(hw.measure(trace(*map(entry, range(1, 21))))["p95_ms"], 19)

    def test_errors(self):
        report = hw.measure(trace(*(entry(status=s) for s in [0, 204, 301, 404, 503])))
        self.assertEqual(report["errors"], 3)

    def test_zero_span(self):
        self.assertIn("0 ms", hw.render(hw.measure(trace(entry(0)))))

    def test_invalid_inputs(self):
        for bad in [trace(), trace(entry(-1)), trace(entry(True)), trace(entry(float("inf"))),
                    trace(entry(start="2026-06-10")), trace(entry(status=99))]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                hw.measure(bad)

    def test_no_raw_fields(self):
        data = entry()
        secret = "PRIVATE<script>"
        data["request"] = {"url": secret, "headers": [secret]}
        data["response"]["content"] = {"mimeType": secret, "text": secret}
        report = hw.measure(trace(data))
        text = hw.render(report, report) + json.dumps(report)
        self.assertNotIn(secret, text)
        self.assertNotIn("2026", text)
        self.assertNotIn("https:", text)

    def test_comparison(self):
        html = hw.render(hw.load(Path("examples/current.har")), hw.load(Path("examples/baseline.har")))
        self.assertIn("+19 ms vs baseline", html)
        self.assertIn("824 ms", html)

    def test_budget_and_overwrite_guard(self):
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()) as out, \
                redirect_stderr(io.StringIO()):
            target = Path(folder) / "report.html"
            args = ["examples/current.har", "--budget-ms", "824"]
            self.assertEqual(hw.main(args + ["--html", str(target)]), 0)
            self.assertFalse(json.loads(out.getvalue())["over_budget"])
            self.assertEqual(hw.main(args + ["--html", str(target)]), 2)
            self.assertEqual(hw.main(["examples/current.har", "--budget-ms", "823"]), 1)

    def test_invalid_file(self):
        with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            self.assertEqual(hw.main(["PRIVATE.har"]), 2)
        self.assertNotIn("PRIVATE", out.getvalue() + err.getvalue())


if __name__ == "__main__":
    unittest.main()
