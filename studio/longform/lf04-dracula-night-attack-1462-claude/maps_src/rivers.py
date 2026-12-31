"""River centre lines from OpenStreetMap (ODbL) -> rivers.json {key: [[lon,lat],...] pieces}. Usage: rivers.py out.json"""
import json,subprocess,sys,time
Q={"danube":'way["waterway"~"river|canal"]["name"~"Dun[aă]re|Дунав|Dunav|Дунав"](43.1,20.0,47.6,29.9)',
"big":'way["waterway"="river"]["name"~"^(Olt|Oltul|Jiu|Jiul|Argeș|Dâmbovița|Ialomița|Buzău|Siret|Prut|Prahova|Teleajen|Vedea|Teleorman|Motru|Gilort|Lotru|Neajlov|Râmnicu Sărat|Bârsa|Mureș|Topolog|Cerna)$"](43.2,21.9,46.6,29.0)',
"south":'way["waterway"="river"]["name"~"(Марица|Искър|Янтра|Осъм|Вит|Тунджа|Огоста|Русенски Лом|Meriç|Έβρος)"](40.6,22.5,44.3,27.0)'}
out={}
for k,q in Q.items():
    for u in ["https://overpass-api.de/api/interpreter"]*4:
        # curl uses the Windows certificate store and verifies the server; no check is switched off
        r=subprocess.run(["curl","-sS","--fail","-m","200","-A","map-tool/1.0","--data-urlencode",f"data=[out:json][timeout:170];{q};out geom tags;",u],capture_output=True)
        try: d=json.loads(r.stdout.decode("utf8")); break
        except Exception as e: print(k,u,r.returncode,r.stderr.decode()[:200],e); time.sleep(20)
    else: raise SystemExit("no data")
    out[k]=[{"n":e["tags"].get("name",""),"p":[[round(p["lon"],5),round(p["lat"],5)] for p in e["geometry"]]} for e in d["elements"] if e.get("geometry")]
    print(k,len(out[k]),sum(len(x["p"]) for x in out[k]),sorted({x["n"] for x in out[k]})[:60])
json.dump(out,open(sys.argv[1],"w",encoding="utf8"),ensure_ascii=False)
