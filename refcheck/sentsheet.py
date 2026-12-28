"""One page record of what left the computer during a run, for the user, an ethics
committee or data governance staff.

It is built from the same network audit as the report: every request RefGuardian made,
grouped by destination, with each value sent. The contact email and the API key are
never shown (NCBI and some sources ask for an email; it is replaced by a placeholder).
Answers taken from the local cache sent nothing and are only counted.
"""
from __future__ import annotations

import csv
import html
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from .netaudit import _CONTROL
from .privacy import NEVER_SENT

SERVICE = {
    "esearch.fcgi": "PubMed search",
    "ecitmatch.cgi": "PubMed citation matcher",
    "efetch.fcgi": "PubMed record fetch (PMIDs only)",
    "esummary.fcgi": "NCBI summary",
}
_HIDE = _CONTROL | {"email", "mailto", "api_key", "mailto_key"}


def sent_rows(audit) -> List[Dict[str, str]]:
    """One row per request that went over the network, with only the values that describe
    the references (control parameters, email and key left out)."""
    rows = []
    for r in getattr(audit, "requests", []) or []:
        if r.from_cache:
            continue
        vals = "; ".join(f"{k} = {v}" for k, v in r.transmitted.items() if k not in _HIDE)
        rows.append(dict(time=r.time, destination=r.host, service=SERVICE.get(r.endpoint, r.endpoint),
                         values_sent=vals or "(no reference data)", result=r.status))
    return rows


def write_sent_sheet(audit, path, input_name: str = "", started: str = "",
                     csv_path: Optional[Path] = None) -> Dict[str, Any]:
    rows = sent_rows(audit)
    cached = sum(1 for r in (getattr(audit, "requests", []) or []) if r.from_cache)
    dests: Dict[str, int] = {}
    for r in rows:
        dests[r["destination"]] = dests.get(r["destination"], 0) + 1
    e = html.escape
    made = datetime.now(timezone.utc).isoformat(timespec="seconds")
    h = ["<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>",
         "<title>What RefGuardian sent over the network</title><style>",
         "body{font-family:Arial,Helvetica,sans-serif;max-width:60rem;margin:2rem auto;padding:0 1rem;color:#222}",
         "h1{font-size:1.4rem}h2{font-size:1.1rem;margin-top:1.6rem}",
         "table{border-collapse:collapse;width:100%;font-size:.85rem}",
         "th,td{border:1px solid #bbb;padding:.3rem .4rem;text-align:left;vertical-align:top}",
         "th{background:#eef2f7}.box{background:#f4f7f4;border:1px solid #9b9;padding:.6rem .8rem}",
         "@media print{body{margin:0}}</style></head><body>",
         "<h1>What RefGuardian sent over the network</h1>",
         f"<p>File checked: <b>{e(input_name or 'not recorded')}</b>. "
         f"Run started {e(started or 'not recorded')}. Sheet made {e(made)} (UTC).</p>"]
    if rows:
        h.append(f"<p class='box'><b>{len(rows)}</b> requests went over the network, to "
                 + ", ".join(f"{e(d)} ({n})" for d, n in dests.items())
                 + f". {cached} more {'was' if cached == 1 else 'were'} answered from the copy kept on this computer "
                 "and sent nothing.</p>")
    else:
        h.append(f"<p class='box'><b>Nothing was sent over the network.</b> "
                 f"{cached} answers came from the copy kept on this computer.</p>")
    h.append("<h2>Never sent</h2><p>" + e(NEVER_SENT[:1].upper() + NEVER_SENT[1:]) + "</p>")
    h.append("<p>The contact email that NCBI and some sources ask for, and any API key, were sent with the "
             "requests but are not shown on this sheet.</p>")
    for d in dests:
        h.append(f"<h2>{e(d)}</h2><table><tr><th>Time (UTC)</th><th>Service</th><th>Values sent</th>"
                 "<th>Result</th></tr>")
        for r in rows:
            if r["destination"] == d:
                h.append(f"<tr><td>{e(r['time'])}</td><td>{e(r['service'])}</td>"
                         f"<td>{e(r['values_sent'])}</td><td>{e(r['result'])}</td></tr>")
        h.append("</table>")
    h.append("<p style='font-size:.8rem;color:#555'>Made by RefGuardian from its own record of each request. "
             "This sheet describes what the program sent. It is not an assessment against any privacy "
             "law or standard.</p></body></html>")
    Path(path).write_text("\n".join(h), encoding="utf-8")
    if csv_path is not None:
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["time", "destination", "service", "values_sent", "result"])
            w.writeheader()
            w.writerows(rows)
    return dict(network_requests=len(rows), answered_from_cache=cached, by_destination=dests)
