#!/usr/bin/env bash
set -euo pipefail
docker compose exec snm python snm_job.py --window_hours "${1:-24}"