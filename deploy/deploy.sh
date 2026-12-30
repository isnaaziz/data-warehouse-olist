#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

# -p olist: nama proyek sendiri, supaya tidak bentrok dengan compose try-out yang juga ada di folder "deploy"
compose=(podman compose -p olist -f deploy/compose.yml)
force=${1:-}

before=$(git rev-parse HEAD)
git pull --ff-only
after=$(git rev-parse HEAD)

if [ "$before" = "$after" ] && [ "$force" != "--force" ]; then
  echo "tidak ada commit baru, lewati deploy (pakai --force untuk paksa)"
  exit 0
fi

"${compose[@]}" build
# podman-compose 1.0.6 tidak me-recreate container lama saat up, jadi down dulu
"${compose[@]}" down
"${compose[@]}" up -d

# Seed ulang data warehouse bila kode ETL, skema, atau target berubah
if [ "$force" = "--force" ] || ! git diff --quiet "$before" "$after" -- etl sql data; then
  for attempt in $(seq 1 5); do
    if podman exec olist_dashboard_1 python etl/etl.py /sumber/archive.zip; then
      break
    fi
    if [ "$attempt" -eq 5 ]; then
      echo "ETL gagal setelah 5 percobaan, cek: podman logs olist_dashboard_1" >&2
      exit 1
    fi
    sleep 4
  done
fi

podman image prune -f >/dev/null
echo "deploy selesai: ${after:0:7}"
