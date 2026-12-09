"""Phase 10 Farm Fixed Assets, WDV/SLM Depreciation & Accounting ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class FarmFixedAsset(TimestampMixin, db.Model):
    """Capitalized agricultural machinery, polyhouse, solar, or storage asset."""

    __tablename__ = "farm_fixed_assets"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    asset_tag = db.Column(db.String(40), unique=True, nullable=False, index=True)
    asset_name = db.Column(db.String(140), nullable=False)
    asset_class = db.Column(db.String(50), nullable=False)
    purchase_date = db.Column(db.Date, nullable=False)
    capex_cost_inr = db.Column(db.Numeric(14, 2), nullable=False)
    salvage_value_inr = db.Column(db.Numeric(14, 2), nullable=False)
    useful_life_years = db.Column(db.Integer, nullable=False)
    depreciation_method = db.Column(db.String(20), nullable=False, default="WDV")  # WDV or SLM
    current_book_value_inr = db.Column(db.Numeric(14, 2), nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "asset_tag": self.asset_tag,
            "asset_name": self.asset_name,
            "asset_class": self.asset_class,
            "purchase_date": self.purchase_date.isoformat() if self.purchase_date else None,
            "capex_cost_inr": float(self.capex_cost_inr),
            "salvage_value_inr": float(self.salvage_value_inr),
            "useful_life_years": self.useful_life_years,
            "depreciation_method": self.depreciation_method,
            "current_book_value_inr": float(self.current_book_value_inr),
        }


class AssetDepreciationEntry(TimestampMixin, db.Model):
    """Annual depreciation charge schedule per fixed asset."""

    __tablename__ = "asset_depreciation_entries"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    asset_id = db.Column(BIGINT_PK, db.ForeignKey("farm_fixed_assets.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    fiscal_year = db.Column(db.String(20), nullable=False)
    opening_wdv_inr = db.Column(db.Numeric(14, 2), nullable=False)
    depreciation_charge_inr = db.Column(db.Numeric(14, 2), nullable=False)
    closing_wdv_inr = db.Column(db.Numeric(14, 2), nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "asset_id": self.asset_id,
            "farm_id": self.farm_id,
            "fiscal_year": self.fiscal_year,
            "opening_wdv_inr": float(self.opening_wdv_inr),
            "depreciation_charge_inr": float(self.depreciation_charge_inr),
            "closing_wdv_inr": float(self.closing_wdv_inr),
        }
