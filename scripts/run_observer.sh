#!/usr/bin/env bash
set -euo pipefail

RUN_DIR="${RUN_DIR:-/var/log/ecs252}"
mkdir -p "$RUN_DIR"

: "${OBSERVER:?OBSERVER is required}"
: "${RUN_ID:?RUN_ID is required}"
: "${DURATION_SEC:=3600}"
: "${PROBE_INTERVAL_SEC:=60}"
: "${STOP_AFTER_RUN:=1}"
: "${EXCHANGES:=coinbase,kraken}"
: "${SYMBOL:=BTC-USD}"
: "${OBSERVER_TYPE:=aws}"
: "${CLOUD_PROVIDER:=aws}"
: "${REGION:=}"
: "${AVAILABILITY_ZONE:=}"
: "${INSTANCE_ID:=}"

export AWS_REGION="${AWS_REGION:-unknown}"
export AWS_AVAILABILITY_ZONE="${AWS_AVAILABILITY_ZONE:-}"
export AWS_INSTANCE_ID="${AWS_INSTANCE_ID:-}"

NETWORK_JSONL="$RUN_DIR/network_probe.jsonl"
METADATA_JSON="$RUN_DIR/metadata.json"
CHRONY_TXT="$RUN_DIR/chrony_tracking.txt"

finish() {
  set +e
  if [[ -n "${S3_BUCKET:-}" && -n "${S3_PREFIX:-}" ]]; then
    aws s3 cp "$RUN_DIR/" "s3://$S3_BUCKET/$S3_PREFIX/$OBSERVER/" --recursive
  fi
}
trap finish EXIT

if [[ "$CLOUD_PROVIDER" == "aws" ]]; then
  TOKEN="$(curl -fsS -X PUT -H 'X-aws-ec2-metadata-token-ttl-seconds: 21600' http://169.254.169.254/latest/api/token || true)"
  meta_get() {
    local path="$1"
    if [[ -n "$TOKEN" ]]; then
      curl -fsS -H "X-aws-ec2-metadata-token: $TOKEN" "http://169.254.169.254/latest/meta-data/$path" || true
    else
      curl -fsS "http://169.254.169.254/latest/meta-data/$path" || true
    fi
  }

  export AWS_INSTANCE_ID="${AWS_INSTANCE_ID:-$(meta_get instance-id)}"
  export AWS_AVAILABILITY_ZONE="${AWS_AVAILABILITY_ZONE:-$(meta_get placement/availability-zone)}"
  if [[ "$AWS_REGION" == "unknown" || -z "$AWS_REGION" ]]; then
    export AWS_REGION="${AWS_AVAILABILITY_ZONE::-1}"
  fi
  REGION="${REGION:-$AWS_REGION}"
  AVAILABILITY_ZONE="${AVAILABILITY_ZONE:-$AWS_AVAILABILITY_ZONE}"
  INSTANCE_ID="${INSTANCE_ID:-$AWS_INSTANCE_ID}"
fi

REGION="${REGION:-unknown}"
AVAILABILITY_ZONE="${AVAILABILITY_ZONE:-}"
INSTANCE_ID="${INSTANCE_ID:-}"

cat > "$METADATA_JSON" <<EOF
{
  "observer": "$OBSERVER",
  "run_id": "$RUN_ID",
  "observer_type": "$OBSERVER_TYPE",
  "cloud_provider": "$CLOUD_PROVIDER",
  "region": "$REGION",
  "availability_zone": "$AVAILABILITY_ZONE",
  "instance_id": "$INSTANCE_ID",
  "started_utc": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "duration_sec": $DURATION_SEC,
  "exchanges": "$EXCHANGES",
  "symbol": "$SYMBOL"
}
EOF

chronyc tracking > "$CHRONY_TXT" 2>&1 || true

python3 /opt/ecs252/network_probe.py \
  --observer "$OBSERVER" \
  --observer-type "$OBSERVER_TYPE" \
  --cloud-provider "$CLOUD_PROVIDER" \
  --region "$REGION" \
  --availability-zone "$AVAILABILITY_ZONE" \
  --instance-id "$INSTANCE_ID" \
  --duration-sec "$DURATION_SEC" \
  --interval-sec "$PROBE_INTERVAL_SEC" \
  --out "$NETWORK_JSONL" \
  > "$RUN_DIR/network_probe_stdout.log" 2> "$RUN_DIR/network_probe_stderr.log" &
PROBE_PID=$!

MARKET_PIDS=()
IFS=',' read -r -a EXCHANGE_LIST <<< "$EXCHANGES"
for EXCHANGE in "${EXCHANGE_LIST[@]}"; do
  EXCHANGE="${EXCHANGE#"${EXCHANGE%%[![:space:]]*}"}"
  EXCHANGE="${EXCHANGE%"${EXCHANGE##*[![:space:]]}"}"
  if [[ -z "$EXCHANGE" ]]; then
    continue
  fi
  CHANNEL="matches"
  if [[ "$EXCHANGE" == "kraken" ]]; then
    CHANNEL="trade"
  fi
  python3 /opt/ecs252/marketdata_collector.py \
    --observer "$OBSERVER" \
    --observer-type "$OBSERVER_TYPE" \
    --cloud-provider "$CLOUD_PROVIDER" \
    --region "$REGION" \
    --availability-zone "$AVAILABILITY_ZONE" \
    --instance-id "$INSTANCE_ID" \
    --exchange "$EXCHANGE" \
    --symbol "$SYMBOL" \
    --channel "$CHANNEL" \
    --duration-sec "$DURATION_SEC" \
    --out "$RUN_DIR/${EXCHANGE}_marketdata.csv" \
    > "$RUN_DIR/${EXCHANGE}_marketdata_stdout.log" 2> "$RUN_DIR/${EXCHANGE}_marketdata_stderr.log" &
  MARKET_PIDS+=("$!")
done

for MARKET_PID in "${MARKET_PIDS[@]}"; do
  wait "$MARKET_PID" || true
done
wait "$PROBE_PID" || true
chronyc tracking >> "$CHRONY_TXT" 2>&1 || true

finish

if [[ "$STOP_AFTER_RUN" == "1" ]]; then
  shutdown -h +1 "ECS252 observer run complete"
fi
