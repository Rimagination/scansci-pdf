from unittest.mock import MagicMock, patch

from scansci_pdf.fetcher import PaperFetcher
from scansci_pdf.sources.carsi import CARSIClient

DOI = "10.1002/anie.202400001"
URL = "https://onlinelibrary.wiley.com/doi/10.1002/anie.202400001"


def _run(tmp_path, login_result, fetch_status=404):
    fetcher = PaperFetcher({"carsi_enabled": True, "cache_dir": str(tmp_path)})
    fetcher._rate_limit = lambda: None
    resp = MagicMock()
    resp.raise_for_status.side_effect = RuntimeError("miss")
    login = MagicMock(return_value=login_result)
    with patch.object(fetcher, "_try_open_access", return_value=None), \
         patch.object(fetcher, "_try_elsevier_api", return_value=None), \
         patch.object(fetcher, "_try_publisher_pdf", return_value=None), \
         patch.object(fetcher, "_load_cache", return_value=None), \
         patch.object(fetcher, "_save_cache"), \
         patch.object(fetcher, "_build_publisher_pdf_url", return_value=URL + "/pdf"), \
         patch("scansci_pdf.sources.carsi.detect_publisher", return_value="wiley"), \
         patch.object(CARSIClient, "login", login), \
         patch.object(CARSIClient, "_get_session") as sess:
        sess.return_value.get.return_value = resp
        try:
            fetcher.fetch(URL)
        except Exception:
            pass
    return login, sess


def test_failed_login_prompts_once(tmp_path):
    login, _ = _run(tmp_path, False)
    assert login.call_count == 1


def test_authenticated_pdf_miss_still_tries_html(tmp_path):
    login, sess = _run(tmp_path, True)
    assert sess.return_value.get.call_count == 2
