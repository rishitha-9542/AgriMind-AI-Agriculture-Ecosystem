"""Business logic service for Agricultural Marketplace Product Catalog."""

import uuid

from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.marketplace import MarketplaceListing
from agrimind.models.user import User
from agrimind.repositories.farm_repository import FarmRepository, PlotRepository
from agrimind.repositories.marketplace_repository import MarketplaceListingRepository
from agrimind.services.audit_service import AuditService


def _ensure_seller_or_admin(user: User, listing: MarketplaceListing) -> None:
    if "farms:manage_all" in set(user.permissions) or user.role == "admin":
        return
    if listing.seller_id == user.id:
        return
    raise ApiError("Only the seller or administrator can modify this listing.", status_code=403, code="FORBIDDEN_MARKETPLACE_SELLER")


class MarketplaceCatalogService:
    """Handles produce/input listings publishing, discovery filtering, and edits."""

    @classmethod
    def list_listings(
        cls,
        user: User,
        page: int,
        per_page: int,
        seller_only: bool = False,
        category: str | None = None,
        crop_name: str | None = None,
        district: str | None = None,
        organic_only: bool = False,
        max_price: float | None = None,
        status: str | None = None,
        search: str | None = None,
    ) -> dict:
        query = MarketplaceListingRepository.list_catalog_query(
            seller_id=user.id if seller_only else None,
            category=category,
            crop_name=crop_name,
            district=district,
            organic_only=organic_only,
            max_price=max_price,
            status=status,
            search=search,
        )
        return paginate_query(query, lambda item: item.to_dict(), page, per_page)

    @classmethod
    def create_listing(cls, user: User, data: dict) -> dict:
        farm = None
        farm_id = data.get("farm_id")
        if farm_id is not None:
            farm = FarmRepository.get_by_id(farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
            if "farms:manage_all" not in set(user.permissions) and farm.owner_id != user.id:
                raise ApiError("You can only create marketplace listings from your own farms.", status_code=403, code="FORBIDDEN_FARM_ACCESS")

        plot_id = data.get("plot_id")
        if plot_id is not None:
            plot = PlotRepository.get_by_id(plot_id)
            if not plot:
                raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
            if farm_id is not None and plot.farm_id != farm_id:
                raise ApiError("Plot does not belong to the specified farm.", status_code=400, code="PLOT_FARM_MISMATCH")

        listing = MarketplaceListing(
            seller_id=user.id,
            farm_id=farm_id,
            plot_id=plot_id,
            listing_code=f"MKT-{uuid.uuid4().hex[:6].upper()}",
            title=data["title"].strip(),
            crop_name=data["crop_name"].strip(),
            variety_name=data.get("variety_name"),
            category=data.get("category", "grains"),
            quality_grade=data.get("quality_grade", "Grade A"),
            is_organic_certified=data.get("is_organic_certified", False),
            moisture_pct=data.get("moisture_pct"),
            available_quantity=data["available_quantity"],
            min_order_quantity=data.get("min_order_quantity", 1.0),
            unit=data.get("unit", "kg"),
            price_per_unit=data["price_per_unit"],
            harvest_date=data.get("harvest_date"),
            available_until=data.get("available_until"),
            pickup_district=data.get("pickup_district") or (farm.district if farm else None),
            pickup_state=data.get("pickup_state") or (farm.state if farm else None),
            delivery_available=data.get("delivery_available", True),
            status="active",
            description=data.get("description"),
        )
        db.session.add(listing)
        db.session.flush()

        AuditService.log(
            action="marketplace_listing.create",
            entity_type="marketplace_listing",
            entity_id=listing.id,
            actor=user,
            details={"listing_code": listing.listing_code, "crop_name": listing.crop_name, "price_per_unit": float(listing.price_per_unit)},
        )
        db.session.commit()
        return listing.to_dict()

    @classmethod
    def get_listing(cls, listing_id: int) -> dict:
        listing = MarketplaceListingRepository.get_by_id(listing_id)
        if not listing:
            raise ApiError("Marketplace listing not found.", status_code=404, code="LISTING_NOT_FOUND")
        return listing.to_dict()

    @classmethod
    def update_listing(cls, user: User, listing_id: int, data: dict) -> dict:
        listing = MarketplaceListingRepository.get_by_id(listing_id)
        if not listing:
            raise ApiError("Marketplace listing not found.", status_code=404, code="LISTING_NOT_FOUND")
        _ensure_seller_or_admin(user, listing)

        for field in (
            "title",
            "variety_name",
            "category",
            "quality_grade",
            "is_organic_certified",
            "available_quantity",
            "min_order_quantity",
            "price_per_unit",
            "available_until",
            "delivery_available",
            "status",
            "description",
        ):
            if field in data:
                setattr(listing, field, data[field])

        if float(listing.available_quantity) <= 0 and listing.status == "active":
            listing.status = "sold_out"

        AuditService.log(
            action="marketplace_listing.update",
            entity_type="marketplace_listing",
            entity_id=listing.id,
            actor=user,
            details={"updated_fields": sorted(data.keys())},
        )
        db.session.commit()
        return listing.to_dict()

    @classmethod
    def delete_listing(cls, user: User, listing_id: int) -> None:
        listing = MarketplaceListingRepository.get_by_id(listing_id)
        if not listing:
            raise ApiError("Marketplace listing not found.", status_code=404, code="LISTING_NOT_FOUND")
        _ensure_seller_or_admin(user, listing)
        code = listing.listing_code
        db.session.delete(listing)
        AuditService.log(
            action="marketplace_listing.delete",
            entity_type="marketplace_listing",
            entity_id=listing_id,
            actor=user,
            details={"listing_code": code},
        )
        db.session.commit()
