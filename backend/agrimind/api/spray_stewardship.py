"""PHI, MRL & FRAC/IRAC Spray Stewardship Advisory API Blueprint."""

from pathlib import Path
import sys

from flask import Blueprint, jsonify, request
from marshmallow import Schema, fields

from agrimind.common.decorators import permissions_required
from agrimind.common.errors import ApiError

_REPO_ROOT = str(Path(__file__).resolve().parents[3])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ml.inference.pesticide_mrl_rotation_matrix import CROP_PROTECTION_MATRIX, evaluate_spray_safety

spray_stewardship_bp = Blueprint("spray_stewardship", __name__)


class SprayCheckSchema(Schema):
    molecule_code = fields.Str(required=True)
    spray_date_iso = fields.Str(required=True)
    planned_harvest_iso = fields.Str(required=True)
    previous_moa_group = fields.Str(load_default=None, allow_none=True)
    export_grade = fields.Boolean(load_default=True)


_spray_check_schema = SprayCheckSchema()


@spray_stewardship_bp.route("/molecules", methods=["GET"])
@permissions_required("quality:read")
def list_crop_protection_molecules():
    items = [
        {
            "molecule_code": m.molecule_code,
            "formulation_name": m.formulation_name,
            "pesticide_class": m.pesticide_class,
            "moa_group": m.moa_group,
            "phi_days": m.phi_days,
            "codex_eu_mrl_ppm": m.codex_eu_mrl_ppm,
            "pollinator_risk": m.pollinator_risk,
            "stewardship_guideline": m.stewardship_guideline,
        }
        for m in CROP_PROTECTION_MATRIX
    ]
    return jsonify({"status": "ok", "data": {"count": len(items), "items": items}}), 200


@spray_stewardship_bp.route("/check-phi", methods=["POST"])
@permissions_required("quality:read")
def check_spray_phi_stewardship():
    payload = _spray_check_schema.load(request.get_json(silent=True) or {})
    try:
        res = evaluate_spray_safety(**payload)
    except ValueError as exc:
        raise ApiError(str(exc), status_code=400) from exc
    return jsonify({"status": "ok", "data": res}), 200
