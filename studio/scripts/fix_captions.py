"""Replace Whisper's spellings with the script's words (timings kept): fix_captions.py <episode_dir>

Whisper hears "Vassa" for "Vasa" and splits numbers oddly; the captions must show the script. Words are aligned
with difflib on normalised tokens; unmatched runs are substituted positionally when the counts agree, otherwise
left as heard. Writes captions/voice.json in place (backup voice.whisper.json).
"""
from __future__ import annotations

import difflib
import json
import re
import shutil
import sys
from pathlib import Path


def tokens(text: str) -> list[str]:
    out = []
    for line in text.splitlines():
        if line.startswith("#") or line.startswith("<!--"):
            continue
        line = re.sub(r"\[pause=[0-9.]+\]", " ", line)
        out += line.split()
    return out


def norm(w: str) -> str:
    return re.sub(r"[^a-z0-9]", "", w.lower())


def main() -> int:
    ep = Path(sys.argv[1]).resolve()
    vj = ep / "captions" / "voice.json"
    data = json.loads(vj.read_text(encoding="utf-8"))
    heard = data["words"]
    script = tokens((ep / "script.md").read_text(encoding="utf-8"))
    a = [norm(w["word"]) for w in heard]
    b = [norm(w) for w in script]
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    changed = 0
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for i, j in zip(range(i1, i2), range(j1, j2)):
                if heard[i]["word"] != script[j]:
                    heard[i]["word"] = script[j]
                    changed += 1
        elif tag == "replace" and (i2 - i1) == (j2 - j1):
            for i, j in zip(range(i1, i2), range(j1, j2)):
                heard[i]["word"] = script[j]
                changed += 1
        elif tag == "replace":
            # merge: give the heard run the script run's text spread across the same slots
            run = script[j1:j2]
            n = i2 - i1
            for k, i in enumerate(range(i1, i2)):
                lo, hi = round(k * len(run) / n), round((k + 1) * len(run) / n)
                heard[i]["word"] = " ".join(run[lo:hi])  # empty slots are dropped below
                changed += 1
        elif tag == "delete":  # Whisper heard extra fragments ("1" before "1628"): drop them from the captions
            for i in range(i1, i2):
                heard[i]["word"] = ""
                changed += 1
        else:
            print(f"note: {tag} heard[{i1}:{i2}]={heard[i1:i2] and [w['word'] for w in heard[i1:i2]]} script[{j1}:{j2}]={script[j1:j2]}")
    data["words"] = [w for w in heard if w["word"].strip()]
    heard = data["words"]
    if not (ep / "captions" / "voice.whisper.json").exists():
        shutil.copyfile(vj, ep / "captions" / "voice.whisper.json")
    vj.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(f"{changed} caption words corrected; {len(heard)} heard vs {len(script)} script words")
    print(" ".join(w["word"] for w in heard))
    return 0


if __name__ == "__main__":
    sys.exit(main())
