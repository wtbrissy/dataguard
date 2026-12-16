"""Standalone report without exposing data values."""
from html import escape

def render_html(result):
    esc = lambda s: escape(str(s))
    passed = result.get("passed", True)
    issues = result.get("issues", [])
    rows = "".join(f'<tr><td>{esc(x["column"])}</td><td>{esc(x["rule"].replace("_"," "))}</td>'
                   f'<td>{x["count"]}</td><td>{esc(", ".join(map(str,x["example_records"])) or "—")}</td></tr>' for x in issues)
    if not rows:
        rows = '<tr><td colspan="4">No contract violations.</td></tr>'
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>DataGuard · Contract check</title><style>
*{{box-sizing:border-box}}body{{background:#eef3f7;color:#1e3246;font:15px system-ui;margin:0}}
main{{max-width:1100px;margin:0 auto;padding:44px 28px}}header{{display:flex;align-items:center;justify-content:space-between}}
h1,h2{{letter-spacing:-.035em;margin:0 0 10px}}small,p{{color:#526778}}
.badge{{border-radius:30px;padding:10px 18px;color:white;background:{"#208560" if passed else "#b54449"};font-weight:700}}
.metrics{{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin:25px 0}}section,.metric{{background:#fff;border:1px solid #d8e2e9;border-radius:14px;padding:24px}}
.metric strong{{display:block;font-size:34px}}table{{border-collapse:collapse;width:100%;margin-top:14px}}
td,th{{padding:14px;text-align:left;border-bottom:1px solid #e3e9ef}}th{{font-size:12px;text-transform:uppercase;color:#506677}} footer{{margin-top:20px;color:#62768a}}
@media(max-width:600px){{.metrics{{grid-template-columns:1fr}}main{{padding:16px}}}}
</style><main><header><div><h1>DataGuard</h1><p>Data contract evaluation · value-free diagnostics</p></div><span class="badge">{"PASS" if passed else "FAIL"}</span></header>
<div class="metrics"><div class="metric"><small>Records checked</small><strong>{result.get("rows",0)}</strong></div><div class="metric"><small>Columns</small><strong>{result.get("columns",0)}</strong></div><div class="metric"><small>Distinct rule failures</small><strong>{len(issues)}</strong></div></div>
<section><h2>Validation findings</h2><table><thead><tr><th>Column</th><th>Contract violation</th><th>Count</th><th>Example record IDs</th></tr></thead><tbody>{rows}</tbody></table></section>
<footer>Streaming CSV checks · Only record numbers are displayed; source data values are not included.</footer></main></html>"""
