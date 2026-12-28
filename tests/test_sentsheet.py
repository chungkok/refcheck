"""The "what was sent" sheet lists every value sent, hides the email and key, and counts cached answers."""
import csv

from refcheck.netaudit import NetworkAudit
from refcheck.sentsheet import sent_rows, write_sent_sheet


def _audit():
    a = NetworkAudit()
    a.add("esearch.fcgi", {"db": "pubmed", "term": "greipp[1au] AND 2005[dp]", "email": "me@uni.edu",
                           "api_key": "SECRETKEY", "tool": "refcheck"}, False, "ok")
    a.add("efetch.fcgi", {"db": "pubmed", "id": "15809451", "email": "me@uni.edu"}, False, "ok")
    a.add("works", {"doi": "10.1200/JCO.2005.04.242", "mailto": "me@uni.edu"}, False, "ok",
          host="api.crossref.org")
    a.add("esearch.fcgi", {"db": "pubmed", "term": "cached query"}, True, "cached")
    return a


def test_sheet_lists_values_and_hides_contact_details(tmp_path):
    out = write_sent_sheet(_audit(), tmp_path / "s.html", input_name="paper.docx", started="2026-12-12",
                           csv_path=tmp_path / "s.csv")
    page = (tmp_path / "s.html").read_text(encoding="utf-8")
    assert out == {"network_requests": 3, "answered_from_cache": 1,
                   "by_destination": {"eutils.ncbi.nlm.nih.gov": 2, "api.crossref.org": 1}}
    for v in ("greipp[1au] AND 2005[dp]", "15809451", "10.1200/JCO.2005.04.242", "paper.docx", "Never sent"):
        assert v in page
    for secret in ("me@uni.edu", "SECRETKEY", "cached query"):
        assert secret not in page
        assert secret not in (tmp_path / "s.csv").read_text(encoding="utf-8")
    assert len(list(csv.DictReader(open(tmp_path / "s.csv", encoding="utf-8")))) == 3


def test_sheet_says_nothing_was_sent_when_offline(tmp_path):
    a = NetworkAudit()
    a.add("esearch.fcgi", {"db": "pubmed", "term": "x"}, True, "cached")
    write_sent_sheet(a, tmp_path / "s.html")
    assert "Nothing was sent over the network" in (tmp_path / "s.html").read_text(encoding="utf-8")
    assert sent_rows(a) == []
