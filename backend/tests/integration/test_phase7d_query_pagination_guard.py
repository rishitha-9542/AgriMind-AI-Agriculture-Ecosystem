"""Phase 7D PR #90: API Pagination Clamping & Eager-Load Query-Budget Guard Tests."""

from sqlalchemy import event

from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.farm import Farm


def test_pagination_clamps_extreme_bounds(client, make_user, auth_headers):
    make_user("page.farmer@farm.test", role_name="farmer")
    hdr = auth_headers("page.farmer@farm.test")["headers"]

    for endpoint in (
        "/api/v1/farms?page=-5&per_page=9999",
        "/api/v1/finance/transactions?page=abc&per_page=5000",
        "/api/v1/marketplace/listings?page=0&per_page=-10",
    ):
        resp = client.get(endpoint, headers=hdr)
        assert resp.status_code == 200
        meta = resp.get_json()["data"]["pagination"]
        assert 1 <= meta["per_page"] <= 100
        assert meta["page"] >= 1


def test_paginate_query_direct_clamp_and_eager_load_query_budget(app, client, make_user, auth_headers):
    make_user("nplus1.farmer@farm.test", role_name="farmer")
    hdr = auth_headers("nplus1.farmer@farm.test")["headers"]

    for idx in range(12):
        assert (
            client.post(
                "/api/v1/farms",
                headers=hdr,
                json={"name": f"Perf Farm {idx}", "district": "Nashik", "state": "Maharashtra", "total_area_acres": 4.0},
            ).status_code
            == 201
        )

    with app.app_context():
        direct = paginate_query(Farm.query.order_by(Farm.id.asc()), lambda f: f.id, page=-1, per_page=5000)
        assert direct["pagination"]["page"] == 1
        assert direct["pagination"]["per_page"] == 100

    # Measure SQL statements executed when listing 12 farms (owner & officer eager-loaded via joinedload)
    executed_sql: list[str] = []

    def _count_sql(conn, cursor, statement, parameters, context, executemany):
        if statement.lstrip().upper().startswith("SELECT"):
            executed_sql.append(statement)

    event.listen(db.engine, "before_cursor_execute", _count_sql)
    try:
        res = client.get("/api/v1/farms?per_page=15", headers=hdr)
        assert res.status_code == 200
        assert len(res.get_json()["data"]["items"]) == 12
    finally:
        event.remove(db.engine, "before_cursor_execute", _count_sql)

    # Without joinedload of owner & assigned_officer, listing 12 farms would fire 24+ extra user lookups
    assert len(executed_sql) <= 20, f"Excessive SELECT query count detected: {len(executed_sql)}"
