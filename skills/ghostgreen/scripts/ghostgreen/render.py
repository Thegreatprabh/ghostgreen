"""Render a single evidence model to the console, JSON, Markdown or offline HTML."""
import html
import json
import re
import unicodedata

from . import __version__


def clean(s):
    return "".join(c if not unicodedata.category(c).startswith("C") else "?" for c in s)


def md(s):
    return re.sub(r"([^\w .,/-])", lambda m: "&#" + str(ord(m[0])) + ";", clean(s))


def public(report, names=False):
    rows = []
    for item in report.rows:
        row = {
            "change": clean(item.change), "suite": item.suite, "status": item.status,
            "total": item.total, "failed_on_rollback": None if item.reason else len(item.failures),
            "added_failures": None if item.reason else len(item.new_failures), "reason": item.reason,
        }
        if names:
            row["tests"] = [clean(n) for n in item.failures]
            row["added_tests"] = [clean(n) for n in item.new_failures]
        rows.append(row)
    return dict(schema=1, version=__version__, engine=report.engine, repeats=report.repeats,
                exit_code=report.code, error=report.error, notes=list(report.notes), rows=rows)


def cells(row):
    total = row["total"]
    failed = row["failed_on_rollback"]
    return [row["change"], row["suite"], f"{total}/{total}",
            "?" if failed is None else f"{total-failed}/{total}", row["status"].upper()]


def detail(row):
    if row["reason"]:
        yield row["reason"]
    if row["suite"] == "With proposed tests" and not row["reason"]:
        yield f'Added tests that caught the rollback: {row["added_failures"]}'
    yield from row.get("tests", [])


HEAD = ["Change", "Suite", "Fixed", "Rollback", "Result"]
GUIDE = [
    "A selected assertion caught each final rollback. Check that it tests the intended behavior.",
    "At least one rollback passed. Check for missing assertions or equivalent behavior.",
    "Evidence is incomplete. Resolve the reported problem before making a decision.",
]


def render(report, fmt="text", names=False):
    data = public(report, names)
    if fmt == "json":
        return json.dumps(data, indent=2)
    if fmt == "html":
        return webpage(data)
    markdown = fmt == "markdown"
    title = f'GhostGreen / {report.engine} / {report.repeats} runs per version'
    lines = [("### " if markdown else "") + title, ""]
    if markdown and data["rows"]:
        lines += ["| " + " | ".join(HEAD) + " |", "| --- | --- | ---: | ---: | --- |"]
    footnotes = []
    for i, row in enumerate(data["rows"], 1):
        values = cells(row)
        if markdown:
            lines.append("| " + " | ".join(map(md, values)) + " |")
            footnotes.extend(f"- Row {i} · {md(s)}" for s in detail(row))
        else:
            change, suite, fixed, old, status = values
            lines += [f"{change}  /  {suite}  /  {status}", f"  Fixed {fixed}    Rollback {old}"]
            lines.extend("  " + s for s in detail(row))
    if footnotes:
        lines.extend(["", *footnotes])
    if report.error:
        lines.extend(["", "INCONCLUSIVE  " + report.error])
    return "\n".join([*lines, "", GUIDE[report.code], *report.notes])


def webpage(data):
    esc = html.escape
    parts = [PAGE, f'<p class="eyebrow">GHOSTGREEN &nbsp; / &nbsp; {esc(data["engine"])}</p>',
             '<h1>Would the tests catch a rollback?</h1>', f'<p>{esc(GUIDE[data["exit_code"]])}</p>']
    if data["error"]:
        parts.append('<p class="warn">' + esc(data["error"]) + '</p>')
    if data["rows"]:
        parts.append("<div><table><thead><tr>" + "".join(f"<th>{t}</th>" for t in HEAD)
                     + "</tr></thead><tbody>")
        for row in data["rows"]:
            cls = "ok" if row["status"] == "detected" else "warn"
            parts.append('<tr>' + ''.join(f'<td>{esc(v)}</td>' for v in cells(row)[:-1])
                         + f'<td class="{cls}">{esc(row["status"].upper())}</td></tr>')
            for item in detail(row):
                parts.append('<tr><td class="note" colspan="5">' + esc(item) + '</td></tr>')
        parts.append("</tbody></table></div>")
    parts.extend(f'<p>{esc(n)}</p>' for n in data["notes"])
    parts.append(f'<footer>GhostGreen {__version__} · {data["repeats"]} runs per version'
                 ' · Counts show passing tests / total tests</footer></main></body></html>')
    return "\n".join(parts)


PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>GhostGreen | Rollback report</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#0c1017;color:#f4f8fd;font:17px/1.55 system-ui,sans-serif}
main{max-width:1080px;padding:6vw 5vw;margin:auto}h1{font-size:clamp(30px,4.4vw,50px);letter-spacing:-.04em;line-height:1.1}
p,footer,.note{color:#b7c5d9}.eyebrow,th,footer,.ok,.warn{font:600 14px/1.5 monospace}
.eyebrow,.ok{color:#b1fb82}.warn{color:#ffd077}div{overflow:auto;border:1px solid #304055;border-radius:14px;margin:32px 0}
table{border-collapse:collapse;width:100%;background:#141c27}th,td{padding:14px 18px;text-align:left;overflow-wrap:anywhere}
th{color:#96c5ff;background:#182434}td{border-top:1px solid #304055;min-width:85px}
td:first-child{min-width:145px}.note{padding-top:4px;font-size:14px;border:0}footer{margin-top:36px}
@media print{body,table,th{background:white}body,th,p,footer,.eyebrow,.ok,.warn,.note{color:black}}
</style></head><body><main>"""
