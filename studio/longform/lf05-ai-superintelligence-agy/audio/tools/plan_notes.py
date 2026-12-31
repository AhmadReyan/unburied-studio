"""Rewrites the two tables of review/notes_sound.md (between the AUTO marks) from the newest mix report: plan_notes.py [draft1]"""
import json, sys; from pathlib import Path
EP = Path(__file__).resolve().parents[2]; tag = sys.argv[1] if len(sys.argv) > 1 else "draft1"; R = json.loads((EP / f"audio/mix_report_{tag}.json").read_text(encoding="utf-8")); sys.path.insert(0, str(EP)); sys.argv = sys.argv[:1]
import build_mix as B
t = lambda s: f"{int(s // 60)}:{s % 60:04.1f}"; step = {(x["at_s"]): x for x in R["music_changes"]}; ch = {round(c["a"] / 30, 1): round(c["change"] / 30, 1) for c in B.cues()}; L = ["| Ch | Film time | Track | Passage in the track | Notes agree with the piece before | Why |", "|---|---|---|---|---|---|"]
for m in R["music"]: L.append(f"| {m['chapter']} | {t(m['in_s'])} to {t(m['out_s'])} | {m['track']} | {t(m['from_s'])} to {t(m['to_s'])} | {'-' if m['notes_agree'] is None else m['notes_agree']} | {m['why']} |")
fixed = set(R["events_with_guessed_frame"]); anc = {e[0]: e[1] for e in B.EVENTS}; E = ["| Sound | Film frame(s) | From | Kind, level | What it belongs to |", "|---|---|---|---|---|"]
for e in R["events"]: E.append(f"| {e['id']} | {str(B.FIXED.get(e['id'], e['film_frame'])).strip('[]')}{' (guess)' if e['id'] in fixed else ''} | {'picture' if e['id'] in B.FIXED else '`' + str(anc[e['id']]) + '`'} | {e['kind']}, {e['level']} dB | {e['note']} |")
B_ = ["| Film time | Air | What |", "|---|---|---|"] + [f"| {t(a / 30)} to {t(b / 30)} | {k}, {l} dB | {n} |" for a, b, k, l, _, n in sorted(B.beds())]
p = EP / "review/notes_sound.md"; s = p.read_text(encoding="utf-8")
for k, rows in (("MUSIC", L), ("EVENTS", E), ("AIR", B_)): a, b = f"<!-- AUTO {k} -->", f"<!-- END {k} -->"; i, j = s.index(a) + len(a), s.index(b); s = s[:i] + "\n" + "\n".join(rows) + "\n" + s[j:]
p.write_text(s, encoding="utf-8"); print("notes updated")
