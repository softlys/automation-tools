# HAR Waterfall

Compare two browser network captures before sending a performance report to a teammate. This Python CLI builds an offline HTML timeline and writes a JSON summary that a build script can check. It keeps URLs, hostnames, raw headers, bodies and absolute timestamps out of both outputs.

![Synthetic request timeline with an orange 5xx response and baseline deltas](examples/report.png)

## Run the sample

Use Python 3.10 or later from the repository root. The standard library is sufficient.

```sh
python har_waterfall.py examples/current.har --baseline examples/baseline.har --html comparison.html --budget-ms 900
```

Open `comparison.html` in a browser. Use a fresh filename for each run. The program refuses to overwrite an existing report or input.

The sample's p95 improved by 100 ms while its overall span grew by 19 ms. The seventh request finishes at 705 ms. An extra JSON request finishes at 824 ms after an earlier 5xx response. A duration percentile alone would miss this change.

## Analyze a capture

1. Save a network trace as HAR from a browser. Keep the original file private and outside the repository.
2. Run `python har_waterfall.py capture.har --html timing.html`. The timeline orders requests by start time. Each horizontal position is relative to the first start.
3. For regression checks, compare captures made with the same cache, device and network settings. Set an upper limit with `--budget-ms`. The baseline supplies deltas only.
4. Inspect the summary before sharing. Timings, counts, status classes and resource categories can still identify traffic patterns.

## Reading the data

JSON contains `current`, `baseline` (null when omitted) and `over_budget`. Each measurement includes the following fields.

| Field | Definition |
| --- | --- |
| `count` | Number of entries across the whole capture |
| `span_ms` | Latest end minus earliest start, including idle gaps |
| `p95_ms` | Nearest-rank 95th percentile of request durations |
| `errors` | Responses with status 0, 4xx or 5xx |
| `rows` | Relative start, duration, fixed MIME category and status class for each request |

Times are rounded to 0.001 ms before aggregation. Zero-duration requests use a minimum two-pixel mark for visibility. An HTTP error does not by itself fail a budget check.

| Exit | Meaning |
| --- | --- |
| 0 | Report built and within budget, or no budget given |
| 1 | Span exceeded the budget. Output is still available |
| 2 | Invalid input, argument or output path |

## Implementation and limits

`measure` normalizes timezone-aware timestamps to UTC and sorts the requests. `render` works from the resulting summary. The HTML has no remote dependencies or JavaScript. Captures are parsed in memory. Use trusted, reasonably sized exports.

The reader accepts a nonempty `log.entries` list with timezone-aware ISO starts, finite nonnegative millisecond durations and integer response statuses. MIME information is optional. This is a timing comparison across all entries, including multiple tabs or navigations if recorded together. It cannot measure paint time, attribute root cause or calculate a browser dependency graph.

Run `python -m unittest -v`. See the [verification notes](QA.md), [contribution guide](CONTRIBUTING.md) and [changes](CHANGELOG.md).
