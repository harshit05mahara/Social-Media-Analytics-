#!/usr/bin/env bash
set -euo pipefail
docker compose down -v
docker compose up -d db
sleep 5
docker compose up -d --build api ingestion snm web