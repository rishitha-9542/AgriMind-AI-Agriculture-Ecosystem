"""ORM model for Soil Testing records."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class SoilTest(TimestampMixin, db.Model):
    """Structured soil nutrient, salinity, pH, and micronutrient test record for a plot."""

    __tablename__ = "soil_tests"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="CASCADE"), nullable=False, index=True)
    recorded_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    sample_code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    sample_date = db.Column(db.Date, nullable=False, index=True)
    sample_depth_cm = db.Column(db.Numeric(6, 2), nullable=False, default=15.0)
    testing_method = db.Column(db.String(50), nullable=False, default="lab")

    nitrogen_kg_ha = db.Column(db.Numeric(7, 2), nullable=False)
    phosphorus_kg_ha = db.Column(db.Numeric(7, 2), nullable=False)
    potassium_kg_ha = db.Column(db.Numeric(7, 2), nullable=False)
    ph = db.Column(db.Numeric(4, 2), nullable=False)
    ec_ds_m = db.Column(db.Numeric(6, 3), nullable=True)
    organic_carbon_pct = db.Column(db.Numeric(5, 2), nullable=True)
    moisture_pct = db.Column(db.Numeric(5, 2), nullable=True)

    calcium_ppm = db.Column(db.Numeric(7, 2), nullable=True)
    magnesium_ppm = db.Column(db.Numeric(7, 2), nullable=True)
    sulfur_ppm = db.Column(db.Numeric(7, 2), nullable=True)
    zinc_ppm = db.Column(db.Numeric(7, 2), nullable=True)
    iron_ppm = db.Column(db.Numeric(7, 2), nullable=True)
    boron_ppm = db.Column(db.Numeric(7, 2), nullable=True)

    soil_texture = db.Column(db.String(60), nullable=True)
    health_rating = db.Column(db.String(30), nullable=False, default="moderate", index=True)
    notes = db.Column(db.Text, nullable=True)

    farm = db.relationship("Farm", foreign_keys=[farm_id])
    plot = db.relationship("FarmPlot", foreign_keys=[plot_id])
    recorded_by = db.relationship("User", foreign_keys=[recorded_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "plot_code": self.plot.plot_code if self.plot else None,
            "recorded_by_id": self.recorded_by_id,
            "recorded_by_name": self.recorded_by.full_name if self.recorded_by else None,
            "sample_code": self.sample_code,
            "sample_date": self.sample_date.isoformat() if self.sample_date else None,
            "sample_depth_cm": float(self.sample_depth_cm),
            "testing_method": self.testing_method,
            "nitrogen_kg_ha": float(self.nitrogen_kg_ha),
            "phosphorus_kg_ha": float(self.phosphorus_kg_ha),
            "potassium_kg_ha": float(self.potassium_kg_ha),
            "ph": float(self.ph),
            "ec_ds_m": float(self.ec_ds_m) if self.ec_ds_m is not None else None,
            "organic_carbon_pct": float(self.organic_carbon_pct) if self.organic_carbon_pct is not None else None,
            "moisture_pct": float(self.moisture_pct) if self.moisture_pct is not None else None,
            "micronutrients": {
                "calcium_ppm": float(self.calcium_ppm) if self.calcium_ppm is not None else None,
                "magnesium_ppm": float(self.magnesium_ppm) if self.magnesium_ppm is not None else None,
                "sulfur_ppm": float(self.sulfur_ppm) if self.sulfur_ppm is not None else None,
                "zinc_ppm": float(self.zinc_ppm) if self.zinc_ppm is not None else None,
                "iron_ppm": float(self.iron_ppm) if self.iron_ppm is not None else None,
                "boron_ppm": float(self.boron_ppm) if self.boron_ppm is not None else None,
            },
            "soil_texture": self.soil_texture,
            "health_rating": self.health_rating,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
