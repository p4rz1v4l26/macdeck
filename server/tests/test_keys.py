from macdeck import keys


def test_keystroke_with_modifiers():
    assert keys.keystroke_script("cmd+shift+4") == (
        'tell application "System Events" to keystroke "4" using {command down, shift down}'
    )


def test_keystroke_named_key():
    assert keys.keystroke_script("ctrl+left") == 'tell application "System Events" to key code 123 using {control down}'


def test_keystroke_strips_quotes():
    assert '"""' not in keys.keystroke_script('cmd+"')


def test_command_for_each_kind():
    assert keys.command_for("app", "Safari") == ["open", "-a", "Safari"]
    assert keys.command_for("url", "https://x.org") == ["open", "https://x.org"]
    assert keys.command_for("shell", "say hi") == ["/bin/zsh", "-lc", "say hi"]
    assert keys.command_for("builtin", "nope") is None


def test_parse_macro():
    steps = keys.parse_macro("app:Safari; wait:1\nkeys:cmd+l;  url:https://github.com ; bogus:x; macro:loop")
    assert steps == [("app", "Safari"), ("wait", "1"), ("keys", "cmd+l"), ("url", "https://github.com")]


def test_parse_macro_caps_steps():
    assert len(keys.parse_macro(";".join(["wait:0"] * 50))) == 20


def test_is_on():
    mac = {"muted": True, "dark": False, "running": ["safari"]}
    assert keys.is_on({"type": "builtin", "value": "mute"}, mac, {}) is True
    assert keys.is_on({"type": "builtin", "value": "dark_mode"}, mac, {}) is False
    assert keys.is_on({"type": "builtin", "value": "play_pause"}, mac, {"playing": True}) is True
    assert keys.is_on({"type": "app", "value": "Safari"}, mac, {}) is True
    assert keys.is_on({"type": "url", "value": "https://x"}, mac, {}) is None
