"""Soil Testing API Blueprint."""

from flask import Blueprint, jsonify, request, send_file

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.common.errors import ApiError
from agrimind.common.pagination import get_pagination_params
from agrimind.schemas.soil_schemas import (
    LabReportCreateSchema,
    LabReportVerifySchema,
    SoilTestCreateSchema,
    SoilTestUpdateSchema,
)
from agrimind.services.soil_analysis_service import SoilAnalysisService
from agrimind.services.soil_service import LabReportService, SoilTestService

soil_bp = Blueprint("soil", __name__)
soil_create_schema = SoilTestCreateSchema()
soil_update_schema = SoilTestUpdateSchema()
lab_report_create_schema = LabReportCreateSchema()
lab_report_verify_schema = LabReportVerifySchema()


def _parse_int_arg(name: str) -> int | None:
    raw = request.args.get(name)
    if raw is None or raw == "":
        return None
    if not raw.isdigit():
        raise ApiError(f"Invalid integer value for '{name}'.", status_code=400, code="INVALID_PARAMETER")
    return int(raw)


@soil_bp.get("/tests")
@permissions_required("soil:read")
def list_soil_tests():
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = SoilTestService.list_tests(
        user=user,
        page=page,
        per_page=per_page,
        farm_id=_parse_int_arg("farm_id"),
        plot_id=_parse_int_arg("plot_id"),
        health_rating=request.args.get("health_rating"),
        testing_method=request.args.get("testing_method"),
        search=request.args.get("search"),
    )
    return jsonify({"status": "ok", "data": data}), 200


@soil_bp.post("/tests")
@permissions_required("soil:manage")
def create_soil_test():
    user = get_current_user()
    payload = soil_create_schema.load(request.get_json(silent=True) or {})
    record = SoilTestService.create_test(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@soil_bp.get("/tests/<int:test_id>")
@permissions_required("soil:read")
def get_soil_test(test_id: int):
    user = get_current_user()
    record = SoilTestService.get_test(user, test_id)
    return jsonify({"status": "ok", "data": record}), 200


@soil_bp.put("/tests/<int:test_id>")
@permissions_required("soil:manage")
def update_soil_test(test_id: int):
    user = get_current_user()
    payload = soil_update_schema.load(request.get_json(silent=True) or {})
    record = SoilTestService.update_test(user, test_id, payload)
    return jsonify({"status": "ok", "data": record}), 200


@soil_bp.delete("/tests/<int:test_id>")
@permissions_required("soil:manage")
def delete_soil_test(test_id: int):
    user = get_current_user()
    SoilTestService.delete_test(user, test_id)
    return jsonify({"status": "ok", "message": "Soil test deleted successfully."}), 200


@soil_bp.get("/lab-reports")
@permissions_required("soil:read")
def list_lab_reports():
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = LabReportService.list_reports(
        user=user,
        page=page,
        per_page=per_page,
        farm_id=_parse_int_arg("farm_id"),
        plot_id=_parse_int_arg("plot_id"),
        soil_test_id=_parse_int_arg("soil_test_id"),
        status=request.args.get("status"),
        search=request.args.get("search"),
    )
    return jsonify({"status": "ok", "data": data}), 200


@soil_bp.post("/lab-reports")
@permissions_required("soil:manage")
def create_lab_report():
    user = get_current_user()
    if request.content_type and "multipart/form-data" in request.content_type:
        raw_payload = {k: (v if v != "" else None) for k, v in request.form.items()}
        attachment = request.files.get("attachment")
    else:
        raw_payload = request.get_json(silent=True) or {}
        attachment = None
    payload = lab_report_create_schema.load(raw_payload)
    record = LabReportService.create_report(user, payload, attachment_file=attachment)
    return jsonify({"status": "ok", "data": record}), 201


@soil_bp.get("/lab-reports/<int:report_id>")
@permissions_required("soil:read")
def get_lab_report(report_id: int):
    user = get_current_user()
    record = LabReportService.get_report(user, report_id)
    return jsonify({"status": "ok", "data": record}), 200


@soil_bp.post("/lab-reports/<int:report_id>/verify")
@permissions_required("soil:verify")
def verify_lab_report(report_id: int):
    user = get_current_user()
    payload = lab_report_verify_schema.load(request.get_json(silent=True) or {})
    record = LabReportService.verify_report(user, report_id, payload)
    return jsonify({"status": "ok", "data": record}), 200


@soil_bp.get("/lab-reports/<int:report_id>/attachment")
@permissions_required("soil:read")
def download_lab_report_attachment(report_id: int):
    user = get_current_user()
    file_path, download_name, mime_type = LabReportService.get_attachment_path(user, report_id)
    return send_file(file_path, mimetype=mime_type, as_attachment=True, download_name=download_name)


@soil_bp.delete("/lab-reports/<int:report_id>")
@permissions_required("soil:manage")
def delete_lab_report(report_id: int):
    user = get_current_user()
    LabReportService.delete_report(user, report_id)
    return jsonify({"status": "ok", "message": "Lab report deleted successfully."}), 200


@soil_bp.get("/overview")
@permissions_required("soil:read")
def get_soil_overview():
    user = get_current_user()
    data = SoilAnalysisService.get_overview(user)
    return jsonify({"status": "ok", "data": data}), 200


@soil_bp.get("/plots/<int:plot_id>/analysis")
@permissions_required("soil:read")
def analyze_plot_soil(plot_id: int):
    user = get_current_user()
    target_crop = request.args.get("target_crop")
    data = SoilAnalysisService.analyze_plot(user, plot_id, target_crop=target_crop)
    return jsonify({"status": "ok", "data": data}), 200


@soil_bp.get("/plots/<int:plot_id>/trend-intelligence")
@permissions_required("soil:read")
def get_plot_trend_intelligence(plot_id: int):
    user = get_current_user()
    data = SoilAnalysisService.get_plot_trend_intelligence(user, plot_id)
    return jsonify({"status": "ok", "data": data}), 200
