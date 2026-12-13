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
