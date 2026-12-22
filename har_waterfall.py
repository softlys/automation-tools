"""Convert HAR timings to a shareable, offline report. Python 3.10+."""

import argparse
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path


def duration(value):
    if type(value) not in (float, int) or not math.isfinite(value) or value < 0:
        raise ValueError
    return float(value)


def group(mime):
    mime = str(mime).lower().partition(";")[0].strip()
    if mime.startswith("image/"):
        return "Image"
    if mime.startswith("font/"):
        return "Font"
    if "javascript" in mime:
        return "Script"
    if "json" in mime:
        return "JSON"
    return {"text/html": "Document", "text/css": "Style"}.get(mime, "Other")


def measure(log):
    """Keep only fixed classes, coarse statuses and times relative to the first start."""
    entries = log["log"]["entries"]
    if not isinstance(entries, list) or not entries:
        raise ValueError
    timed = []
    for entry in entries:
        iso = entry["startedDateTime"]
        start = datetime.fromisoformat(iso.removesuffix("Z") + ("+00:00" if iso.endswith("Z") else ""))
        if start.tzinfo is None:
            raise ValueError
        response = entry["response"]
        status = response["status"]
        if type(status) is not int or (status != 0 and not 100 <= status <= 599):
            raise ValueError
        category = group(response.get("content", {}).get("mimeType"))
        code = f"{status // 100}xx" if status else "None"
        timed.append((start.astimezone(timezone.utc), category, code, duration(entry["time"])))
    timed.sort(key=lambda t: t[0])
    rows = []
    for start, category, code, elapsed in timed:
        offset = (start - timed[0][0]).total_seconds() * 1000
        rows.append(dict(start_ms=round(offset, 3), duration_ms=round(elapsed, 3),
                         kind=category, status=code))
    durations = sorted(row["duration_ms"] for row in rows)
    return dict(count=len(rows),
                span_ms=round(max(row["start_ms"] + row["duration_ms"] for row in rows), 3),
                p95_ms=durations[math.ceil(0.95 * len(rows)) - 1],
                errors=sum(row["status"] in {"4xx", "5xx", "None"} for row in rows),
                rows=rows)


STYLE = """
*{box-sizing:border-box} body{margin:0;background:#f4f6f7;color:#15304a;font:16px/1.5 system-ui}
main{width:min(980px,94%);margin:40px auto}
h1{font-size:36px;margin:0 0 5px;letter-spacing:-.04em} p{margin:0 0 25px;color:#516679}
div{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px}
article,section{background:white;border:1px solid #dfe6ea;border-radius:12px;padding:18px}
section{margin:18px 0;overflow:auto} small{color:#546980} strong{display:block;font-size:26px}
table{width:100%;text-align:left;border-collapse:collapse;white-space:nowrap;font-variant-numeric:tabular-nums}
th{font-weight:550;color:#546980;font-size:14px} td,th{padding:10px 8px;border-bottom:1px solid #edf0f2}
td:last-child,th:last-child{text-align:right} td:nth-child(4){width:53%;min-width:190px}
i{display:block;height:16px;border-radius:4px;background:#008576;min-width:2px}
.bad{background:#bd4818} b{color:#008576;letter-spacing:.1em;font-size:13px}
"""


def render(current, baseline=None):
    """Render output of measure(). No HAR text, network resources or scripts."""
    cards = []
    for key, label, unit in (("span_ms", "Request span", " ms"), ("p95_ms", "p95 duration", " ms"),
                             ("count", "Requests", ""), ("errors", "Errors", "")):
        n = current[key]
        sub = f"{n - baseline[key]:+.6g}{unit} vs baseline" if baseline else "Current capture"
        cards.append(f"<article>{label}<strong>{n:g}{unit}</strong><small>{sub}</small></article>")
    rows = []
    scale = current["span_ms"] or 1
    for i, row in enumerate(current["rows"], 1):
        offset = row["start_ms"]
        elapsed = row["duration_ms"]
        style = f"margin-left:{100*(offset/scale):.5f}%;width:{100*(elapsed/scale):.5f}%"
        color = "bad" if row["status"] in {"4xx", "5xx", "None"} else ""
        rows.append(f"<tr><td>{i:02} · {row['kind']}</td><td>{row['status']}</td>"
                    f"<td>{offset:g} ms</td><td><i class='{color}' style='{style}'></i></td>"
                    f"<td>{elapsed:g} ms</td></tr>")
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Request waterfall</title><style>{STYLE}</style>
<main><b>HAR WATERFALL / LOCAL REPORT</b><h1>Request timeline</h1>
<p>Relative to the first request. Orange marks HTTP errors and responses without a status.</p>
<div>{''.join(cards)}</div><section>
<table><thead><tr><th>Resource</th><th>Status</th><th>Start</th>
<th>0 – {current['span_ms']:g} ms</th><th>Duration</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></section>
<p>Request span includes overlapping work only once. p95 uses the nearest rank.
Resource names, hosts and request contents are omitted.</p></main></html>"""


def load(path):
    return measure(json.loads(path.read_text(encoding="utf-8-sig")))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--html", type=Path, help="write a new offline HTML file")
    parser.add_argument("--budget-ms", type=float, help="fail if the request span exceeds this")
    args = parser.parse_args(argv)
    try:
        if args.budget_ms is not None:
            duration(args.budget_ms)
        current = load(args.capture)
        baseline = load(args.baseline) if args.baseline else None
        if args.html:
            with args.html.open("x", encoding="utf-8") as file:
                file.write(render(current, baseline))
    except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError):
        print("Check HAR structure, timestamps, durations, budget and unused output path.", file=sys.stderr)
        return 2
    breached = args.budget_ms is not None and current["span_ms"] > args.budget_ms
    print(json.dumps(dict(current=current, baseline=baseline, over_budget=breached), indent=2))
    return int(breached)


if __name__ == "__main__":
    sys.exit(main())
