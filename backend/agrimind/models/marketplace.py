"""ORM models for Agricultural Marketplace Listings, Orders, and Farmer Settlements."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class MarketplaceListing(TimestampMixin, db.Model):
    """Farm harvest or agricultural produce listing published to buyers."""

    __tablename__ = "marketplace_listings"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    seller_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="SET NULL"), nullable=True, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="SET NULL"), nullable=True, index=True)

    listing_code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    title = db.Column(db.String(150), nullable=False)
    crop_name = db.Column(db.String(80), nullable=False, index=True)
    variety_name = db.Column(db.String(100), nullable=True)
    category = db.Column(db.String(40), nullable=False, default="grains", index=True)

    quality_grade = db.Column(db.String(40), nullable=False, default="Grade A")
    is_organic_certified = db.Column(db.Boolean, nullable=False, default=False, index=True)
    moisture_pct = db.Column(db.Numeric(5, 2), nullable=True)

    available_quantity = db.Column(db.Numeric(12, 2), nullable=False)
    min_order_quantity = db.Column(db.Numeric(10, 2), nullable=False, default=1.0)
    unit = db.Column(db.String(20), nullable=False, default="kg")
    price_per_unit = db.Column(db.Numeric(10, 2), nullable=False)

    harvest_date = db.Column(db.Date, nullable=True)
    available_until = db.Column(db.Date, nullable=True, index=True)
    pickup_district = db.Column(db.String(80), nullable=True, index=True)
    pickup_state = db.Column(db.String(80), nullable=True)
    delivery_available = db.Column(db.Boolean, nullable=False, default=True)
    status = db.Column(db.String(30), nullable=False, default="active", index=True)
    description = db.Column(db.Text, nullable=True)

    seller = db.relationship("User", foreign_keys=[seller_id])
    farm = db.relationship("Farm", foreign_keys=[farm_id])
    plot = db.relationship("FarmPlot", foreign_keys=[plot_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "seller_id": self.seller_id,
            "seller_name": self.seller.full_name if self.seller else None,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "listing_code": self.listing_code,
            "title": self.title,
            "crop_name": self.crop_name,
            "variety_name": self.variety_name,
            "category": self.category,
            "quality_grade": self.quality_grade,
            "is_organic_certified": self.is_organic_certified,
            "moisture_pct": float(self.moisture_pct) if self.moisture_pct is not None else None,
            "available_quantity": float(self.available_quantity),
            "min_order_quantity": float(self.min_order_quantity),
            "unit": self.unit,
            "price_per_unit": float(self.price_per_unit),
            "harvest_date": self.harvest_date.isoformat() if self.harvest_date else None,
            "available_until": self.available_until.isoformat() if self.available_until else None,
            "pickup_district": self.pickup_district,
            "pickup_state": self.pickup_state,
            "delivery_available": self.delivery_available,
            "status": self.status,
            "description": self.description,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class MarketplaceOrder(TimestampMixin, db.Model):
    """Buyer-seller produce order with fulfillment status lifecycle."""

    __tablename__ = "marketplace_orders"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    buyer_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    seller_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    order_number = db.Column(db.String(50), unique=True, nullable=False, index=True)
    order_date = db.Column(db.Date, nullable=False, index=True)
    status = db.Column(db.String(30), nullable=False, default="placed", index=True)

    subtotal_amount = db.Column(db.Numeric(14, 2), nullable=False)
    delivery_fee = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    total_amount = db.Column(db.Numeric(14, 2), nullable=False)

    delivery_address = db.Column(db.Text, nullable=True)
    buyer_notes = db.Column(db.Text, nullable=True)
    confirmed_at = db.Column(db.DateTime, nullable=True)
    delivered_at = db.Column(db.DateTime, nullable=True)

    buyer = db.relationship("User", foreign_keys=[buyer_id])
    seller = db.relationship("User", foreign_keys=[seller_id])
    items = db.relationship("MarketplaceOrderItem", back_populates="order", cascade="all, delete-orphan")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "buyer_id": self.buyer_id,
            "buyer_name": self.buyer.full_name if self.buyer else None,
            "seller_id": self.seller_id,
            "seller_name": self.seller.full_name if self.seller else None,
            "order_number": self.order_number,
            "order_date": self.order_date.isoformat() if self.order_date else None,
            "status": self.status,
            "subtotal_amount": float(self.subtotal_amount),
            "delivery_fee": float(self.delivery_fee),
            "total_amount": float(self.total_amount),
            "delivery_address": self.delivery_address,
            "buyer_notes": self.buyer_notes,
            "confirmed_at": self.confirmed_at.isoformat() if self.confirmed_at else None,
            "delivered_at": self.delivered_at.isoformat() if self.delivered_at else None,
            "items": [line.to_dict() for line in self.items],
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class MarketplaceOrderItem(TimestampMixin, db.Model):
    """Line item inside a MarketplaceOrder linked to its source listing."""

    __tablename__ = "marketplace_order_items"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    order_id = db.Column(BIGINT_PK, db.ForeignKey("marketplace_orders.id", ondelete="CASCADE"), nullable=False, index=True)
    listing_id = db.Column(
        BIGINT_PK, db.ForeignKey("marketplace_listings.id", ondelete="SET NULL"), nullable=True, index=True
    )
    crop_name = db.Column(db.String(80), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    quantity = db.Column(db.Numeric(12, 2), nullable=False)
    unit = db.Column(db.String(20), nullable=False, default="kg")
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)
    line_total = db.Column(db.Numeric(14, 2), nullable=False)

    order = db.relationship("MarketplaceOrder", back_populates="items")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "order_id": self.order_id,
            "listing_id": self.listing_id,
            "crop_name": self.crop_name,
            "title": self.title,
            "quantity": float(self.quantity),
            "unit": self.unit,
            "unit_price": float(self.unit_price),
            "line_total": float(self.line_total),
        }


class MarketplacePayment(TimestampMixin, db.Model):
    """Buyer payment and farmer net settlement ledger record for a marketplace order."""

    __tablename__ = "marketplace_payments"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    order_id = db.Column(
        BIGINT_PK, db.ForeignKey("marketplace_orders.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    buyer_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    seller_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    recorded_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    transaction_code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    invoice_number = db.Column(db.String(50), unique=True, nullable=False, index=True)
    payment_method = db.Column(db.String(30), nullable=False, default="upi")
    payment_reference = db.Column(db.String(100), nullable=True)

    gross_amount = db.Column(db.Numeric(14, 2), nullable=False)
    platform_fee = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    net_seller_payout = db.Column(db.Numeric(14, 2), nullable=False)
    payment_status = db.Column(db.String(30), nullable=False, default="paid", index=True)

    paid_at = db.Column(db.DateTime, nullable=False)
    settled_at = db.Column(db.DateTime, nullable=True)
    payout_reference = db.Column(db.String(100), nullable=True)
    notes = db.Column(db.Text, nullable=True)

    order = db.relationship("MarketplaceOrder", foreign_keys=[order_id])
    buyer = db.relationship("User", foreign_keys=[buyer_id])
    seller = db.relationship("User", foreign_keys=[seller_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "order_id": self.order_id,
            "order_number": self.order.order_number if self.order else None,
            "buyer_id": self.buyer_id,
            "buyer_name": self.buyer.full_name if self.buyer else None,
            "seller_id": self.seller_id,
            "seller_name": self.seller.full_name if self.seller else None,
            "transaction_code": self.transaction_code,
            "invoice_number": self.invoice_number,
            "payment_method": self.payment_method,
            "payment_reference": self.payment_reference,
            "gross_amount": float(self.gross_amount),
            "platform_fee": float(self.platform_fee),
            "net_seller_payout": float(self.net_seller_payout),
            "payment_status": self.payment_status,
            "paid_at": self.paid_at.isoformat() if self.paid_at else None,
            "settled_at": self.settled_at.isoformat() if self.settled_at else None,
            "payout_reference": self.payout_reference,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
