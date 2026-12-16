from pathlib import Path
import json
from dataguard.core import load_contract, validate
from dataguard.report import render_html

root=Path(__file__).resolve().parents[2]
result=validate(root/"examples/bad.csv",load_contract(root/"examples/contract.yaml"))
(root/"docs/demo/index.html").write_text(render_html(result),encoding="utf-8")
(root/"docs/demo/results.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
