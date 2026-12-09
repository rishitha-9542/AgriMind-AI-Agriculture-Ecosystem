"""Phase 10 Farm Fixed Asset Depreciation & Balance Sheet Service."""

from __future__ import annotations

from datetime import date
import uuid

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.asset_accounting import AssetDepreciationEntry, FarmFixedAsset
from agrimind.models.user import User
from agrimind.repositories.farm_repository import FarmRepository
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService


class AssetAccountingService:
    @staticmethod
    def register_asset(user: User, payload: dict) -> dict:
        farm = FarmRepository.get_by_id(payload["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)
        capex = float(payload["capex_cost_inr"])
        salvage = float(payload.get("salvage_value_inr", round(capex * 0.10, 2)))
        asset = FarmFixedAsset(
            farm_id=farm.id,
            created_by_id=user.id,
            asset_tag=f"AST-{uuid.uuid4().hex[:6].upper()}",
            asset_name=payload["asset_name"].strip(),
            asset_class=payload.get("asset_class", "machinery"),
            purchase_date=date.fromisoformat(str(payload.get("purchase_date") or date.today().isoformat())),
            capex_cost_inr=capex,
            salvage_value_inr=salvage,
            useful_life_years=max(1, int(payload.get("useful_life_years", 10))),
            depreciation_method=payload.get("depreciation_method", "WDV"),
            current_book_value_inr=capex,
        )
        db.session.add(asset)
        db.session.commit()
        return asset.to_dict()

    @staticmethod
    def list_assets(user: User) -> list[dict]:
        query = FarmFixedAsset.query.order_by(FarmFixedAsset.id.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.filter(FarmFixedAsset.farm_id.in_(farm_ids))
        return [a.to_dict() for a in query.all()]

    @staticmethod
    def post_annual_depreciation(user: User, asset_id: int, fiscal_year: str = "FY2026-27", wdv_rate_pct: float = 15.0) -> dict:
        asset = db.session.get(FarmFixedAsset, asset_id)
        if not asset:
            raise ApiError("Fixed asset not found.", status_code=404, code="ASSET_NOT_FOUND")
        farm = FarmRepository.get_by_id(asset.farm_id)
        FarmService._ensure_farm_write_access(user, farm)

        opening = float(asset.current_book_value_inr)
        salvage = float(asset.salvage_value_inr)
        if opening <= salvage:
            charge = 0.0
        elif asset.depreciation_method == "SLM":
            raw = (float(asset.capex_cost_inr) - salvage) / asset.useful_life_years
            charge = round(min(opening - salvage, raw), 2)
        else:
            raw = opening * (max(1.0, float(wdv_rate_pct)) / 100.0)
            charge = round(min(opening - salvage, raw), 2)

        closing = round(opening - charge, 2)
        asset.current_book_value_inr = closing
        entry = AssetDepreciationEntry(
            asset_id=asset.id,
            farm_id=asset.farm_id,
            fiscal_year=fiscal_year,
            opening_wdv_inr=opening,
            depreciation_charge_inr=charge,
            closing_wdv_inr=closing,
        )
        db.session.add(entry)
        db.session.commit()
        return entry.to_dict()
