"""Deterministic soil health diagnostics, nutrient sufficiency scoring, amendment planning, and trend analysis."""

from pathlib import Path
import sys

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.farm import Farm
from agrimind.models.soil import SoilLabReport, SoilTest
from agrimind.models.user import User
from agrimind.repositories.farm_repository import PlotRepository
from agrimind.repositories.soil_repository import _apply_farm_scope
from agrimind.services.farm_service import FarmService

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.inference.soil_trend_intelligence import analyze_soil_health_trends  # noqa: E402

# Crop baseline target NPK ranges (kg/ha) and optimal pH window
CROP_TARGET_PROFILES = {
    "rice": {"n": (90, 140), "p": (35, 60), "k": (40, 70), "ph": (5.5, 7.0)},
    "wheat": {"n": (100, 150), "p": (45, 70), "k": (35, 65), "ph": (6.0, 7.5)},
    "maize": {"n": (100, 150), "p": (45, 75), "k": (40, 75), "ph": (5.8, 7.2)},
    "cotton": {"n": (80, 130), "p": (40, 65), "k": (40, 80), "ph": (6.2, 8.0)},
    "sugarcane": {"n": (150, 220), "p": (60, 90), "k": (80, 130), "ph": (6.0, 7.8)},
    "soybean": {"n": (30, 60), "p": (45, 75), "k": (40, 70), "ph": (6.0, 7.2)},
    "tomato": {"n": (90, 130), "p": (50, 80), "k": (60, 100), "ph": (6.0, 7.0)},
}

DEFAULT_PROFILE = {"n": (50, 140), "p": (25, 80), "k": (35, 130), "ph": (6.0, 7.5)}


def _classify_band(value: float, low_bound: float, high_bound: float) -> str:
    if value < low_bound:
        return "deficient"
    if value > high_bound:
        return "excess"
    return "optimal"


def _classify_ph(ph: float) -> tuple[str, str]:
    if ph < 5.5:
        return "strongly_acidic", "deficient"
    if ph < 6.0:
        return "moderately_acidic", "warning"
    if ph <= 7.5:
        return "neutral_optimal", "optimal"
    if ph <= 8.2:
        return "moderately_alkaline", "warning"
    return "strongly_alkaline", "excess"


def _classify_salinity(ec_ds_m: float | None) -> tuple[str, str]:
    if ec_ds_m is None:
        return "not_measured", "neutral"
    if ec_ds_m < 1.0:
        return "non_saline", "optimal"
    if ec_ds_m <= 2.0:
        return "slightly_saline", "optimal"
    if ec_ds_m <= 4.0:
        return "moderately_saline", "warning"
    return "highly_saline", "critical"


class SoilAnalysisService:
    """Computes nutrient balance, amendment recommendations, and temporal soil trends for plots."""

    @classmethod
    def get_overview(cls, user: User) -> dict:
        perms = set(user.permissions)
        tests_query = _apply_farm_scope(
            SoilTest.query.join(Farm, SoilTest.farm_id == Farm.id),
            SoilTest,
            user.id,
            perms,
        )
        reports_query = _apply_farm_scope(
            SoilLabReport.query.join(Farm, SoilLabReport.farm_id == Farm.id),
            SoilLabReport,
            user.id,
            perms,
        )

        tests = tests_query.all()
        reports = reports_query.all()
        rating_counts = {"optimal": 0, "moderate": 0, "deficient": 0, "critical": 0}
        latest_by_plot = {}
        for t in tests:
            rating_counts[t.health_rating] = rating_counts.get(t.health_rating, 0) + 1
            prev = latest_by_plot.get(t.plot_id)
            if prev is None or (t.sample_date, t.id) > (prev.sample_date, prev.id):
                latest_by_plot[t.plot_id] = t

        attention_plots = [
            {
                "plot_id": t.plot_id,
                "plot_name": t.plot.name if t.plot else None,
                "farm_name": t.farm.name if t.farm else None,
                "health_rating": t.health_rating,
                "sample_date": t.sample_date.isoformat() if t.sample_date else None,
                "ph": float(t.ph),
            }
            for t in latest_by_plot.values()
            if t.health_rating in ("deficient", "critical")
        ]

        return {
            "total_soil_tests": len(tests),
            "plots_tested": len(latest_by_plot),
            "rating_distribution": rating_counts,
            "lab_reports": {
                "total": len(reports),
                "pending": sum(1 for r in reports if r.status == "pending"),
                "verified": sum(1 for r in reports if r.status == "verified"),
                "rejected": sum(1 for r in reports if r.status == "rejected"),
            },
            "plots_needing_attention": attention_plots,
        }

    @classmethod
    def analyze_plot(cls, user: User, plot_id: int, target_crop: str | None = None) -> dict:
        plot = PlotRepository.get_by_id(plot_id)
        if not plot:
            from agrimind.common.errors import ApiError

            raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
        FarmService._ensure_farm_read_access(user, plot.farm)

        tests = (
            SoilTest.query.filter_by(plot_id=plot_id)
            .order_by(SoilTest.sample_date.asc(), SoilTest.id.asc())
            .all()
        )
        lab_reports = (
            SoilLabReport.query.filter_by(plot_id=plot_id)
            .order_by(SoilLabReport.report_date.desc(), SoilLabReport.id.desc())
            .all()
        )

        crop_key = (target_crop or plot.current_crop or "").strip().lower()
        profile = CROP_TARGET_PROFILES.get(crop_key, DEFAULT_PROFILE)

        if not tests:
            return {
                "plot": plot.to_dict(),
                "target_crop": crop_key or None,
                "has_tests": False,
                "sample_count": 0,
                "lab_reports_summary": {
                    "total": len(lab_reports),
                    "verified": sum(1 for r in lab_reports if r.status == "verified"),
                    "pending": sum(1 for r in lab_reports if r.status == "pending"),
                },
                "recommendations": [
                    {
                        "category": "sampling",
                        "priority": "high",
                        "title": "Collect Initial Baseline Soil Sample",
                        "action": "Record a soil sample (0-15 cm depth) before finalizing fertilizer application.",
                    }
                ],
                "trend_points": [],
                "deltas_from_previous": None,
            }

        latest = tests[-1]
        n_val = float(latest.nitrogen_kg_ha)
        p_val = float(latest.phosphorus_kg_ha)
        k_val = float(latest.potassium_kg_ha)
        ph_val = float(latest.ph)
        ec_val = float(latest.ec_ds_m) if latest.ec_ds_m is not None else None
        oc_val = float(latest.organic_carbon_pct) if latest.organic_carbon_pct is not None else None

        n_status = _classify_band(n_val, *profile["n"])
        p_status = _classify_band(p_val, *profile["p"])
        k_status = _classify_band(k_val, *profile["k"])
        ph_label, ph_status = _classify_ph(ph_val)
        salinity_label, salinity_status = _classify_salinity(ec_val)

        # Deterministic 0-100 health index weighted across N, P, K, pH, OC, and EC
        score = 0.0
        for st in (n_status, p_status, k_status):
            score += 20.0 if st == "optimal" else (12.0 if st == "excess" else 6.0)
        if profile["ph"][0] <= ph_val <= profile["ph"][1]:
            score += 20.0
        elif ph_status == "warning":
            score += 11.0
        else:
            score += 4.0

        if oc_val is not None:
            if oc_val >= 0.75:
                score += 10.0
            elif oc_val >= 0.45:
                score += 6.0
            else:
                score += 2.0
        else:
            score += 6.0

        if salinity_status in ("optimal", "neutral"):
            score += 10.0
        elif salinity_status == "warning":
            score += 5.0
        else:
            score += 0.0

        health_index = int(round(min(100.0, max(0.0, score))))

        recommendations = cls._build_recommendations(
            latest=latest,
            profile=profile,
            crop_key=crop_key,
            n_val=n_val,
            p_val=p_val,
            k_val=k_val,
            ph_val=ph_val,
            ec_val=ec_val,
            oc_val=oc_val,
            area_acres=float(plot.area_acres),
        )

        trend_points = [
            {
                "test_id": t.id,
                "sample_code": t.sample_code,
                "sample_date": t.sample_date.isoformat(),
                "nitrogen_kg_ha": float(t.nitrogen_kg_ha),
                "phosphorus_kg_ha": float(t.phosphorus_kg_ha),
                "potassium_kg_ha": float(t.potassium_kg_ha),
                "ph": float(t.ph),
                "ec_ds_m": float(t.ec_ds_m) if t.ec_ds_m is not None else None,
                "organic_carbon_pct": float(t.organic_carbon_pct) if t.organic_carbon_pct is not None else None,
                "health_rating": t.health_rating,
            }
            for t in tests
        ]

        deltas = None
        if len(tests) >= 2:
            prev = tests[-2]
            deltas = {
                "compared_with_date": prev.sample_date.isoformat(),
                "nitrogen_kg_ha_delta": round(n_val - float(prev.nitrogen_kg_ha), 2),
                "phosphorus_kg_ha_delta": round(p_val - float(prev.phosphorus_kg_ha), 2),
                "potassium_kg_ha_delta": round(k_val - float(prev.potassium_kg_ha), 2),
                "ph_delta": round(ph_val - float(prev.ph), 2),
                "organic_carbon_pct_delta": (
                    round(oc_val - float(prev.organic_carbon_pct), 2)
                    if oc_val is not None and prev.organic_carbon_pct is not None
                    else None
                ),
            }

        return {
            "plot": plot.to_dict(),
            "target_crop": crop_key or None,
            "has_tests": True,
            "sample_count": len(tests),
            "latest_test": latest.to_dict(),
            "soil_health_index": health_index,
            "diagnostics": {
                "nitrogen": {"value": n_val, "target_range": list(profile["n"]), "status": n_status},
                "phosphorus": {"value": p_val, "target_range": list(profile["p"]), "status": p_status},
                "potassium": {"value": k_val, "target_range": list(profile["k"]), "status": k_status},
                "ph": {"value": ph_val, "classification": ph_label, "target_range": list(profile["ph"]), "status": ph_status},
                "salinity": {"ec_ds_m": ec_val, "classification": salinity_label, "status": salinity_status},
                "organic_carbon_pct": {
                    "value": oc_val,
                    "status": "optimal" if (oc_val is not None and oc_val >= 0.75) else ("warning" if oc_val is not None and oc_val >= 0.45 else ("deficient" if oc_val is not None else "not_measured")),
                },
            },
            "lab_reports_summary": {
                "total": len(lab_reports),
                "verified": sum(1 for r in lab_reports if r.status == "verified"),
                "pending": sum(1 for r in lab_reports if r.status == "pending"),
            },
            "recommendations": recommendations,
            "trend_points": trend_points,
            "deltas_from_previous": deltas,
        }

    @staticmethod
    def _build_recommendations(
        latest: SoilTest,
        profile: dict,
        crop_key: str,
        n_val: float,
        p_val: float,
        k_val: float,
        ph_val: float,
        ec_val: float | None,
        oc_val: float | None,
        area_acres: float,
    ) -> list[dict]:
        recs = []
        area_ha = round(area_acres * 0.404686, 2)

        if ph_val < profile["ph"][0]:
            lime_kg_ha = round((profile["ph"][0] - ph_val) * 1200.0, 1)
            recs.append(
                {
                    "category": "ph_amendment",
                    "priority": "high",
                    "title": "Apply Agricultural Lime to Neutralize Soil Acidity",
                    "action": (
                        f"Broadcast ~{lime_kg_ha} kg/ha of agricultural limestone ({round(lime_kg_ha * area_ha, 1)} kg for {area_acres} acres) "
                        f"and incorporate 3-4 weeks prior to sowing."
                    ),
                }
            )
        elif ph_val > profile["ph"][1]:
            gypsum_kg_ha = round((ph_val - profile["ph"][1]) * 1000.0, 1)
            recs.append(
                {
                    "category": "ph_amendment",
                    "priority": "high",
                    "title": "Apply Agricultural Gypsum & Organic Matter for Alkalinity",
                    "action": (
                        f"Apply ~{gypsum_kg_ha} kg/ha gypsum ({round(gypsum_kg_ha * area_ha, 1)} kg plot total) "
                        "paired with FYM/compost to lower pH and improve root nutrient availability."
                    ),
                }
            )

        if ec_val is not None and ec_val > 2.5:
            recs.append(
                {
                    "category": "salinity_management",
                    "priority": "high" if ec_val > 4.0 else "medium",
                    "title": "Flush Root-Zone Salts & Improve Drainage",
                    "action": f"Measured EC is {ec_val:.2f} dS/m. Schedule heavy pre-sowing leaching irrigation and avoid chloride-based fertilizers.",
                }
            )

        if n_val < profile["n"][0]:
            n_deficit = profile["n"][0] - n_val
            urea_kg_ha = round(n_deficit / 0.46, 1)
            recs.append(
                {
                    "category": "macronutrient_n",
                    "priority": "high",
                    "title": "Split Nitrogen Supplementation Required",
                    "action": (
                        f"Deficit of {n_deficit:.1f} kg N/ha{f' for {crop_key}' if crop_key else ''}. "
                        f"Apply ~{urea_kg_ha} kg/ha Urea ({round(urea_kg_ha * area_ha, 1)} kg plot total) in 2-3 split doses."
                    ),
                }
            )

        if p_val < profile["p"][0]:
            p_deficit = profile["p"][0] - p_val
            dap_kg_ha = round(p_deficit / 0.46, 1)
            recs.append(
                {
                    "category": "macronutrient_p",
                    "priority": "medium",
                    "title": "Basal Phosphorus Enrichment Needed",
                    "action": (
                        f"Deficit of {p_deficit:.1f} kg P/ha. Incorporate ~{dap_kg_ha} kg/ha DAP "
                        f"({round(dap_kg_ha * area_ha, 1)} kg plot total) near the root zone at basal dressing."
                    ),
                }
            )

        if k_val < profile["k"][0]:
            k_deficit = profile["k"][0] - k_val
            mop_kg_ha = round(k_deficit / 0.60, 1)
            recs.append(
                {
                    "category": "macronutrient_k",
                    "priority": "medium",
                    "title": "Potassium (Potash) Replenishment Recommended",
                    "action": (
                        f"Deficit of {k_deficit:.1f} kg K/ha. Apply ~{mop_kg_ha} kg/ha MOP (Muriate of Potash) "
                        f"({round(mop_kg_ha * area_ha, 1)} kg plot total)."
                    ),
                }
            )

        if oc_val is not None and oc_val < 0.5:
            recs.append(
                {
                    "category": "organic_matter",
                    "priority": "medium",
                    "title": "Rebuild Soil Organic Carbon",
                    "action": f"Organic carbon is low ({oc_val:.2f}%). Incorporate 4-5 tonnes/ha well-decomposed compost or green manure crop.",
                }
            )

        if latest.zinc_ppm is not None and float(latest.zinc_ppm) < 0.6:
            recs.append(
                {
                    "category": "micronutrient",
                    "priority": "medium",
                    "title": "Correct Zinc Deficiency",
                    "action": f"Zinc is low ({float(latest.zinc_ppm):.2f} ppm). Apply 25 kg/ha Zinc Sulfate (ZnSO4) at sowing.",
                }
            )

        if not recs:
            recs.append(
                {
                    "category": "maintenance",
                    "priority": "low",
                    "title": "Maintain Balanced Nutrient Program",
                    "action": "All primary macronutrients and pH fall within target ranges. Continue seasonal maintenance fertilization and retest in 6 months.",
                }
            )
        return recs

    @classmethod
    def get_plot_trend_intelligence(cls, user: User, plot_id: int) -> dict:
        plot = PlotRepository.get_by_id(plot_id)
        if not plot:
            raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
        FarmService._ensure_farm_read_access(user, plot.farm)
        rows = (
            SoilTest.query.filter_by(plot_id=plot.id)
            .order_by(SoilTest.sample_date.asc(), SoilTest.id.asc())
            .all()
        )
        serialized = [r.to_dict() for r in rows]
        intel = analyze_soil_health_trends(serialized)
        intel["plot_id"] = plot.id
        intel["plot_name"] = plot.name
        intel["farm_id"] = plot.farm_id
        return intel


def count_soil_tables_for_healthcheck() -> int:
    return db.session.query(SoilTest.id).count()
