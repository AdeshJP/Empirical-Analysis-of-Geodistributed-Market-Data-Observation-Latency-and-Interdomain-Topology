#!/usr/bin/env python3
import os, json, csv
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT=os.path.join(ROOT,"analysis_outputs")
REGIONS=["aws-ap-northeast-1","aws-us-east-1","aws-us-west-2",
         "gcp-asia-northeast1","gcp-us-east1","gcp-us-west1"]
mkt=json.load(open(os.path.join(OUT,"market_latency_results.json")))
net=json.load(open(os.path.join(OUT,"network_probe_results.json")))
CB="ws-feed.exchange.coinbase.com:443"; KR="ws.kraken.com:443"
def g(d,*ks):
    for k in ks:
        if d is None: return ""
        d=d.get(k) if isinstance(d,dict) else None
    return "" if d is None else d
rows=[]
for r in REGIONS:
    prov="aws" if r.startswith("aws") else "gcp"
    cb=mkt[r]["coinbase"]; kr=mkt[r]["kraken"]
    cbl=cb.get("latency_ms",{}) if cb.get("present") else {}
    krl=kr.get("latency_ms",{}) if kr.get("present") else {}
    rtt=net.get(r,{}).get("ping_rtt_avg_ms",{}).get(CB,{}) if net.get(r,{}).get("present") else {}
    rttk=net.get(r,{}).get("ping_rtt_avg_ms",{}).get(KR,{}) if net.get(r,{}).get("present") else {}
    tcp=net.get(r,{}).get("tcp_tls_connect_ms",{}).get(CB,{}) if net.get(r,{}).get("present") else {}
    hop=net.get(r,{}).get("hop_counts",{}).get(CB,{}) if net.get(r,{}).get("present") else {}
    def rnd(v): return round(v,3) if isinstance(v,(int,float)) else ""
    rows.append({
        "region":r,"cloud":prov,
        "coinbase_present":cb.get("present",False),
        "coinbase_count":cb.get("count",""),
        "coinbase_median_ms":rnd(cbl.get("median")),
        "coinbase_mean_ms":rnd(cbl.get("mean")),
        "coinbase_p95_ms":rnd(cbl.get("p95")),
        "coinbase_p99_ms":rnd(cbl.get("p99")),
        "coinbase_max_ms":rnd(cbl.get("max")),
        "kraken_present":kr.get("present",False),
        "kraken_count":kr.get("count","") if kr.get("present") else "",
        "kraken_median_ms":rnd(krl.get("median")),
        "kraken_p95_ms":rnd(krl.get("p95")),
        "kraken_p99_ms":rnd(krl.get("p99")),
        "kraken_max_ms":rnd(krl.get("max")),
        "edge_ping_rtt_median_ms_coinbase":rnd(rtt.get("median")),
        "edge_ping_rtt_median_ms_kraken":rnd(rttk.get("median")),
        "tcp_tls_connect_median_ms_coinbase":rnd(tcp.get("median")),
        "traceroute_hop_count_median":rnd(hop.get("median")),
        "probe_t_min":net.get(r,{}).get("t_min","") if net.get(r,{}).get("present") else "",
        "probe_t_max":net.get(r,{}).get("t_max","") if net.get(r,{}).get("present") else "",
        "coinbase_duration_hours":rnd(cb.get("duration_hours")) if cb.get("present") else "",
    })
cols=list(rows[0].keys())
with open(os.path.join(OUT,"region_comparison.csv"),"w",newline="") as f:
    w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); w.writerows(rows)
print("wrote region_comparison.csv")
for r in rows: print(r["region"],r["coinbase_median_ms"],r["kraken_median_ms"],r["edge_ping_rtt_median_ms_coinbase"])
