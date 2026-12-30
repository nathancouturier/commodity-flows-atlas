"""One request to UN Comtrade: annual declarations of one year, both flows, all partners, the six-digit codes of the seven groups. At most 15 requests in all (ct/log.txt counts them)."""
import json, os, sys, time, datetime
import requests
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
LOG=S+"ct/log.txt"
CODES="270111,270112,270119,270120,270210,270220,100110,100190,100111,100119,100191,100199,251010,251020,250310,250390,250300,280200,720410,720421,720429,720430,720441,720449,720450,720310,720390,151110,151190"
def made():
    return sum(1 for _ in open(LOG)) if os.path.exists(LOG) else 0
for year in sys.argv[1:]:
    out=S+f"ct/codes_{year}.json"
    if os.path.exists(out): print(year,"on disk"); continue
    if made()>=15: print("15 requests made: stop"); sys.exit(1)
    if os.path.exists(LOG):
        wait=5-(time.time()-os.path.getmtime(LOG))
        if wait>0: time.sleep(wait)
    t0=time.time()
    with open(LOG,"a") as f: f.write(f"{datetime.datetime.utcnow().isoformat()} {year}\n")
    r=requests.get("https://comtradeapi.un.org/data/v1/get/C/A/HS",params={"period":year,"cmdCode":CODES,"flowCode":"M,X","partner2Code":0,"motCode":0,"customsCode":"C00"},timeout=(20,240),headers={"User-Agent":"data-check/1.0"})
    print(year,"HTTP",r.status_code,len(r.content),"bytes",round(time.time()-t0,1),"s")
    if r.status_code!=200:
        print(r.text[:300]); print("refusal or error: stop"); sys.exit(1)
    d=r.json()
    if d.get("error") or not isinstance(d.get("data"),list): print("error:",str(d)[:300]); sys.exit(1)
    print(year,"rows",len(d["data"]),"count",d.get("count"))
    json.dump(d,open(out,"w"))
print("requests made so far:",made())
