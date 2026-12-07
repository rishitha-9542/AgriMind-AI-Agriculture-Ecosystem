"""Business logic service for Marketplace Orders, atomic stock reservation, and fulfillment lifecycle."""

import uuid

from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.marketplace import MarketplaceOrder, MarketplaceOrderItem, MarketplacePayment
from agrimind.models.user import User
from agrimind.repositories.marketplace_repository import (
    MarketplaceListingRepository,
    MarketplaceOrderRepository,
    MarketplacePaymentRepository,
)
from agrimind.services.audit_service import AuditService

ALLOWED_TRANSITIONS = {
    "placed": ("confirmed", "cancelled"),
    "confirmed": ("packed", "cancelled"),
    "packed": ("dispatched", "cancelled"),
    "dispatched": ("delivered",),
    "delivered": (),
    "cancelled": (),
}


class MarketplaceOrderService:
    """Handles produce order checkout, stock reservation/restoration, and status transitions."""

    @classmethod
    def list_orders(
        cls,
        user: User,
        page: int,
        per_page: int,
        role_view: str | None = None,
        status: str | None = None,
    ) -> dict:
        is_admin = "farms:manage_all" in set(user.permissions) or user.role == "admin"
        query = MarketplaceOrderRepository.list_user_orders_query(
            user_id=user.id,
            is_admin=is_admin,
            role_view=role_view,
            status=status,
        )
        return paginate_query(query, lambda o: o.to_dict(), page, per_page)

    @classmethod
    def create_order(cls, user: User, data: dict) -> dict:
        lines = data["items"]
        resolved_seller_id = None
        prepared_lines = []
        subtotal = 0.0

        for line_in in lines:
            listing = MarketplaceListingRepository.get_by_id(line_in["listing_id"])
            if not listing:
                raise ApiError("Marketplace listing not found.", status_code=404, code="LISTING_NOT_FOUND")
            if listing.seller_id == user.id:
                raise ApiError("You cannot place an order for your own listing.", status_code=400, code="SELF_ORDER_NOT_ALLOWED")
            if listing.status != "active":
                raise ApiError(f"Listing '{listing.title}' is not active.", status_code=400, code="LISTING_INACTIVE")

            if resolved_seller_id is None:
                resolved_seller_id = listing.seller_id
            elif resolved_seller_id != listing.seller_id:
                raise ApiError(
                    "All items in a single marketplace order must belong to the same seller.",
                    status_code=400,
                    code="MIXED_SELLER_ORDER",
                )

            qty = float(line_in["quantity"])
            min_qty = float(listing.min_order_quantity)
            avail = float(listing.available_quantity)
            if qty < min_qty:
                raise ApiError(
                    f"Minimum order quantity for '{listing.title}' is {min_qty} {listing.unit}.",
                    status_code=400,
                    code="BELOW_MIN_ORDER_QTY",
                )
            if qty > avail:
                raise ApiError(
                    f"Insufficient quantity for '{listing.title}' ({avail} {listing.unit} remaining).",
                    status_code=400,
                    code="INSUFFICIENT_LISTING_STOCK",
                )

            unit_price = float(listing.price_per_unit)
            line_total = round(qty * unit_price, 2)
            subtotal += line_total
            prepared_lines.append((listing, qty, unit_price, line_total))

        delivery_fee = round(float(data.get("delivery_fee", 0.0)), 2)
        subtotal = round(subtotal, 2)
        total = round(subtotal + delivery_fee, 2)

        order = MarketplaceOrder(
            buyer_id=user.id,
            seller_id=resolved_seller_id,
            order_number=f"ORD-{uuid.uuid4().hex[:6].upper()}",
            order_date=utcnow().date(),
            status="placed",
            subtotal_amount=subtotal,
            delivery_fee=delivery_fee,
            total_amount=total,
            delivery_address=data.get("delivery_address"),
            buyer_notes=data.get("buyer_notes"),
        )
        db.session.add(order)
        db.session.flush()

        for listing, qty, unit_price, line_total in prepared_lines:
            new_avail = round(float(listing.available_quantity) - qty, 2)
            listing.available_quantity = new_avail
            if new_avail <= 0:
                listing.status = "sold_out"
            db.session.add(
                MarketplaceOrderItem(
                    order_id=order.id,
                    listing_id=listing.id,
                    crop_name=listing.crop_name,
                    title=listing.title,
                    quantity=qty,
                    unit=listing.unit,
                    unit_price=unit_price,
                    line_total=line_total,
                )
            )

        AuditService.log(
            action="marketplace_order.create",
            entity_type="marketplace_order",
            entity_id=order.id,
            actor=user,
            details={"order_number": order.order_number, "total_amount": total, "seller_id": resolved_seller_id},
        )
        db.session.commit()
        return order.to_dict()

    @staticmethod
    def _get_authorized_order(user: User, order_id: int) -> MarketplaceOrder:
        order = MarketplaceOrderRepository.get_by_id(order_id)
        if not order:
            raise ApiError("Marketplace order not found.", status_code=404, code="ORDER_NOT_FOUND")
        is_admin = "farms:manage_all" in set(user.permissions) or user.role == "admin"
        if not is_admin and user.id not in (order.buyer_id, order.seller_id):
            raise ApiError("You do not have access to this marketplace order.", status_code=403, code="FORBIDDEN_ORDER_ACCESS")
        return order

    @classmethod
    def get_order(cls, user: User, order_id: int) -> dict:
        return cls._get_authorized_order(user, order_id).to_dict()

    @classmethod
    def transition_order(cls, user: User, order_id: int, target_status: str) -> dict:
        order = cls._get_authorized_order(user, order_id)
        is_admin = "farms:manage_all" in set(user.permissions) or user.role == "admin"
        allowed = ALLOWED_TRANSITIONS.get(order.status, ())
        if target_status not in allowed:
            raise ApiError(
                f"Cannot transition order from '{order.status}' to '{target_status}'.",
                status_code=400,
                code="INVALID_ORDER_TRANSITION",
            )

        if target_status == "cancelled":
            if not is_admin and user.id != order.seller_id and not (user.id == order.buyer_id and order.status == "placed"):
                raise ApiError(
                    "Buyer can only cancel an order while status is 'placed'.",
                    status_code=403,
                    code="FORBIDDEN_ORDER_CANCEL",
                )
            for item in order.items:
                if item.listing_id is not None:
                    listing = MarketplaceListingRepository.get_by_id(item.listing_id)
                    if listing:
                        listing.available_quantity = round(float(listing.available_quantity) + float(item.quantity), 2)
                        if listing.status == "sold_out" and float(listing.available_quantity) > 0:
                            listing.status = "active"
        else:
            if not is_admin and user.id != order.seller_id:
                raise ApiError("Only the seller or admin can advance fulfillment.", status_code=403, code="FORBIDDEN_ORDER_FULFILL")
            if target_status == "confirmed":
                order.confirmed_at = utcnow()
            elif target_status == "delivered":
                order.delivered_at = utcnow()

        order.status = target_status
        AuditService.log(
            action=f"marketplace_order.{target_status}",
            entity_type="marketplace_order",
            entity_id=order.id,
            actor=user,
            details={"order_number": order.order_number, "status": target_status},
        )
        db.session.commit()
        return order.to_dict()


class MarketplacePaymentService:
    """Handles produce order payments, platform fee accounting, and farmer payouts."""

    PLATFORM_FEE_RATE = 0.02

    @classmethod
    def list_payments(cls, user: User, page: int, per_page: int, payment_status: str | None = None) -> dict:
        is_admin = "farms:manage_all" in set(user.permissions) or user.role == "admin"
        query = MarketplacePaymentRepository.list_user_payments_query(
            user_id=user.id, is_admin=is_admin, payment_status=payment_status
        )
        return paginate_query(query, lambda p: p.to_dict(), page, per_page)

    @classmethod
    def pay_order(cls, user: User, order_id: int, data: dict) -> dict:
        order = MarketplaceOrderService._get_authorized_order(user, order_id)
        is_admin = "farms:manage_all" in set(user.permissions) or user.role == "admin"
        if not is_admin and order.buyer_id != user.id:
            raise ApiError("Only the buyer or admin can pay for this order.", status_code=403, code="FORBIDDEN_ORDER_PAYMENT")
        if order.status == "cancelled":
            raise ApiError("Cannot pay for a cancelled marketplace order.", status_code=400, code="ORDER_CANCELLED")
        if MarketplacePaymentRepository.get_by_order_id(order.id):
            raise ApiError("Payment has already been recorded for this order.", status_code=409, code="ORDER_ALREADY_PAID")

        gross = float(order.total_amount)
        fee = round(gross * cls.PLATFORM_FEE_RATE, 2)
        net_payout = round(gross - fee, 2)

        payment = MarketplacePayment(
            order_id=order.id,
            buyer_id=order.buyer_id,
            seller_id=order.seller_id,
            recorded_by_id=user.id,
            transaction_code=f"PAY-{uuid.uuid4().hex[:6].upper()}",
            invoice_number=f"INV-{uuid.uuid4().hex[:6].upper()}",
            payment_method=data.get("payment_method", "upi"),
            payment_reference=data.get("payment_reference"),
            gross_amount=gross,
            platform_fee=fee,
            net_seller_payout=net_payout,
            payment_status="paid",
            paid_at=utcnow(),
            notes=data.get("notes"),
        )
        db.session.add(payment)
        db.session.flush()
        AuditService.log(
            action="marketplace_payment.pay",
            entity_type="marketplace_payment",
            entity_id=payment.id,
            actor=user,
            details={"transaction_code": payment.transaction_code, "gross_amount": gross, "net_seller_payout": net_payout},
        )
        db.session.commit()
        return payment.to_dict()

    @classmethod
    def settle_farmer_payout(cls, user: User, payment_id: int, data: dict) -> dict:
        payment = MarketplacePaymentRepository.get_by_id(payment_id)
        if not payment:
            raise ApiError("Payment record not found.", status_code=404, code="PAYMENT_NOT_FOUND")
        is_admin = "farms:manage_all" in set(user.permissions) or user.role == "admin"
        if not is_admin and payment.seller_id != user.id:
            raise ApiError("Only the seller or admin can settle farmer payout.", status_code=403, code="FORBIDDEN_SETTLEMENT")
        if payment.payment_status != "paid":
            raise ApiError("Only paid transactions can be settled to the farmer.", status_code=400, code="INVALID_PAYMENT_STATE")

        payment.payment_status = "settled_to_farmer"
        payment.settled_at = utcnow()
        payment.payout_reference = data.get("payout_reference") or f"NEFT-{uuid.uuid4().hex[:6].upper()}"
        if data.get("notes"):
            payment.notes = data["notes"]

        AuditService.log(
            action="marketplace_payment.settle",
            entity_type="marketplace_payment",
            entity_id=payment.id,
            actor=user,
            details={"transaction_code": payment.transaction_code, "payout_reference": payment.payout_reference},
        )
        db.session.commit()
        return payment.to_dict()
