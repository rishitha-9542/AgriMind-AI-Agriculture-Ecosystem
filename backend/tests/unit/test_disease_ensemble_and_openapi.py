"""Unit tests for disease ensemble calibration and OpenAPI 3.1 generator."""

from ml.inference.disease_ensemble_calibrator import (
    aggregate_multiframe_leaf_scans,
    expected_calibration_error,
    softmax_with_temperature,
)
from agrimind.common.openapi_generator import build_openapi_spec


def test_temperature_softmax_and_ece():
    sharp = softmax_with_temperature([3.0, 1.0, 0.2], temperature=0.5)
    flat = softmax_with_temperature([3.0, 1.0, 0.2], temperature=2.5)
    assert sharp[0] > flat[0]
    assert abs(sum(sharp) - 1.0) < 1e-4

    ece_res = expected_calibration_error([0.9, 0.85, 0.2, 0.95], [True, True, False, True], num_bins=5)
    assert 0.0 <= ece_res["ece"] <= 1.0


def test_multiframe_consensus_aggregates_and_flags_ood():
    res = aggregate_multiframe_leaf_scans([
        {"quality_weight": 1.0, "probabilities": {"Early_blight": 0.82, "Healthy": 0.18}},
        {"quality_weight": 0.5, "probabilities": {"Early_blight": 0.70, "Healthy": 0.30}},
    ])
    assert res["consensus_disease"] == "Early_blight"
    assert res["ood_uncertain_flag"] is False

    uncertain = aggregate_multiframe_leaf_scans([
        {"quality_weight": 1.0, "probabilities": {"A": 0.34, "B": 0.33, "C": 0.33}},
    ])
    assert uncertain["ood_uncertain_flag"] is True


def test_openapi_spec_builder_maps_routes():
    class _DummyRule:
        def __init__(self, rule, endpoint, methods):
            self.rule = rule
            self.endpoint = endpoint
            self.methods = set(methods)

    class _DummyMap:
        def iter_rules(self):
            return [
                _DummyRule("/api/v1/health", "health.health_check", ["GET", "HEAD"]),
                _DummyRule("/api/v1/farms/<int:farm_id>", "farms.get_farm", ["GET"]),
            ]

    def _fn1():
        """Health endpoint."""

    def _fn2():
        """Get farm detail."""

    class _DummyApp:
        url_map = _DummyMap()
        view_functions = {"health.health_check": _fn1, "farms.get_farm": _fn2}

    spec = build_openapi_spec(_DummyApp())
    assert spec["openapi"] == "3.1.0"
    assert "/api/v1/farms/{farm_id}" in spec["paths"]
    assert spec["paths"]["/api/v1/farms/{farm_id}"]["get"]["parameters"][0]["schema"]["type"] == "integer"
