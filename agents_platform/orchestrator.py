"""Starter Master Orchestrator for the 31-Agent GoFans Controlled Autonomous System."""

from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

BASE_DIR = Path(__file__).parent
REGISTRY_PATH = BASE_DIR / "agent_registry.json"
LOG_PATH = BASE_DIR / "tasks_log.jsonl"


@dataclass
class TaskRecord:
    task_id: str
    agent_id: str
    action: str
    critical: bool
    owner_approved: bool
    status: str  # completed | awaiting_approval | budget_blocked | failed
    tokens_used: int
    cost_usd: float
    timestamp_utc: str
    note: str = ""


class MasterOrchestrator:
    def __init__(self, registry_path: Path = REGISTRY_PATH, log_path: Path = LOG_PATH) -> None:
        self.registry_data = json.loads(registry_path.read_text(encoding="utf-8"))
        self.agents = {a["id"]: a for a in self.registry_data["agents"]}
        self.daily_budget_usd = float(self.registry_data.get("daily_budget_usd", 10.0))
        self.log_path = log_path

    def _append_log(self, record: TaskRecord) -> None:
        with self.log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(asdict(record)) + "\n")

    def _spent_today(self) -> float:
        if not self.log_path.exists():
            return 0.0
        today = datetime.now(timezone.utc).date().isoformat()
        total = 0.0
        for line in self.log_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            if row["timestamp_utc"].startswith(today):
                total += float(row.get("cost_usd", 0.0))
        return total

    def dispatch(
        self,
        task_id: str,
        agent_id: str,
        action: str,
        *,
        critical: Optional[bool] = None,
        owner_approved: bool = False,
        estimated_tokens: int = 1000,
        estimated_cost_usd: float = 0.01,
    ) -> TaskRecord:
        if agent_id not in self.agents:
            raise ValueError(f"Unknown agent_id: {agent_id}")

        agent = self.agents[agent_id]
        needs_approval = bool(agent["requires_owner_approval"]) if critical is None else (
            critical or bool(agent["requires_owner_approval"])
        )
        now = datetime.now(timezone.utc).isoformat()

        if self._spent_today() + estimated_cost_usd > self.daily_budget_usd:
            rec = TaskRecord(
                task_id=task_id,
                agent_id=agent_id,
                action=action,
                critical=needs_approval,
                owner_approved=owner_approved,
                status="budget_blocked",
                tokens_used=0,
                cost_usd=0.0,
                timestamp_utc=now,
                note=f"Daily budget ${self.daily_budget_usd:.2f} reached.",
            )
            self._append_log(rec)
            return rec

        if needs_approval and not owner_approved:
            rec = TaskRecord(
                task_id=task_id,
                agent_id=agent_id,
                action=action,
                critical=True,
                owner_approved=False,
                status="awaiting_approval",
                tokens_used=0,
                cost_usd=0.0,
                timestamp_utc=now,
                note="Blocked until owner approves critical action.",
            )
            self._append_log(rec)
            return rec

        rec = TaskRecord(
            task_id=task_id,
            agent_id=agent_id,
            action=action,
            critical=needs_approval,
            owner_approved=owner_approved,
            status="completed",
            tokens_used=estimated_tokens,
            cost_usd=estimated_cost_usd,
            timestamp_utc=now,
            note="Executed in controlled autonomous mode.",
        )
        self._append_log(rec)
        return rec

    def daily_report(self) -> dict:
        counts = {"completed": 0, "awaiting_approval": 0, "budget_blocked": 0, "failed": 0}
        tokens = 0
        cost = 0.0
        if self.log_path.exists():
            today = datetime.now(timezone.utc).date().isoformat()
            for line in self.log_path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                row = json.loads(line)
                if row["timestamp_utc"].startswith(today):
                    counts[row["status"]] = counts.get(row["status"], 0) + 1
                    tokens += int(row.get("tokens_used", 0))
                    cost += float(row.get("cost_usd", 0.0))
        return {
            "date_utc": datetime.now(timezone.utc).date().isoformat(),
            "registered_agents": len(self.agents),
            "counts": counts,
            "tokens_used": tokens,
            "cost_usd": round(cost, 4),
            "daily_budget_usd": self.daily_budget_usd,
        }


if __name__ == "__main__":
    orch = MasterOrchestrator()
    print("Loaded agents:", len(orch.agents))
    print(orch.dispatch("demo-safe-1", "social_media", "Draft daily Tenglish Reel hook"))
    print(orch.dispatch("demo-crit-1", "payment_management", "Approve creator payout batch"))
    print("Daily Report:", json.dumps(orch.daily_report(), indent=2))
