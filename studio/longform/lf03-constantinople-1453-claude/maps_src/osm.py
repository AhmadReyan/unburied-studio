import json,sys,urllib.request,urllib.parse
q='[out:json][timeout:60];(way["historic"~"city_?wall|citywalls"](40.98,28.90,41.05,29.0);way["barrier"="city_wall"](40.98,28.90,41.05,29.0);node["historic"~"city_gate"](40.98,28.90,41.05,29.0);way["historic"~"city_gate"](40.98,28.90,41.05,29.0););out geom tags;'
for u in("https://overpass-api.de/api/interpreter","https://overpass.kumi.systems/api/interpreter"):
    try:
        r=urllib.request.Request(u,data=urllib.parse.urlencode({"data":q}).encode(),headers={"User-Agent":"map-tool/1.0"})
        d=json.load(urllib.request.urlopen(r,timeout=90)); break
    except Exception as e: print(u,e)
json.dump(d,open(sys.argv[1],"w"))
for e in d["elements"]:
    n=e.get("tags",{}).get("name","")
    g=e.get("geometry") or [{"lat":e.get("lat"),"lon":e.get("lon")}]
    print(n[:34],len(g),[(round(p["lat"],4),round(p["lon"],4)) for p in (g[0],g[-1])])
