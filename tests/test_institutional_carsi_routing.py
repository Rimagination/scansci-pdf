from __future__ import annotations

from types import SimpleNamespace

from scansci_pdf import browser_backend, publisher_profiles, session_broker
from scansci_pdf.institutional import instsci_bridge


def test_institution_query_prefers_webvpn_school():
    config = {
        "vpnsci_enabled": True,
        "vpnsci_school": "WebVPN University",
        "carsi_enabled": True,
        "carsi_idp_name": "武汉大学",
    }
    assert instsci_bridge._institution_query(config) == "WebVPN University"


def test_institution_query_falls_back_to_carsi_idp():
    config = {"carsi_enabled": True, "carsi_idp_name": "Wuhan University"}
    assert instsci_bridge._institution_query(config) == "Wuhan University"


def test_institution_query_translates_known_chinese_name():
    config = {"carsi_enabled": True, "carsi_idp_name": "武汉大学"}
    assert instsci_bridge._institution_query(config) == "Wuhan"


def test_institution_query_ignores_disabled_carsi():
    config = {"carsi_enabled": False, "carsi_idp_name": "武汉大学"}
    assert instsci_bridge._institution_query(config) == ""


def test_browser_batch_uses_carsi_institution_query(monkeypatch, tmp_path):
    captured = {}

    class FakeContext:
        def close(self):
            pass

    class FakeDownloader:
        def __init__(self, **kwargs):
            captured.update(kwargs)

        def _launch_context(self):
            return FakeContext()

        def fetch_one(self, context, record, run_dir):
            return SimpleNamespace(
                ok=False,
                pdf_path=None,
                reason="test stop",
                size_bytes=0,
                text_length=0,
            )

    monkeypatch.setattr(browser_backend, "is_available", lambda *a, **k: True)
    # Patch the canonical module, not the institutional re-export shim. Patching
    # the shim leaves a stale attribute behind after teardown and can bypass
    # later tests that patch the canonical downloader.
    monkeypatch.setattr(
        "scansci_pdf.publisher_batch.PublisherBatchDownloader",
        FakeDownloader,
    )

    instsci_bridge._try_browser_batch_download(
        "10.1109/IGARSS.2019.8898314",
        tmp_path / "paper.pdf",
        {"carsi_enabled": True, "carsi_idp_name": "武汉大学"},
        publisher_profiles.get_publisher_profile("IEEE"),
    )

    assert captured["institution_query"] == "Wuhan"


def test_session_broker_uses_carsi_institution_query(monkeypatch, tmp_path):
    captured = {}

    def submit(**kwargs):
        captured.update(kwargs)
        return {}

    monkeypatch.setattr(session_broker, "broker_is_running", lambda _key: True)
    monkeypatch.setattr(session_broker, "submit_broker_job", submit)

    instsci_bridge._try_session_broker(
        "10.1109/IGARSS.2019.8898314",
        tmp_path / "paper.pdf",
        {"carsi_enabled": True, "carsi_idp_name": "武汉大学"},
        publisher_profiles.get_publisher_profile("IEEE"),
    )

    assert captured["institution"] == "Wuhan"
