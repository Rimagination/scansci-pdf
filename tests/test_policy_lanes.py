"""POLICY-01 / SI-01 regression tests.

- ``grey_allowed`` is a pure veto on grey sources: explicit user restrictions
  (scihub_enabled=false, download_strategy=legal_only) survive lane scheduling.
- ``run_lanes`` must never widen authorization: overflow must not get a grey
  retry when the user disabled grey sources.
- ``StrategyRegistry.get_for_doi`` must fall back to the Generic strategy for
  unknown DOI prefixes instead of returning None.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from scansci_pdf.pipeline import _institutional_configured, grey_allowed, run_lanes
from scansci_pdf.publisher_strategies.registry import StrategyRegistry
from scansci_pdf.pipeline import QueueEntry


@pytest.fixture(autouse=True)
def _disable_oa_enrichment(monkeypatch):
    """Lane-routing tests must not depend on live OA metadata services."""
    monkeypatch.setattr("scansci_pdf.pipeline._enrich_oa_urls", lambda *a, **k: None)


class TestGreyAllowed:
    def test_default_permits_grey(self):
        assert grey_allowed(None) is True
        assert grey_allowed({}) is True
        assert grey_allowed({"download_strategy": "fastest"}) is True
        assert grey_allowed({"download_strategy": "scihub_only"}) is True
        assert grey_allowed({"scihub_enabled": True}) is True

    def test_explicit_vetoes(self):
        assert grey_allowed({"scihub_enabled": False}) is False
        assert grey_allowed({"download_strategy": "legal_only"}) is False
        assert grey_allowed({"scihub_enabled": False, "download_strategy": "fastest"}) is False
        assert grey_allowed({"scihub_enabled": True, "download_strategy": "legal_only"}) is False


class TestRunLanesNoAuthorizationWidening:
    def _entries(self, identifiers: list[str]) -> list[QueueEntry]:
        return [QueueEntry(identifier=i, channel="grey") for i in identifiers]

    def test_grey_disabled_skips_grey_batch(self, tmp_path, monkeypatch):
        called = {}
        monkeypatch.setattr(
            "scansci_pdf.sources.batch_download",
            lambda *a, **k: called.setdefault("batch", k) or {"results": []},
        )
        results = run_lanes(
            self._entries(["10.1000/grey1", "10.1000/grey2"]),
            tmp_path, config={"scihub_enabled": False}, allow_grey=True,
        )
        assert "batch" not in called, "grey batch must not run when grey disabled"

    def test_grey_enabled_runs_grey_batch(self, tmp_path, monkeypatch):
        called = {}
        monkeypatch.setattr(
            "scansci_pdf.sources.batch_download",
            lambda *a, **k: called.setdefault("batch", k) or {"results": []},
        )
        run_lanes(
            self._entries(["10.1000/grey1"]),
            tmp_path, config={"scihub_enabled": True}, allow_grey=True,
        )
        assert "batch" in called


class TestInstitutionalOverflow:
    @staticmethod
    def _configure_fake_institutional(monkeypatch, calls):
        from scansci_pdf.institutional import config_adapter, fetcher

        class FakeResult:
            def __init__(self, doi):
                self.doi = doi

            def to_dict(self):
                return {
                    "success": True,
                    "doi": self.doi,
                    "file": f"{self.doi}.pdf",
                    "source": "institutional:test",
                }

        class FakeFetcher:
            def __init__(self, _config):
                pass

            def fetch_with_result(self, doi):
                calls.append(doi)
                return FakeResult(doi)

            def close(self):
                pass

        monkeypatch.setattr(
            config_adapter.ConfigAdapter,
            "load",
            classmethod(lambda cls: SimpleNamespace(_config={})),
        )
        monkeypatch.setattr(fetcher, "PaperFetcher", FakeFetcher)

    def test_fast_failure_overflows_to_institutional_when_grey_disabled(
        self, tmp_path, monkeypatch
    ):
        doi = "10.1016/j.test.2026.1"
        calls = []
        self._configure_fake_institutional(monkeypatch, calls)
        monkeypatch.setattr(
            "scansci_pdf.pipeline._run_fast_lane",
            lambda *a, **k: [{"success": False, "doi": doi, "error": "API miss"}],
        )

        results = run_lanes(
            [QueueEntry(identifier=doi, channel="elsevier")],
            tmp_path,
            config={
                "scihub_enabled": False,
                "carsi_enabled": True,
                "carsi_idp_name": "Wuhan University",
                "fast_retry": False,
            },
            allow_grey=True,
        )

        assert calls == [doi]
        assert any(row.get("success") and row.get("doi") == doi for row in results)

    def test_fast_failure_does_not_overflow_when_institutional_disabled(
        self, tmp_path, monkeypatch
    ):
        doi = "10.1016/j.test.2026.1"
        calls = []
        self._configure_fake_institutional(monkeypatch, calls)
        monkeypatch.setattr(
            "scansci_pdf.pipeline._run_fast_lane",
            lambda *a, **k: [{"success": False, "doi": doi, "error": "API miss"}],
        )

        run_lanes(
            [QueueEntry(identifier=doi, channel="elsevier")],
            tmp_path,
            config={"scihub_enabled": False, "fast_retry": False},
            allow_grey=True,
            allow_institution=False,
        )

        assert calls == []

    def test_grey_failure_overflows_to_institutional(self, tmp_path, monkeypatch):
        doi = "10.1000/grey-failure"
        calls = []
        self._configure_fake_institutional(monkeypatch, calls)
        monkeypatch.setattr(
            "scansci_pdf.sources.batch_download",
            lambda *a, **k: {"results": [{"success": False, "doi": doi, "error": "no PDF found"}]},
        )

        run_lanes(
            [QueueEntry(identifier=doi, channel="grey")],
            tmp_path,
            config={
                "scihub_enabled": True,
                "carsi_enabled": True,
                "carsi_idp_name": "Wuhan University",
                "fast_retry": False,
            },
        )

        assert calls == [doi]

    def test_grey_success_skips_institutional(self, tmp_path, monkeypatch):
        doi = "10.1000/grey-success"
        calls = []
        self._configure_fake_institutional(monkeypatch, calls)
        monkeypatch.setattr(
            "scansci_pdf.sources.batch_download",
            lambda *a, **k: {"results": [{"success": True, "doi": doi, "file": "x.pdf"}]},
        )

        run_lanes(
            [QueueEntry(identifier=doi, channel="grey")],
            tmp_path,
            config={
                "scihub_enabled": True,
                "carsi_enabled": True,
                "carsi_idp_name": "Wuhan University",
                "fast_retry": False,
            },
        )

        assert calls == []

    def test_institutional_configuration_detection(self):
        assert _institutional_configured({"carsi_enabled": True, "carsi_idp_name": "武汉大学"})
        assert _institutional_configured({"vpnsci_enabled": True, "vpnsci_school": "武汉大学"})
        assert _institutional_configured({"ezproxy_enabled": True, "ezproxy_login_url": "https://proxy"})
        assert not _institutional_configured({"elsevier_api_key": "key-only"})
        assert not _institutional_configured({"carsi_enabled": False, "carsi_idp_name": "武汉大学"})


class TestGetForDoiGenericFallback:
    def test_unknown_prefix_falls_back_to_generic(self):
        strategy = StrategyRegistry.get_for_doi("10.99999/unknown.1")
        assert strategy is not None
        assert strategy.name.lower() == "generic"

    def test_known_prefix_prefers_specific_strategy(self):
        from scansci_pdf.publisher_strategies import StrategyRegistry as Reg
        generic = Reg._by_name.get("generic")
        strategy = Reg.get_for_doi("10.1016/j.foo.2026.01.001")
        assert strategy is not None
        assert strategy is not generic, "Elsevier DOI must not fall back to Generic"
        assert any(p.startswith("10.1016") for p in strategy.doi_prefixes)