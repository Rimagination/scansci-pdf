import pytest
from unittest.mock import MagicMock, patch

from scansci_pdf.fetcher import PaperFetcher
from scansci_pdf.sources.carsi import CARSIClient

DOI = "10.1002/anie.202400001"
URL = "https://onlinelibrary.wiley.com/doi/10.1002/anie.202400001"


@pytest.fixture
def fetcher(tmp_path):
    f = PaperFetcher({"carsi_enabled": True, "cache_dir": str(tmp_path)})
    f._rate_limit = lambda: None
    with patch.object(f, "_try_open_access", return_value=None), \
            patch.object(f, "_try_elsevier_api", return_value=None), \
            patch.object(f, "_try_publisher_pdf", return_value=None), \
            patch.object(f, "_build_publisher_pdf_url", return_value=URL + "/pdf"), \
            patch("scansci_pdf.sources.carsi.detect_publisher", return_value="wiley"):
        yield f


@pytest.mark.parametrize("outcome", ["failed", "cancelled", "timeout"])
def test_failed_sign_in_prompts_once(fetcher, outcome):
    """A failed, cancelled or timed-out browser login must not be retried by the HTML fallback."""
    browser_login = MagicMock(return_value=False)  # failed or cancelled sign-in
    if outcome == "timeout":
        browser_login.side_effect = TimeoutError
    with patch.object(CARSIClient, "_try_load_cookies", return_value=False), \
            patch("scansci_pdf.browser_login.carsi_login", browser_login):
        fetcher.fetch_with_result(URL)
    assert browser_login.call_count == 1


def test_authenticated_pdf_miss_still_tries_html(fetcher):
    resp = MagicMock()
    resp.raise_for_status.side_effect = RuntimeError("miss")
    with patch.object(CARSIClient, "login", return_value=True), \
            patch.object(CARSIClient, "_get_session") as sess:
        sess.return_value.get.return_value = resp
        fetcher.fetch_with_result(URL)
    requested = [c.args[0] for c in sess.return_value.get.call_args_list]
    assert requested == [URL + "/pdf", URL]
