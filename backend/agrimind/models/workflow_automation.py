"""Phase 6 Cross-Domain Workflow Automation Rules & Execution Log ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin, utcnow


class AutomationRule(TimestampMixin, db.Model):
    """User-configured trigger -> action automation workflow spanning AgriMind domains."""

    __tablename__ = "automation_rules"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    user_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="SET NULL"), nullable=True, index=True)
    name = db.Column(db.String(160), nullable=False)
    trigger_type = db.Column(db.String(50), nullable=False, index=True)
    condition_json = db.Column(db.JSON, nullable=False, default=dict)
    action_type = db.Column(db.String(50), nullable=False, index=True)
    action_params_json = db.Column(db.JSON, nullable=False, default=dict)
    cooldown_minutes = db.Column(db.Integer, nullable=False, default=60)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    last_triggered_at = db.Column(db.DateTime, nullable=True)
    trigger_count = db.Column(db.Integer, nullable=False, default=0)

    user = db.relationship("User", foreign_keys=[user_id])
    farm = db.relationship("Farm", foreign_keys=[farm_id])
    executions = db.relationship(
        "AutomationExecutionLog",
        back_populates="rule",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "name": self.name,
            "trigger_type": self.trigger_type,
            "condition": self.condition_json or {},
            "action_type": self.action_type,
            "action_params": self.action_params_json or {},
            "cooldown_minutes": self.cooldown_minutes,
            "is_active": self.is_active,
            "last_triggered_at": self.last_triggered_at.isoformat() if self.last_triggered_at else None,
            "trigger_count": self.trigger_count,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class AutomationExecutionLog(TimestampMixin, db.Model):
    """Audit log of every automated rule evaluation and resulting cross-module action."""

    __tablename__ = "automation_execution_logs"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    rule_id = db.Column(
        BIGINT_PK, db.ForeignKey("automation_rules.id", ondelete="CASCADE"), nullable=False, index=True
    )
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="SET NULL"), nullable=True, index=True)
    executed_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    trigger_type = db.Column(db.String(50), nullable=False)
    action_type = db.Column(db.String(50), nullable=False)
    dry_run = db.Column(db.Boolean, nullable=False, default=False)
    status = db.Column(db.String(30), nullable=False, index=True)
    matched_count = db.Column(db.Integer, nullable=False, default=0)
    result_summary = db.Column(db.String(400), nullable=False)
    action_artifact_json = db.Column(db.JSON, nullable=True)
    executed_at = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)

    rule = db.relationship("AutomationRule", back_populates="executions")
    farm = db.relationship("Farm", foreign_keys=[farm_id])
    executed_by = db.relationship("User", foreign_keys=[executed_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "rule_id": self.rule_id,
            "rule_name": self.rule.name if self.rule else None,
            "farm_id": self.farm_id,
            "executed_by_id": self.executed_by_id,
            "trigger_type": self.trigger_type,
            "action_type": self.action_type,
            "dry_run": self.dry_run,
            "status": self.status,
            "matched_count": self.matched_count,
            "result_summary": self.result_summary,
            "action_artifact": self.action_artifact_json or {},
            "executed_at": self.executed_at.isoformat() if self.executed_at else None,
        }
