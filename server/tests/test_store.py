import json

from macdeck import store


def test_clean_keys_drops_unknown_kinds_and_trims():
    out = store.clean_keys([{"type": "app", "label": "x" * 50, "folder": "  Web  "}, {"type": "rm -rf"}, "junk"])
    assert len(out) == 1
    assert out[0]["label"] == "x" * 24
    assert out[0]["folder"] == "Web"
    assert out[0]["id"]


def test_clean_alerts_accepts_text_and_clamps():
    out = store.clean_alerts({"claude": "90, 75, abc, 500", "meeting_minutes": 999, "battery": -5})
    assert out["claude"] == [75, 90]
    assert out["meeting_minutes"] == 120
    assert out["battery"] == 0


def test_clean_calendar_ignores_empty_links():
    out = store.clean_calendar({"days": "60", "ics": [{"url": " "}, {"name": "G", "url": "https://c/x.ics"}]})
    assert out["days"] == 30
    assert out["ics"] == [{"name": "G", "url": "https://c/x.ics", "color": None}]


def test_new_store_gets_key_and_default_keys(tmp_path):
    s = store.Store(tmp_path)
    assert len(s.config["key"]) > 16
    assert [k["label"] for k in s.config["shortcuts"]][:2] == ["Safari", "VS Code"]
    assert (tmp_path / "config.json").stat().st_mode & 0o777 == 0o600


def test_old_emoji_icons_are_cleared_once(tmp_path):
    (tmp_path / "config.json").write_text(
        json.dumps(
            {
                "key": "k" * 20,
                "shortcuts": [{"id": "a1", "icon": "🧭", "label": "Safari", "type": "app", "value": "Safari"}],
            }
        )
    )
    s = store.Store(tmp_path)
    assert s.config["shortcuts"][0]["icon"] == ""
    s.config["shortcuts"][0]["icon"] = "🎧"
    s.save_config()
    assert store.Store(tmp_path).config["shortcuts"][0]["icon"] == "🎧"
