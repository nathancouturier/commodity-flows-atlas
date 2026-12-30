import json, sys
S="/tmp/claude-0/s/976777888693/scratchpad/conduct/rev_codes/"
y,rep,par,flow,pre=sys.argv[1:6]
d=json.load(open(S+f"ct/codes_{y}.json"))["data"]
rows=[r for r in d if str(r["reporterCode"])==rep and str(r["partnerCode"])==par and r["flowCode"]==flow and str(r["cmdCode"]).startswith(pre)]
print(len(rows)); 
if rows: print(sorted(rows[0].keys()))
for r in rows: print({k:r[k] for k in ("cmdCode","classificationCode","qtyUnitCode","qty","isQtyEstimated","altQtyUnitCode","altQty","netWgt","isNetWgtEstimated","grossWgt","primaryValue","cifvalue","fobvalue","isReported","isAggregate","legacyEstimationFlag") if k in r})
