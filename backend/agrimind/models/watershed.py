"""Phase 10 Watershed Conservation, Farm Ponds & Agroforestry ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class WatershedStructure(TimestampMixin, db.Model):
    """Rainwater harvesting farm pond, check dam, contour bund, or percolation pit."""

    __tablename__ = "watershed_structures"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    structure_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    structure_type = db.Column(db.String(40), nullable=False)  # farm_pond, check_dam, contour_bund, recharge_shaft
    capacity_m3 = db.Column(db.Numeric(12, 2), nullable=False)
    current_storage_m3 = db.Column(db.Numeric(12, 2), nullable=False, default=0.0)
    catchment_area_ha = db.Column(db.Numeric(8, 2), nullable=False, default=2.0)
    lined_geomembrane = db.Column(db.Boolean, nullable=False, default=True)
    status = db.Column(db.String(30), nullable=False, default="active")

    def to_dict(self) -> dict:
        fill_pct = round((float(self.current_storage_m3) / max(1.0, float(self.capacity_m3))) * 100.0, 2)
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "structure_code": self.structure_code,
            "structure_type": self.structure_type,
            "capacity_m3": float(self.capacity_m3),
            "current_storage_m3": float(self.current_storage_m3),
            "fill_pct": fill_pct,
            "catchment_area_ha": float(self.catchment_area_ha),
            "lined_geomembrane": self.lined_geomembrane,
            "status": self.status,
        }


class AgroforestryTreeStand(TimestampMixin, db.Model):
    """Boundary/alley agroforestry timber, fruit & nitrogen-fixing tree stand."""

    __tablename__ = "agroforestry_tree_stands"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    recorded_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    species_name = db.Column(db.String(100), nullable=False)
    planting_pattern = db.Column(db.String(40), nullable=False, default="boundary_shelterbelt")
    tree_count = db.Column(db.Integer, nullable=False)
    age_years = db.Column(db.Numeric(5, 2), nullable=False, default=2.0)
    survival_pct = db.Column(db.Numeric(5, 2), nullable=False, default=90.0)
    annual_co2_sequestration_tonnes = db.Column(db.Numeric(10, 3), nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "species_name": self.species_name,
            "planting_pattern": self.planting_pattern,
            "tree_count": self.tree_count,
            "age_years": float(self.age_years),
            "survival_pct": float(self.survival_pct),
            "annual_co2_sequestration_tonnes": float(self.annual_co2_sequestration_tonnes),
        }
