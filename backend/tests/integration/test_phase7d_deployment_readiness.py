"""Phase 7D PR #93: Production WSGI, Health/Readiness Probes & Deployment Preflight Tests."""

from pathlib import Path

from scripts.preflight_check import REPO_ROOT, run_preflight


def test_health_live_and_ready_probes_with_metadata(client):
    live = client.get("/api/v1/health/live")
    assert live.status_code == 200
    assert live.get_json()["probe"] == "live"

    ready = client.get("/api/v1/health/ready")
    assert ready.status_code == 200
    d = ready.get_json()
    assert d["schema_ready"] is True
    assert d["table_count"] >= 115
    assert d["blueprint_count"] >= 25
    assert isinstance(d["ml_models_dir_exists"], bool)


def test_production_deployment_artifacts_and_preflight():
    report = run_preflight()
    assert report["deploy_manifests_complete"] is True
    assert report["ml_models_dir_exists"] is True
    assert report["migration_count"] >= 60

    backend_docker = (REPO_ROOT / "backend" / "Dockerfile").read_text(encoding="utf-8")
    assert "USER agrimind" in backend_docker
    assert 'CMD ["python", "wsgi.py"]' in backend_docker

    nginx_conf = (REPO_ROOT / "frontend" / "nginx.conf").read_text(encoding="utf-8")
    assert "proxy_pass http://backend:5000/api/" in nginx_conf
    assert "X-Frame-Options" in nginx_conf
    assert "try_files $uri $uri/ /index.html;" in nginx_conf

    compose = (REPO_ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    assert "healthcheck:" in compose
    assert "mysql:8.0" in compose
    assert Path(REPO_ROOT / "backend" / "wsgi.py").is_file()
