"""Built in examples for the app's "Try an example" option.

An example is a file in the examples folder plus the PubMed answers recorded for it
(examples/example_responses.json, made by examples/make_examples.py --record). The answers
are loaded into a temporary cache that the app reads in offline mode, so an example needs
no email and sends nothing over the network. Results are those of the recording date.
"""
from __future__ import annotations

import json
import sqlite3
import tempfile
import time
from pathlib import Path
from typing import Dict, Optional

from .netaudit import DiskCache

EXAMPLE_DIR = Path(__file__).resolve().parent.parent / "examples"
RESPONSES = EXAMPLE_DIR / "example_responses.json"
# Extra sources used when recording and replaying. Retraction Watch is left out (its file is
# large and changes, and the retraction in the example is linked in PubMed). OpenAlex, DOAJ and
# Unpaywall are left out because the recording machine could not reach them; add them here and
# record again to include them.
EXAMPLE_SOURCES = ("crossref", "doi", "nlmcatalog")      # used if the recording does not list its own
RECORD_SOURCES = ("crossref", "openalex", "doi", "nlmcatalog", "doaj", "unpaywall")
EXAMPLE_EMAIL = "example@refcheck.invalid"   # never sent: examples run offline

EXAMPLES: Dict[str, str] = {
    "Word manuscript with citations (13 references)": "example_manuscript.docx",
    "Reference list as plain text (13 references)": "example_references.txt",
    "Reference list written by a language model (3 correct, 12 invented or corrupted)": "example_ai_references.txt",
}


DESCRIPTION = {
    "example_manuscript.docx": "A short fictional manuscript in Word citing 13 references. Most are real papers "
                               "chosen to show each kind of result. References 8, 11, 12 and 13 are invented.",
    "example_references.txt": "The same 13 references as a plain text list, without the manuscript text.",
    "example_ai_references.txt": "A reference list of the kind a language model writes. References 1, 4 and 13 "
                                 "are real. The other 12 are invented or corrupted in the ways models do it: "
                                 "invented papers, real DOIs or PMIDs of other papers, changed titles or authors, "
                                 "hybrids of two papers, unregistered identifiers and incomplete entries.",
}
SOURCE_NAMES = {"crossref": "Crossref", "openalex": "OpenAlex", "doi": "doi.org", "nlmcatalog": "NLM Catalog",
                "doaj": "DOAJ", "unpaywall": "Unpaywall", "retractionwatch": "Retraction Watch"}


def available() -> Dict[str, str]:
    """Examples whose file and recorded answers are both present."""
    try:
        data = json.loads(RESPONSES.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    # an example is offered only if the recording covered it (older recordings list no files)
    recorded = set(data.get("files") or ("example_manuscript.docx", "example_references.txt"))
    return {label: f for label, f in EXAMPLES.items() if f in recorded and (EXAMPLE_DIR / f).exists()}


def load(label: str) -> tuple:
    """(file name, bytes) of an example."""
    name = EXAMPLES[label]
    return name, (EXAMPLE_DIR / name).read_bytes()


def recorded_sources() -> tuple:
    """The extra sources the recording was made with (replaying others would find no answers)."""
    try:
        return tuple(json.loads(RESPONSES.read_text(encoding="utf-8")).get("sources") or EXAMPLE_SOURCES)
    except (OSError, ValueError):
        return EXAMPLE_SOURCES


def recorded_date() -> str:
    try:
        return json.loads(RESPONSES.read_text(encoding="utf-8")).get("recorded", "")
    except (OSError, ValueError):
        return ""


def replay_cache(folder: Optional[str] = None) -> str:
    """Write the recorded answers into a new SQLite cache and return its path."""
    data = json.loads(RESPONSES.read_text(encoding="utf-8"))
    if folder is None:
        from .privacy import register_for_cleanup
        folder = tempfile.mkdtemp(prefix="refcheck_example_")
        register_for_cleanup(folder)
    path = Path(folder) / "example_cache.sqlite"
    DiskCache(str(path))                       # creates the table
    con = sqlite3.connect(str(path))
    with con:
        con.executemany("INSERT OR REPLACE INTO responses VALUES (?, ?, ?, ?)",
                        [(r["key"], r["endpoint"], time.time(), r["body"]) for r in data["responses"]])
    con.close()
    return str(path)
