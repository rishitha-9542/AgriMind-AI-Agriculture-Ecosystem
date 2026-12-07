"""Cross-module Advanced Analytics & Farm Performance aggregation service."""

import csv
import io

from agrimind.models.ai_records import CropRecommendation, DiseaseDetection
from agrimind.models.community import CommunityPost
from agrimind.models.consultation import ExpertConsultation
from agrimind.models.equipment import EquipmentAsset, EquipmentBooking, EquipmentRentalSettlement
from agrimind.models.farm import Farm, FarmPlot
from agrimind.models.finance import FinanceTransaction
from agrimind.models.inventory import FertilizerInventoryItem, SeedInventoryItem
from agrimind.models.irrigation import IrrigationSchedule, WaterConsumptionLog
from agrimind.models.logistics import LogisticsShipment
from agrimind.models.marketplace import MarketplaceListing, MarketplaceOrder, MarketplacePayment
from agrimind.models.schemes import SchemeApplication
from agrimind.models.soil import SoilTest
from agrimind.repositories.scope import apply_farm_scope


class AnalyticsService:
    """Computes genuine cross-module KPIs, per-farm profitability, and CSV reports."""

    @staticmethod
    def _scoped_farms(user):
        perms = set(user.permissions)
        return apply_farm_scope(Farm.query, Farm, user.id, perms).all()

    @classmethod
    def get_overview(cls, user) -> dict:
        perms = set(user.permissions)
        is_privileged = user.role in ("admin", "field_officer", "agronomist")
        farms = cls._scoped_farms(user)
        farm_ids = [f.id for f in farms]

        plots_q = FarmPlot.query.filter(FarmPlot.farm_id.in_(farm_ids)) if farm_ids else FarmPlot.query.filter(False)
        plots = plots_q.all()

        soil_tests = (
            SoilTest.query.filter(SoilTest.farm_id.in_(farm_ids)).all()
            if farm_ids
            else []
        )
        optimal_soil = sum(1 for st in soil_tests if st.health_rating == "optimal")
        optimal_soil_pct = round((optimal_soil / len(soil_tests)) * 100, 1) if soil_tests else 0.0

        schedules = (
            IrrigationSchedule.query.filter(IrrigationSchedule.farm_id.in_(farm_ids), IrrigationSchedule.status == "active").count()
            if farm_ids
            else 0
        )
        water_logs = (
            WaterConsumptionLog.query.filter(WaterConsumptionLog.farm_id.in_(farm_ids)).all()
            if farm_ids
            else []
        )
        total_water_liters = round(sum(float(w.volume_liters) for w in water_logs), 2)

        seeds = SeedInventoryItem.query.filter(SeedInventoryItem.farm_id.in_(farm_ids)).all() if farm_ids else []
        ferts = FertilizerInventoryItem.query.filter(FertilizerInventoryItem.farm_id.in_(farm_ids)).all() if farm_ids else []
        inv_value = round(sum(float(i.quantity_on_hand) * float(i.unit_cost) for i in seeds + ferts), 2)
        inv_alerts = sum(1 for i in seeds + ferts if i.stock_status in ("low_stock", "out_of_stock", "expired"))

        if is_privileged:
            crop_recs = CropRecommendation.query.count()
            detections = DiseaseDetection.query.all()
        else:
            crop_recs = CropRecommendation.query.filter(CropRecommendation.user_id == user.id).count()
            detections = DiseaseDetection.query.filter(DiseaseDetection.user_id == user.id).all()
        severe_alerts = sum(1 for d in detections if d.severity_level == "severe")

        equip_assets = EquipmentAsset.query.count() if is_privileged else EquipmentAsset.query.filter(EquipmentAsset.owner_id == user.id).count()
        bookings_q = EquipmentBooking.query if is_privileged else EquipmentBooking.query.filter(
            (EquipmentBooking.renter_id == user.id) | (EquipmentBooking.owner_id == user.id)
        )
        settlements_q = EquipmentRentalSettlement.query if is_privileged else EquipmentRentalSettlement.query.filter(
            (EquipmentRentalSettlement.renter_id == user.id) | (EquipmentRentalSettlement.owner_id == user.id)
        )
        rental_revenue = round(sum(float(s.net_payable_amount) for s in settlements_q.all()), 2)

        active_listings = MarketplaceListing.query.filter(MarketplaceListing.status == "active").count()
        orders_q = MarketplaceOrder.query if is_privileged else MarketplaceOrder.query.filter(
            (MarketplaceOrder.buyer_id == user.id) | (MarketplaceOrder.seller_id == user.id)
        )
        orders = orders_q.all()
        payments_q = MarketplacePayment.query if is_privileged else MarketplacePayment.query.filter(
            (MarketplacePayment.buyer_id == user.id) | (MarketplacePayment.seller_id == user.id)
        )
        payments = payments_q.all()

        txs = FinanceTransaction.query.filter(FinanceTransaction.farm_id.in_(farm_ids)).all() if farm_ids else []
        total_income = round(sum(float(t.amount) for t in txs if t.entry_type == "income"), 2)
        total_expense = round(sum(float(t.amount) for t in txs if t.entry_type == "expense"), 2)
        net_profit = round(total_income - total_expense, 2)
        roi_pct = round((net_profit / total_expense) * 100, 1) if total_expense > 0 else 0.0

        apps_q = SchemeApplication.query if is_privileged else SchemeApplication.query.filter(SchemeApplication.applicant_id == user.id)
        apps = apps_q.all()
        disbursed_apps = [a for a in apps if a.status in ("approved", "disbursed")]
        disbursed_amt = round(sum(float(a.approved_amount or 0) for a in apps if a.status == "disbursed"), 2)

        cons_q = ExpertConsultation.query if is_privileged else ExpertConsultation.query.filter(
            (ExpertConsultation.farmer_id == user.id) | (ExpertConsultation.expert_id == user.id)
        )
        consultations = cons_q.all()
        posts = CommunityPost.query.all()

        shipments_q = LogisticsShipment.query if is_privileged else LogisticsShipment.query.filter(
            LogisticsShipment.created_by_id == user.id
        )
        shipments = shipments_q.all()
        delivered_shp = [s for s in shipments if s.status == "delivered"]
        on_time = sum(
            1
            for s in delivered_shp
            if not s.expected_delivery_at or (s.delivered_at and s.delivered_at <= s.expected_delivery_at)
        )
        on_time_rate = round((on_time / len(delivered_shp)) * 100, 1) if delivered_shp else 100.0

        return {
            "scope": "platform" if "farms:read_all" in perms else "user",
            "farms": {
                "total_farms": len(farms),
                "total_acreage": round(sum(float(f.total_area_acres) for f in farms), 2),
                "total_plots": len(plots),
                "active_plots": sum(1 for p in plots if p.status == "active"),
            },
            "ai_insights": {
                "crop_recommendations_count": crop_recs,
                "disease_detections_count": len(detections),
                "severe_disease_alerts": severe_alerts,
            },
            "soil_and_irrigation": {
                "soil_tests_count": len(soil_tests),
                "optimal_soil_pct": optimal_soil_pct,
                "active_irrigation_schedules": schedules,
                "total_water_liters": total_water_liters,
            },
            "inventory": {
                "total_stock_value": inv_value,
                "low_or_expired_alerts": inv_alerts,
            },
            "equipment": {
                "total_assets": equip_assets,
                "rental_bookings_count": bookings_q.count(),
                "rental_revenue_settled": rental_revenue,
            },
            "marketplace": {
                "active_listings": active_listings,
                "orders_count": len(orders),
                "gross_sales": round(sum(float(o.total_amount) for o in orders), 2),
                "settled_farmer_payouts": round(
                    sum(float(p.net_seller_payout) for p in payments if p.payment_status == "settled_to_farmer"), 2
                ),
            },
            "finance": {
                "total_income": total_income,
                "total_expense": total_expense,
                "net_profit": net_profit,
                "roi_pct": roi_pct,
            },
            "schemes": {
                "applications_count": len(apps),
                "approved_or_disbursed_count": len(disbursed_apps),
                "disbursed_subsidies_amount": disbursed_amt,
            },
            "community_and_advisory": {
                "consultations_total": len(consultations),
                "consultations_resolved": sum(1 for c in consultations if c.status == "resolved"),
                "community_posts": len(posts),
                "community_resolved_posts": sum(1 for p in posts if p.is_resolved),
            },
            "logistics": {
                "shipments_total": len(shipments),
                "delivered_shipments": len(delivered_shp),
                "on_time_rate_pct": on_time_rate,
                "total_cargo_kg": round(sum(float(s.cargo_weight_kg) for s in shipments), 2),
            },
        }

    @classmethod
    def get_farm_performance(cls, user) -> list[dict]:
        farms = cls._scoped_farms(user)
        rows = []
        for farm in farms:
            plots_count = farm.plots.count()
            soil_count = SoilTest.query.filter(SoilTest.farm_id == farm.id).count()
            water_logs = WaterConsumptionLog.query.filter(WaterConsumptionLog.farm_id == farm.id).all()
            water_liters = round(sum(float(w.volume_liters) for w in water_logs), 2)
            txs = FinanceTransaction.query.filter(FinanceTransaction.farm_id == farm.id).all()
            income = round(sum(float(t.amount) for t in txs if t.entry_type == "income"), 2)
            expense = round(sum(float(t.amount) for t in txs if t.entry_type == "expense"), 2)
            net_profit = round(income - expense, 2)
            roi_pct = round((net_profit / expense) * 100, 1) if expense > 0 else 0.0
            diseases = DiseaseDetection.query.filter(DiseaseDetection.farm_id == farm.id).count()
            shipments = LogisticsShipment.query.filter(LogisticsShipment.farm_id == farm.id).count()

            rows.append(
                {
                    "farm_id": farm.id,
                    "farm_name": farm.name,
                    "district": farm.district,
                    "acreage": float(farm.total_area_acres),
                    "plots_count": plots_count,
                    "soil_tests_count": soil_count,
                    "water_liters": water_liters,
                    "income": income,
                    "expense": expense,
                    "net_profit": net_profit,
                    "roi_pct": roi_pct,
                    "disease_detections": diseases,
                    "shipments_count": shipments,
                }
            )
        return rows

    @classmethod
    def export_overview_csv(cls, user) -> str:
        rows = cls.get_farm_performance(user)
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(
            [
                "farm_id",
                "farm_name",
                "district",
                "acreage",
                "plots_count",
                "soil_tests_count",
                "water_liters",
                "income",
                "expense",
                "net_profit",
                "roi_pct",
                "disease_detections",
                "shipments_count",
            ]
        )
        for row in rows:
            writer.writerow(
                [
                    row["farm_id"],
                    row["farm_name"],
                    row["district"],
                    row["acreage"],
                    row["plots_count"],
                    row["soil_tests_count"],
                    row["water_liters"],
                    row["income"],
                    row["expense"],
                    row["net_profit"],
                    row["roi_pct"],
                    row["disease_detections"],
                    row["shipments_count"],
                ]
            )
        return output.getvalue()

    @classmethod
    def get_monthly_trends(cls, user) -> list[dict]:
        is_privileged = user.role in ("admin", "field_officer", "agronomist")
        farms = cls._scoped_farms(user)
        farm_ids = [f.id for f in farms]
        buckets: dict[str, dict] = {}

        def _bucket(ym: str) -> dict:
            return buckets.setdefault(
                ym,
                {
                    "month": ym,
                    "income": 0.0,
                    "expense": 0.0,
                    "net_profit": 0.0,
                    "marketplace_sales": 0.0,
                    "shipments_count": 0,
                },
            )

        txs = FinanceTransaction.query.filter(FinanceTransaction.farm_id.in_(farm_ids)).all() if farm_ids else []
        for t in txs:
            ym = t.transaction_date.strftime("%Y-%m")
            b = _bucket(ym)
            amt = float(t.amount)
            if t.entry_type == "income":
                b["income"] = round(b["income"] + amt, 2)
            else:
                b["expense"] = round(b["expense"] + amt, 2)
            b["net_profit"] = round(b["income"] - b["expense"], 2)

        orders_q = MarketplaceOrder.query if is_privileged else MarketplaceOrder.query.filter(
            (MarketplaceOrder.buyer_id == user.id) | (MarketplaceOrder.seller_id == user.id)
        )
        for o in orders_q.all():
            ym = o.order_date.strftime("%Y-%m")
            b = _bucket(ym)
            b["marketplace_sales"] = round(b["marketplace_sales"] + float(o.total_amount), 2)

        shipments_q = LogisticsShipment.query if is_privileged else LogisticsShipment.query.filter(
            LogisticsShipment.created_by_id == user.id
        )
        for s in shipments_q.all():
            ym = s.scheduled_pickup_at.strftime("%Y-%m")
            _bucket(ym)["shipments_count"] += 1

        return [buckets[k] for k in sorted(buckets.keys())]

    @classmethod
    def get_benchmarks(cls, user) -> dict:
        rows = cls.get_farm_performance(user)
        if not rows:
            return {"farms_evaluated": 0, "avg_roi_pct": 0.0, "top_profit_farm": None, "top_roi_farm": None}
        top_profit = max(rows, key=lambda r: r["net_profit"])
        top_roi = max(rows, key=lambda r: r["roi_pct"])
        avg_roi = round(sum(r["roi_pct"] for r in rows) / len(rows), 1)
        return {
            "farms_evaluated": len(rows),
            "avg_roi_pct": avg_roi,
            "top_profit_farm": {"farm_name": top_profit["farm_name"], "net_profit": top_profit["net_profit"]},
            "top_roi_farm": {"farm_name": top_roi["farm_name"], "roi_pct": top_roi["roi_pct"]},
        }
