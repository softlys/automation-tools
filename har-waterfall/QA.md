# Verification

Nine unittest cases passed locally on Windows with Python 3.10.0. They cover overlapping requests across time zones, nearest-rank p95, failure groups, zero-length traces, malformed fields, sensitive input omission, baseline deltas, exit codes, an existing output file and an unreadable input.

The README sample rendered in Chromium with eight table rows. The screenshot records the local result. Its span is 824 ms, compared with 805 ms for the baseline. Its p95 is 398 ms and one response is in the 5xx class.

To repeat, run `python -m unittest -v` and the sample command in the README. A separate run with `--budget-ms 823` should exit 1. CI is configured for two Python versions. Local verification did not exercise every browser export format.
