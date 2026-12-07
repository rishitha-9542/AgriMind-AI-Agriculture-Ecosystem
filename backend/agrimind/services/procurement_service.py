"""Business logic service for Suppliers and Purchase Order procurement workflow."""

import uuid

from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.inventory import (
    FertilizerTransaction,
    PurchaseOrder,
    PurchaseOrderItem,
    SeedStockTransaction,
    Supplier,
)
from agrimind.models.user import User
from agrimind.repositories.farm_repository import FarmRepository
from agrimind.repositories.inventory_repository import (
    FertilizerInventoryRepository,
    PurchaseOrderRepository,
    SeedInventoryRepository,
    SupplierRepository,
)
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService
from agrimind.services.inventory_service import _ensure_inventory_write_access


class SupplierService:
    """Manages farm-level agricultural supplier records."""

    @classmethod
    def list_suppliers(
        cls,
        user: User,
        page: int,
        per_page: int,
        farm_id: int | None = None,
        search: str | None = None,
    ) -> dict:
        query = SupplierRepository.list_accessible_query(
            user_id=user.id,
            permissions=set(user.permissions),
            farm_id=farm_id,
            search=search,
        )
        return paginate_query(query, lambda s: s.to_dict(), page, per_page)

    @classmethod
    def create_supplier(cls, user: User, data: dict) -> dict:
        farm = FarmRepository.get_by_id(data["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        _ensure_inventory_write_access(user, farm)

        sup = Supplier(
            farm_id=farm.id,
            created_by_id=user.id,
            supplier_code=f"SUP-{uuid.uuid4().hex[:6].upper()}",
            name=data["name"].strip(),
            contact_person=data.get("contact_person"),
            phone=data.get("phone"),
            email=data.get("email"),
            address=data.get("address"),
            supply_categories=data.get("supply_categories"),
            rating=data.get("rating"),
            is_active=True,
        )
        db.session.add(sup)
        db.session.flush()
        AuditService.log(
            action="supplier.create",
            entity_type="supplier",
            entity_id=sup.id,
            actor=user,
            details={"supplier_code": sup.supplier_code, "name": sup.name},
        )
        db.session.commit()
        return sup.to_dict()

    @classmethod
    def update_supplier(cls, user: User, supplier_id: int, data: dict) -> dict:
        sup = SupplierRepository.get_by_id(supplier_id)
        if not sup:
            raise ApiError("Supplier not found.", status_code=404, code="SUPPLIER_NOT_FOUND")
        _ensure_inventory_write_access(user, sup.farm)

        for field in ("name", "contact_person", "phone", "email", "address", "supply_categories", "rating", "is_active"):
            if field in data:
                setattr(sup, field, data[field])

        AuditService.log(
            action="supplier.update",
            entity_type="supplier",
            entity_id=sup.id,
            actor=user,
            details={"updated_fields": sorted(data.keys())},
        )
        db.session.commit()
        return sup.to_dict()

    @classmethod
    def delete_supplier(cls, user: User, supplier_id: int) -> None:
        sup = SupplierRepository.get_by_id(supplier_id)
        if not sup:
            raise ApiError("Supplier not found.", status_code=404, code="SUPPLIER_NOT_FOUND")
        _ensure_inventory_write_access(user, sup.farm)
        code = sup.supplier_code
        db.session.delete(sup)
        AuditService.log(
            action="supplier.delete",
            entity_type="supplier",
            entity_id=supplier_id,
            actor=user,
            details={"supplier_code": code},
        )
        db.session.commit()


class PurchaseOrderService:
    """Manages purchase order creation, submission, cancellation, and atomic inventory receiving."""

    @classmethod
    def list_orders(
        cls,
        user: User,
        page: int,
        per_page: int,
        farm_id: int | None = None,
        supplier_id: int | None = None,
        status: str | None = None,
    ) -> dict:
        query = PurchaseOrderRepository.list_accessible_query(
            user_id=user.id,
            permissions=set(user.permissions),
            farm_id=farm_id,
            supplier_id=supplier_id,
            status=status,
        )
        return paginate_query(query, lambda po: po.to_dict(), page, per_page)

    @classmethod
    def create_order(cls, user: User, data: dict) -> dict:
        farm = FarmRepository.get_by_id(data["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        _ensure_inventory_write_access(user, farm)

        supplier = SupplierRepository.get_by_id(data["supplier_id"])
        if not supplier:
            raise ApiError("Supplier not found.", status_code=404, code="SUPPLIER_NOT_FOUND")
        if supplier.farm_id != farm.id:
            raise ApiError("Supplier belongs to a different farm.", status_code=400, code="SUPPLIER_FARM_MISMATCH")

        po = PurchaseOrder(
            farm_id=farm.id,
            supplier_id=supplier.id,
            created_by_id=user.id,
            po_number=f"PO-{uuid.uuid4().hex[:6].upper()}",
            order_date=data["order_date"],
            expected_delivery_date=data.get("expected_delivery_date"),
            status="draft",
            notes=data.get("notes"),
        )
        db.session.add(po)
        db.session.flush()

        grand_total = 0.0
        for line in data["items"]:
            seed_item_id = line.get("seed_item_id")
            fert_item_id = line.get("fertilizer_item_id")
            if seed_item_id is not None:
                s_item = SeedInventoryRepository.get_by_id(seed_item_id)
                if not s_item or s_item.farm_id != farm.id:
                    raise ApiError("Referenced seed inventory item is invalid for this farm.", status_code=400, code="INVALID_LINE_ITEM")
            if fert_item_id is not None:
                f_item = FertilizerInventoryRepository.get_by_id(fert_item_id)
                if not f_item or f_item.farm_id != farm.id:
                    raise ApiError("Referenced fertilizer inventory item is invalid for this farm.", status_code=400, code="INVALID_LINE_ITEM")

            line_total = round(float(line["quantity"]) * float(line["unit_price"]), 2)
            grand_total += line_total
            db.session.add(
                PurchaseOrderItem(
                    purchase_order_id=po.id,
                    item_type=line["item_type"],
                    seed_item_id=seed_item_id,
                    fertilizer_item_id=fert_item_id,
                    item_name=line["item_name"].strip(),
                    quantity=line["quantity"],
                    unit=line.get("unit", "kg"),
                    unit_price=line["unit_price"],
                    line_total=line_total,
                )
            )

        po.total_amount = round(grand_total, 2)
        db.session.flush()
        AuditService.log(
            action="purchase_order.create",
            entity_type="purchase_order",
            entity_id=po.id,
            actor=user,
            details={"po_number": po.po_number, "total_amount": float(po.total_amount), "line_count": len(data["items"])},
        )
        db.session.commit()
        return po.to_dict()

    @classmethod
    def get_order(cls, user: User, po_id: int) -> dict:
        po = PurchaseOrderRepository.get_by_id(po_id)
        if not po:
            raise ApiError("Purchase order not found.", status_code=404, code="PO_NOT_FOUND")
        FarmService._ensure_farm_read_access(user, po.farm)
        return po.to_dict()

    @classmethod
    def submit_order(cls, user: User, po_id: int) -> dict:
        po = PurchaseOrderRepository.get_by_id(po_id)
        if not po:
            raise ApiError("Purchase order not found.", status_code=404, code="PO_NOT_FOUND")
        _ensure_inventory_write_access(user, po.farm)
        if po.status != "draft":
            raise ApiError("Only draft purchase orders can be submitted.", status_code=400, code="INVALID_PO_TRANSITION")
        po.status = "ordered"
        AuditService.log(
            action="purchase_order.submit",
            entity_type="purchase_order",
            entity_id=po.id,
            actor=user,
            details={"po_number": po.po_number},
        )
        db.session.commit()
        return po.to_dict()

    @classmethod
    def receive_order(cls, user: User, po_id: int) -> dict:
        po = PurchaseOrderRepository.get_by_id(po_id)
        if not po:
            raise ApiError("Purchase order not found.", status_code=404, code="PO_NOT_FOUND")
        _ensure_inventory_write_access(user, po.farm)
        if po.status not in ("draft", "ordered"):
            raise ApiError("Only draft or ordered purchase orders can be received.", status_code=400, code="INVALID_PO_TRANSITION")

        today = utcnow().date()
        for line in po.items:
            qty = float(line.quantity)
            if line.seed_item_id is not None:
                s_item = SeedInventoryRepository.get_by_id(line.seed_item_id)
                if s_item:
                    new_bal = round(float(s_item.quantity_on_hand) + qty, 2)
                    s_item.quantity_on_hand = new_bal
                    db.session.add(
                        SeedStockTransaction(
                            seed_item_id=s_item.id,
                            farm_id=po.farm_id,
                            performed_by_id=user.id,
                            transaction_type="stock_in",
                            quantity_delta=qty,
                            balance_after=new_bal,
                            transaction_date=today,
                            notes=f"Received via Purchase Order {po.po_number}",
                        )
                    )
            if line.fertilizer_item_id is not None:
                f_item = FertilizerInventoryRepository.get_by_id(line.fertilizer_item_id)
                if f_item:
                    new_bal = round(float(f_item.quantity_on_hand) + qty, 2)
                    f_item.quantity_on_hand = new_bal
                    db.session.add(
                        FertilizerTransaction(
                            fertilizer_item_id=f_item.id,
                            farm_id=po.farm_id,
                            performed_by_id=user.id,
                            transaction_type="stock_in",
                            quantity_delta=qty,
                            balance_after=new_bal,
                            transaction_date=today,
                            notes=f"Received via Purchase Order {po.po_number}",
                        )
                    )

        po.status = "received"
        po.received_at = utcnow()
        po.received_by_id = user.id
        AuditService.log(
            action="purchase_order.receive",
            entity_type="purchase_order",
            entity_id=po.id,
            actor=user,
            details={"po_number": po.po_number, "total_amount": float(po.total_amount)},
        )
        db.session.commit()
        return po.to_dict()

    @classmethod
    def cancel_order(cls, user: User, po_id: int) -> dict:
        po = PurchaseOrderRepository.get_by_id(po_id)
        if not po:
            raise ApiError("Purchase order not found.", status_code=404, code="PO_NOT_FOUND")
        _ensure_inventory_write_access(user, po.farm)
        if po.status == "received":
            raise ApiError("Received purchase orders cannot be cancelled.", status_code=400, code="INVALID_PO_TRANSITION")
        po.status = "cancelled"
        AuditService.log(
            action="purchase_order.cancel",
            entity_type="purchase_order",
            entity_id=po.id,
            actor=user,
            details={"po_number": po.po_number},
        )
        db.session.commit()
        return po.to_dict()


class InventoryAnalyticsService:
    """Computes inventory valuation, category breakdown, procurement spend, and stock alerts."""

    @classmethod
    def get_analytics(cls, user: User, farm_id: int | None = None) -> dict:
        perms = set(user.permissions)
        seeds = SeedInventoryRepository.list_accessible_query(user.id, perms, farm_id=farm_id).all()
        ferts = FertilizerInventoryRepository.list_accessible_query(user.id, perms, farm_id=farm_id).all()
        suppliers = SupplierRepository.list_accessible_query(user.id, perms, farm_id=farm_id).all()
        orders = PurchaseOrderRepository.list_accessible_query(user.id, perms, farm_id=farm_id).all()

        seed_val = round(sum(float(s.quantity_on_hand) * float(s.unit_cost) for s in seeds), 2)
        fert_val = round(sum(float(f.quantity_on_hand) * float(f.unit_cost) for f in ferts), 2)

        cat_breakdown: dict[str, dict] = {}
        for f in ferts:
            entry = cat_breakdown.setdefault(f.category, {"count": 0, "total_value": 0.0})
            entry["count"] += 1
            entry["total_value"] = round(entry["total_value"] + float(f.quantity_on_hand) * float(f.unit_cost), 2)

        from agrimind.services.inventory_service import FertilizerInventoryService

        alerts = FertilizerInventoryService.get_alerts(user, farm_id=farm_id)
        low_count = sum(1 for item in seeds + ferts if item.stock_status in ("low_stock", "out_of_stock"))
        expired_count = sum(1 for item in seeds + ferts if item.stock_status == "expired")

        open_pos = sum(1 for po in orders if po.status in ("draft", "ordered"))
        received_spend = round(sum(float(po.total_amount) for po in orders if po.status == "received"), 2)

        return {
            "seed_count": len(seeds),
            "fertilizer_count": len(ferts),
            "seed_valuation": seed_val,
            "fertilizer_valuation": fert_val,
            "total_inventory_value": round(seed_val + fert_val, 2),
            "low_stock_count": low_count,
            "expired_count": expired_count,
            "supplier_count": len(suppliers),
            "open_purchase_orders": open_pos,
            "received_po_spend": received_spend,
            "fertilizer_category_breakdown": cat_breakdown,
            "alerts": alerts,
        }
