"""F37 : analyse pré-enregistrée (protocole-reserve-performance-F37.md, règle figée). Usage : analyze_f37.py CA.jsonl CB.jsonl OUT.json"""
import json, sys
from scipy.stats import beta


def cp_low(k, n, a=0.05):
    return 0.0 if k == 0 else float(beta.ppf(a / 2, k, n - k + 1))


def cp_up(k, n, a=0.05):
    return 1.0 if k == n else float(beta.ppf(1 - a / 2, k + 1, n - k))


def load(path):
    rows, seen = [], set()
    for line in open(path, encoding="utf-8"):
        r = json.loads(line)
        key = (r["family"], r["length"], r["snr"], r["index"])
        assert "crash" not in r and key not in seen, key
        seen.add(key)
        x = r["P1"]["arms"]["B"]["performance"]
        e = x["engine"]
        rows.append(dict(key=key, ms=x["ms"], inept=bool(x["inept"]), stable=x["stable"], reserve=e["limit"] - e["worstPS"], spread=e["worstPS"] - e["nominalPS"]))
    return rows


dev, val = load(sys.argv[1]), load(sys.argv[2])
published = {}
out = dict(n_dev=len(dev), n_val=len(val), inept_dev=sum(r["inept"] for r in dev), inept_val=sum(r["inept"] for r in val),
           unstable=[r["key"] for r in dev + val if r["stable"] is False])
for name, sign in (("reserve", -1), ("spread", +1)):       # signal = reserve <= t  /  spread >= t
    pos = [r[name] for r in dev if r["inept"]]
    t = max(pos) if sign < 0 else min(pos)
    flag = (lambda v: v <= t) if sign < 0 else (lambda v: v >= t)
    rate = lambda rows: sum(flag(r[name]) for r in rows if not r["inept"]) / sum(1 for r in rows if not r["inept"])
    vp = [r for r in val if r["inept"]]
    res = dict(threshold=t, alert_rate_dev=rate(dev), alert_rate_val=rate(val), val_inept_flagged=sum(flag(r[name]) for r in vp), val_inept=len(vp),
               val_inept_values=[r[name] for r in vp], dev_inept_values=pos,
               median_nonInept_dev=sorted(r[name] for r in dev if not r["inept"])[len([1 for r in dev if not r["inept"]]) // 2])
    res["adopted"] = bool(res["alert_rate_dev"] <= 0.30 and res["alert_rate_val"] <= 0.30 and res["val_inept_flagged"] == res["val_inept"] and res["val_inept"] > 0)
    out[name] = res
json.dump(out, open(sys.argv[3], "w"), indent=1)
print(json.dumps(out, indent=1))
