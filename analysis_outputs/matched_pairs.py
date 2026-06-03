#!/usr/bin/env python3
"""Matched-trade cross-region confirmation (Coinbase).

For a fixed exchange_event_time window, build trade_id -> observation latency
for every region, intersect on trade_ids seen in ALL regions, then for each
matched trade determine which region observed it first and the per-trade lead.
Because exchange_event_time is identical for a given trade_id across regions,
the difference in latency equals the difference in arrival time (clock-sync
audited separately), so this is a true matched-pair "who sees it first" test.
"""
import os, json
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "Data")
OUT = os.path.join(ROOT, "analysis_outputs")
REGIONS = ["aws-ap-northeast-1","aws-us-east-1","aws-us-west-2",
           "gcp-asia-northeast1","gcp-us-east1","gcp-us-west1"]
WIN_START = np.datetime64("2026-05-23T00:00:00")
WIN_END   = np.datetime64("2026-05-23T00:30:00")
USECOLS = ["exchange_event_time","arrival_time_unix_ns","trade_id"]

def load_region(region):
    path=os.path.join(DATA,region,"coinbase_marketdata.csv")
    out={}
    started=False
    for ch in pd.read_csv(path, usecols=USECOLS, chunksize=500_000,
                          dtype={"arrival_time_unix_ns":"Int64","trade_id":"string",
                                 "exchange_event_time":"string"}):
        ev=pd.to_datetime(ch["exchange_event_time"],utc=True,errors="coerce").to_numpy(dtype="datetime64[ns]")
        evns=ev.astype("int64")
        mask=(ev>=WIN_START)&(ev<WIN_END)
        if mask.any():
            started=True
            sub=ch.loc[mask]
            evns_sub=evns[mask]
            arr=sub["arrival_time_unix_ns"].astype("float64").to_numpy()
            lat=(arr-evns_sub.astype("float64"))/1e6
            for tid,l in zip(sub["trade_id"].to_numpy(), lat):
                # keep min latency per trade_id (first observation if dup)
                if tid not in out or l<out[tid]:
                    out[tid]=float(l)
        elif started:
            break  # passed the window (file is chronological by arrival)
    return out

def main():
    perreg={r:load_region(r) for r in REGIONS}
    for r in REGIONS:
        print(f"{r}: {len(perreg[r])} trades in window", flush=True)
    common=set.intersection(*[set(d) for d in perreg.values()])
    print(f"common matched trades: {len(common)}", flush=True)
    common=sorted(common)
    lat=np.array([[perreg[r][t] for r in REGIONS] for t in common])  # n x 6
    # per-trade winner
    winners=np.argmin(lat,axis=1)
    win_counts={REGIONS[i]:int((winners==i).sum()) for i in range(len(REGIONS))}
    # median latency per region over matched set
    med={REGIONS[i]:float(np.median(lat[:,i])) for i in range(len(REGIONS))}
    # pairwise median lead vs aws-us-east-1 (reference fastest)
    ref=REGIONS.index("aws-us-east-1")
    lead_vs_ref={REGIONS[i]:float(np.median(lat[:,i]-lat[:,ref])) for i in range(len(REGIONS))}
    res={"window":[str(WIN_START),str(WIN_END)],
         "matched_trades":len(common),
         "first_observer_counts":win_counts,
         "first_observer_pct":{k:100.0*v/len(common) for k,v in win_counts.items()},
         "median_latency_ms_matched":med,
         "median_lead_ms_vs_aws_us_east_1":lead_vs_ref}
    with open(os.path.join(OUT,"matched_pairs_results.json"),"w") as f:
        json.dump(res,f,indent=2)
    print(json.dumps(res,indent=2))

if __name__=="__main__":
    main()
