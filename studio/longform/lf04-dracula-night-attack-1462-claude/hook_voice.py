"""New opening (Reyan, 2026-12-25): records the lines with the narrator of build_voice.py and prints how they fit into the first 1274 frames. Changes nothing else."""
import asyncio, re, sys
from pathlib import Path
src = (Path(__file__).resolve().parent / "build_voice.py").read_text(encoding="utf-8").rsplit("asyncio.run(main())", 1)[0]
exec(compile(src, "build_voice.py", "exec"))
LINES = ["Dracula stands over the sultan, with his sword raised. One blow, and the war might be over.",
         "That was the plan. This is what really happened.",
         "In June 1462, Dracula rode into a camp of tens of thousands of men, to kill one of them. Mehmed, the sultan who had taken Constantinople.",
         "His riders came with torches and horns. They found a great tent. They charged.",
         "It was the wrong one.",
         "This Dracula was no vampire. He was a real prince, named Vlad.",
         "And the man who would take his throne was not the sultan. It was his own little brother."]
HRATE = {4: "-12%", 1: "-3%"}
async def go():
    sem = asyncio.Semaphore(4); return await asyncio.gather(*(tts(t, NARR[0], HRATE.get(i, NARR[1]), NARR[2], sem) for i, t in enumerate(LINES)))
CUT = 1274                                    # film frame where "It began twenty years earlier" starts its row: nothing from here on may move
START = [.45, 6.75, 10.40, 20.75, 27.60, 30.40, 35.10]     # seconds, one per line
ROWSPEC = [("s00", "3D", (0,), 0, "The plan: the red tent. Dracula behind the sultan, the blade going up. It never lands. (D2, D8)"),
           ("s01", "CLIPS", (1, 2), 196, "Torches light at the forest edge; hundreds ride out; the camp, and at its heart the red tents. (D1-D7)"),
           ("s02", "CLIPS", (3,), 616, "The riders come in, the great tent, the charge. (D8)"),
           ("s03", "CLIPS", (4,), 819, "The open door of the great tent: an empty seat."),
           ("s04", "CLIPS", (5, 6), 906, "Vlad as a silhouette and the outline of Wallachia; a rider seen from behind; two boys at a gate. (D6, D9, D17)")]
def apply():
    c = asyncio.run(go()); old, sr = sf.read(str(EP / "backup_old_opening/voice.wav")); assert sr == SR; cut = int(CUT * SR / FPS); new = np.zeros((cut, 2)); paras = []
    for t, st, (a, w) in zip(LINES, START, c):
        x = np.column_stack([a, a]) * .92; x *= min(1, .95 / np.abs(x).max()); i = int(st * SR); assert i + len(x) < cut and (not paras or st > paras[-1]["words"][-1][2] + .2), t; new[i:i + len(x)] += x
        ww = [[q, round(st + b, 3), round(st + e, 3)] for q, b, e in w]; paras.append({"speaker": None, "text": t, "start_s": st, "end_s": ww[-1][2], "words": ww})
    assert np.abs(old[cut - 200:cut]).max() < 1e-3, "the old voice is speaking at the cut"
    v = np.concatenate([new, old[cut:]]); assert len(v) == len(old); sf.write(str(EP / "audio/voice.wav"), v, SR, subtype="PCM_24")
    rows = json.loads((EP / "backup_old_opening/shots_raw.json").read_text(encoding="utf-8")); keep = [r for r in rows if r["start_frame"] >= CUT]; assert keep[0]["start_frame"] == CUT and len(rows) - len(keep) == 4
    ends = [r[3] for r in ROWSPEC[1:]] + [CUT]; first = [dict(id=i, chapter=1, kind=k, note=n, paras=[paras[q] for q in ls], start_frame=a, end_frame=b, frames=b - a) for (i, k, ls, a, n), b in zip(ROWSPEC, ends)]
    for r in first:
        for p in r["paras"]: assert r["start_frame"] / FPS < p["start_s"] and p["end_s"] < r["end_frame"] / FPS, (r["id"], p["text"])
    (EP / "shots_raw.json").write_text(json.dumps(first + keep, ensure_ascii=False, indent=1), encoding="utf-8")
    tl = json.loads((EP / "backup_old_opening/timeline.json").read_text(encoding="utf-8")); tl["words"] = [w for p in paras for w in p["words"]] + [w for w in tl["words"] if w[1] * FPS >= CUT]; (EP / "audio/timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1), encoding="utf-8")
    for r in first: print(r["id"], r["start_frame"], r["end_frame"], [(w[0], round(w[1] * FPS) - r["start_frame"]) for p in r["paras"] for w in p["words"]])


if __name__ == "__main__": apply()
