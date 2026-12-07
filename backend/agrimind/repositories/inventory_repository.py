"""Repository layer for Inventory Management."""

from sqlalchemy import or_

from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.farm import Farm
from agrimind.models.inventory import (
    FertilizerInventoryItem,
    FertilizerTransaction,
    PurchaseOrder,
    SeedInventoryItem,
    SeedStockTransaction,
    Supplier,
)
from agrimind.repositories.scope import apply_farm_scope


def _apply_stock_status_filter(query, model_cls, stock_status: str):
    today = utcnow().date()
    status = stock_status.strip().lower()
    if status == "expired":
        return query.filter(model_cls.expiry_date.isnot(None), model_cls.expiry_date < today)
    unexpired = or_(model_cls.expiry_date.is_(None), model_cls.expiry_date >= today)
    if status == "out_of_stock":
        return query.filter(unexpired, model_cls.quantity_on_hand <= 0)
    if status == "low_stock":
        return query.filter(
            unexpired,
            model_cls.quantity_on_hand > 0,
            model_cls.quantity_on_hand <= model_cls.reorder_level,
        )
    if status == "in_stock":
        return query.filter(unexpired, model_cls.quantity_on_hand > model_cls.reorder_level)
    return query


class SeedInventoryRepository:
    @staticmethod
    def get_by_id(item_id: int) -> SeedInventoryItem | None:
        return db.session.get(SeedInventoryItem, item_id)

    @staticmethod
    def get_by_sku(sku_code: str) -> SeedInventoryItem | None:
        return SeedInventoryItem.query.filter_by(sku_code=sku_code).first()

    @staticmethod
    def list_accessible_query(
        user_id: int,
        permissions: set[str],
        farm_id: int | None = None,
        crop_name: str | None = None,
        stock_status: str | None = None,
        search: str | None = None,
    ):
        query = apply_farm_scope(
            SeedInventoryItem.query.join(Farm, SeedInventoryItem.farm_id == Farm.id),
            SeedInventoryItem,
            user_id,
            permissions,
        )
        if farm_id is not None:
            query = query.filter(SeedInventoryItem.farm_id == farm_id)
        if crop_name:
            query = query.filter(SeedInventoryItem.crop_name.ilike(f"%{crop_name.strip()}%"))
        if stock_status:
            query = _apply_stock_status_filter(query, SeedInventoryItem, stock_status)
        if search:
            term = f"%{search.strip()}%"
            query = query.filter(
                or_(
                    SeedInventoryItem.sku_code.ilike(term),
                    SeedInventoryItem.crop_name.ilike(term),
                    SeedInventoryItem.variety_name.ilike(term),
                    SeedInventoryItem.batch_number.ilike(term),
                )
            )
        return query.order_by(SeedInventoryItem.crop_name.asc(), SeedInventoryItem.id.desc())

    @staticmethod
    def list_transactions_query(seed_item_id: int):
        return SeedStockTransaction.query.filter_by(seed_item_id=seed_item_id).order_by(
            SeedStockTransaction.transaction_date.desc(), SeedStockTransaction.id.desc()
        )


class FertilizerInventoryRepository:
    @staticmethod
    def get_by_id(item_id: int) -> FertilizerInventoryItem | None:
        return db.session.get(FertilizerInventoryItem, item_id)

    @staticmethod
    def get_by_sku(sku_code: str) -> FertilizerInventoryItem | None:
        return FertilizerInventoryItem.query.filter_by(sku_code=sku_code).first()

    @staticmethod
    def list_accessible_query(
        user_id: int,
        permissions: set[str],
        farm_id: int | None = None,
        category: str | None = None,
        stock_status: str | None = None,
        hazard_level: str | None = None,
        search: str | None = None,
    ):
        query = apply_farm_scope(
            FertilizerInventoryItem.query.join(Farm, FertilizerInventoryItem.farm_id == Farm.id),
            FertilizerInventoryItem,
            user_id,
            permissions,
        )
        if farm_id is not None:
            query = query.filter(FertilizerInventoryItem.farm_id == farm_id)
        if category:
            query = query.filter(FertilizerInventoryItem.category == category.strip())
        if hazard_level:
            query = query.filter(FertilizerInventoryItem.hazard_level == hazard_level.strip())
        if stock_status:
            query = _apply_stock_status_filter(query, FertilizerInventoryItem, stock_status)
        if search:
            term = f"%{search.strip()}%"
            query = query.filter(
                or_(
                    FertilizerInventoryItem.sku_code.ilike(term),
                    FertilizerInventoryItem.product_name.ilike(term),
                    FertilizerInventoryItem.npk_ratio.ilike(term),
                    FertilizerInventoryItem.batch_number.ilike(term),
                )
            )
        return query.order_by(FertilizerInventoryItem.product_name.asc(), FertilizerInventoryItem.id.desc())

    @staticmethod
    def list_transactions_query(fertilizer_item_id: int):
        return FertilizerTransaction.query.filter_by(fertilizer_item_id=fertilizer_item_id).order_by(
            FertilizerTransaction.transaction_date.desc(), FertilizerTransaction.id.desc()
        )


class SupplierRepository:
    @staticmethod
    def get_by_id(supplier_id: int) -> Supplier | None:
        return db.session.get(Supplier, supplier_id)

    @staticmethod
    def list_accessible_query(user_id: int, permissions: set[str], farm_id: int | None = None, search: str | None = None):
        query = apply_farm_scope(
            Supplier.query.join(Farm, Supplier.farm_id == Farm.id),
            Supplier,
            user_id,
            permissions,
        )
        if farm_id is not None:
            query = query.filter(Supplier.farm_id == farm_id)
        if search:
            term = f"%{search.strip()}%"
            query = query.filter(
                or_(
                    Supplier.supplier_code.ilike(term),
                    Supplier.name.ilike(term),
                    Supplier.supply_categories.ilike(term),
                )
            )
        return query.order_by(Supplier.name.asc(), Supplier.id.desc())


class PurchaseOrderRepository:
    @staticmethod
    def get_by_id(po_id: int) -> PurchaseOrder | None:
        return db.session.get(PurchaseOrder, po_id)

    @staticmethod
    def list_accessible_query(
        user_id: int,
        permissions: set[str],
        farm_id: int | None = None,
        supplier_id: int | None = None,
        status: str | None = None,
    ):
        query = apply_farm_scope(
            PurchaseOrder.query.join(Farm, PurchaseOrder.farm_id == Farm.id),
            PurchaseOrder,
            user_id,
            permissions,
        )
        if farm_id is not None:
            query = query.filter(PurchaseOrder.farm_id == farm_id)
        if supplier_id is not None:
            query = query.filter(PurchaseOrder.supplier_id == supplier_id)
        if status:
            query = query.filter(PurchaseOrder.status == status.strip())
        return query.order_by(PurchaseOrder.order_date.desc(), PurchaseOrder.id.desc())
