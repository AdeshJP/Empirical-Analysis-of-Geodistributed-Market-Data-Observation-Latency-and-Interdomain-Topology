import argparse
from itertools import combinations
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def percentile(series: pd.Series, q: float) -> float:
    if series.empty:
        return float("nan")
    return float(series.quantile(q))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Analyze relative observation lag for matched market-data messages."
    )
    parser.add_argument("--infile", default="sample_data/local_coinbase_btcusd_ws_sample.csv")
    parser.add_argument("--outdir", default="reports")
    args = parser.parse_args()

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    data = pd.read_csv(args.infile, dtype={"message_id": str})
    key_cols = ["exchange", "symbol", "message_id"]
    data["arrival_time_unix_ns"] = pd.to_numeric(data["arrival_time_unix_ns"])

    seen_counts = data.groupby(key_cols)["observer"].nunique().rename("observer_count")
    matched_keys = seen_counts[seen_counts >= 2].reset_index()[key_cols]
    matched = data.merge(matched_keys, on=key_cols, how="inner").copy()

    earliest = matched.groupby(key_cols)["arrival_time_unix_ns"].transform("min")
    matched["relative_lag_ms"] = (matched["arrival_time_unix_ns"] - earliest) / 1_000_000
    matched["is_earliest"] = matched["relative_lag_ms"].eq(0)

    summary = (
        matched.groupby("observer")
        .agg(
            observations=("message_id", "count"),
            matched_messages=("message_id", "nunique"),
            median_lag_ms=("relative_lag_ms", "median"),
            p95_lag_ms=("relative_lag_ms", lambda s: percentile(s, 0.95)),
            p99_lag_ms=("relative_lag_ms", lambda s: percentile(s, 0.99)),
            max_lag_ms=("relative_lag_ms", "max"),
            earliest_win_rate=("is_earliest", "mean"),
        )
        .reset_index()
    )
    summary.to_csv(outdir / "sample_observation_lag_summary.csv", index=False)

    pivot = matched.pivot_table(
        index=key_cols, columns="observer", values="arrival_time_unix_ns", aggfunc="min"
    )
    pair_rows = []
    for left, right in combinations(pivot.columns, 2):
        both = pivot[[left, right]].dropna()
        skew_ms = (both[left] - both[right]) / 1_000_000
        pair_rows.append(
            {
                "observer_pair": f"{left} minus {right}",
                "matched_messages": len(both),
                "median_skew_ms": skew_ms.median(),
                "p95_abs_skew_ms": skew_ms.abs().quantile(0.95),
                "max_abs_skew_ms": skew_ms.abs().max(),
            }
        )
    pairwise = pd.DataFrame(pair_rows)
    pairwise.to_csv(outdir / "sample_pairwise_skew_summary.csv", index=False)

    plt.figure(figsize=(6, 3.2))
    for observer, group in matched.groupby("observer"):
        values = group["relative_lag_ms"].sort_values().reset_index(drop=True)
        if values.empty:
            continue
        y = (values.index + 1) / len(values)
        plt.plot(values, y, label=observer)
    plt.xlabel("Relative observation lag (ms)")
    plt.ylabel("CDF")
    plt.grid(True, alpha=0.25)
    plt.legend()
    plt.tight_layout()
    plt.savefig(outdir / "sample_observation_lag_cdf.png", dpi=180)

    print("Matched messages:", matched[key_cols].drop_duplicates().shape[0])
    print(summary.round(4).to_string(index=False))
    print(pairwise.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
