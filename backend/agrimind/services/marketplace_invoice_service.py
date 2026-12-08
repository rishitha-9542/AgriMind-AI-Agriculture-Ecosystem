"""Business logic for GST/HSN compliant marketplace tax invoice generation."""

from __future__ import annotations

import secrets

from sqlalchemy import or_

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.marketplace import MarketplaceListing, MarketplaceOrder
from agrimind.models.marketplace_invoice import MarketplaceTaxInvoice
from agrimind.models.user import User
from agrimind.services.audit_service import AuditService

HSN_BY_CATEGORY: dict[str, tuple[str, float]] = {
    "grains": ("1001", 5.0),
    "pulses": ("0713", 5.0),
    "vegetables": ("0709", 0.0),
    "fruits": ("0810", 0.0),
    "spices": ("0910", 5.0),
    "oilseeds": ("1207", 5.0),
}


class MarketplaceInvoiceService:
    """Computes HSN/GST split taxes (CGST+SGST vs IGST) and persists order tax invoices."""

    @classmethod
    def list_invoices(cls, user: User, order_id: int | None = None) -> list[dict]:
        query = MarketplaceTaxInvoice.query.order_by(MarketplaceTaxInvoice.issued_at.desc())
        is_admin = "farms:manage_all" in set(user.permissions) or user.role == "admin"
        if not is_admin:
            query = query.filter(
                or_(
                    MarketplaceTaxInvoice.buyer_id == user.id,
                    MarketplaceTaxInvoice.seller_id == user.id,
                )
            )
        if order_id is not None:
            query = query.filter(MarketplaceTaxInvoice.order_id == int(order_id))
        return [row.to_dict() for row in query.all()]

    @classmethod
    def generate_order_invoice(cls, user: User, order_id: int, payload: dict | None = None) -> dict:
        data = payload or {}
        order = db.session.get(MarketplaceOrder, order_id)
        if not order:
            raise ApiError("Marketplace order not found.", status_code=404, code="ORDER_NOT_FOUND")

        is_admin = "farms:manage_all" in set(user.permissions) or user.role == "admin"
        if not is_admin and order.buyer_id != user.id and order.seller_id != user.id:
            raise ApiError("You do not have permission to invoice this order.", status_code=403, code="FORBIDDEN")
        if order.status == "cancelled":
            raise ApiError("Cannot generate a tax invoice for a cancelled order.", status_code=400, code="ORDER_CANCELLED")
        if MarketplaceTaxInvoice.query.filter_by(order_id=order.id).first():
            raise ApiError("Tax invoice already issued for this order.", status_code=409, code="INVOICE_EXISTS")

        supply_type = str(data.get("supply_type") or "intra_state").strip()
        if supply_type not in {"intra_state", "inter_state"}:
            raise ApiError("supply_type must be 'intra_state' or 'inter_state'.", status_code=400, code="INVALID_SUPPLY_TYPE")

        default_hsn, default_rate = ("1001", 5.0)
        if order.items:
            first_listing_id = order.items[0].listing_id
            if first_listing_id:
                listing = db.session.get(MarketplaceListing, first_listing_id)
                if listing and listing.category in HSN_BY_CATEGORY:
                    default_hsn, default_rate = HSN_BY_CATEGORY[listing.category]

        hsn_code = str(data.get("hsn_code") or default_hsn).strip()
        gst_rate = float(data["gst_rate_pct"]) if data.get("gst_rate_pct") is not None else default_rate
        if gst_rate < 0 or gst_rate > 28:
            raise ApiError("GST rate must be between 0% and 28%.", status_code=400, code="INVALID_GST_RATE")

        taxable = round(float(order.total_amount), 2)
        total_tax = round(taxable * (gst_rate / 100.0), 2)
        if supply_type == "intra_state":
            cgst = round(total_tax / 2.0, 2)
            sgst = round(total_tax - cgst, 2)
            igst = 0.0
        else:
            cgst = 0.0
            sgst = 0.0
            igst = total_tax

        grand_total = round(taxable + total_tax, 2)
        line_items = [line.to_dict() for line in (order.items or [])]

        invoice = MarketplaceTaxInvoice(
            order_id=order.id,
            buyer_id=order.buyer_id,
            seller_id=order.seller_id,
            issued_by_id=user.id,
            invoice_number=f"TAXINV-{secrets.token_hex(4).upper()}",
            hsn_code=hsn_code,
            seller_gstin=(data.get("seller_gstin") or None),
            buyer_gstin=(data.get("buyer_gstin") or None),
            supply_type=supply_type,
            taxable_amount=taxable,
            gst_rate_pct=round(gst_rate, 2),
            cgst_amount=cgst,
            sgst_amount=sgst,
            igst_amount=igst,
            total_tax_amount=total_tax,
            grand_total_amount=grand_total,
            line_items_json=line_items,
            issued_at=utcnow(),
        )
        db.session.add(invoice)
        db.session.flush()

        AuditService.log(
            action="marketplace_invoice.generate",
            entity_type="marketplace_tax_invoice",
            entity_id=invoice.id,
            actor=user,
            details={
                "invoice_number": invoice.invoice_number,
                "order_id": order.id,
                "hsn_code": hsn_code,
                "grand_total_amount": grand_total,
            },
        )
        db.session.commit()
        return invoice.to_dict()
