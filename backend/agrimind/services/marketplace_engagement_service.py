"""Business logic for Marketplace Produce Reviews and Bulk Price Negotiation Offers."""

from datetime import date
from decimal import Decimal
import uuid

from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.marketplace import MarketplaceListing, MarketplaceOrder, MarketplaceOrderItem
from agrimind.models.marketplace_extras import MarketplacePriceOffer, MarketplaceReview


class MarketplaceEngagementService:
    """Manages verified buyer produce reviews and seller-buyer price quote offers."""

    @staticmethod
    def list_reviews(listing_id: int) -> dict:
        listing = db.session.get(MarketplaceListing, listing_id)
        if not listing:
            raise ApiError("Marketplace listing not found.", status_code=404, code="LISTING_NOT_FOUND")
        reviews = (
            MarketplaceReview.query.filter(MarketplaceReview.listing_id == listing_id)
            .order_by(MarketplaceReview.created_at.desc(), MarketplaceReview.id.desc())
            .all()
        )
        avg_rating = round(sum(r.rating for r in reviews) / len(reviews), 2) if reviews else 0.0
        return {
            "listing_id": listing_id,
            "average_rating": avg_rating,
            "total_reviews": len(reviews),
            "items": [r.to_dict() for r in reviews],
        }

    @staticmethod
    def add_review(user, listing_id: int, payload: dict) -> dict:
        listing = db.session.get(MarketplaceListing, listing_id)
        if not listing:
            raise ApiError("Marketplace listing not found.", status_code=404, code="LISTING_NOT_FOUND")
        if listing.seller_id == user.id:
            raise ApiError("Sellers cannot review their own produce listing.", status_code=403, code="SELF_REVIEW_BLOCKED")

        verified = (
            MarketplaceOrderItem.query.join(MarketplaceOrder, MarketplaceOrderItem.order_id == MarketplaceOrder.id)
            .filter(
                MarketplaceOrderItem.listing_id == listing_id,
                MarketplaceOrder.buyer_id == user.id,
                MarketplaceOrder.status != "cancelled",
            )
            .first()
            is not None
        )
        review = MarketplaceReview(
            listing_id=listing_id,
            reviewer_id=user.id,
            rating=payload["rating"],
            freshness_score=payload.get("freshness_score", 5),
            comment=payload["comment"].strip(),
            is_verified_buyer=verified,
        )
        db.session.add(review)
        db.session.commit()
        return review.to_dict()

    @staticmethod
    def list_offers(user, page: int, per_page: int, status: str | None = None) -> dict:
        query = MarketplacePriceOffer.query
        if user.role != "admin":
            query = query.filter(
                (MarketplacePriceOffer.buyer_id == user.id) | (MarketplacePriceOffer.seller_id == user.id)
            )
        if status:
            query = query.filter(MarketplacePriceOffer.status == status)
        query = query.order_by(MarketplacePriceOffer.created_at.desc(), MarketplacePriceOffer.id.desc())
        return paginate_query(query, lambda item: item.to_dict(), page, per_page)

    @staticmethod
    def create_offer(user, listing_id: int, payload: dict) -> dict:
        listing = db.session.get(MarketplaceListing, listing_id)
        if not listing or listing.status != "active":
            raise ApiError("Active marketplace listing not found.", status_code=404, code="LISTING_NOT_FOUND")
        if listing.seller_id == user.id:
            raise ApiError("Sellers cannot make offers on their own listings.", status_code=403, code="SELF_OFFER_BLOCKED")

        qty = Decimal(str(payload["requested_quantity"]))
        if qty < listing.min_order_quantity:
            raise ApiError("Requested quantity is below listing minimum order quantity.", status_code=400, code="BELOW_MIN_QTY")
        if qty > listing.available_quantity:
            raise ApiError("Requested quantity exceeds available stock.", status_code=409, code="INSUFFICIENT_STOCK")

        offer = MarketplacePriceOffer(
            listing_id=listing.id,
            buyer_id=user.id,
            seller_id=listing.seller_id,
            offer_code=f"OFR-{uuid.uuid4().hex[:8].upper()}",
            requested_quantity=qty,
            offered_price_per_unit=Decimal(str(payload["offered_price_per_unit"])),
            status="pending",
            buyer_notes=payload.get("buyer_notes"),
        )
        db.session.add(offer)
        db.session.commit()
        return offer.to_dict()

    @staticmethod
    def respond_offer(user, offer_id: int, payload: dict) -> dict:
        offer = db.session.get(MarketplacePriceOffer, offer_id)
        if not offer:
            raise ApiError("Price offer not found.", status_code=404, code="OFFER_NOT_FOUND")
        if user.role != "admin" and offer.seller_id != user.id:
            raise ApiError("Only the seller or Admin can respond to this offer.", status_code=403, code="FORBIDDEN")
        if offer.status in ("accepted", "rejected"):
            raise ApiError("This price offer is already finalized.", status_code=409, code="OFFER_CLOSED")

        action = payload["action"]
        offer.seller_response = payload.get("seller_response")
        if action == "countered":
            if payload.get("counter_price_per_unit") is None:
                raise ApiError("counter_price_per_unit is required for counter offers.", status_code=400, code="COUNTER_PRICE_REQUIRED")
            offer.counter_price_per_unit = Decimal(str(payload["counter_price_per_unit"]))
            offer.status = "countered"
            db.session.commit()
            return {"offer": offer.to_dict(), "order": None}

        if action == "rejected":
            offer.status = "rejected"
            db.session.commit()
            return {"offer": offer.to_dict(), "order": None}

        # Accept -> reserve listing stock and materialize order at agreed unit price
        listing = offer.listing
        if not listing or listing.available_quantity < offer.requested_quantity:
            raise ApiError("Insufficient remaining stock to accept this offer.", status_code=409, code="INSUFFICIENT_STOCK")

        unit_price = offer.counter_price_per_unit or offer.offered_price_per_unit
        line_total = (offer.requested_quantity * unit_price).quantize(Decimal("0.01"))
        listing.available_quantity = (listing.available_quantity - offer.requested_quantity).quantize(Decimal("0.01"))
        if listing.available_quantity <= 0:
            listing.status = "sold_out"

        order = MarketplaceOrder(
            buyer_id=offer.buyer_id,
            seller_id=offer.seller_id,
            order_number=f"ORD-{uuid.uuid4().hex[:8].upper()}",
            order_date=date.today(),
            status="confirmed",
            subtotal_amount=line_total,
            delivery_fee=Decimal("0.00"),
            total_amount=line_total,
            buyer_notes=f"Accepted bulk quote {offer.offer_code}",
        )
        db.session.add(order)
        db.session.flush()
        db.session.add(
            MarketplaceOrderItem(
                order_id=order.id,
                listing_id=listing.id,
                crop_name=listing.crop_name,
                title=listing.title,
                quantity=offer.requested_quantity,
                unit=listing.unit,
                unit_price=unit_price,
                line_total=line_total,
            )
        )
        offer.status = "accepted"
        db.session.commit()
        return {"offer": offer.to_dict(), "order": order.to_dict()}
