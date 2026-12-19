"""Tests for the 1.12 optimization batch: mirror health, Turnstile
interactive mode, institutional lane parallelism, SI parallelism."""

import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from scansci_pdf import domain_db, pipeline
from scansci_pdf.pipeline import QueueEntry
from scansci_pdf.sources import scihub

VG_VERIFICATION = ('<html><head><title>Verification - Sci-Hub</title></head>'
                   '<body><script src="https://challenges.cloudflare.com/turnstile/v0/api.js"></script></body></html>')
AL_HOMEPAGE = '<html><head><title>Sci-Hub - search proxy to download articles</title></head></html>'
ARTICLE = '<html><body><iframe src="//sci-hub.ru/downloads/x.pdf"></iframe></body></html>'
ALTCHA_WALL = '<html><head><title>Sci-Hub: 你是机器人吗？</title></head><body>altcha</body></html>'


class MirrorClassificationTests(unittest.TestCase):
    def test_turnstile_page(self):
        self.assertEqual(scihub._classify_mirror_page(VG_VERIFICATION), "turnstile")

    def test_homepage_shell(self):
        self.assertEqual(scihub._classify_mirror_page(AL_HOMEPAGE), "homepage")

    def test_article_not_structural(self):
        self.assertEqual(scihub._classify_mirror_page(ARTICLE), "other")

    def test_altcha_left_to_dedicated_solver(self):
        self.assertEqual(scihub._classify_mirror_page(ALTCHA_WALL), "other")


class StructuralCooldownTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(domain_db.close_connection)
        self.cfg = {"cache_dir": str(Path(self.tmp.name) / "cache")}
        domain_db.reset_wall_state(self.cfg)
        self.addCleanup(lambda: (domain_db.close_connection(), domain_db.reset_wall_state(self.cfg)))

    def test_structural_failure_skips_mirror_for_hours(self):
        scihub._note_structural("https://sci-hub.vg", self.cfg)
        self.assertTrue(scihub._wall_guard("https://sci-hub.vg", self.cfg))
        remaining = domain_db.get_wall_state("https://sci-hub.vg", self.cfg)["cooldown_until"] - time.time()
        self.assertGreater(remaining, 3600, "structural skip must be hours, not seconds")

    def test_structural_does_not_touch_other_mirrors(self):
        scihub._note_structural("https://sci-hub.vg", self.cfg)
        self.assertFalse(scihub._wall_guard("https://sci-hub.ru", self.cfg))


class HomepageCanaryProbeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(domain_db.close_connection)
        self.cfg = {"cache_dir": str(Path(self.tmp.name) / "cache")}
        domain_db.reset_wall_state(self.cfg)
        self.addCleanup(lambda: (domain_db.close_connection(), domain_db.reset_wall_state(self.cfg)))

    def test_healthy_mirror_unindexed_doi_does_not_cooldown_and_caches(self):
        calls = []

        def fake_solve(url, cfg, max_timeout=30000):
            calls.append(url)
            if scihub._CANARY_DOI in url:
                return {"solution": {"response": ARTICLE}}
            return {"solution": {"response": AL_HOMEPAGE}}

        notes = []
        with patch("scansci_pdf.browser_engine.solve_url", side_effect=fake_solve):
            res = scihub._browser_first_download(
                "https://sci-hub.vg/10.1000/unindexed-1",
                "10.1000/unindexed-1",
                Path(self.tmp.name) / "a.pdf",
                self.cfg,
                fail_notes=notes,
            )
            self.assertIsNone(res)
            self.assertEqual(notes, ["not_in_library"])
            self.assertFalse(scihub._wall_guard("sci-hub.vg", self.cfg))
            self.assertEqual(len(calls), 2)

            # Second unindexed DOI within 2h TTL hits cache (no extra canary request)
            notes2 = []
            scihub._browser_first_download(
                "https://sci-hub.vg/10.1000/unindexed-2",
                "10.1000/unindexed-2",
                Path(self.tmp.name) / "b.pdf",
                self.cfg,
                fail_notes=notes2,
            )
            self.assertEqual(notes2, ["not_in_library"])
            self.assertEqual(len(calls), 3)

    def test_dead_mirror_fails_canary_and_cools_down_immediately(self):
        notes = []
        with patch("scansci_pdf.browser_engine.solve_url", return_value={"solution": {"response": AL_HOMEPAGE}}):
            scihub._browser_first_download(
                "https://sci-hub.al/10.1000/any-doi",
                "10.1000/any-doi",
                Path(self.tmp.name) / "c.pdf",
                self.cfg,
                fail_notes=notes,
            )
        self.assertEqual(notes, ["structural_homepage"])
        self.assertTrue(scihub._wall_guard("sci-hub.al", self.cfg))

    def test_inconclusive_canary_does_not_false_ban_mirror(self):
        def fake_solve(url, cfg, max_timeout=30000):
            if scihub._CANARY_DOI in url:
                return {"solution": {"response": VG_VERIFICATION}}
            return {"solution": {"response": AL_HOMEPAGE}}

        notes = []
        with patch("scansci_pdf.browser_engine.solve_url", side_effect=fake_solve):
            scihub._browser_first_download(
                "https://sci-hub.ee/10.1000/any-doi",
                "10.1000/any-doi",
                Path(self.tmp.name) / "d.pdf",
                self.cfg,
                fail_notes=notes,
            )
        self.assertEqual(notes, ["not_in_library"])
        self.assertFalse(scihub._wall_guard("sci-hub.ee", self.cfg))


import time  # noqa: E402


class HeadlessProbeTests(unittest.TestCase):
    def test_scihub_browser_headless_overrides(self):
        self.assertTrue(scihub._racing_browser_headless({"scihub_browser_headless": True}))
        self.assertFalse(scihub._racing_browser_headless({"browser_headless": False}))


class InstitutionalParallelTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(domain_db.close_connection)
        self.out = Path(self.tmp.name)

    def _cfg(self, workers):
        return {"institutional_workers": workers, "download_si": False, "lane_oa_enrich": False}

    def _run(self, dois, workers, mock_cls):
        entries = [QueueEntry(identifier=d, channel="institution") for d in dois]
        with patch("scansci_pdf.institutional.fetcher.PaperFetcher", mock_cls), \
             patch("scansci_pdf.institutional.config_adapter.ConfigAdapter") as mock_cfg:
            mock_cfg.load.return_value = MagicMock(_config={})
            pipeline.run_lanes(entries, self.out, config=self._cfg(workers), allow_grey=False)

    def test_default_is_serial_one_fetcher(self):
        dois = [f"10.1/inst-{i}" for i in range(4)]
        mock_cls = MagicMock()
        mock_cls.return_value.fetch_with_result.return_value.to_dict.return_value = {
            "success": True, "doi": "x"}
        self._run(dois, 1, mock_cls)
        self.assertEqual(mock_cls.call_count, 1, "workers=1 must stay serial")

    def test_workers_two_splits_and_covers_all(self):
        dois = [f"10.1/inst-{i}" for i in range(4)]
        mock_cls = MagicMock()
        inst = mock_cls.return_value
        inst.fetch_with_result.return_value.to_dict.return_value = {"success": True, "doi": "x"}
        self._run(dois, 2, mock_cls)
        self.assertEqual(mock_cls.call_count, 2, "two fetchers, each with its own login")
        seen = [c.args[0] for c in inst.fetch_with_result.call_args_list if c.args]
        self.assertEqual(sorted(seen), sorted(dois), "all DOIs must be covered exactly once")


class SIParallelTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(domain_db.close_connection)
        self.out = Path(self.tmp.name)

    def test_parallel_si_covers_every_successful_paper(self):
        results = [{"success": True, "doi": f"10.1/p{i}", "file": str(self.out / f"p{i}.pdf")}
                   for i in range(3)]
        with patch.object(pipeline, "fetch_supplementary",
                          return_value=[str(self.out / "a_SI1.pdf")]) as mock_fetch:
            pipeline._fetch_si_for_results(results, self.out, {"download_si": True})
        self.assertEqual(mock_fetch.call_count, 3)
        manifest = json.loads((self.out / "si_manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(len(manifest), 3)


if __name__ == "__main__":
    unittest.main()


class TransientRetryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name)

    def test_transient_failures_retried_and_recovered(self):
        entries = [QueueEntry(identifier="10.1016/x", channel="elsevier")]
        results = [{"success": False, "doi": "10.1016/x",
                    "error": "fast lane failed (no OA url / API miss)"}]
        retry_call = {}

        def fake_fast(fast_entries, out, config, workers=8, progress=None, delay=0.0):
            retry_call["entries"] = [e.identifier for e in fast_entries]
            return [{"success": True, "doi": "10.1016/x", "file": str(self.out / "x.pdf")}]

        cfg = {"fast_retry": True, "fast_retry_wait_sec": 0}
        with patch.object(pipeline, "_run_fast_lane", side_effect=fake_fast), \
             patch.object(pipeline.time, "sleep"):
            pipeline._transient_retry(results, entries, self.out, cfg)
        self.assertTrue(results[0]["success"], "transient failure must be recovered")
        self.assertEqual(retry_call["entries"], ["10.1016/x"])

    def test_permission_failure_not_retried(self):
        entries = [QueueEntry(identifier="10.1016/y", channel="elsevier")]
        results = [{"success": False, "doi": "10.1016/y", "error": "NOT_ENTITLED"}]
        with patch.object(pipeline, "_run_fast_lane",
                          side_effect=AssertionError("permission failures must not retry")), \
             patch.object(pipeline.time, "sleep"):
            pipeline._transient_retry(results, entries, self.out,
                                      {"fast_retry": True, "fast_retry_wait_sec": 0})

    def test_kill_switch(self):
        entries = [QueueEntry(identifier="10.1016/z", channel="elsevier")]
        results = [{"success": False, "doi": "10.1016/z",
                    "error": "fast lane failed (no OA url / API miss)"}]
        with patch.object(pipeline, "_run_fast_lane",
                          side_effect=AssertionError("must not retry when off")):
            pipeline._transient_retry(results, entries, self.out, {"fast_retry": False})
        self.assertFalse(results[0]["success"])


class OaBrowserFallbackTests(unittest.TestCase):
    """OA 直链 403（Wiley pdfdirect 挡无指纹请求）→ 浏览器兜底。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name)

    def test_oa_403_falls_back_to_browser(self):
        entries = [QueueEntry(identifier="10.1002/agg2.20145",
                              channel="oa", oa_url="https://onlinelibrary.wiley.com/doi/pdfdirect/x")]
        with patch.object(pipeline, "_download_url", return_value=None), \
             patch("scansci_pdf.browser_engine.download_pdf_via_browser",
                          return_value=True) as mock_browser, \
             patch("builtins.open", create=True):
            r = pipeline._run_fast_lane(entries, self.out, {"workers": 1})
        self.assertTrue(r[0]["success"])
        self.assertEqual(r[0]["source"], "oa_browser")
        mock_browser.assert_called_once()

    def test_browser_fallback_off_when_disabled(self):
        entries = [QueueEntry(identifier="10.1002/agg2.20145",
                              channel="oa", oa_url="https://onlinelibrary.wiley.com/doi/pdfdirect/x")]
        cfg = {"workers": 1, "oa_browser_fallback": False}
        with patch.object(pipeline, "_download_url", return_value=None), \
             patch("scansci_pdf.browser_engine.download_pdf_via_browser",
                          side_effect=AssertionError("must not run when disabled")):
            r = pipeline._run_fast_lane(entries, self.out, cfg)
        self.assertFalse(r[0]["success"])


if __name__ == "__main__":
    unittest.main()
