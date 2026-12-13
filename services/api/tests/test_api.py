from tests.conftest import photo_bytes


def test_health(client):
    body = client.get("/v1/health").json()
    assert body["status"] == "ok" and body["model_version"].startswith("damage-v1")


def test_analyze_returns_outlines_and_tiers(client):
    r = client.post(
        "/v1/analyze", files={"image": ("car.jpg", photo_bytes(), "image/jpeg")}
    )
    assert r.status_code == 200
    body = r.json()
    assert (body["width"], body["height"]) == (800, 600)
    assert [d["tier"] for d in body["damages"]] == ["auto", "suggested"]
    assert all(
        0 <= x <= 1 for d in body["damages"] for poly in d["polygons"] for x, _ in poly
    )


def test_analyze_rejects_bad_uploads(client):
    r = client.post(
        "/v1/analyze", files={"image": ("x.jpg", b"not an image", "image/jpeg")}
    )
    assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_image"


def test_analyze_enforces_the_size_limit(client):
    big = b"\xff" * (10 * 1024 * 1024 + 1)
    r = client.post("/v1/analyze", files={"image": ("x.jpg", big, "image/jpeg")})
    assert r.status_code == 413


def test_advise_asks_questions_then_answers(client):
    body = {
        "car": {"make": "Hyundai", "model": "Elantra", "year": 2018},
        "part": "front_door",
        "side": "left",
        "damages": [{"family": "panel", "size_level": "small"}],
    }
    first = client.post("/v1/advise", json=body).json()
    assert first["method"] is None and "door_open" in first["questions"]
    body["answers"] = {
        "door_open": False,
        "visible_inside": False,
        "paint_cracked": False,
    }
    second = client.post("/v1/advise", json=body).json()
    assert second["method"] == "pdr" and second["cost"]["status"] == "not_available"


def test_advise_rejects_unknown_parts_and_extra_fields(client):
    body = {
        "car": {"make": "a", "model": "b", "year": 2020},
        "part": "spoiler",
        "damages": [],
    }
    assert (
        client.post("/v1/advise", json=body).json()["error"]["code"] == "unknown_part"
    )
    body["part"], body["admin"] = "hood", True
    assert client.post("/v1/advise", json=body).status_code == 422


def test_parts_list(client):
    names = {p["name"] for p in client.get("/v1/parts").json()}
    assert {"front_door", "rear_quarter_panel", "headlight"} <= names


def test_security_headers_on_every_response(client):
    r = client.get("/v1/health")
    for header in (
        "X-Content-Type-Options",
        "X-Frame-Options",
        "Content-Security-Policy",
        "Strict-Transport-Security",
        "Referrer-Policy",
        "X-Request-ID",
    ):
        assert header in r.headers
    assert r.headers["Cache-Control"] == "no-store"


def test_validation_errors_name_fields_but_do_not_echo_input(client):
    secret = "<script>alert(1)</script>"
    body = {
        "car": {"make": secret * 10, "model": "b", "year": 1800},
        "part": "hood",
        "damages": [],
    }
    r = client.post("/v1/advise", json=body)
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "invalid_request"
    assert "car.year" in r.text and "script" not in r.text


def test_unexpected_errors_are_logged_not_shown(caplog):
    from fastapi.testclient import TestClient

    from app.main import create_app
    from app.settings import Settings

    def broken(_):
        raise ValueError("internal detail: /secret/path")

    c = TestClient(
        create_app(Settings(), segment=broken), raise_server_exceptions=False
    )
    r = c.post("/v1/analyze", files={"image": ("car.jpg", photo_bytes(), "image/jpeg")})
    assert r.status_code == 500
    assert "secret" not in r.text and "Reference" in r.json()["error"]["message"]
    assert "internal detail" in caplog.text


def test_docs_can_be_turned_off():
    from fastapi.testclient import TestClient

    from app.main import create_app
    from app.settings import Settings
    from tests.conftest import fake_segment

    c = TestClient(create_app(Settings(enable_docs=False), segment=fake_segment))
    r = c.get("/docs")
    assert r.status_code == 404
    assert (
        r.headers["Content-Security-Policy"]
        == "default-src 'none'; frame-ancestors 'none'"
    )
    assert c.get("/openapi.json").status_code == 404


def test_api_key_guards_everything_but_health():
    from fastapi.testclient import TestClient

    from app.main import create_app
    from app.settings import Settings
    from tests.conftest import fake_segment

    c = TestClient(create_app(Settings(api_key="s3cret"), segment=fake_segment))
    assert c.get("/v1/health").status_code == 200
    assert c.get("/v1/parts").status_code == 401
    assert c.get("/v1/parts", headers={"X-API-Key": "wrong"}).status_code == 401
    assert c.get("/v1/parts", headers={"X-API-Key": "s3cret"}).status_code == 200
    r = c.post("/v1/analyze", files={"image": ("car.jpg", photo_bytes(), "image/jpeg")})
    assert r.status_code == 401 and "X-Request-ID" in r.headers
