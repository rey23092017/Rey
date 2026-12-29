# GoFans 31-Agent Starter Orchestrator

Lightweight blueprint implementing the **31-Agent Controlled Autonomous** architecture:
- `agent_registry.json` — all 31 agents across 5 departments with schedules, token budgets, and approval flags
- `orchestrator.py` — Master Orchestrator with persistent JSONL history (`tasks_log.jsonl`), owner approval gates, budget enforcement, and daily summary reporting

## Run Locally
```bash
python orchestrator.py
```

## Production Notes
- Host workers on a cloud scheduler (e.g., cron / queue worker) for 24/7 execution.
- Keep `requires_owner_approval: true` for **Payments**, **Finance/Payouts**, **Security**, **Fraud Detection**, **DevOps Deploys**, and **Database Migrations**.
- Wire each agent ID to its actual tool adapter before enabling automated runs.
