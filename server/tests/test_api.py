def test_wifi_device_needs_the_key(remote, app):
    assert remote.get("/api/state").status_code == 401
    key = app.state.deck.config["key"]
    r = remote.get("/api/state", headers={"X-Key": key})
    assert r.status_code == 200
    assert r.json()["local"] is False


def test_state_never_reveals_commands(local):
    keys = local.get("/api/state").json()["shortcuts"]
    assert keys and all("value" not in k for k in keys)


def test_cross_site_request_is_refused(local):
    r = local.post("/api/notify", json={"title": "x"}, headers={"Origin": "http://evil.example"})
    assert r.status_code == 403


def test_only_this_mac_can_change_settings(remote, local, app):
    key = app.state.deck.config["key"]
    assert remote.get("/api/config", headers={"X-Key": key}).status_code == 403
    assert remote.put("/api/config", json={"rest_minutes": 1}, headers={"X-Key": key}).status_code == 403
    assert local.get("/api/config").status_code == 200


def test_settings_round_trip(local):
    cfg = local.get("/api/config").json()
    cfg["shortcuts"].append({"label": "Notes", "type": "app", "value": "Notes", "color": "#ffd60a", "folder": "Work"})
    assert local.put("/api/config", json={"shortcuts": cfg["shortcuts"], "rest_minutes": 3}).json() == {"ok": True}
    after = local.get("/api/config").json()
    assert after["shortcuts"][-1]["folder"] == "Work"
    assert after["rest_minutes"] == 3


def test_todos_and_note(local):
    local.post("/api/todos", json={"title": "Ship it"})
    todo = local.post("/api/todos", json={"title": "Write docs"}).json()["todos"][0]
    assert local.post("/api/todos/toggle", json={"id": todo["id"]}).json()["todos"][0]["done"] is True
    assert [t["title"] for t in local.post("/api/todos/clear").json()["todos"]] == ["Write docs"]
    assert local.put("/api/note", json={"text": "hello"}).json()["text"] == "hello"
    assert local.post("/api/todos", json={"title": "  "}).status_code == 400


def test_notify(local):
    local.post("/api/notify", json={"title": "Build done", "level": "nonsense"})
    alert = local.get("/api/state").json()["alerts"][-1]
    assert alert["title"] == "Build done"
    assert alert["level"] == "info"


def test_unknown_key(local):
    assert local.post("/api/shortcut/nope").status_code == 404
