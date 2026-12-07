"""Repository layer for Marketplace Listings."""

from sqlalchemy import or_

from agrimind.extensions import db
from agrimind.models.marketplace import MarketplaceListing, MarketplaceOrder


class MarketplaceListingRepository:
    @staticmethod
    def get_by_id(listing_id: int) -> MarketplaceListing | None:
        return db.session.get(MarketplaceListing, listing_id)

    @staticmethod
    def list_catalog_query(
        seller_id: int | None = None,
        category: str | None = None,
        crop_name: str | None = None,
        district: str | None = None,
        organic_only: bool = False,
        max_price: float | None = None,
        status: str | None = None,
        search: str | None = None,
    ):
        query = MarketplaceListing.query
        if seller_id is not None:
            query = query.filter(MarketplaceListing.seller_id == seller_id)
        if category:
            query = query.filter(MarketplaceListing.category == category.strip())
        if crop_name:
            query = query.filter(MarketplaceListing.crop_name.ilike(f"%{crop_name.strip()}%"))
        if district:
            query = query.filter(MarketplaceListing.pickup_district.ilike(f"%{district.strip()}%"))
        if organic_only:
            query = query.filter(MarketplaceListing.is_organic_certified.is_(True))
        if max_price is not None:
            query = query.filter(MarketplaceListing.price_per_unit <= max_price)
        if status:
            query = query.filter(MarketplaceListing.status == status.strip())
        if search:
            term = f"%{search.strip()}%"
            query = query.filter(
                or_(
                    MarketplaceListing.listing_code.ilike(term),
                    MarketplaceListing.title.ilike(term),
                    MarketplaceListing.crop_name.ilike(term),
                    MarketplaceListing.variety_name.ilike(term),
                )
            )
        return query.order_by(MarketplaceListing.created_at.desc(), MarketplaceListing.id.desc())


class MarketplaceOrderRepository:
    @staticmethod
    def get_by_id(order_id: int) -> MarketplaceOrder | None:
        return db.session.get(MarketplaceOrder, order_id)

    @staticmethod
    def list_user_orders_query(user_id: int, is_admin: bool = False, role_view: str | None = None, status: str | None = None):
        query = MarketplaceOrder.query
        if is_admin and role_view == "all":
            pass
        elif role_view == "seller":
            query = query.filter(MarketplaceOrder.seller_id == user_id)
        elif role_view == "buyer":
            query = query.filter(MarketplaceOrder.buyer_id == user_id)
        elif not is_admin:
            query = query.filter(or_(MarketplaceOrder.buyer_id == user_id, MarketplaceOrder.seller_id == user_id))
        if status:
            query = query.filter(MarketplaceOrder.status == status.strip())
        return query.order_by(MarketplaceOrder.order_date.desc(), MarketplaceOrder.id.desc())
