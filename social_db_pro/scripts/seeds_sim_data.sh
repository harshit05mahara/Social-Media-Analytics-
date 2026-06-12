#!/usr/bin/env bash
set -euo pipefail
docker compose exec ingestion python run.py --simulate --users "${1:-250}" --posts "${2:-2000}" --window_hours "${3:-48}"