#!/bin/bash
# v2 chain: wait for the render run -> dispatch finalize with that run id -> wait -> verify release
R=Skullface5/dyatlov-pass-video
RUN=46003967615
cd /home/Alucard/Projects/dyatlov-render || exit 1

echo "== waiting for render run $RUN"
for i in $(seq 1 80); do
  S=$(timeout 30 gh api repos/$R/actions/runs/$RUN -q .status 2>/dev/null)
  if [ "$S" = "completed" ]; then break; fi
  sleep 30
done
C=$(timeout 30 gh api repos/$R/actions/runs/$RUN -q .conclusion 2>/dev/null)
echo "== RENDER conclusion=$C at $(date '+%H:%M:%S')"
if [ "$C" != "success" ]; then
  timeout 60 gh api repos/$R/actions/runs/$RUN/jobs -q '.jobs[]|select(.conclusion!="success")|"FAILED JOB \(.name) \(.conclusion)"' 2>/dev/null
  echo "== render failed, stopping"; exit 1
fi
echo "== chunks uploaded: $(timeout 30 gh api repos/$R/actions/runs/$RUN/artifacts -q '[.artifacts[]|select(.name|startswith("chunk-"))]|length' 2>/dev/null)/19"

echo "== dispatching finalize"
timeout 60 gh workflow run finalize.yml --repo $R -f run_id=$RUN || echo "dispatch failed"
sleep 20
for i in $(seq 1 80); do
  line=$(timeout 30 gh run list --repo $R --workflow=finalize.yml --limit 1 --json status,conclusion -q '.[0]|"\(.status)|\(.conclusion)"' 2>/dev/null)
  echo "   finalize: $line"
  case "$line" in *"|completed"*) break ;; esac
  sleep 30
done

echo "== release assets =="
timeout 60 gh release view dyatlov-render --repo $R --json assets -q '.assets[]|"ASSET \(.name) \(.size/1048576|floor)MB"' 2>/dev/null
echo "== independent header check on the public link =="
U=https://github.com/$R/releases/download/dyatlov-render/dyatlov-720p-review.mp4
T=$(mktemp /tmp/rev.XXXX.mp4)
timeout 240 curl -sL -r 0-1200000 -o "$T" "$U"
ffprobe -v error -show_entries format=duration:stream=codec_name,width,height,channels -of default=nw=1 "$T"
rm -f "$T"
echo "== CHAIN_DONE at $(date '+%H:%M:%S')"