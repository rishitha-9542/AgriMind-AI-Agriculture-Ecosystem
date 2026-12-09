"""Phase 10 Soil Microbiome, Biofertilizer & Compost Curing API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.schemas.soil_microbiome_schemas import (
    BiofertilizerLogCreateSchema,
    CompostBatchCreateSchema,
    MicrobiomeAssayCreateSchema,
)
from agrimind.services.soil_microbiome_service import SoilMicrobiomeService

microbiome_bp = Blueprint("microbiome", __name__)
assay_schema = MicrobiomeAssayCreateSchema()
inoc_schema = BiofertilizerLogCreateSchema()
compost_schema = CompostBatchCreateSchema()


@microbiome_bp.get("/assays")
@permissions_required("soil:read")
def list_assays():
    return jsonify({"status": "ok", "data": {"items": SoilMicrobiomeService.list_assays(get_current_user())}}), 200


@microbiome_bp.post("/assays")
@permissions_required("soil:manage")
def create_assay():
    payload = assay_schema.load(request.get_json(silent=True) or {})
    return jsonify({"status": "ok", "data": SoilMicrobiomeService.record_assay(get_current_user(), payload)}), 201


@microbiome_bp.get("/inoculations")
@permissions_required("soil:read")
def list_inoculations():
    return jsonify({"status": "ok", "data": {"items": SoilMicrobiomeService.list_inoculations(get_current_user())}}), 200


@microbiome_bp.post("/inoculations")
@permissions_required("soil:manage")
def create_inoculation():
    payload = inoc_schema.load(request.get_json(silent=True) or {})
    return jsonify({"status": "ok", "data": SoilMicrobiomeService.log_inoculation(get_current_user(), payload)}), 201


@microbiome_bp.get("/compost-batches")
@permissions_required("soil:read")
def list_compost():
    return jsonify({"status": "ok", "data": {"items": SoilMicrobiomeService.list_compost_batches(get_current_user())}}), 200


@microbiome_bp.post("/compost-batches")
@permissions_required("soil:manage")
def create_compost():
    payload = compost_schema.load(request.get_json(silent=True) or {})
    return jsonify({"status": "ok", "data": SoilMicrobiomeService.create_compost_batch(get_current_user(), payload)}), 201
