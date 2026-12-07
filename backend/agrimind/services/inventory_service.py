"""Business logic service for Seed Inventory & Stock Transactions."""

import uuid
from datetime import timedelta

from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.inventory import (
    FertilizerInventoryItem,
    FertilizerTransaction,
    SeedInventoryItem,
    SeedStockTransaction,
)
from agrimind.models.user import User
from agrimind.repositories.farm_repository import FarmRepository, PlotRepository
from agrimind.repositories.inventory_repository import (
    FertilizerInventoryRepository,
    SeedInventoryRepository,
)
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService

OUTBOUND_TX_TYPES = {"sowing_issue", "field_use", "spoilage"}
INBOUND_TX_TYPES = {"stock_in", "return"}


def _ensure_inventory_write_access(user: User, farm) -> None:
    perms = set(user.permissions)
    if "farms:manage_all" in perms:
        return
    if "farms:manage_own" in perms and farm.owner_id == user.id:
        return
    if "farms:manage_assigned" in perms and farm.assigned_officer_id == user.id:
        return
    raise ApiError("You do not have permission to modify inventory on this farm.", status_code=403, code="FORBIDDEN_INVENTORY_ACCESS")


def _compute_stock_adjustment(user: User, item, data: dict) -> tuple[float, float, int | None, str]:
    """Validate plot scope and compute (delta, new_balance, plot_id, tx_type) atomically."""
    _ensure_inventory_write_access(user, item.farm)
    plot_id = data.get("plot_id")
    if plot_id is not None:
        plot = PlotRepository.get_by_id(plot_id)
        if not plot:
            raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
        if plot.farm_id != item.farm_id:
            raise ApiError("Target plot belongs to a different farm.", status_code=400, code="PLOT_FARM_MISMATCH")

    tx_type = data["transaction_type"]
    qty = float(data["quantity"])
    delta = -qty if tx_type in OUTBOUND_TX_TYPES else qty
    current_qty = float(item.quantity_on_hand)
    new_balance = round(current_qty + delta, 2)
    if new_balance < 0:
        raise ApiError(
            f"Insufficient stock ({current_qty} {item.unit} available, requested {qty} {item.unit}).",
            status_code=400,
            code="INSUFFICIENT_STOCK",
        )
    return delta, new_balance, plot_id, tx_type


class SeedInventoryService:
    """Manages seed inventory items and plot sowing allocations."""

    @classmethod
    def list_seeds(
        cls,
        user: User,
        page: int,
        per_page: int,
        farm_id: int | None = None,
        crop_name: str | None = None,
        stock_status: str | None = None,
        search: str | None = None,
    ) -> dict:
        query = SeedInventoryRepository.list_accessible_query(
            user_id=user.id,
            permissions=set(user.permissions),
            farm_id=farm_id,
            crop_name=crop_name,
            stock_status=stock_status,
            search=search,
        )
        return paginate_query(query, lambda item: item.to_dict(), page, per_page)

    @classmethod
    def create_seed(cls, user: User, data: dict) -> dict:
        farm = FarmRepository.get_by_id(data["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        _ensure_inventory_write_access(user, farm)

        sku_code = (data.get("sku_code") or f"SED-{uuid.uuid4().hex[:6].upper()}").strip().upper()
        if SeedInventoryRepository.get_by_sku(sku_code):
            raise ApiError("A seed item with this SKU already exists.", status_code=409, code="SKU_EXISTS")

        initial_qty = float(data.get("quantity_on_hand", 0.0))
        item = SeedInventoryItem(
            farm_id=farm.id,
            created_by_id=user.id,
            sku_code=sku_code,
            crop_name=data["crop_name"].strip(),
            variety_name=data["variety_name"].strip(),
            batch_number=data["batch_number"].strip(),
            quantity_on_hand=initial_qty,
            unit=data.get("unit", "kg"),
            reorder_level=data.get("reorder_level", 10.0),
            unit_cost=data.get("unit_cost", 0.0),
            germination_rate_pct=data.get("germination_rate_pct"),
            is_treated=data.get("is_treated", False),
            treatment_chemical=data.get("treatment_chemical"),
            expiry_date=data.get("expiry_date"),
            storage_location=data.get("storage_location"),
            notes=data.get("notes"),
        )
        db.session.add(item)
        db.session.flush()

        if initial_qty > 0:
            db.session.add(
                SeedStockTransaction(
                    seed_item_id=item.id,
                    farm_id=farm.id,
                    performed_by_id=user.id,
                    transaction_type="stock_in",
                    quantity_delta=initial_qty,
                    balance_after=initial_qty,
                    transaction_date=utcnow().date(),
                    notes="Opening stock lot registration.",
                )
            )

        AuditService.log(
            action="seed_inventory.create",
            entity_type="seed_inventory_item",
            entity_id=item.id,
            actor=user,
            details={"sku_code": item.sku_code, "crop_name": item.crop_name, "quantity_on_hand": initial_qty},
        )
        db.session.commit()
        return item.to_dict()

    @classmethod
    def get_seed(cls, user: User, item_id: int) -> dict:
        item = SeedInventoryRepository.get_by_id(item_id)
        if not item:
            raise ApiError("Seed inventory item not found.", status_code=404, code="SEED_ITEM_NOT_FOUND")
        FarmService._ensure_farm_read_access(user, item.farm)
        return item.to_dict()

    @classmethod
    def update_seed(cls, user: User, item_id: int, data: dict) -> dict:
        item = SeedInventoryRepository.get_by_id(item_id)
        if not item:
            raise ApiError("Seed inventory item not found.", status_code=404, code="SEED_ITEM_NOT_FOUND")
        _ensure_inventory_write_access(user, item.farm)

        for field in (
            "crop_name",
            "variety_name",
            "batch_number",
            "unit",
            "reorder_level",
            "unit_cost",
            "germination_rate_pct",
            "is_treated",
            "treatment_chemical",
            "expiry_date",
            "storage_location",
            "notes",
        ):
            if field in data:
                setattr(item, field, data[field])

        AuditService.log(
            action="seed_inventory.update",
            entity_type="seed_inventory_item",
            entity_id=item.id,
            actor=user,
            details={"updated_fields": sorted(data.keys())},
        )
        db.session.commit()
        return item.to_dict()

    @classmethod
    def adjust_stock(cls, user: User, item_id: int, data: dict) -> dict:
        item = SeedInventoryRepository.get_by_id(item_id)
        if not item:
            raise ApiError("Seed inventory item not found.", status_code=404, code="SEED_ITEM_NOT_FOUND")
        delta, new_balance, plot_id, tx_type = _compute_stock_adjustment(user, item, data)

        item.quantity_on_hand = new_balance
        tx = SeedStockTransaction(
            seed_item_id=item.id,
            farm_id=item.farm_id,
            plot_id=plot_id,
            performed_by_id=user.id,
            transaction_type=tx_type,
            quantity_delta=delta,
            balance_after=new_balance,
            transaction_date=data.get("transaction_date") or utcnow().date(),
            notes=data.get("notes"),
        )
        db.session.add(tx)
        db.session.flush()

        AuditService.log(
            action="seed_inventory.adjust",
            entity_type="seed_inventory_item",
            entity_id=item.id,
            actor=user,
            details={"transaction_type": tx_type, "quantity_delta": delta, "balance_after": new_balance},
        )
        db.session.commit()
        return {"item": item.to_dict(), "transaction": tx.to_dict()}

    @classmethod
    def list_transactions(cls, user: User, item_id: int, page: int, per_page: int) -> dict:
        item = SeedInventoryRepository.get_by_id(item_id)
        if not item:
            raise ApiError("Seed inventory item not found.", status_code=404, code="SEED_ITEM_NOT_FOUND")
        FarmService._ensure_farm_read_access(user, item.farm)
        query = SeedInventoryRepository.list_transactions_query(item_id)
        return paginate_query(query, lambda tx: tx.to_dict(), page, per_page)

    @classmethod
    def delete_seed(cls, user: User, item_id: int) -> None:
        item = SeedInventoryRepository.get_by_id(item_id)
        if not item:
            raise ApiError("Seed inventory item not found.", status_code=404, code="SEED_ITEM_NOT_FOUND")
        perms = set(user.permissions)
        if "farms:manage_all" not in perms and not ("farms:manage_own" in perms and item.farm.owner_id == user.id):
            raise ApiError("Only the farm owner or an administrator can delete seed inventory items.", status_code=403, code="FORBIDDEN_INVENTORY_DELETE")

        sku = item.sku_code
        db.session.delete(item)
        AuditService.log(
            action="seed_inventory.delete",
            entity_type="seed_inventory_item",
            entity_id=item_id,
            actor=user,
            details={"sku_code": sku},
        )
        db.session.commit()


class FertilizerInventoryService:
    """Manages fertilizer and crop input inventory lots, applications, and alerts."""

    @classmethod
    def list_fertilizers(
        cls,
        user: User,
        page: int,
        per_page: int,
        farm_id: int | None = None,
        category: str | None = None,
        stock_status: str | None = None,
        hazard_level: str | None = None,
        search: str | None = None,
    ) -> dict:
        query = FertilizerInventoryRepository.list_accessible_query(
            user_id=user.id,
            permissions=set(user.permissions),
            farm_id=farm_id,
            category=category,
            stock_status=stock_status,
            hazard_level=hazard_level,
            search=search,
        )
        return paginate_query(query, lambda item: item.to_dict(), page, per_page)

    @classmethod
    def create_fertilizer(cls, user: User, data: dict) -> dict:
        farm = FarmRepository.get_by_id(data["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        _ensure_inventory_write_access(user, farm)

        sku_code = (data.get("sku_code") or f"FRT-{uuid.uuid4().hex[:6].upper()}").strip().upper()
        if FertilizerInventoryRepository.get_by_sku(sku_code):
            raise ApiError("A fertilizer item with this SKU already exists.", status_code=409, code="SKU_EXISTS")

        initial_qty = float(data.get("quantity_on_hand", 0.0))
        item = FertilizerInventoryItem(
            farm_id=farm.id,
            created_by_id=user.id,
            sku_code=sku_code,
            product_name=data["product_name"].strip(),
            category=data.get("category", "npk_complex"),
            npk_ratio=data.get("npk_ratio"),
            manufacturer=data.get("manufacturer"),
            batch_number=data["batch_number"].strip(),
            quantity_on_hand=initial_qty,
            unit=data.get("unit", "kg"),
            reorder_level=data.get("reorder_level", 20.0),
            unit_cost=data.get("unit_cost", 0.0),
            hazard_level=data.get("hazard_level", "caution"),
            storage_requirements=data.get("storage_requirements"),
            expiry_date=data.get("expiry_date"),
            notes=data.get("notes"),
        )
        db.session.add(item)
        db.session.flush()

        if initial_qty > 0:
            db.session.add(
                FertilizerTransaction(
                    fertilizer_item_id=item.id,
                    farm_id=farm.id,
                    performed_by_id=user.id,
                    transaction_type="stock_in",
                    quantity_delta=initial_qty,
                    balance_after=initial_qty,
                    transaction_date=utcnow().date(),
                    notes="Opening fertilizer lot registration.",
                )
            )

        AuditService.log(
            action="fertilizer_inventory.create",
            entity_type="fertilizer_inventory_item",
            entity_id=item.id,
            actor=user,
            details={"sku_code": item.sku_code, "product_name": item.product_name, "quantity_on_hand": initial_qty},
        )
        db.session.commit()
        return item.to_dict()

    @classmethod
    def get_fertilizer(cls, user: User, item_id: int) -> dict:
        item = FertilizerInventoryRepository.get_by_id(item_id)
        if not item:
            raise ApiError("Fertilizer inventory item not found.", status_code=404, code="FERTILIZER_ITEM_NOT_FOUND")
        FarmService._ensure_farm_read_access(user, item.farm)
        return item.to_dict()

    @classmethod
    def update_fertilizer(cls, user: User, item_id: int, data: dict) -> dict:
        item = FertilizerInventoryRepository.get_by_id(item_id)
        if not item:
            raise ApiError("Fertilizer inventory item not found.", status_code=404, code="FERTILIZER_ITEM_NOT_FOUND")
        _ensure_inventory_write_access(user, item.farm)

        for field in (
            "product_name",
            "category",
            "npk_ratio",
            "manufacturer",
            "batch_number",
            "unit",
            "reorder_level",
            "unit_cost",
            "hazard_level",
            "storage_requirements",
            "expiry_date",
            "notes",
        ):
            if field in data:
                setattr(item, field, data[field])

        AuditService.log(
            action="fertilizer_inventory.update",
            entity_type="fertilizer_inventory_item",
            entity_id=item.id,
            actor=user,
            details={"updated_fields": sorted(data.keys())},
        )
        db.session.commit()
        return item.to_dict()

    @classmethod
    def adjust_stock(cls, user: User, item_id: int, data: dict) -> dict:
        item = FertilizerInventoryRepository.get_by_id(item_id)
        if not item:
            raise ApiError("Fertilizer inventory item not found.", status_code=404, code="FERTILIZER_ITEM_NOT_FOUND")
        delta, new_balance, plot_id, tx_type = _compute_stock_adjustment(user, item, data)

        item.quantity_on_hand = new_balance
        tx = FertilizerTransaction(
            fertilizer_item_id=item.id,
            farm_id=item.farm_id,
            plot_id=plot_id,
            performed_by_id=user.id,
            transaction_type=tx_type,
            quantity_delta=delta,
            balance_after=new_balance,
            transaction_date=data.get("transaction_date") or utcnow().date(),
            application_rate_kg_ha=data.get("application_rate_kg_ha"),
            notes=data.get("notes"),
        )
        db.session.add(tx)
        db.session.flush()

        AuditService.log(
            action="fertilizer_inventory.adjust",
            entity_type="fertilizer_inventory_item",
            entity_id=item.id,
            actor=user,
            details={"transaction_type": tx_type, "quantity_delta": delta, "balance_after": new_balance},
        )
        db.session.commit()
        return {"item": item.to_dict(), "transaction": tx.to_dict()}

    @classmethod
    def list_transactions(cls, user: User, item_id: int, page: int, per_page: int) -> dict:
        item = FertilizerInventoryRepository.get_by_id(item_id)
        if not item:
            raise ApiError("Fertilizer inventory item not found.", status_code=404, code="FERTILIZER_ITEM_NOT_FOUND")
        FarmService._ensure_farm_read_access(user, item.farm)
        query = FertilizerInventoryRepository.list_transactions_query(item_id)
        return paginate_query(query, lambda tx: tx.to_dict(), page, per_page)

    @classmethod
    def delete_fertilizer(cls, user: User, item_id: int) -> None:
        item = FertilizerInventoryRepository.get_by_id(item_id)
        if not item:
            raise ApiError("Fertilizer inventory item not found.", status_code=404, code="FERTILIZER_ITEM_NOT_FOUND")
        perms = set(user.permissions)
        if "farms:manage_all" not in perms and not ("farms:manage_own" in perms and item.farm.owner_id == user.id):
            raise ApiError("Only the farm owner or an administrator can delete fertilizer items.", status_code=403, code="FORBIDDEN_INVENTORY_DELETE")

        sku = item.sku_code
        db.session.delete(item)
        AuditService.log(
            action="fertilizer_inventory.delete",
            entity_type="fertilizer_inventory_item",
            entity_id=item_id,
            actor=user,
            details={"sku_code": sku},
        )
        db.session.commit()

    @classmethod
    def get_alerts(cls, user: User, farm_id: int | None = None, expiry_window_days: int = 30) -> dict:
        perms = set(user.permissions)
        seeds = SeedInventoryRepository.list_accessible_query(user.id, perms, farm_id=farm_id).all()
        ferts = FertilizerInventoryRepository.list_accessible_query(user.id, perms, farm_id=farm_id).all()
        today = utcnow().date()
        cutoff = today + timedelta(days=expiry_window_days)

        low_or_out = []
        expiring_or_expired = []
        for item_type, item_list in (("seed", seeds), ("fertilizer", ferts)):
            for obj in item_list:
                d = obj.to_dict()
                d["item_type"] = item_type
                d["label"] = d.get("variety_name") or d.get("product_name")
                if obj.stock_status in ("low_stock", "out_of_stock"):
                    low_or_out.append(d)
                if obj.expiry_date is not None and obj.expiry_date <= cutoff:
                    expiring_or_expired.append(d)

        return {
            "low_or_out_of_stock": low_or_out,
            "expiring_or_expired": expiring_or_expired,
            "total_alerts": len(low_or_out) + len(expiring_or_expired),
        }
