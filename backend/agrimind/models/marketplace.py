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
