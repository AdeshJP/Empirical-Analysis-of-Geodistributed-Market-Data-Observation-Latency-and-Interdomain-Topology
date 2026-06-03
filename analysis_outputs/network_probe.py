#!/usr/bin/env python3
"""Network-probe analysis from network_probe.jsonl per region.

Extracts:
  ping            -> ICMP RTT (rtt min/avg/max/mdev parsed from stdout), packet loss
  tcp_connect_*   -> TCP+TLS connect ms (tcp_tls_connect_ms)
  traceroute      -> ASN path (hop_asns), hop count
  endpoint_geolocation -> CloudFlare edge city/country/org per endpoint
  origin_asn      -> observer's own ASN/country
Read-only over Data/; writes JSON + samples to analysis_outputs/.
"""
import os, json, re
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "Data")
OUT = os.path.join(ROOT, "analysis_outputs")
REGIONS = ["aws-ap-northeast-1","aws-us-east-1","aws-us-west-2",
           "gcp-asia-northeast1","gcp-us-east1","gcp-us-west1"]

RTT_RE = re.compile(r"rtt min/avg/max/mdev = ([\d.]+)/([\d.]+)/([\d.]+)/([\d.]+) ms")
LOSS_RE = re.compile(r"(\d+)% packet loss")

def stats(a):
    a=np.asarray(a,dtype="float64")
    a=a[~np.isnan(a)]
    if a.size==0: return None
    return {"count":int(a.size),"min":float(a.min()),"median":float(np.percentile(a,50)),
            "mean":float(a.mean()),"p95":float(np.percentile(a,95)),
            "p99":float(np.percentile(a,99)),"max":float(a.max()),"std":float(a.std())}

def analyze(path):
    # per-endpoint accumulators
    rec_counts={}
    ping_rtt={}      # endpoint -> list of avg rtt
    ping_loss={}     # endpoint -> list of loss%
    tcp_ms={}        # endpoint -> list of tcp_tls_connect_ms
    tcp_fail={}      # endpoint -> failures (ok false)
    geo={}           # endpoint -> set of (ip,city,country,org)
    origin=set()     # (asn,country,prefix)
    asn_paths={}     # endpoint -> Counter of tuple(non-empty asn path)
    hop_counts={}    # endpoint -> list of hop counts
    t_min=None; t_max=None
    with open(path) as f:
        for line in f:
            line=line.strip()
            if not line: continue
            try: r=json.loads(line)
            except Exception: continue
            rt=r.get("record_type")
            rec_counts[rt]=rec_counts.get(rt,0)+1
            ep=r.get("endpoint","?")
            ts=r.get("timestamp_utc")
            if ts:
                t_min=ts if t_min is None or ts<t_min else t_min
                t_max=ts if t_max is None or ts>t_max else t_max
            if rt=="ping":
                out=r.get("stdout","") or ""
                m=RTT_RE.search(out)
                if m: ping_rtt.setdefault(ep,[]).append(float(m.group(2)))
                lm=LOSS_RE.search(out)
                if lm: ping_loss.setdefault(ep,[]).append(float(lm.group(1)))
            elif rt in ("tcp_connect_hostname","tcp_connect_ip"):
                v=r.get("tcp_tls_connect_ms")
                if r.get("ok") and v is not None:
                    tcp_ms.setdefault(ep,[]).append(float(v))
                elif not r.get("ok"):
                    tcp_fail[ep]=tcp_fail.get(ep,0)+1
            elif rt=="endpoint_geolocation":
                geo.setdefault(ep,set()).add((r.get("ip"),r.get("city"),r.get("country"),r.get("org")))
            elif rt=="origin_asn":
                origin.add((r.get("asn"),r.get("country"),r.get("prefix")))
            elif rt=="traceroute":
                ap=tuple(a for a in (r.get("asn_path") or []) if a)
                if ap:
                    asn_paths.setdefault(ep,{})
                    asn_paths[ep][ap]=asn_paths[ep].get(ap,0)+1
                hops=r.get("hop_asns") or []
                if hops: hop_counts.setdefault(ep,[]).append(len(hops))
    res={"record_counts":rec_counts,"t_min":t_min,"t_max":t_max,
         "ping_rtt_avg_ms":{ep:stats(v) for ep,v in ping_rtt.items()},
         "ping_loss_pct":{ep:stats(v) for ep,v in ping_loss.items()},
         "tcp_tls_connect_ms":{ep:stats(v) for ep,v in tcp_ms.items()},
         "tcp_failures":tcp_fail,
         "geolocation":{ep:[list(t) for t in s] for ep,s in geo.items()},
         "origin_asn":[list(t) for t in origin],
         "hop_counts":{ep:stats(v) for ep,v in hop_counts.items()},
         "asn_paths":{ep:{ " > ".join(k):v for k,v in sorted(d.items(),key=lambda kv:-kv[1])}
                      for ep,d in asn_paths.items()},
        }
    # store raw ping samples for plots
    samples={ep:v for ep,v in ping_rtt.items()}
    return res, samples

def main():
    out={}
    allsamp={}
    for r in REGIONS:
        p=os.path.join(DATA,r,"network_probe.jsonl")
        if not os.path.exists(p) or os.path.getsize(p)==0:
            out[r]={"present":False}; print(f"[skip] {r}"); continue
        print(f"[run ] {r} ({os.path.getsize(p)/1e6:.0f} MB) ...",flush=True)
        res,samp=analyze(p); res["present"]=True; out[r]=res
        allsamp[r]=samp
        cb=res["ping_rtt_avg_ms"].get("ws-feed.exchange.coinbase.com:443")
        kr=res["ping_rtt_avg_ms"].get("ws.kraken.com:443")
        print(f"       coinbase_rtt_med={cb['median'] if cb else None} "
              f"kraken_rtt_med={kr['median'] if kr else None} "
              f"records={sum(res['record_counts'].values())}",flush=True)
    with open(os.path.join(OUT,"network_probe_results.json"),"w") as f:
        json.dump(out,f,indent=2)
    with open(os.path.join(OUT,"ping_samples.json"),"w") as f:
        json.dump(allsamp,f)
    print("WROTE network_probe_results.json",flush=True)

if __name__=="__main__":
    main()
