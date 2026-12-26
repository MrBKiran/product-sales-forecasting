"""The web page in docs/ must give the same answers as the Python code. Needs Node; skipped without it."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from sales import sample, stock
from sales.export import site_data

ROOT = Path(__file__).parents[1]
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="Node is not installed")


def js(expression, data):
    code = ("const M=require('./docs/model.js');const d=JSON.parse(require('fs').readFileSync(0,'utf8'));"
            f"console.log(JSON.stringify({expression}))")
    out = subprocess.run(["node", "-e", code], input=json.dumps(data), capture_output=True, text=True,
                         encoding="utf-8", check=True, cwd=ROOT)
    return json.loads(out.stdout)


def test_browser_orders_match_python():
    cases = [[120, 70, 10, 15], [5, 500, 0, 10], [55.0000001, 0, 0, 0], [0.2, 0, 0, 0], [99.5, 1, 2, 3]]
    assert js("d.map(c => M.order(...c))", cases) == [stock.order(*c) for c in cases]
    assert js("[-1, null].map(v => { try { return M.order(1, v ?? NaN, 0, 0) } catch (e) { return 'refused' } })", 0) == ["refused"] * 2


def test_page_data_lines_up_with_the_backtest():
    d = site_data(sample.make())
    assert len(d["weeks"]) == 4 and len(d["sold"]) == 10
    got = js("d.weeks.flatMap(w => Object.keys(d.sold).map(i => { const r = M.week(d, i, w); return [r.demand, r.sold] }))", d)
    assert sum(abs(p - a) for p, a in got) / 40 == pytest.approx(d["test"][d["method"]]["weekly_mae"], abs=1e-3)
