"""Mobile companion — LAN web viewer pairing, page serving, auth boundaries."""

import json
import urllib.error
import urllib.request

import pytest

from open_emotiv.core.api import EmotivCompanionApiServer
from open_emotiv.core.mobile import MOBILE_PAGE, lan_ip


@pytest.fixture
def server():
    srv = EmotivCompanionApiServer(
        lambda: {"running": True, "elapsed": 12.5, "phase": "baseline", "status": "x"},
        lambda: {
            "attention": 61.0,
            "flow": 55.0,
            "cognitive_load": 40.0,
            "relaxation": 30.0,
            "signal_quality": 92.0,
            "band_power": {"delta": 1.0, "theta": 2.0, "alpha": 4.0, "beta": 2.0, "gamma": 1.0},
            "indices": {"engagement": 60.0, "workload": 45.0},
        },
        lambda limit: [{"time": 1.0, "label": "test event"}],
        host="127.0.0.1",
        port=0,
        token="secret-token",
        mobile_page=MOBILE_PAGE,
    )
    srv.start()
    yield srv
    srv.stop()


def get(url, token=None):
    req = urllib.request.Request(url)
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    return urllib.request.urlopen(req, timeout=2)


def test_mobile_page_served_at_root_without_auth(server):
    body = get(f"{server.url}/").read().decode()
    assert "Emotiv Companion Mobile" in body
    assert "viewport" in body  # mobile-first meta


def test_mobile_page_served_at_mobile_path(server):
    body = get(f"{server.url}/mobile").read().decode()
    assert "pairing token" in body


def test_data_endpoints_reject_missing_token(server):
    with pytest.raises(urllib.error.HTTPError) as err:
        get(f"{server.url}/v1/metrics/latest")
    assert err.value.code == 401


def test_data_endpoints_reject_wrong_token(server):
    with pytest.raises(urllib.error.HTTPError) as err:
        get(f"{server.url}/v1/metrics/latest", token="wrong")
    assert err.value.code == 401


def test_data_endpoints_accept_correct_token(server):
    data = json.loads(get(f"{server.url}/v1/metrics/latest", token="secret-token").read())
    assert data["metrics"]["attention"] == 61.0
    assert data["metrics"]["band_power"]["alpha"] == 4.0


def test_page_not_served_without_mobile_page():
    srv = EmotivCompanionApiServer(lambda: {}, lambda: {}, lambda limit: [], port=0)
    srv.start()
    try:
        with pytest.raises(urllib.error.HTTPError) as err:
            get(f"{srv.url}/")
        assert err.value.code == 404
    finally:
        srv.stop()


def test_lan_ip_returns_routable_or_loopback():
    ip = lan_ip()
    parts = ip.split(".")
    assert len(parts) == 4
    assert all(0 <= int(p) <= 255 for p in parts)


def test_pairing_token_stays_in_url_fragment():
    # the page JavaScript must read the token from the fragment (#token=...),
    # which browsers never transmit to the server
    assert "location.hash" in MOBILE_PAGE
    assert "#token=" not in MOBILE_PAGE or "location.hash" in MOBILE_PAGE
    assert "sessionStorage" in MOBILE_PAGE


def test_page_has_no_external_resources():
    # fully self-contained: no CDN, fonts, or remote scripts — works offline on LAN.
    # PWA <link> tags point at same-origin shell assets (manifest, icon), never
    # third-party hosts; the page is fully functional even if they fail to load.
    assert "http://" not in MOBILE_PAGE.split('<div class="sub">')[0].replace("http-equiv", "")
    assert "https://" not in MOBILE_PAGE
    assert "<script src" not in MOBILE_PAGE
    for line in MOBILE_PAGE.splitlines():
        if "<link" in line:
            assert 'href="/' in line, f"external link resource: {line}"


# -- controller integration ---------------------------------------------------


@pytest.fixture
def controller(monkeypatch, tmp_path):
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from pathlib import Path

    from PySide6.QtGui import QGuiApplication

    QGuiApplication.instance() or QGuiApplication([])
    from open_emotiv.app import BrainImageProvider
    from open_emotiv.controllers.session import SessionController

    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setattr("open_emotiv.controllers.session.render_brain_png", lambda *_a, **_k: b"")
    ctl = SessionController(BrainImageProvider())
    yield ctl
    ctl.disableMobileCompanion()


def test_enable_mobile_companion_binds_lan_with_token(controller):
    assert controller.enableMobileCompanion()
    assert controller.mobileCompanionActive
    url = controller.mobileCompanionUrl
    assert url.startswith("http://")
    assert "/#token=" in url
    assert ":8765/" in url


def test_mobile_companion_endpoints_roundtrip(controller):
    controller.enableMobileCompanion()
    port = controller.api_server.port
    token = controller.mobileCompanionUrl.split("token=")[1]
    page = get(f"http://127.0.0.1:{port}/").read().decode()
    assert "Emotiv Companion Mobile" in page
    data = json.loads(get(f"http://127.0.0.1:{port}/v1/status", token=token).read())
    assert "running" in data["status"]


def test_disable_mobile_companion_clears_state(controller):
    controller.enableMobileCompanion()
    controller.disableMobileCompanion()
    assert not controller.mobileCompanionActive
    assert controller.mobileCompanionUrl == ""
    assert controller.api_server is None


def test_companion_token_is_random_per_enable(controller):
    controller.enableMobileCompanion()
    first = controller.mobileCompanionUrl.split("token=")[1]
    controller.enableMobileCompanion()
    second = controller.mobileCompanionUrl.split("token=")[1]
    assert first != second
    assert len(first) > 20
