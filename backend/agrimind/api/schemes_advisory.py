"""Government Schemes Eligibility & Subsidy Estimator API Blueprint."""

from pathlib import Path
import sys

from flask import Blueprint, jsonify, request
from marshmallow import Schema, fields

from agrimind.common.decorators import permissions_required

_REPO_ROOT = str(Path(__file__).resolve().parents[3])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ml.inference.schemes_eligibility_engine import AGRI_SCHEME_CATALOG, evaluate_scheme_eligibility

schemes_advisory_bp = Blueprint("schemes_advisory", __name__)


class SchemeMatchRequestSchema(Schema):
    land_area_ha = fields.Float(load_default=2.0)
    is_fpo_member = fields.Boolean(load_default=False)
    category = fields.Str(load_default=None, allow_none=True)
    farmer_segment = fields.Str(load_default="small_marginal")


_match_schema = SchemeMatchRequestSchema()


@schemes_advisory_bp.route("/catalog", methods=["GET"])
@permissions_required("finance:read")
def list_schemes_catalog():
    category = request.args.get("category")
    items = evaluate_scheme_eligibility(land_area_ha=1.0, is_fpo_member=True, category=category)
    return jsonify({"status": "ok", "data": {"count": len(items), "total_schemes": len(AGRI_SCHEME_CATALOG), "items": items}}), 200


@schemes_advisory_bp.route("/match", methods=["POST"])
@permissions_required("finance:read")
def match_eligible_schemes():
    payload = _match_schema.load(request.get_json(silent=True) or {})
    matched = evaluate_scheme_eligibility(
        land_area_ha=payload["land_area_ha"],
        is_fpo_member=payload["is_fpo_member"],
        category=payload["category"],
        farmer_segment=payload["farmer_segment"],
    )
    return jsonify({"status": "ok", "data": {"matched_count": len(matched), "items": matched}}), 200
