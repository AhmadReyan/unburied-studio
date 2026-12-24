import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shotlib import *
@shot("t1", row="s27", at=0, frames=60)
def t1(c, F):
    import build_walls as W
    W.build(c, damage=1.0, bridge=False, city=False); exp = look("night", az=300)
    T = W.terrain_fns(1.0, W.BREACH_X, W.BREACH_HW)
    a, z = (40, -44, 5), (43, -42, 5)
    S.crowd(c, "janissary", "march", (45, -36, 74, -26), 40, seed=1, heading=90, lod=0, ground=lambda x, y: T["para"](x, y))
    torches(c, [(48 + 5 * i, -30 + (i % 3) * 3, 2.6) for i in range(6)], a)
    cam_move([(1, a, (60, -20, 2)), (F, z, (61, -18, 3))], 32); return exp
if __name__ == "__main__": main()
