"""Opening of 2026-12-27 (Reyan: the fight hook). New lines for s00 and s01 only; from film frame 616 on nothing moves. Reads backup_hook_v2 as the old state. Usage: hook_voice2.py [apply]"""
import json, sys
import hook_voice as H
import numpy as np, soundfile as sf, asyncio
EP, SR, FPS = H.EP, H.SR, H.FPS; OLD = EP / "backup_hook_v2"; CUT = 616
L = [("Dracula cuts his way through the Ottoman camp, to reach one man.", .68, "+9%"), ("Sultan Mehmed, who took Constantinople.", 4.47, None), ("One blow, and the war might be over.", 7.05, None),
     ("That was the plan. This is what really happened.", 9.75, "-3%"), ("In June 1462, Dracula rode into a camp of tens of thousands of men, to kill one of them.", 13.35, None)]
ROWS = [("s00", "3D", (0, 1, 2), 0, 276, "The plan, as a fight in the burning camp: Dracula kills a janissary, the sultan fights back, their eyes meet; the picture stops before the blades touch. (D2, D8)"), ("s01", "CLIPS", (3, 4), 276, 616, "Torches light at the forest edge; hundreds ride out; the camp, and at its heart the red tents. (D1-D7)")]
async def go():
    sem = asyncio.Semaphore(4); return await asyncio.gather(*(H.tts(t, H.NARR[0], r or H.NARR[1], H.NARR[2], sem) for t, _, r in L))
def main():
    c = asyncio.run(go()); old, sr = sf.read(str(OLD / "voice.wav")); assert sr == SR; cut = int(CUT * SR / FPS); new = np.zeros((cut, 2)); paras = []
    for (t, st, _), (a, w) in zip(L, c):
        x = np.column_stack([a, a]) * .92; x *= min(1, .95 / np.abs(x).max()); i = int(st * SR); ww = [[q, round(st + b, 3), round(st + e, 3)] for q, b, e in w]; print(f"{st:6.2f} - {ww[-1][2]:6.2f}  {t}"); assert i + len(x) < cut + SR and (not paras or st > paras[-1]["words"][-1][2] + .15), t; x = x[:cut - i]; new[i:i + len(x)] += x; paras.append(dict(speaker=None, text=t, start_s=st, end_s=ww[-1][2], words=ww))
    for q in paras: print([(w[0], round(w[1] * FPS)) for w in q["words"]])
    assert np.abs(old[cut - 200:cut]).max() < 1e-3
    if "apply" not in sys.argv: sf.write(str(EP / "review/hook3/voice_try.wav"), new, SR); return
    v = np.concatenate([new, old[cut:]]); assert len(v) == len(old); sf.write(str(EP / "audio/voice.wav"), v, SR, subtype="PCM_24"); R = json.loads((OLD / "shots_raw.json").read_text(encoding="utf-8")); keep = [r for r in R if r["start_frame"] >= CUT]; assert keep[0]["start_frame"] == CUT and len(R) - len(keep) == 2
    first = [dict(id=i, chapter=1, kind=k, note=n, paras=[paras[q] for q in ls], start_frame=a, end_frame=b, frames=b - a) for i, k, ls, a, b, n in ROWS]
    for r in first:
        for q in r["paras"]: assert r["start_frame"] / FPS < q["start_s"] and q["end_s"] < r["end_frame"] / FPS, (r["id"], q["text"])
    (EP / "shots_raw.json").write_text(json.dumps(first + keep, ensure_ascii=False, indent=1), encoding="utf-8"); tl = json.loads((OLD / "timeline.json").read_text(encoding="utf-8")); tl["words"] = [w for q in paras for w in q["words"]] + [w for w in tl["words"] if w[1] * FPS >= CUT]; (EP / "audio/timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1), encoding="utf-8"); print("APPLIED")
main()
