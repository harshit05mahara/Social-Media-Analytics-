# Social Media Analytical Database with Implemented SNM and Interactive Analytics Dashboard

End-to-end MVP: Ingestion → PostgreSQL → SNM (NetworkX + Louvain) → FastAPI → React Dashboard.

## Quickstart
1) Install Docker Desktop
2) Start stack
   docker compose up --build
3) Seed simulated data
   docker compose exec ingestion python run.py --simulate --users 250 --posts 2000 --window_hours 48
4) Run SNM job (24h window)
   docker compose exec snm python snm_job.py --window_hours 24
5) Open
   - API docs: http://localhost:8000/docs
   - Dashboard: http://localhost:3000

## Services
- db: PostgreSQL 15 (migrations auto-applied)
- ingestion: Python data generator and loaders
- snm: Social Network Mining job (communities, influencers, co-occurrence, cascades)
- api: FastAPI analytics endpoints
- web: React + Tailwind dashboard

## Docs
See docs/architecture.md and docs/erd.md