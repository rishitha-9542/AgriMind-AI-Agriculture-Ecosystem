"""Phase 9 Farm Workforce, Muster & Payroll Service."""

from __future__ import annotations

from datetime import date
import uuid

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.finance import FinanceTransaction
from agrimind.models.user import User
from agrimind.models.workforce import FarmWorkerProfile, WorkforceAttendanceLog, WorkforcePayrollRun
from agrimind.repositories.farm_repository import FarmRepository
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService


class WorkforceService:
    @staticmethod
    def create_worker(user: User, payload: dict) -> dict:
        farm = FarmRepository.get_by_id(payload["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)
        w = FarmWorkerProfile(
            farm_id=farm.id,
            created_by_id=user.id,
            worker_code=f"WRK-{uuid.uuid4().hex[:6].upper()}",
            full_name=payload["full_name"].strip(),
            skill_category=payload.get("skill_category", "general_field"),
            daily_wage_inr=float(payload["daily_wage_inr"]),
            piece_rate_per_kg_inr=float(payload.get("piece_rate_per_kg_inr", 2.5)),
        )
        db.session.add(w)
        db.session.commit()
        return w.to_dict()

    @staticmethod
    def list_workers(user: User) -> list[dict]:
        query = FarmWorkerProfile.query.order_by(FarmWorkerProfile.id.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.filter(FarmWorkerProfile.farm_id.in_(farm_ids))
        return [w.to_dict() for w in query.all()]

    @staticmethod
    def log_attendance(user: User, payload: dict) -> dict:
        worker = db.session.get(FarmWorkerProfile, payload["worker_id"])
        if not worker:
            raise ApiError("Worker profile not found.", status_code=404, code="WORKER_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, worker.farm)

        hours = max(0.5, min(16.0, float(payload.get("hours_worked", 8.0))))
        harvest_kg = max(0.0, float(payload.get("harvest_kg", 0.0)))
        hourly_wage = float(worker.daily_wage_inr) / 8.0
        base_pay = hours * hourly_wage
        piece_pay = harvest_kg * float(worker.piece_rate_per_kg_inr)
        earned = round(max(base_pay, piece_pay) if payload.get("piece_rate_mode") else (base_pay + piece_pay), 2)

        log = WorkforceAttendanceLog(
            worker_id=worker.id,
            farm_id=worker.farm_id,
            work_date=date.fromisoformat(str(payload.get("work_date") or date.today().isoformat())),
            hours_worked=hours,
            harvest_kg=harvest_kg,
            earned_wage_inr=earned,
            task_label=payload.get("task_label", "field_operations"),
        )
        db.session.add(log)
        db.session.commit()
        return log.to_dict()

    @staticmethod
    def list_attendance(user: User) -> list[dict]:
        query = WorkforceAttendanceLog.query.order_by(WorkforceAttendanceLog.work_date.desc(), WorkforceAttendanceLog.id.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.filter(WorkforceAttendanceLog.farm_id.in_(farm_ids))
        return [a.to_dict() for a in query.limit(100).all()]

    @staticmethod
    def run_payroll(user: User, payload: dict) -> dict:
        farm = FarmRepository.get_by_id(payload["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)

        p_start = date.fromisoformat(str(payload["period_start"]))
        p_end = date.fromisoformat(str(payload["period_end"]))
        logs = WorkforceAttendanceLog.query.filter(
            WorkforceAttendanceLog.farm_id == farm.id,
            WorkforceAttendanceLog.work_date >= p_start,
            WorkforceAttendanceLog.work_date <= p_end,
        ).all()
        if not logs:
            raise ApiError("No attendance logs found in this payroll window.", status_code=400, code="NO_ATTENDANCE_LOGS")

        by_worker: dict[int, dict] = {}
        for l in logs:
            entry = by_worker.setdefault(l.worker_id, {
                "worker_id": l.worker_id,
                "worker_name": l.worker.full_name if l.worker else f"Worker#{l.worker_id}",
                "days_logged": 0,
                "total_hours": 0.0,
                "total_harvest_kg": 0.0,
                "gross_pay_inr": 0.0,
            })
            entry["days_logged"] += 1
            entry["total_hours"] = round(entry["total_hours"] + float(l.hours_worked), 2)
            entry["total_harvest_kg"] = round(entry["total_harvest_kg"] + float(l.harvest_kg), 2)
            entry["gross_pay_inr"] = round(entry["gross_pay_inr"] + float(l.earned_wage_inr), 2)

        breakdown = list(by_worker.values())
        total_gross = round(sum(b["gross_pay_inr"] for b in breakdown), 2)
        run_code = f"PAY-{uuid.uuid4().hex[:6].upper()}"

        run = WorkforcePayrollRun(
            farm_id=farm.id,
            approved_by_id=user.id,
            run_code=run_code,
            period_start=p_start,
            period_end=p_end,
            total_gross_inr=total_gross,
            worker_count=len(breakdown),
            breakdown_json=breakdown,
        )
        db.session.add(run)
        db.session.add(
            FinanceTransaction(
                farm_id=farm.id,
                recorded_by_id=user.id,
                entry_type="expense",
                category="labor",
                amount=total_gross,
                transaction_date=p_end,
                counterparty="Farm Workforce Payroll",
                reference_code=run_code,
                notes=f"Payroll {p_start.isoformat()}..{p_end.isoformat()} ({len(breakdown)} workers)",
            )
        )
        db.session.flush()
        AuditService.log("workforce.payroll_disbursed", "workforce_payroll_run", run.id, actor=user, details={"total_gross_inr": total_gross})
        db.session.commit()
        return run.to_dict()

    @staticmethod
    def list_payrolls(user: User) -> list[dict]:
        query = WorkforcePayrollRun.query.order_by(WorkforcePayrollRun.id.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.filter(WorkforcePayrollRun.farm_id.in_(farm_ids))
        return [r.to_dict() for r in query.all()]
