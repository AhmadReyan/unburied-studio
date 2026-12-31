"""Feeds the SPOKEN lines to cinecode/words_check.py. Run on script.md directly it reads 0 strings, so its PASS says nothing."""
import json, re, subprocess, sys
from pathlib import Path
E = Path(__file__).resolve().parent; T = re.sub(r"(?s)<!--.*?-->", "", (E / "script.md").read_text(encoding="utf-8"))
L = [re.sub(r'^\*\*.+?:\*\* "(.+)"$', r"\1", s.strip()) for s in T.splitlines() if s.strip() and not s.startswith(("#", "*["))]
def go(lines, name):
    p = E / "out" / name; p.write_text(json.dumps([{"text": l} for l in lines], ensure_ascii=False), encoding="utf-8")
    r = subprocess.run([sys.executable, str(E.parents[1] / "scripts/cinecode/words_check.py"), str(p)], capture_output=True, text=True, encoding="utf-8", errors="replace"); return r.returncode, r.stdout + r.stderr
print("control (must fail):", go(["A tapestry \u2014 imagine that."], "lint_bad.json")[0]); c, o = go(L, "lint.json"); print(o, "exit", c); print("words", sum(len(l.split()) for l in L), "lines", len(L))
