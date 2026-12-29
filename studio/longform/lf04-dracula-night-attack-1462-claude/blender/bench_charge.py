"""Runs `shots_charge_test.py <shot> bench <n>` through the queue and samples memory. Usage: python bench_charge.py a,b 20,60,150 [opt=val]"""
import ctypes, json, os, re, subprocess, sys, threading, time
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__)); shots, ns, *opts = sys.argv[1:]
class MS(ctypes.Structure): _fields_ = [("l", wintypes.DWORD), ("load", wintypes.DWORD)] + [(k, ctypes.c_ulonglong) for k in ("total", "avail", "tp", "ap", "tv", "av", "ae")]
def ram(): m = MS(); m.l = ctypes.sizeof(m); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); return (m.total - m.avail) / 2 ** 30
def smi(): return int(subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout.split()[0])
def proc():
    o = subprocess.run(["tasklist", "/fi", "imagename eq blender.exe", "/fo", "csv", "/nh"], capture_output=True, text=True).stdout; return max([int(re.sub(r"\D", "", l.split('","')[-1])) / 2 ** 20 for l in o.splitlines() if "blender" in l] or [0])
for s in shots.split(","):
    for n in ns.split(","):
        pk = dict(gpu=0, ram=0, blender=0); stop = []; r0 = ram(); g0 = smi()
        def poll():
            while not stop: pk["gpu"] = max(pk["gpu"], smi()); pk["ram"] = max(pk["ram"], ram()); pk["blender"] = max(pk["blender"], proc()); time.sleep(.15)
        t = threading.Thread(target=poll); t.start(); o = subprocess.run([sys.executable, os.path.join(HERE, "run_blender.py"), os.path.join(HERE, "shots_charge_test.py"), s, "bench", n, *opts], capture_output=True, text=True).stdout; stop.append(1); t.join()
        fr = [float(x) for x in re.findall(r"1920x1080 ([\d.]+)s", o)]; b = re.search(r"BUILD.* ([\d.]+)s", o); bad = [l for l in o.splitlines() if re.search(r"rror|memory|only \d", l)]
        print(json.dumps(dict(shot=s, riders=int(n), build_s=b and float(b[1]), frames_s=fr, gpu_peak_MiB=pk["gpu"], gpu_idle=g0, blender_GB=round(pk["blender"], 2), sys_GB=round(pk["ram"], 1), sys_before=round(r0, 1), notes=bad[:3])), flush=True)
