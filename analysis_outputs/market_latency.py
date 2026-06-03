#!/usr/bin/env python3
"""Streaming observation-latency analysis for collected EOD market-data CSVs.

Observation latency = arrival_time_unix_ns - exchange_event_time (ns).
This is how long after the exchange's stated event time the observer received
the message. exchange_event_time is set by the exchange and is identical for the
same trade across all regions, so per-region latency distributions are directly
comparable (subject to clock sync, audited separately).

Read-only: touches only Data/ for input and writes JSON/sample to analysis_outputs/.
"""
import os, json, sys
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "Data")
OUT = os.path.join(ROOT, "analysis_outputs")
REGIONS = ["aws-ap-northeast-1","aws-us-east-1","aws-us-west-2",
           "gcp-asia-northeast1","gcp-us-east1","gcp-us-west1"]
USECOLS = ["exchange_event_time","arrival_time_unix_ns","trade_id","peer_ip"]
CHUNK = 1_000_000
SAMPLE_TARGET = 150_000  # latencies retained per file for plotting

def pct(a, q):
    return float(np.percentile(a, q)) if a.size else None

def analyze(path):
    n=0; neg=0; parse_bad=0
    lat_chunks=[]            # store all latencies (float32 ms)
    arr_min=None; arr_max=None
    peer_counts={}
    for ch in pd.read_csv(path, usecols=USECOLS, chunksize=CHUNK,
                          dtype={"arrival_time_unix_ns":"Int64","trade_id":"string",
                                 "peer_ip":"string","exchange_event_time":"string"}):
        # event time -> ns (pandas 3.0-safe via numpy datetime64)
        ev = pd.to_datetime(ch["exchange_event_time"], utc=True, errors="coerce")
        ev_np = ev.to_numpy(dtype="datetime64[ns]")
        nat = np.isnat(ev_np)
        ev_ns = ev_np.astype("int64").astype("float64")
        ev_ns[nat] = np.nan
        arr = ch["arrival_time_unix_ns"].astype("float64").to_numpy()
        bad = np.isnan(ev_ns) | np.isnan(arr)
        parse_bad += int(bad.sum())
        lat_ms = (arr - ev_ns)/1e6
        lat_ms = lat_ms[~bad]
        n += int(lat_ms.size)
        neg += int((lat_ms < 0).sum())
        lat_chunks.append(lat_ms.astype("float32"))
        # coverage from arrival ns
        a = arr[~np.isnan(arr)]
        if a.size:
            amn=a.min(); amx=a.max()
            arr_min = amn if arr_min is None else min(arr_min,amn)
            arr_max = amx if arr_max is None else max(arr_max,amx)
        # peer ip counts
        vc = ch["peer_ip"].value_counts(dropna=True)
        for ip,c in vc.items():
            peer_counts[ip]=peer_counts.get(ip,0)+int(c)
    lat = np.concatenate(lat_chunks) if lat_chunks else np.array([],dtype="float32")
    # sample for plotting
    if lat.size > SAMPLE_TARGET:
        idx = np.random.default_rng(42).choice(lat.size, SAMPLE_TARGET, replace=False)
        sample = lat[idx]
    else:
        sample = lat
    res = {
        "file": os.path.relpath(path, ROOT),
        "count": n,
        "parse_failures": parse_bad,
        "negative_latency_count": neg,
        "negative_latency_pct": (100.0*neg/n) if n else None,
        "latency_ms": {
            "min": pct(lat,0), "p1": pct(lat,1), "p25": pct(lat,25),
            "median": pct(lat,50), "mean": float(lat.mean()) if lat.size else None,
            "p75": pct(lat,75), "p95": pct(lat,95), "p99": pct(lat,99),
            "p999": pct(lat,99.9), "max": pct(lat,100),
            "std": float(lat.std()) if lat.size else None,
        },
        "arrival_unix_ns_min": float(arr_min) if arr_min is not None else None,
        "arrival_unix_ns_max": float(arr_max) if arr_max is not None else None,
        "duration_hours": ((arr_max-arr_min)/1e9/3600) if (arr_min is not None and arr_max is not None) else None,
        "peer_ip_top": dict(sorted(peer_counts.items(), key=lambda kv:-kv[1])[:8]),
        "peer_ip_unique": len(peer_counts),
    }
    return res, sample

def main():
    results={}
    for r in REGIONS:
        results[r]={}
        for ex in ["coinbase","kraken"]:
            p=os.path.join(DATA,r,f"{ex}_marketdata.csv")
            if not os.path.exists(p) or os.path.getsize(p)==0:
                results[r][ex]={"file": os.path.relpath(p,ROOT), "present": False}
                print(f"[skip] {r}/{ex}: missing", flush=True)
                continue
            print(f"[run ] {r}/{ex} ({os.path.getsize(p)/1e9:.2f} GB) ...", flush=True)
            res, sample = analyze(p)
            res["present"]=True
            results[r][ex]=res
            np.save(os.path.join(OUT, f"sample_{r}_{ex}.npy"), sample)
            m=res["latency_ms"]
            print(f"       n={res['count']:,} median={m['median']:.2f}ms p95={m['p95']:.2f}ms "
                  f"p99={m['p99']:.2f}ms neg={res['negative_latency_pct']:.3f}%", flush=True)
    with open(os.path.join(OUT,"market_latency_results.json"),"w") as f:
        json.dump(results,f,indent=2)
    print("WROTE market_latency_results.json", flush=True)

if __name__=="__main__":
    main()
