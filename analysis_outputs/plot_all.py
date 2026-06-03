#!/usr/bin/env python3
"""Generate PNG figures from precomputed analysis artifacts."""
import os, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "analysis_outputs")
PLT = os.path.join(OUT, "plots")
os.makedirs(PLT, exist_ok=True)

REGIONS = ["aws-ap-northeast-1","aws-us-east-1","aws-us-west-2",
           "gcp-asia-northeast1","gcp-us-east1","gcp-us-west1"]
COLOR = {"aws":"#ff9900","gcp":"#4285F4"}
def col(r): return COLOR["aws"] if r.startswith("aws") else COLOR["gcp"]

mkt = json.load(open(os.path.join(OUT,"market_latency_results.json")))
net = json.load(open(os.path.join(OUT,"network_probe_results.json")))
matched = json.load(open(os.path.join(OUT,"matched_pairs_results.json")))

def savefig(name):
    plt.tight_layout(); plt.savefig(os.path.join(PLT,name),dpi=130); plt.close()
    print("wrote",name)

# 1. Coinbase median+p95 by region (sorted by median)
rows=[(r,mkt[r]["coinbase"]["latency_ms"]) for r in REGIONS if mkt[r]["coinbase"].get("present")]
rows.sort(key=lambda x:x[1]["median"])
labels=[r for r,_ in rows]; med=[m["median"] for _,m in rows]; p95=[m["p95"] for _,m in rows]
x=np.arange(len(labels))
plt.figure(figsize=(9,5))
plt.bar(x-0.2,med,0.4,label="median",color=[col(r) for r in labels])
plt.bar(x+0.2,p95,0.4,label="p95",color=[col(r) for r in labels],alpha=0.5)
for i,(mv,pv) in enumerate(zip(med,p95)):
    plt.text(i-0.2,mv,f"{mv:.0f}",ha="center",va="bottom",fontsize=8)
    plt.text(i+0.2,pv,f"{pv:.0f}",ha="center",va="bottom",fontsize=8)
plt.xticks(x,labels,rotation=20,ha="right"); plt.ylabel("Observation latency (ms)")
plt.title("Coinbase BTC-USD observation latency by region (median & p95)\nlower = earlier observation; orange=AWS, blue=GCP")
plt.legend(); savefig("fig1_coinbase_median_p95_by_region.png")

# 2. Coinbase latency CDF per region
plt.figure(figsize=(9,5.5))
for r in REGIONS:
    p=os.path.join(OUT,f"sample_{r}_coinbase.npy")
    if not os.path.exists(p): continue
    s=np.load(p); s=np.sort(s); y=np.linspace(0,1,len(s))
    plt.plot(s,y,label=r,color=col(r),
             linestyle="-" if "east" in r else ("--" if "west" in r else ":"))
plt.xlim(0,250); plt.xlabel("Observation latency (ms)"); plt.ylabel("CDF")
plt.title("Coinbase observation-latency CDF by region (0-250 ms)")
plt.grid(alpha=0.3); plt.legend(); savefig("fig2_coinbase_latency_cdf.png")

# 3. Kraken median+p95 by region (where present)
rows=[(r,mkt[r]["kraken"]["latency_ms"]) for r in REGIONS if mkt[r]["kraken"].get("present")]
rows.sort(key=lambda x:x[1]["median"])
labels=[r for r,_ in rows]; med=[m["median"] for _,m in rows]; p95=[m["p95"] for _,m in rows]
x=np.arange(len(labels))
plt.figure(figsize=(8,5))
plt.bar(x-0.2,med,0.4,label="median",color=[col(r) for r in labels])
plt.bar(x+0.2,p95,0.4,label="p95",color=[col(r) for r in labels],alpha=0.5)
for i,(mv,pv) in enumerate(zip(med,p95)):
    plt.text(i-0.2,mv,f"{mv:.0f}",ha="center",va="bottom",fontsize=8)
    plt.text(i+0.2,pv,f"{pv:.0f}",ha="center",va="bottom",fontsize=8)
plt.xticks(x,labels,rotation=20,ha="right"); plt.ylabel("Observation latency (ms)")
plt.title("Kraken BTC/USD observation latency by region (median & p95)\n(only 4 regions have Kraken data)")
plt.legend(); savefig("fig3_kraken_median_p95_by_region.png")

# 4. AWS vs GCP by geographic locality (coinbase median)
pairs=[("US-East","aws-us-east-1","gcp-us-east1"),
       ("US-West","aws-us-west-2","gcp-us-west1"),
       ("Asia (Tokyo)","aws-ap-northeast-1","gcp-asia-northeast1")]
x=np.arange(len(pairs))
aws=[mkt[a]["coinbase"]["latency_ms"]["median"] for _,a,_ in pairs]
gcp=[mkt[g]["coinbase"]["latency_ms"]["median"] for _,_,g in pairs]
plt.figure(figsize=(8,5))
plt.bar(x-0.2,aws,0.4,label="AWS",color=COLOR["aws"])
plt.bar(x+0.2,gcp,0.4,label="GCP",color=COLOR["gcp"])
for i,(a,g) in enumerate(zip(aws,gcp)):
    plt.text(i-0.2,a,f"{a:.0f}",ha="center",va="bottom",fontsize=9)
    plt.text(i+0.2,g,f"{g:.0f}",ha="center",va="bottom",fontsize=9)
plt.xticks(x,[p[0] for p in pairs]); plt.ylabel("Median observation latency (ms)")
plt.title("AWS vs GCP Coinbase median observation latency, by co-located region pair")
plt.legend(); savefig("fig4_aws_vs_gcp_by_locality.png")

# 5. Decoupling: edge ping RTT vs observation latency (coinbase)
ep="ws-feed.exchange.coinbase.com:443"
labels=[r for r in REGIONS if mkt[r]["coinbase"].get("present")]
rtt=[net[r]["ping_rtt_avg_ms"][ep]["median"] for r in labels]
obs=[mkt[r]["coinbase"]["latency_ms"]["median"] for r in labels]
plt.figure(figsize=(8,5.5))
for r,xr,yo in zip(labels,rtt,obs):
    plt.scatter(xr,yo,color=col(r),s=70)
    plt.annotate(r,(xr,yo),fontsize=8,xytext=(5,3),textcoords="offset points")
plt.xlabel("Median ICMP RTT to CloudFlare edge (ms)")
plt.ylabel("Median Coinbase observation latency (ms)")
plt.title("Last-mile edge RTT does NOT predict observation latency\n(edge is local everywhere; latency tracks origin->edge backhaul)")
plt.grid(alpha=0.3); savefig("fig5_edgeRTT_vs_obslatency.png")

# 6. First-observer share (matched 30-min window)
fo=matched["first_observer_pct"]
labels=list(fo.keys()); vals=[fo[k] for k in labels]
order=np.argsort(vals)[::-1]
labels=[labels[i] for i in order]; vals=[vals[i] for i in order]
plt.figure(figsize=(8,5))
plt.bar(labels,vals,color=[col(r) for r in labels])
for i,v in enumerate(vals): plt.text(i,v,f"{v:.1f}%",ha="center",va="bottom",fontsize=9)
plt.ylabel("% of matched trades observed first")
plt.title(f"Earliest observer per matched Coinbase trade\n(n={matched['matched_trades']} trades, {matched['window'][0]}..{matched['window'][1]} UTC)")
plt.xticks(rotation=20,ha="right"); savefig("fig6_first_observer_share.png")

# 7. TCP/TLS connect ms by region (coinbase ws-feed)
labels=[r for r in REGIONS if ep in net[r].get("tcp_tls_connect_ms",{})]
tcp=[net[r]["tcp_tls_connect_ms"][ep]["median"] for r in labels]
order=np.argsort(tcp)
labels=[labels[i] for i in order]; tcp=[tcp[i] for i in order]
plt.figure(figsize=(8,5))
plt.bar(labels,tcp,color=[col(r) for r in labels])
for i,v in enumerate(tcp): plt.text(i,v,f"{v:.0f}",ha="center",va="bottom",fontsize=9)
plt.ylabel("Median TCP+TLS connect time (ms)")
plt.title("TCP+TLS connection-setup time to Coinbase edge by region")
plt.xticks(rotation=20,ha="right"); savefig("fig7_tcp_tls_connect_by_region.png")

# 8. Box-style distribution (coinbase) using percentiles
labels=[r for r in REGIONS if mkt[r]["coinbase"].get("present")]
data=[]
for r in labels:
    p=os.path.join(OUT,f"sample_{r}_coinbase.npy")
    s=np.load(p); data.append(s[s<300])  # clip extreme tail for readability
plt.figure(figsize=(9,5.5))
bp=plt.boxplot(data,labels=labels,showfliers=False,patch_artist=True,whis=(5,95))
for patch,r in zip(bp["boxes"],labels): patch.set_facecolor(col(r)); patch.set_alpha(0.6)
plt.ylabel("Observation latency (ms, <300ms)"); plt.xticks(rotation=20,ha="right")
plt.title("Coinbase observation-latency distribution by region (box = IQR, whiskers = p5-p95)")
plt.grid(alpha=0.3,axis="y"); savefig("fig8_coinbase_boxplot.png")

print("ALL PLOTS DONE")
