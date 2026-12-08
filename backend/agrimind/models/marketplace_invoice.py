"""Marketplace GST/HSN compliant tax invoice model."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin, utcnow


class MarketplaceTaxInvoice(TimestampMixin, db.Model):
    """Generates itemized GST tax invoices (CGST/SGST or IGST) for marketplace orders."""

    __tablename__ = "marketplace_tax_invoices"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    order_id = db.Column(
        BIGINT_PK,
        db.ForeignKey("marketplace_orders.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    buyer_id = db.Column(
        BIGINT_PK,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    seller_id = db.Column(
        BIGINT_PK,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    issued_by_id = db.Column(
        BIGINT_PK,
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    invoice_number = db.Column(db.String(50), nullable=False, unique=True)
    hsn_code = db.Column(db.String(20), nullable=False)
    seller_gstin = db.Column(db.String(20), nullable=True)
    buyer_gstin = db.Column(db.String(20), nullable=True)
    supply_type = db.Column(db.String(20), nullable=False, default="intra_state")
    taxable_amount = db.Column(db.Float, nullable=False)
    gst_rate_pct = db.Column(db.Float, nullable=False, default=5.0)
    cgst_amount = db.Column(db.Float, nullable=False, default=0.0)
    sgst_amount = db.Column(db.Float, nullable=False, default=0.0)
    igst_amount = db.Column(db.Float, nullable=False, default=0.0)
    total_tax_amount = db.Column(db.Float, nullable=False, default=0.0)
    grand_total_amount = db.Column(db.Float, nullable=False)
    line_items_json = db.Column(db.JSON, nullable=False, default=list)
    issued_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    order = db.relationship("MarketplaceOrder", foreign_keys=[order_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "order_id": self.order_id,
            "order_number": self.order.order_number if self.order else None,
            "buyer_id": self.buyer_id,
            "seller_id": self.seller_id,
            "issued_by_id": self.issued_by_id,
            "invoice_number": self.invoice_number,
            "hsn_code": self.hsn_code,
            "seller_gstin": self.seller_gstin,
            "buyer_gstin": self.buyer_gstin,
            "supply_type": self.supply_type,
            "taxable_amount": self.taxable_amount,
            "gst_rate_pct": self.gst_rate_pct,
            "cgst_amount": self.cgst_amount,
            "sgst_amount": self.sgst_amount,
            "igst_amount": self.igst_amount,
            "total_tax_amount": self.total_tax_amount,
            "grand_total_amount": self.grand_total_amount,
            "line_items": list(self.line_items_json or []),
            "issued_at": self.issued_at.isoformat() if self.issued_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
