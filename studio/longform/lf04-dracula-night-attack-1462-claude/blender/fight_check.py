"""Numbers and stick figures of the hook fight without rendering: wrist angle, blade over the own face, blade speed, planted feet, blade against bodies. Writes review/hook3/check.json"""
import os, sys, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, math, shots_hook as H, kit
from fight import A, LG, S, rot
def proj(cam, q):
    p, t, _, l = cam[:4]; p, t = np.array(p, float), np.array(t, float); z = (t - p) / np.linalg.norm(t - p); x = np.cross(z, A(0, 0, 1)); x /= np.linalg.norm(x); y = np.cross(x, z); d = np.asarray(q) - p; D = max(.05, d @ z); return [960 + d @ x / D * l / 36 * 1920, 540 - d @ y / D * l / 36 * 1920, D]
def seg(p, a, b): ab = b - a; u = float(np.clip((p - a) @ ab / (ab @ ab), 0, 1)); return float(np.linalg.norm(p - a - ab * u)), u
def body(f, t):
    J = f.solve(t); w = lambda q: J["o"] + J["Rw"] @ (np.asarray(q) * J["k"]); P = J["P"]; O = A(0, 0, J["z"] + S.REST); r = dict(head=w(J["W"] + J["Rc"] @ A(.03, 0, .50)), neck=w(J["W"] + J["Rc"] @ A(0, 0, .33)), hip=w(O), chest=w(J["W"] + J["Rc"] @ A(0, 0, .18)))
    for sd, y in (("L", 1), ("R", -1)):
        hip = O + J["Rp"] @ A(0, .092 * y, -.03); an = P["f" + sd] + rot(P["y" + sd], P["p" + sd]) @ A(-.13, 0, .08); po = J["Rp"] @ A(1, .18 * y, 0) + .35 * rot(P["y" + sd])[:, 0]; kn = S.ik(hip, an, LG, LG, po); r["leg" + sd] = [w(hip), w(kn), w(an), w(an + rot(P["y" + sd]) @ A(.2, 0, -.06))]; sh, el, wr, fd = J["H"][sd]; r["arm" + sd] = [w(sh), w(el), w(wr)]
    r["blade"] = list(f.blade(t)); fd = J["H"]["R"][3]; r["wrist"] = math.degrees(math.acos(float(np.clip(fd @ J["M"][:, 2], -1, 1)))); r["N"] = J["Rw"] @ J["P"]["nR"]; r["fd"] = J["Rw"] @ fd; r["edge"] = J["Rw"] @ J["M"][:, 0]; return r
def main():
    v, j, p, ck = H.kill(92); sets = [("s00a", 92, [v, j], lambda f: H.cam_kill(f, ck), ck)]; m, a, p, ck1 = H.answer(58); sets.append(("s00b", 58, [m, a], H.cam_answer, ck1)); v, j, p, ck2 = H.assault(62); sets.append(("s00c", 62, [v, j], H.cam_assault, ck2)); v, m, p, q, ck3 = H.duel(64); sets.append(("s00d", 64, [v, m], H.cam_duel, ck3)); out = {}
    for sid, F, men, cam, ck in sets:
        fr = []; bad = [{} for _ in men]; prev = [None] * len(men)
        for f in range(1, F + 1):
            t = ck(f); B = [body(m, t) for m in men]; c = cam(f); row = []
            for i, b in enumerate(B):
                g = lambda k, x: bad[i].setdefault(k, []).append((f, round(float(x), 2)))
                if b["wrist"] > 108: g("wrist", b["wrist"])
                h = np.array(proj(c, b["head"])); r = .125 / h[2] * c[3] / 36 * 1920; s0, s1 = (np.array(proj(c, q)) for q in b["blade"]); d, u = seg(h[:2], s0[:2], s1[:2]); front = s0[2] + (s1[2] - s0[2]) * u < h[2]
                if d < r and front: g("own face crossed", d / r)
                for k, o in enumerate(B):   # the blade over the other man's face, on screen and in front of it
                    if k == i: continue
                    ho = np.array(proj(c, o["head"])); ro = .125 / ho[2] * c[3] / 36 * 1920; do, uo = seg(ho[:2], s0[:2], s1[:2])
                    if do < ro and s0[2] + (s1[2] - s0[2]) * uo < ho[2] + .1: g("other's face crossed", do / ro)
                if seg(b["head"], *b["blade"])[0] < .16: g("blade in own head", seg(b["head"], *b["blade"])[0])
                for k, o in enumerate(B):
                    if k != i:
                        for nm, q, rr in (("chest", o["chest"], .17), ("head", o["head"], .12)):
                            e = seg(q, *b["blade"])[0]
                            if e < rr: g("through the other's " + nm, e)
                if prev[i]:
                    a0 = prev[i]; roll = math.degrees(math.acos(float(np.clip(a0["edge"] @ b["edge"], -1, 1)))); 
                    if roll > 50: g("blade turns/frame", roll)
                    if np.linalg.norm(a0["blade"][1] - b["blade"][1]) > .75: g("tip m/frame", np.linalg.norm(a0["blade"][1] - b["blade"][1]))
                prev[i] = b; row.append(dict(head=[*h[:2], r], pts={k: [proj(c, q)[:2] for q in ([b["neck"], b["chest"], b["hip"]] if k == "spine" else b[k])] for k in ("spine", "legL", "legR", "armL", "armR", "blade")}))
            fr.append(row)
        out[sid] = fr
        for i, m in enumerate(men): print("CHECK", sid, m.who[0], {k: (len(v), v[:9]) for k, v in bad[i].items()})
    json.dump(out, open(os.path.join(kit.EP, "review/hook3/check.json"), "w"))
main()
