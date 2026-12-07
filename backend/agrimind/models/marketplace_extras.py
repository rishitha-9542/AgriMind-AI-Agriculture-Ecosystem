"""ORM models for Marketplace Produce Reviews and Bulk Price Negotiation Offers."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class MarketplaceReview(TimestampMixin, db.Model):
    """Buyer quality review and rating for a marketplace produce listing."""

    __tablename__ = "marketplace_reviews"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    listing_id = db.Column(
        BIGINT_PK, db.ForeignKey("marketplace_listings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    reviewer_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    rating = db.Column(db.Integer, nullable=False)
    freshness_score = db.Column(db.Integer, nullable=False, default=5)
    comment = db.Column(db.Text, nullable=False)
    is_verified_buyer = db.Column(db.Boolean, nullable=False, default=False)

    listing = db.relationship("MarketplaceListing", foreign_keys=[listing_id])
    reviewer = db.relationship("User", foreign_keys=[reviewer_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "listing_id": self.listing_id,
            "listing_title": self.listing.title if self.listing else None,
            "reviewer_id": self.reviewer_id,
            "reviewer_name": self.reviewer.full_name if self.reviewer else None,
            "rating": self.rating,
            "freshness_score": self.freshness_score,
            "comment": self.comment,
            "is_verified_buyer": self.is_verified_buyer,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class MarketplacePriceOffer(TimestampMixin, db.Model):
    """Buyer-to-seller negotiated bulk quote request on an active produce listing."""

    __tablename__ = "marketplace_price_offers"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    listing_id = db.Column(
        BIGINT_PK, db.ForeignKey("marketplace_listings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    buyer_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    seller_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    offer_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    requested_quantity = db.Column(db.Numeric(12, 2), nullable=False)
    offered_price_per_unit = db.Column(db.Numeric(10, 2), nullable=False)
    counter_price_per_unit = db.Column(db.Numeric(10, 2), nullable=True)
    status = db.Column(db.String(30), nullable=False, default="pending", index=True)
    buyer_notes = db.Column(db.Text, nullable=True)
    seller_response = db.Column(db.Text, nullable=True)

    listing = db.relationship("MarketplaceListing", foreign_keys=[listing_id])
    buyer = db.relationship("User", foreign_keys=[buyer_id])
    seller = db.relationship("User", foreign_keys=[seller_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "listing_id": self.listing_id,
            "listing_title": self.listing.title if self.listing else None,
            "crop_name": self.listing.crop_name if self.listing else None,
            "buyer_id": self.buyer_id,
            "buyer_name": self.buyer.full_name if self.buyer else None,
            "seller_id": self.seller_id,
            "seller_name": self.seller.full_name if self.seller else None,
            "offer_code": self.offer_code,
            "requested_quantity": float(self.requested_quantity),
            "offered_price_per_unit": float(self.offered_price_per_unit),
            "counter_price_per_unit": (
                float(self.counter_price_per_unit) if self.counter_price_per_unit is not None else None
            ),
            "status": self.status,
            "buyer_notes": self.buyer_notes,
            "seller_response": self.seller_response,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
