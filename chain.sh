#!/bin/bash
# Autonomous chain: wait for render → dispatch compress → wait → print release assets
R=Skullface5/dyatlov-pass-video
cd /home/Alucard/Projects/dyatlov-render || exit 1

echo "== waiting for render run 45988005324"
for i in $(seq 1 80); do
  S=$(timeout 30 gh api repos/$R/actions/runs/45988005324 -q .status 2>/dev/null)
  if [ "$S" = "completed" ]; then break; fi
  sleep 30
done
C=$(timeout 30 gh api repos/$R/actions/runs/45988005324 -q .conclusion 2>/dev/null)
echo "== RENDER completed conclusion=$C at $(date '+%H:%M:%S')"
SZ=$(timeout 30 gh api repos/$R/actions/runs/45988005324/artifacts -q '.artifacts[]|select(.name=="dyatlov-mp4")|(.size_in_bytes/1048576|floor)' 2>/dev/null)
echo "== MASTER_SIZE_MB=$SZ"
if [ "$C" != "success" ]; then echo "== RENDER FAILED - stopping chain"; exit 1; fi

echo "== dispatching compress"
timeout 60 gh workflow run compress.yml --repo $R -f run_id=45988005324 || echo "dispatch failed"
sleep 20

for i in $(seq 1 80); do
  line=$(timeout 30 gh run list --repo $R --workflow=compress.yml --limit 1 --json databaseId,status,conclusion -q '.[0] | "\(.databaseId)|\(.status)|\(.conclusion)"' 2>/dev/null)
  echo "   compress: $line"
  case "$line" in
    *"|completed|"*) break ;;
  esac
  sleep 30
done

echo "== release assets"
timeout 60 gh release view dyatlov-render --repo $R --json assets -q '.assets[] | "ASSET \(.name) \(.size/1048576|floor)MB"' 2>/dev/null
echo "== RELEASE_URL https://github.com/$R/releases/tag/dyatlov-render"
echo "== CHAIN_DONE at $(date '+%H:%M:%S')"