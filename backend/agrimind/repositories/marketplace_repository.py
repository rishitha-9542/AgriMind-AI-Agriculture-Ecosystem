"""Repository layer for Marketplace Listings."""

from sqlalchemy import or_

from agrimind.extensions import db
from agrimind.models.marketplace import MarketplaceListing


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
