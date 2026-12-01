#!/usr/bin/env bash
# Simple traffic generator for the canary demo.
# Usage: ./scripts/load.sh [frontend-url]
set -euo pipefail
URL="${1:-http://$(kubectl get ingress frontend -n frontend -o jsonpath='{.status.loadBalancer.ingress[0].hostname}')}"
echo "sending traffic to $URL (Ctrl+C to stop)"
while true; do
  code=$(curl -s -o /dev/null -w '%{http_code}' -X POST "$URL/buy" -d "item=book&amount=199")
  printf '%s %s\n' "$(date +%T)" "$code"
  sleep 0.2
done
