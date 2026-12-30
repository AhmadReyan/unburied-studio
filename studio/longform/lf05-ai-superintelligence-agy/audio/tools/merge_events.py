"""Exact picture frames for the sounds: review/events_*.json + the table in review/notes_cards.md -> audio/event_frames.json {sound id: film frame, or a list of frames}.
A changed file needs one new run of this script, then build_mix.py. A sound whose picture event is missing is left out here; build_mix.py then uses its word anchor and lists it as a guess (or skips it, if it has no anchor)."""
import json, re, sys; from pathlib import Path
EP = Path(__file__).resolve().parents[2]
# sound id: (file, row, words in the event text (regular expression), which one: 0 = first, -1 = last, "all" = list)
RULES = {f"{r}_{k}": ("lab", r, p, w) for r in ("s01", "s46", "s54") for k, p, w in (("slam", "door hits", 0), ("bolts", "^bolt", "all"), ("body", "shoulder|body", 0), ("fists", "^fist(?!.*far)", "all"), ("far", "^fist.*far", "all"), ("slide", "palms?.*(slid|slip)", 0))}
RULES |= {
    "s04_press": ("lab", "s04", "CANCEL is pressed", 0), "s49_press": ("lab", "s49", "CANCEL is pressed", 0), "s37_visor": ("lab", "s37", "visor lights", 0), "s45_run": ("lab", "s45", "running step", "all"), "s45_lamps": ("lab", "s45", "corridor lamp", "all"),
    "s57_sent": ("lab", "s57", "call goes through", 0), "s57_bolts": ("lab", "s57", "bolts slide", 0), "s57_door": ("lab", "s57", "starts to slide", 0), "s57_step": ("lab", "s57", "first step", 0), "s57_hand": ("lab", "s57", "hand rests", 0),
    "s08_start": ("world", "s08", "race off", 0), "s08_pass": ("world", "s08", "pass the camera", 0), "s09_pops": ("world", "s09", "bursts", "all"), "s10_up": ("world", "s10", "pops up", "all"), "s10_pops": ("world", "s10", "bursts", "all"),
    "s11_pops": ("world", "s11", "bursts", "all"), "s11_fire": ("world", "s11", "catches fire", 0), "s11_crash": ("world", "s11", "crash", 0), "s11_pass": ("world", "s11", "shoots past", "all"),
    "s14_lean": ("world", "s14", "begins to lean", 0), "s14_thud": ("world", "s14", "hits the floor", 0), "s14_bounce": ("world", "s14", "bounces", 0), "s44_tide": ("world", "s44", "clips slide in", 0), "s44_fence": ("world", "s44", "fence boards", "all"), "s44_wall": ("world", "s44", "reach the house", 0), "s44_window": ("world", "s44", "window light", 0),
    "s52_g1": ("world", "s52", "grapes", 0), "s52_g2": ("world", "s52", "bread", 0), "s52_g3": ("world", "s52", "cup", 0), "s52_g4": ("world", "s52", "doll", 0),
    **{f"{r}_paws": ("dog", r, "footfall", "all") for r in ("s27", "s28", "s29", "s30")}, "s29_press": ("dog", "s29", "button down", 0), "s30_press": ("dog", "s30", "button down", 0), "s32_down": ("dog", "s32", "body touches", 0), "s32_palm": ("dog", "s32", "palm rests", 0), "s34_cup": ("dog", "s34", "closes on the cup", 0), "s34_switch": ("dog", "s34", "close on the switch", 0),
    "s23_hand": ("aether", "s23", "hand is closed", 0), "s23_lamp": ("aether", "s23", "LAMP CLICK", 0), "s41_turn": ("aether", "s41", "begins to turn", 0), "s48_palm": ("aether", "s48", "PALM ON GLASS", 0), "s56_steps": ("aether", "s56", "step back", "all"),
    "s05_thud": ("cards", "s05", "FICTION lands", 0), "s13_pause": ("cards", "s13", "PAUSED", 0), "s53_cover": ("cards", "s53", "covers the button", -1), "s53_reach": ("cards", "s53", "reaches the button", -1),
}
def read():
    E = {f: json.loads((EP / f"review/events_{f}.json").read_text(encoding="utf-8")) for f in ("lab", "world", "dog", "aether")}; E["cards"] = []
    for m in re.finditer(r"^\| ([\d][^|]*)\| (s\d+) \|(.*)\|\s*$", (EP / "review/notes_cards.md").read_text(encoding="utf-8"), re.M):
        n = [int(x) for x in re.findall(r"\d{3,5}", m[1])]; E["cards"] += [dict(row=m[2], event=m[3], frame=f) for f in n]
    return E
def main():
    E = read(); old = json.loads(p.read_text(encoding="utf-8")) if (p := EP / "audio/event_frames.json").exists() else {}; out, missing = {}, []; rows = {s["id"]: s for s in json.loads((EP / "shots_raw.json").read_text(encoding="utf-8"))}
    for i, (f, row, pat, w) in RULES.items():
        h = sorted(e["frame"] for e in E[f] if e["row"] == row and re.search(pat, e["event"], re.I))
        if not h: missing.append(i); continue
        bad = [x for x in h if not rows[row]["start_frame"] <= x < rows[row]["end_frame"]]; assert not bad, (i, bad, "outside its row")
        out[i] = h if w == "all" else h[w]
    p.write_text("{\n" + ",\n".join(f' "{k}": {json.dumps(v)}' for k, v in out.items()) + "\n}\n", encoding="utf-8")
    print(len(out), "sounds have exact frames; not in the files:", ", ".join(missing) or "none"); [print("changed:", k, old.get(k), "->", out.get(k)) for k in sorted(set(old) | set(out)) if old and old.get(k) != out.get(k)]
if __name__ == "__main__": main()
