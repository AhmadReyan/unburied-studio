import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shotlib import *
import fx
sys.path.insert(0, os.path.normpath(os.path.join(kit.EP, "..", "..", "vendor")))
import sand3d as s3d
@shot("t1", row="s01", at=0, frames=30)
def t1(c, F):
    exp = look("night", az=300); k = kit.Mesh(); k.box(-5, 5, -8, 8, -.1, 0); k.obj("floor", [fx.water("floor", ripple=0.)], c)
    k = kit.Mesh(); k.lathe([(.0, 0), (.4, 0), (.3, 1.6), (0, 1.9)]); k.obj("man", [kit.mat_plain("p", (.7, .68, .62), .3)], c, 40)
    a = fx.air(c, (-5, -8, 0), (5, 8, 5), .05); fx.beam(c, (0, 0, 5), (0, 0, 0), 900, 30, (1., .85, .6)); fx.reflections(); fx.finish(); cam_move([(1, (0, -5, 1.4), (0, 0, 1)), (F, (.4, -4.6, 1.4), (0, 0, 1))], 35); return .6
if __name__ == "__main__": main()
