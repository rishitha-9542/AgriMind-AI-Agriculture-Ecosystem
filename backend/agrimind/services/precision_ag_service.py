"""Phase 6 Precision Agriculture Geospatial Zone & Variable-Rate Prescription Service."""

import math

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.inventory import FertilizerInventoryItem
from agrimind.models.precision_ag import PlotGeoZone, PrecisionApplicationLog, VariableRatePrescription
from agrimind.models.soil import SoilTest
from agrimind.models.user import User
from agrimind.repositories.farm_repository import FarmRepository, PlotRepository
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService


def _analyze_geojson_ring(geojson_poly: dict) -> tuple[float, float, float]:
    """Compute centroid (lat, lng) and approximate area in acres from a GeoJSON Polygon."""
    ring = list(geojson_poly["coordinates"][0])
    if ring[0] != ring[-1]:
        ring.append(ring[0])
    pts = ring[:-1] if len(ring) > 3 else ring
    centroid_lng = sum(float(p[0]) for p in pts) / len(pts)
    centroid_lat = sum(float(p[1]) for p in pts) / len(pts)

    # Local equirectangular projection for Shoelace area (acres)
    cos_lat = max(0.1, math.cos(math.radians(centroid_lat)))
    meters_per_deg_lat = 111132.92
    meters_per_deg_lng = 111412.84 * cos_lat

    xy = [((float(p[0]) - centroid_lng) * meters_per_deg_lng, (float(p[1]) - centroid_lat) * meters_per_deg_lat) for p in ring]
    area_m2 = 0.5 * abs(sum(xy[i][0] * xy[i + 1][1] - xy[i + 1][0] * xy[i][1] for i in range(len(xy) - 1)))
    area_acres = max(0.1, round(area_m2 / 4046.86, 3))
    return round(centroid_lat, 6), round(centroid_lng, 6), area_acres


def _classify_zone(ndvi: float, ndwi: float, moisture: float) -> str:
    if moisture >= 80.0 or ndwi >= 0.45:
        return "waterlogged"
    if ndvi >= 0.65 and moisture >= 40.0:
        return "high_vigor"
    if moisture < 28.0 or ndwi < 0.0:
        return "stress_dry"
    if ndvi < 0.35:
        return "saline_patch"
    return "moderate_vigor"


class PrecisionAgService:
    @staticmethod
    def list_zones(user: User, farm_id: int | None = None, plot_id: int | None = None) -> list[dict]:
        query = PlotGeoZone.query.order_by(PlotGeoZone.plot_id.asc(), PlotGeoZone.zone_code.asc())
        if farm_id is not None:
            farm = FarmRepository.get_by_id(farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            query = query.filter(PlotGeoZone.farm_id == farm_id)
        else:
            farm_ids = IotService._accessible_farm_ids(user)
            if farm_ids is not None:
                if not farm_ids:
                    return []
                query = query.filter(PlotGeoZone.farm_id.in_(farm_ids))
        if plot_id is not None:
            query = query.filter(PlotGeoZone.plot_id == plot_id)
        return [z.to_dict() for z in query.all()]

    @staticmethod
    def create_zone(user: User, payload: dict) -> dict:
        plot = PlotRepository.get_by_id(payload["plot_id"])
        if not plot:
            raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
        FarmService._ensure_plot_write_access(user, plot.farm)

        code = payload["zone_code"].strip().upper()
        if PlotGeoZone.query.filter_by(plot_id=plot.id, zone_code=code).first():
            raise ApiError(f"Zone code '{code}' already exists on this plot.", status_code=409, code="DUPLICATE_ZONE")

        poly = payload["geojson_polygon"]
        c_lat, c_lng, computed_acres = _analyze_geojson_ring(poly)
        area_acres = payload.get("area_acres") or computed_acres

        ndvi = payload.get("ndvi_score", 0.55)
        ndwi = payload.get("ndwi_score", 0.15)
        moisture = payload.get("moisture_index", 45.0)
        z_class = payload.get("zone_class") or _classify_zone(ndvi, ndwi, moisture)

        zone = PlotGeoZone(
            farm_id=plot.farm_id,
            plot_id=plot.id,
            created_by_id=user.id,
            zone_code=code,
            zone_name=payload["zone_name"].strip(),
            zone_class=z_class,
            area_acres=area_acres,
            centroid_lat=c_lat,
            centroid_lng=c_lng,
            geojson_polygon_json=poly,
            ndvi_score=ndvi,
            ndwi_score=ndwi,
            moisture_index=moisture,
            slope_pct=payload.get("slope_pct", 1.5),
            notes=payload.get("notes"),
        )
        db.session.add(zone)
        db.session.flush()
        AuditService.log(
            action="precision.geo_zone_created",
            entity_type="plot_geo_zone",
            entity_id=zone.id,
            actor=user,
            details={"plot_id": plot.id, "zone_code": code, "zone_class": z_class},
        )
        db.session.commit()
        return zone.to_dict()

    @staticmethod
    def delete_zone(user: User, zone_id: int) -> None:
        zone = db.session.get(PlotGeoZone, zone_id)
        if not zone:
            raise ApiError("Management zone not found.", status_code=404, code="ZONE_NOT_FOUND")
        FarmService._ensure_plot_write_access(user, zone.farm)
        AuditService.log(
            action="precision.geo_zone_deleted",
            entity_type="plot_geo_zone",
            entity_id=zone.id,
            actor=user,
            details={"zone_code": zone.zone_code},
        )
        db.session.delete(zone)
        db.session.commit()

    @staticmethod
    def list_prescriptions(user: User, farm_id: int | None = None, plot_id: int | None = None) -> list[dict]:
        query = VariableRatePrescription.query.order_by(VariableRatePrescription.created_at.desc())
        if farm_id is not None:
            farm = FarmRepository.get_by_id(farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            query = query.filter(VariableRatePrescription.farm_id == farm_id)
        else:
            farm_ids = IotService._accessible_farm_ids(user)
            if farm_ids is not None:
                if not farm_ids:
                    return []
                query = query.filter(VariableRatePrescription.farm_id.in_(farm_ids))
        if plot_id is not None:
            query = query.filter(VariableRatePrescription.plot_id == plot_id)
        return [p.to_dict() for p in query.all()]

    @staticmethod
    def create_prescription(user: User, payload: dict) -> dict:
        zone = db.session.get(PlotGeoZone, payload["zone_id"])
        if not zone:
            raise ApiError("Management zone not found.", status_code=404, code="ZONE_NOT_FOUND")
        FarmService._ensure_plot_write_access(user, zone.farm)

        rate = float(payload["target_rate_per_acre"])
        total_qty = round(rate * float(zone.area_acres), 2)
        rx = VariableRatePrescription(
            farm_id=zone.farm_id,
            plot_id=zone.plot_id,
            zone_id=zone.id,
            created_by_id=user.id,
            input_category=payload["input_category"],
            target_rate_per_acre=rate,
            unit=payload.get("unit", "kg"),
            total_quantity_required=total_qty,
            estimated_cost=payload.get("estimated_cost", 0.0),
            status="draft",
            rationale=payload["rationale"].strip(),
        )
        db.session.add(rx)
        db.session.flush()
        AuditService.log(
            action="precision.vra_prescription_created",
            entity_type="variable_rate_prescription",
            entity_id=rx.id,
            actor=user,
            details={"zone_id": zone.id, "input_category": rx.input_category, "total_qty": total_qty},
        )
        db.session.commit()
        return rx.to_dict()

    @staticmethod
    def generate_plot_vra_prescriptions(user: User, plot_id: int) -> dict:
        plot = PlotRepository.get_by_id(plot_id)
        if not plot:
            raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
        FarmService._ensure_plot_write_access(user, plot.farm)

        zones = PlotGeoZone.query.filter_by(plot_id=plot.id).all()
        if not zones:
            raise ApiError("Create at least one PlotGeoZone before generating VRA prescriptions.", status_code=400, code="NO_ZONES")

        soil = (
            SoilTest.query.filter_by(plot_id=plot.id)
            .order_by(SoilTest.sample_date.desc(), SoilTest.id.desc())
            .first()
        )
        n_val = float(soil.nitrogen_kg_ha) if soil and soil.nitrogen_kg_ha is not None else 55.0
        ph_val = float(soil.ph) if soil and soil.ph is not None else 6.8
        urea_item = FertilizerInventoryItem.query.filter(
            FertilizerInventoryItem.farm_id == plot.farm_id,
            FertilizerInventoryItem.category == "nitrogenous",
        ).first()

        created = []
        total_urea_needed = 0.0
        for z in zones:
            # Base nitrogen dosage scaled inversely with zone NDVI & constrained by waterlogging
            base_n_per_acre = 38.0 if n_val < 50.0 else 28.0
            if z.zone_class == "waterlogged":
                rate = round(base_n_per_acre * 0.75, 2)
                note = "Reduced N rate (-25%) in waterlogged zone to minimize nitrate leaching."
            elif z.zone_class == "stress_dry":
                rate = round(base_n_per_acre * 0.85, 2)
                note = "Split moderate N dose tailored for dry-stress zone; pair with drip moisture."
            elif z.zone_class == "saline_patch":
                rate = round(base_n_per_acre * 1.15, 2)
                note = "Elevated organic-buffered nutrition target for low-NDVI patch recovery."
            elif z.zone_class == "high_vigor":
                rate = round(base_n_per_acre * 0.9, 2)
                note = "Maintenance rate sufficient for high-vigor canopy zone."
            else:
                rate = round(base_n_per_acre * 1.05, 2)
                note = "Standard spatially balanced N application."

            qty = round(rate * float(z.area_acres), 2)
            total_urea_needed += qty
            rx = VariableRatePrescription(
                farm_id=plot.farm_id,
                plot_id=plot.id,
                zone_id=z.id,
                soil_test_id=soil.id if soil else None,
                fertilizer_item_id=urea_item.id if urea_item else None,
                created_by_id=user.id,
                input_category="nitrogen_urea",
                target_rate_per_acre=rate,
                unit="kg",
                total_quantity_required=qty,
                estimated_cost=round(qty * 7.5, 2),
                status="draft",
                rationale=note,
            )
            db.session.add(rx)
            created.append(rx)

            # Optional soil amendment when pH is out of neutral band
            if ph_val < 5.7 or ph_val > 8.2:
                amendment_rate = 120.0 if z.zone_class == "saline_patch" else 85.0
                amend_qty = round(amendment_rate * float(z.area_acres), 2)
                amend_rx = VariableRatePrescription(
                    farm_id=plot.farm_id,
                    plot_id=plot.id,
                    zone_id=z.id,
                    soil_test_id=soil.id if soil else None,
                    created_by_id=user.id,
                    input_category="lime_gypsum",
                    target_rate_per_acre=amendment_rate,
                    unit="kg",
                    total_quantity_required=amend_qty,
                    estimated_cost=round(amend_qty * 4.5, 2),
                    status="draft",
                    rationale=f"Soil pH={ph_val} outside target band (5.8-8.0); spatially varied soil conditioner.",
                )
                db.session.add(amend_rx)
                created.append(amend_rx)

        stock_on_hand = float(urea_item.quantity_on_hand) if urea_item else 0.0
        db.session.commit()
        return {
            "plot_id": plot.id,
            "zones_evaluated": len(zones),
            "prescriptions_created": len(created),
            "total_nitrogen_urea_kg": round(total_urea_needed, 2),
            "inventory_stock_kg": stock_on_hand,
            "inventory_shortfall_kg": round(max(0.0, total_urea_needed - stock_on_hand), 2),
            "items": [c.to_dict() for c in created],
        }

    @staticmethod
    def transition_prescription(user: User, rx_id: int, target_status: str) -> dict:
        rx = db.session.get(VariableRatePrescription, rx_id)
        if not rx:
            raise ApiError("Variable-rate prescription not found.", status_code=404, code="RX_NOT_FOUND")
        FarmService._ensure_plot_write_access(user, rx.farm)
        if target_status not in {"approved", "applied"}:
            raise ApiError("Invalid transition status.", status_code=400, code="INVALID_STATUS")
        rx.status = target_status
        if target_status == "applied":
            rx.applied_at = utcnow()
        AuditService.log(
            action=f"precision.vra_{target_status}",
            entity_type="variable_rate_prescription",
            entity_id=rx.id,
            actor=user,
            details={"status": target_status},
        )
        db.session.commit()
        return rx.to_dict()

    @staticmethod
    def export_plot_geojson(user: User, plot_id: int) -> dict:
        plot = PlotRepository.get_by_id(plot_id)
        if not plot:
            raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
        FarmService._ensure_farm_read_access(user, plot.farm)

        zones = PlotGeoZone.query.filter_by(plot_id=plot.id).order_by(PlotGeoZone.zone_code.asc()).all()
        features = []
        for z in zones:
            features.append(
                {
                    "type": "Feature",
                    "properties": {
                        "zone_id": z.id,
                        "zone_code": z.zone_code,
                        "zone_name": z.zone_name,
                        "zone_class": z.zone_class,
                        "area_acres": float(z.area_acres),
                        "ndvi_score": float(z.ndvi_score),
                        "ndwi_score": float(z.ndwi_score),
                        "moisture_index": float(z.moisture_index),
                    },
                    "geometry": z.geojson_polygon_json,
                }
            )
        return {"type": "FeatureCollection", "plot_id": plot.id, "plot_name": plot.name, "features": features}

    @staticmethod
    def log_vra_application(user: User, rx_id: int, payload: dict) -> dict:
        rx = db.session.get(VariableRatePrescription, rx_id)
        if not rx:
            raise ApiError("Variable-rate prescription not found.", status_code=404, code="RX_NOT_FOUND")
        FarmService._ensure_plot_write_access(user, rx.farm)

        actual_qty = payload.get("actual_quantity")
        if actual_qty is None or float(actual_qty) < 0:
            raise ApiError("Valid actual_quantity (>= 0) is required.", status_code=400, code="INVALID_QUANTITY")
        actual_f = float(actual_qty)
        planned_f = float(rx.total_quantity_required)
        variance_pct = round(((actual_f - planned_f) / planned_f) * 100.0, 2) if planned_f > 0 else 0.0
        speed_kmh = float(payload.get("applicator_speed_kmh") or 6.5)
        swath_m = float(payload.get("swath_accuracy_m") or 0.4)
        track_status = "drift_warning" if (abs(variance_pct) > 10.0 or swath_m > 1.5) else "verified"

        rx.status = "applied"
        rx.applied_at = utcnow()

        log = PrecisionApplicationLog(
            prescription_id=rx.id,
            farm_id=rx.farm_id,
            plot_id=rx.plot_id,
            zone_id=rx.zone_id,
            applied_by_id=user.id,
            planned_quantity=planned_f,
            actual_quantity=actual_f,
            variance_pct=variance_pct,
            applicator_speed_kmh=speed_kmh,
            swath_accuracy_m=swath_m,
            gps_track_status=track_status,
            applied_at=rx.applied_at,
        )
        db.session.add(log)
        db.session.flush()
        AuditService.log(
            action="precision.vra_application_logged",
            entity_type="precision_application_log",
            entity_id=log.id,
            actor=user,
            details={"prescription_id": rx.id, "variance_pct": variance_pct, "gps_track_status": track_status},
        )
        db.session.commit()
        return log.to_dict()

    @staticmethod
    def list_vra_applications(user: User, plot_id: int | None = None) -> list[dict]:
        query = PrecisionApplicationLog.query
        if plot_id is not None:
            plot = PlotRepository.get_by_id(plot_id)
            if not plot:
                raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, plot.farm)
            query = query.filter(PrecisionApplicationLog.plot_id == plot_id)
        else:
            accessible = IotService._accessible_farm_ids(user)
            if accessible is not None:
                if not accessible:
                    return []
                query = query.filter(PrecisionApplicationLog.farm_id.in_(accessible))
        rows = (
            query.order_by(PrecisionApplicationLog.applied_at.desc(), PrecisionApplicationLog.id.desc())
            .limit(40)
            .all()
        )
        return [r.to_dict() for r in rows]
