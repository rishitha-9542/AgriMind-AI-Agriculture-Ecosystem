"""ORM models for Seed Inventory and Stock Transactions."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin, utcnow


def compute_stock_status(quantity_on_hand: float, reorder_level: float, expiry_date) -> str:
    """Determine item availability classification."""
    if expiry_date is not None and expiry_date < utcnow().date():
        return "expired"
    if quantity_on_hand <= 0:
        return "out_of_stock"
    if quantity_on_hand <= reorder_level:
        return "low_stock"
    return "in_stock"


class SeedInventoryItem(TimestampMixin, db.Model):
    """Farm seed stock lot tracking germination rate, treatment, batch, and expiry."""

    __tablename__ = "seed_inventory_items"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    sku_code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    crop_name = db.Column(db.String(80), nullable=False, index=True)
    variety_name = db.Column(db.String(100), nullable=False)
    batch_number = db.Column(db.String(60), nullable=False)
    quantity_on_hand = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    unit = db.Column(db.String(20), nullable=False, default="kg")
    reorder_level = db.Column(db.Numeric(12, 2), nullable=False, default=10)
    unit_cost = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    germination_rate_pct = db.Column(db.Numeric(5, 2), nullable=True)
    is_treated = db.Column(db.Boolean, nullable=False, default=False)
    treatment_chemical = db.Column(db.String(120), nullable=True)
    expiry_date = db.Column(db.Date, nullable=True, index=True)
    storage_location = db.Column(db.String(120), nullable=True)
    notes = db.Column(db.Text, nullable=True)

    farm = db.relationship("Farm", foreign_keys=[farm_id])
    created_by = db.relationship("User", foreign_keys=[created_by_id])

    @property
    def stock_status(self) -> str:
        return compute_stock_status(
            float(self.quantity_on_hand),
            float(self.reorder_level),
            self.expiry_date,
        )

    def to_dict(self) -> dict:
        qty = float(self.quantity_on_hand)
        cost = float(self.unit_cost)
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "created_by_id": self.created_by_id,
            "sku_code": self.sku_code,
            "crop_name": self.crop_name,
            "variety_name": self.variety_name,
            "batch_number": self.batch_number,
            "quantity_on_hand": qty,
            "unit": self.unit,
            "reorder_level": float(self.reorder_level),
            "unit_cost": cost,
            "total_value": round(qty * cost, 2),
            "germination_rate_pct": float(self.germination_rate_pct) if self.germination_rate_pct is not None else None,
            "is_treated": self.is_treated,
            "treatment_chemical": self.treatment_chemical,
            "expiry_date": self.expiry_date.isoformat() if self.expiry_date else None,
            "storage_location": self.storage_location,
            "stock_status": self.stock_status,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class SeedStockTransaction(TimestampMixin, db.Model):
    """Audit ledger of seed additions, sowing issues to plots, and adjustments."""

    __tablename__ = "seed_transactions"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    seed_item_id = db.Column(BIGINT_PK, db.ForeignKey("seed_inventory_items.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="SET NULL"), nullable=True, index=True)
    performed_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    transaction_type = db.Column(db.String(30), nullable=False, index=True)
    quantity_delta = db.Column(db.Numeric(12, 2), nullable=False)
    balance_after = db.Column(db.Numeric(12, 2), nullable=False)
    transaction_date = db.Column(db.Date, nullable=False, index=True)
    notes = db.Column(db.Text, nullable=True)

    seed_item = db.relationship("SeedInventoryItem", foreign_keys=[seed_item_id])
    plot = db.relationship("FarmPlot", foreign_keys=[plot_id])
    performed_by = db.relationship("User", foreign_keys=[performed_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "seed_item_id": self.seed_item_id,
            "sku_code": self.seed_item.sku_code if self.seed_item else None,
            "farm_id": self.farm_id,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "performed_by_id": self.performed_by_id,
            "performed_by_name": self.performed_by.full_name if self.performed_by else None,
            "transaction_type": self.transaction_type,
            "quantity_delta": float(self.quantity_delta),
            "balance_after": float(self.balance_after),
            "transaction_date": self.transaction_date.isoformat() if self.transaction_date else None,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class FertilizerInventoryItem(TimestampMixin, db.Model):
    """Farm fertilizer and crop input inventory lot with NPK grade, hazard, and expiry."""

    __tablename__ = "fertilizer_inventory_items"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    sku_code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    product_name = db.Column(db.String(120), nullable=False, index=True)
    category = db.Column(db.String(40), nullable=False, default="npk_complex", index=True)
    npk_ratio = db.Column(db.String(30), nullable=True)
    manufacturer = db.Column(db.String(100), nullable=True)
    batch_number = db.Column(db.String(60), nullable=False)
    quantity_on_hand = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    unit = db.Column(db.String(20), nullable=False, default="kg")
    reorder_level = db.Column(db.Numeric(12, 2), nullable=False, default=20)
    unit_cost = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    hazard_level = db.Column(db.String(30), nullable=False, default="caution", index=True)
    storage_requirements = db.Column(db.String(200), nullable=True)
    expiry_date = db.Column(db.Date, nullable=True, index=True)
    notes = db.Column(db.Text, nullable=True)

    farm = db.relationship("Farm", foreign_keys=[farm_id])
    created_by = db.relationship("User", foreign_keys=[created_by_id])

    @property
    def stock_status(self) -> str:
        return compute_stock_status(
            float(self.quantity_on_hand),
            float(self.reorder_level),
            self.expiry_date,
        )

    def to_dict(self) -> dict:
        qty = float(self.quantity_on_hand)
        cost = float(self.unit_cost)
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "created_by_id": self.created_by_id,
            "sku_code": self.sku_code,
            "product_name": self.product_name,
            "category": self.category,
            "npk_ratio": self.npk_ratio,
            "manufacturer": self.manufacturer,
            "batch_number": self.batch_number,
            "quantity_on_hand": qty,
            "unit": self.unit,
            "reorder_level": float(self.reorder_level),
            "unit_cost": cost,
            "total_value": round(qty * cost, 2),
            "hazard_level": self.hazard_level,
            "storage_requirements": self.storage_requirements,
            "expiry_date": self.expiry_date.isoformat() if self.expiry_date else None,
            "stock_status": self.stock_status,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class FertilizerTransaction(TimestampMixin, db.Model):
    """Audit ledger of fertilizer receipts, field applications, and adjustments."""

    __tablename__ = "fertilizer_transactions"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    fertilizer_item_id = db.Column(
        BIGINT_PK, db.ForeignKey("fertilizer_inventory_items.id", ondelete="CASCADE"), nullable=False, index=True
    )
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="SET NULL"), nullable=True, index=True)
    performed_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    transaction_type = db.Column(db.String(30), nullable=False, index=True)
    quantity_delta = db.Column(db.Numeric(12, 2), nullable=False)
    balance_after = db.Column(db.Numeric(12, 2), nullable=False)
    transaction_date = db.Column(db.Date, nullable=False, index=True)
    application_rate_kg_ha = db.Column(db.Numeric(8, 2), nullable=True)
    notes = db.Column(db.Text, nullable=True)

    fertilizer_item = db.relationship("FertilizerInventoryItem", foreign_keys=[fertilizer_item_id])
    plot = db.relationship("FarmPlot", foreign_keys=[plot_id])
    performed_by = db.relationship("User", foreign_keys=[performed_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "fertilizer_item_id": self.fertilizer_item_id,
            "sku_code": self.fertilizer_item.sku_code if self.fertilizer_item else None,
            "farm_id": self.farm_id,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "performed_by_id": self.performed_by_id,
            "performed_by_name": self.performed_by.full_name if self.performed_by else None,
            "transaction_type": self.transaction_type,
            "quantity_delta": float(self.quantity_delta),
            "balance_after": float(self.balance_after),
            "transaction_date": self.transaction_date.isoformat() if self.transaction_date else None,
            "application_rate_kg_ha": float(self.application_rate_kg_ha) if self.application_rate_kg_ha is not None else None,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Supplier(TimestampMixin, db.Model):
    """Agricultural input supplier directory entry per farm."""

    __tablename__ = "suppliers"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    supplier_code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    name = db.Column(db.String(150), nullable=False)
    contact_person = db.Column(db.String(120), nullable=True)
    phone = db.Column(db.String(40), nullable=True)
    email = db.Column(db.String(150), nullable=True)
    address = db.Column(db.Text, nullable=True)
    supply_categories = db.Column(db.String(150), nullable=True)
    rating = db.Column(db.Numeric(3, 2), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    farm = db.relationship("Farm", foreign_keys=[farm_id])
    created_by = db.relationship("User", foreign_keys=[created_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "supplier_code": self.supplier_code,
            "name": self.name,
            "contact_person": self.contact_person,
            "phone": self.phone,
            "email": self.email,
            "address": self.address,
            "supply_categories": self.supply_categories,
            "rating": float(self.rating) if self.rating is not None else None,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class PurchaseOrder(TimestampMixin, db.Model):
    """Farm procurement purchase order linked to a supplier and line items."""

    __tablename__ = "purchase_orders"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    supplier_id = db.Column(BIGINT_PK, db.ForeignKey("suppliers.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    received_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    po_number = db.Column(db.String(50), unique=True, nullable=False, index=True)
    order_date = db.Column(db.Date, nullable=False, index=True)
    expected_delivery_date = db.Column(db.Date, nullable=True)
    received_at = db.Column(db.DateTime, nullable=True)
    status = db.Column(db.String(30), nullable=False, default="draft", index=True)
    total_amount = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    notes = db.Column(db.Text, nullable=True)

    farm = db.relationship("Farm", foreign_keys=[farm_id])
    supplier = db.relationship("Supplier", foreign_keys=[supplier_id])
    created_by = db.relationship("User", foreign_keys=[created_by_id])
    received_by = db.relationship("User", foreign_keys=[received_by_id])
    items = db.relationship("PurchaseOrderItem", back_populates="purchase_order", cascade="all, delete-orphan")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "supplier_id": self.supplier_id,
            "supplier_name": self.supplier.name if self.supplier else None,
            "po_number": self.po_number,
            "order_date": self.order_date.isoformat() if self.order_date else None,
            "expected_delivery_date": self.expected_delivery_date.isoformat() if self.expected_delivery_date else None,
            "received_at": self.received_at.isoformat() if self.received_at else None,
            "received_by_name": self.received_by.full_name if self.received_by else None,
            "status": self.status,
            "total_amount": float(self.total_amount),
            "notes": self.notes,
            "items": [line.to_dict() for line in self.items],
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class PurchaseOrderItem(TimestampMixin, db.Model):
    """Line item belonging to a purchase order, optionally linked to an inventory lot."""

    __tablename__ = "purchase_order_items"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    purchase_order_id = db.Column(
        BIGINT_PK, db.ForeignKey("purchase_orders.id", ondelete="CASCADE"), nullable=False, index=True
    )
    item_type = db.Column(db.String(30), nullable=False, default="seed")
    seed_item_id = db.Column(BIGINT_PK, db.ForeignKey("seed_inventory_items.id", ondelete="SET NULL"), nullable=True, index=True)
    fertilizer_item_id = db.Column(
        BIGINT_PK, db.ForeignKey("fertilizer_inventory_items.id", ondelete="SET NULL"), nullable=True, index=True
    )
    item_name = db.Column(db.String(150), nullable=False)
    quantity = db.Column(db.Numeric(12, 2), nullable=False)
    unit = db.Column(db.String(20), nullable=False, default="kg")
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)
    line_total = db.Column(db.Numeric(14, 2), nullable=False)

    purchase_order = db.relationship("PurchaseOrder", back_populates="items")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "purchase_order_id": self.purchase_order_id,
            "item_type": self.item_type,
            "seed_item_id": self.seed_item_id,
            "fertilizer_item_id": self.fertilizer_item_id,
            "item_name": self.item_name,
            "quantity": float(self.quantity),
            "unit": self.unit,
            "unit_price": float(self.unit_price),
            "line_total": float(self.line_total),
        }
