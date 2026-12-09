"""20-Machine Agricultural Equipment Engineering Specs, Field Capacity & TCO Analyzer."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class EquipmentEngineeringSpec:
    model_code: str
    name: str
    category: str
    rated_kw: float
    field_capacity_ha_hr: float
    fuel_l_per_hr: float
    service_interval_hrs: int
    capex_inr: float
    economic_life_hrs: int


def _build_specs() -> dict[str, EquipmentEngineeringSpec]:
    rows = [('TRAC-35', '35 HP Compact Tractor', 'tractor', 26.0, 2.1, 3.8, 250, 750000, 12000), ('TRAC-50', '50 HP Utility 4WD Tractor', 'tractor', 37.3, 2.8, 5.4, 250, 980000, 12000), ('TRAC-75', '75 HP Heavy-Duty Tractor', 'tractor', 56.0, 3.6, 8.2, 250, 1450000, 15000), ('ROTA-18', '1.8m Rotary Tiller (Rotavator)', 'rotavator', 35.0, 0.45, 5.2, 100, 125000, 4000), ('MBPL-2', '2-Bottom Reversible MB Plough', 'tillage', 36.0, 0.32, 5.5, 150, 88000, 5000), ('CHIS-5', '5-Tyne Subsoiler / Chisel Plough', 'tillage', 48.0, 0.55, 6.8, 200, 95000, 5000), ('LASR-LD', 'Laser Land Leveller Bucket + Transmitter', 'precision', 45.0, 0.35, 5.8, 200, 380000, 6000), ('ZTSD-11', '11-Row Zero-Till Seed-cum-Fertilizer Drill', 'seeder', 35.0, 0.65, 4.4, 150, 110000, 4500), ('PNEU-6', '6-Row Pneumatic Precision Planter', 'seeder', 42.0, 0.85, 4.9, 120, 420000, 5000), ('PADDY-6', '6-Row Walk-Behind Rice Transplanter', 'seeder', 4.5, 0.22, 1.4, 100, 340000, 3500), ('BOOM-12', '12m Tractor-Mounted Boom Sprayer (400L)', 'sprayer', 28.0, 2.4, 3.6, 100, 145000, 4000), ('ORCH-AIR', '600L Axial Air-Blast Orchard Sprayer', 'sprayer', 38.0, 1.4, 4.8, 100, 260000, 4500), ('UAV-10L', '10L Autonomous Agri-Spray Hexacopter', 'drone', 2.2, 3.2, 0.0, 50, 550000, 2000), ('UAV-MS', 'RTK Multispectral Mapping Drone', 'drone', 0.6, 14.0, 0.0, 50, 480000, 2500), ('COMB-SP', 'Self-Propelled Combine Harvester (14ft)', 'harvester', 74.0, 1.35, 14.5, 200, 2650000, 10000), ('THRE-MC', 'Multi-Crop Axial Flow Thresher', 'thresher', 28.0, 0.9, 4.2, 150, 220000, 6000), ('BALR-SQ', 'Rectangular Straw Baler', 'harvester', 45.0, 0.8, 6.2, 120, 1150000, 6000), ('SHRD-RS', 'Tractor PTO Crop Residue Mulcher', 'mulcher', 45.0, 0.58, 6.0, 100, 195000, 4500), ('PUMP-5HP', '5 HP Solar BLDC Submersible Pump', 'irrigation_pump', 3.7, 0.0, 0.0, 500, 280000, 20000), ('PUMP-10HP', '10 HP Centrifugal VFD Pump Set', 'irrigation_pump', 7.5, 0.0, 0.0, 500, 185000, 18000)]
    return {
        r[0]: EquipmentEngineeringSpec(
            model_code=r[0],
            name=r[1],
            category=r[2],
            rated_kw=r[3],
            field_capacity_ha_hr=r[4],
            fuel_l_per_hr=r[5],
            service_interval_hrs=r[6],
            capex_inr=r[7],
            economic_life_hrs=r[8],
        )
        for r in rows
    }


EQUIPMENT_ENGINEERING_CATALOG: dict[str, EquipmentEngineeringSpec] = _build_specs()


def compute_equipment_tco(
    model_code: str,
    annual_hours: float = 600.0,
    diesel_inr_l: float = 92.0,
    operator_inr_hr: float = 120.0,
    target_area_ha: float = 50.0,
) -> dict:
    """Compute hourly owning + operating cost, cost per hectare, and payback utilization."""
    spec = EQUIPMENT_ENGINEERING_CATALOG.get(model_code.strip().upper())
    if not spec:
        raise ValueError(f"Unknown equipment model '{model_code}'.")

    hrs = max(50.0, float(annual_hours))
    salvage = spec.capex_inr * 0.10
    depreciation_hr = (spec.capex_inr - salvage) / max(100, spec.economic_life_hrs)
    interest_ins_hr = ((spec.capex_inr + salvage) * 0.5 * 0.10) / hrs
    repair_maint_hr = (spec.capex_inr * 0.05) / hrs
    fuel_hr = spec.fuel_l_per_hr * float(diesel_inr_l)
    total_hr_cost = depreciation_hr + interest_ins_hr + repair_maint_hr + fuel_hr + float(operator_inr_hr)

    cap = max(0.05, spec.field_capacity_ha_hr) if spec.field_capacity_ha_hr > 0 else 1.0
    cost_per_ha = total_hr_cost / cap if spec.field_capacity_ha_hr > 0 else 0.0
    hours_for_area = float(target_area_ha) / cap if spec.field_capacity_ha_hr > 0 else 0.0

    return {
        "spec": asdict(spec),
        "hourly_fixed_cost_inr": round(depreciation_hr + interest_ins_hr, 2),
        "hourly_variable_cost_inr": round(repair_maint_hr + fuel_hr + float(operator_inr_hr), 2),
        "total_cost_per_hour_inr": round(total_hr_cost, 2),
        "cost_per_hectare_inr": round(cost_per_ha, 2),
        "hours_required_for_target_area": round(hours_for_area, 2),
        "next_service_due_interval_hrs": spec.service_interval_hrs,
    }
