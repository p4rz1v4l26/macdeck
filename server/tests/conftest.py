import pytest
from fastapi.testclient import TestClient

from macdeck.server import create_app


@pytest.fixture
def home(tmp_path):
    return tmp_path


@pytest.fixture
def app(home):
    return create_app(home=home, demo_mode=True, background=False)


@pytest.fixture
def local(app):
    """A client that looks like this Mac (or a phone on USB)."""
    return TestClient(app, base_url="http://localhost", client=("127.0.0.1", 50000))


@pytest.fixture
def remote(app):
    """A client that looks like a phone on Wi-Fi."""
    return TestClient(app, base_url="http://192.168.1.20:8765", client=("192.168.1.30", 50000))
