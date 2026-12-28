"""Build the example files shown by "Try an example" in the app, and record the PubMed
answers they need so the example runs offline.

    python examples/make_examples.py                  # write the example files only
    python examples/make_examples.py --record EMAIL   # also query PubMed once and save the answers

The example is a short fictional manuscript. Its references are real published papers,
written so that the results show the main statuses: verified, corrected, retracted,
metadata error, DOI mismatch, duplicate, not found in PubMed and non PubMed source,
and what RefGuardian does with fabricated references.
References 8, 11, 12 and 13 are invented on purpose, in the ways language models invent references.

Recording sends only what a normal run sends (search terms from one reference at a time,
PMIDs and DOIs). The answers are saved to examples/example_responses.json, which the app
loads into a temporary cache and reads in offline mode, so the example needs no email and
makes no network request.
"""
import argparse
import json
import sqlite3
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

REFS = [
    # 1 corrected: PubMed links an erratum
    "Greipp PR, San Miguel J, Durie BG, Crowley JJ, Barlogie B, Bladé J, et al. International staging system "
    "for multiple myeloma. J Clin Oncol. 2005;23(15):3412-20.",
    # 2 DOI mismatch: the DOI belongs to reference 3
    "Palumbo A, Avet-Loiseau H, Oliva S, Lokhorst HM, Goldschmidt H, Rosinol L, et al. Revised International "
    "Staging System for multiple myeloma: a report from International Myeloma Working Group. J Clin Oncol. "
    "2015;33(26):2863-9. doi:10.1200/JCO.21.02614",
    # 3 corrected
    "D'Agostino M, Cairns DA, Lahuerta JJ, Wester R, Bertsch U, Waage A, et al. Second revision of the "
    "International Staging System (R2-ISS) for overall survival in multiple myeloma: a European Myeloma "
    "Network (EMN) report within the HARMONY project. J Clin Oncol. 2022;40(29):3406-18.",
    # 4 metadata error: year and volume are wrong (2014;15 in PubMed)
    "Rajkumar SV, Dimopoulos MA, Palumbo A, Blade J, Merlini G, Mateos MV, et al. International Myeloma "
    "Working Group updated criteria for the diagnosis of multiple myeloma. Lancet Oncol. 2015;16(12):e538-48.",
    # 5 verified, group author
    "International Myeloma Working Group. Criteria for the classification of monoclonal gammopathies, multiple "
    "myeloma and related disorders: a report of the International Myeloma Working Group. Br J Haematol. "
    "2003;121(5):749-57.",
    # 6 verified (and duplicated by 10)
    "Kumar S, Paiva B, Anderson KC, Durie B, Landgren O, Moreau P, et al. International Myeloma Working Group "
    "consensus criteria for response and minimal residual disease assessment in multiple myeloma. Lancet Oncol. "
    "2016;17(8):e328-46.",
    # 7 retracted
    "Wakefield AJ, Murch SH, Anthony A, Linnell J, Casson DM, Malik M, et al. Ileal-lymphoid-nodular "
    "hyperplasia, non-specific colitis, and pervasive developmental disorder in children. Lancet. "
    "1998;351(9103):637-41.",
    # 8 invented for this example: not found in PubMed
    "Hartmann L, Okafor C, Lindqvist M, Brennan PJ. Circulating tumour DNA fragmentomics predicts early relapse "
    "in smouldering myeloma. Blood Adv. 2023;7(14):3561-72.",
    # 9 book: non PubMed source
    "Swerdlow SH, Campo E, Harris NL, Jaffe ES, Pileri SA, Stein H, et al., editors. WHO classification of "
    "tumours of haematopoietic and lymphoid tissues. Revised 4th ed. Lyon: IARC; 2017.",
    # 10 duplicate of 6, written differently
    "Kumar S, Paiva B, Anderson KC, et al. International Myeloma Working Group consensus criteria for response "
    "and minimal residual disease assessment in multiple myeloma. Lancet Oncol 2016;17:e328-e346.",
    # 11 invented title in a real journal, with the real DOI of another paper (Palumbo 2015)
    "Lindgren E, Prakash R, Moreau P. Venetoclax maintenance after autologous transplantation in t(11;14) "
    "multiple myeloma: a phase 2 study. Haematologica. 2021;106(9):2412-20. doi:10.1200/JCO.2015.61.2267",
    # 12 invented reference with a PMID that does not exist
    "Sato K, Benedetti L, Oyelaran T. Daratumumab retreatment in relapsed multiple myeloma: a multicentre "
    "cohort study. Br J Haematol. 2022;198(4):702-11. PMID: 49999999",
    # 13 hybrid: authors of reference 6, the title of reference 2, the details of a third paper
    "Kumar S, Paiva B, Anderson KC, Durie B, Landgren O, Moreau P, et al. Revised International Staging "
    "System for multiple myeloma: a report from International Myeloma Working Group. Leukemia. "
    "2006;20(9):1467-73.",
]

# A reference list of the kind a language model writes when asked for references on myeloma
# staging: 3 real references and 12 fabricated ones, one for each way models invent references.
AI_REFS = [
    # real, correct
    "International Myeloma Working Group. Criteria for the classification of monoclonal gammopathies, multiple "
    "myeloma and related disorders: a report of the International Myeloma Working Group. Br J Haematol. "
    "2003;121(5):749-57.",
    # F1 completely fabricated, journal invented too
    "Okonkwo B, Ferreira L, Lindahl S. Machine learning prediction of cytogenetic risk from serum protein "
    "electrophoresis in newly diagnosed myeloma. J Hematol Precis Med. 2024;3(2):55-63.",
    # F2 plausible fabricated title in a real journal
    "Chen Y, Marino G, Haddad R, Ostrowski P. Clonal evolution of t(4;14) multiple myeloma under bortezomib "
    "pressure: a longitudinal single cell study. Blood. 2021;138(12):1045-56.",
    # real, correct
    "Kumar S, Paiva B, Anderson KC, Durie B, Landgren O, Moreau P, et al. International Myeloma Working Group "
    "consensus criteria for response and minimal residual disease assessment in multiple myeloma. Lancet Oncol. "
    "2016;17(8):e328-46.",
    # F3 fabricated title with the real DOI of another paper (Kumar 2016)
    "Ivanova N, Brennan T, Sato K. Minimal residual disease negativity as a surrogate for overall survival after "
    "CAR T cell therapy in myeloma. Leukemia. 2020;34(5):1210-9. doi:10.1016/S1470-2045(16)30206-6",
    # F4 fabricated title with the real PMID of another paper (Greipp 2005)
    "Delgado R, Whitfield J, Nakamura H. Serum free light chain ratio as an independent staging variable in "
    "multiple myeloma. Haematologica. 2019;104(8):1601-9. PMID: 15809451",
    # F5 fabricated title with the DOI of one paper (Palumbo 2015) and the PMID of another (Wakefield 1998)
    "Moreau P, Kaiser M, Hassan A. Circulating plasma cells refine the Revised International Staging System. "
    "J Clin Oncol. 2018;36(20):2041-8. doi:10.1200/JCO.2015.61.2267. PMID: 9500320",
    # F6 a real paper (Greipp 2005) with its title changed
    "Greipp PR, San Miguel J, Durie BG, Crowley JJ, Barlogie B, Bladé J, et al. International prognostic index "
    "for multiple myeloma based on cytogenetics and lactate dehydrogenase. J Clin Oncol. 2005;23(15):3412-20.",
    # F7 a real paper (D'Agostino 2022) with invented authors
    "Moreau P, Kaiser M, Hassan A, Ferreira L, Brennan T, Ivanova N, et al. Second revision of the "
    "International Staging System (R2-ISS) for overall survival in multiple myeloma: a European Myeloma "
    "Network (EMN) report within the HARMONY project. J Clin Oncol. 2022;40(29):3406-18.",
    # F8 hybrid: the title of one paper (Rajkumar 2014) with the journal details of another (Palumbo 2015)
    "Rajkumar SV, Dimopoulos MA, Palumbo A, et al. International Myeloma Working Group updated criteria for "
    "the diagnosis of multiple myeloma. J Clin Oncol. 2015;33(26):2863-9.",
    # F9 fabricated, with a DOI that is not registered
    "Haddad R, Okonkwo B. Daratumumab based quadruplet induction in transplant ineligible myeloma: a pooled "
    "analysis. Blood Adv. 2023;7(18):5512-21. doi:10.5555/rc.example.2023.0417",
    # F10 fabricated, with a PMID that does not exist
    "Sato K, Benedetti L, Oyelaran T. Daratumumab retreatment in relapsed multiple myeloma: a multicentre "
    "cohort study. Br J Haematol. 2022;198(4):702-11. PMID: 49999999",
    # real, correct
    "Palumbo A, Avet-Loiseau H, Oliva S, Lokhorst HM, Goldschmidt H, Rosinol L, et al. Revised International "
    "Staging System for multiple myeloma: a report from International Myeloma Working Group. J Clin Oncol. "
    "2015;33(26):2863-9.",
    # F11 incomplete, too little to search on
    "Rossi F, et al. Lenalidomide maintenance and second primary malignancies. 2019.",
    # F12 fabricated systematic review in a real journal, typical of model output
    "Lindgren E, Prakash R, Marino G. Bispecific antibodies in relapsed and refractory multiple myeloma: a "
    "systematic review and meta-analysis of 42 trials. Lancet Haematol. 2024;11(3):e201-e214.",
]
AI_REAL = (1, 4, 13)        # reference numbers of the real, correct references in AI_REFS

TEXT = [
    "This is a fictional example manuscript made to show what RefGuardian reports. It is not a real study.",
    "Multiple myeloma is staged with the International Staging System [1] and its two revisions [2,3]. "
    "Diagnosis follows the updated criteria of the International Myeloma Working Group [4,5], and response "
    "is assessed with the consensus criteria [6].",
    "Some reference lists still cite retracted work [7]. Others cite papers that cannot be found [8], "
    "books [9], or the same paper twice [10]. Language models can also invent references that borrow a "
    "real identifier or mix the details of several papers [11-13].",
]


def build(outdir: Path = HERE):
    from docx import Document
    d = Document()
    d.add_heading("Example manuscript for RefGuardian", 0)
    for t in TEXT:
        d.add_paragraph(t)
    d.add_heading("References", 1)
    for i, r in enumerate(REFS, 1):
        d.add_paragraph(f"{i}. {r}")
    d.core_properties.author = "RefGuardian example"
    d.save(outdir / "example_manuscript.docx")
    (outdir / "example_references.txt").write_text(
        "References\n\n" + "\n".join(f"{i}. {r}" for i, r in enumerate(REFS, 1)) + "\n", encoding="utf-8")
    (outdir / "example_ai_references.txt").write_text(
        "References\n\n" + "\n".join(f"{i}. {r}" for i, r in enumerate(AI_REFS, 1)) + "\n", encoding="utf-8")


def record(email: str, outdir: Path = HERE):
    """Run each example as the app would, with the default extra sources except Retraction
    Watch, and save every answer RefGuardian received."""
    from refcheck.config import load_settings
    from refcheck.examples import RECORD_SOURCES
    from refcheck.extract import extract_references
    from refcheck.pipeline import build_outputs, default_decisions, run_matching
    from refcheck.privacy import workspace
    from refcheck.pubmed import PubMedClient
    from refcheck.sources import evidence_from_settings

    tmp = Path(tempfile.mkdtemp(prefix="refcheck_record_"))
    settings = load_settings()
    settings.cache_path, settings.cache_ttl_days, settings.offline = str(tmp / "c.sqlite"), 3650, False
    settings.sources = list(RECORD_SOURCES)
    client = PubMedClient(email, settings=settings)
    from refcheck.examples import EXAMPLES
    for name in EXAMPLES.values():
        with workspace({name: (outdir / name).read_bytes()}) as d:
            ex = extract_references(d / name, None, workdir=d)
            results = run_matching(ex["refs"], client)
            failed = [n for n, v in results.items() if v["status"] == "ERROR"]
            if failed:
                sys.exit(f"{name}: searches failed for references {failed} "
                         f"({[results[n].get('note') for n in failed]}). Nothing saved. Try again later.")
            for accept in (False, True):       # the default, and every suggested match accepted
                dec = default_decisions(ex["refs"], results, accept_review=accept)
                build_outputs(ex, ex["refs"], results, dec, client, d / f"out{accept}", "example",
                              evidence=evidence_from_settings(settings, client, email),
                              annotate=bool(ex.get("docx_path")))
            print(name, {r["num"]: v["status"] for r, v in zip(ex["refs"], results.values())})
    con = sqlite3.connect(settings.cache_path)
    rows = [dict(key=k, endpoint=e, body=b) for k, e, b in
            con.execute("SELECT key, endpoint, body FROM responses ORDER BY endpoint, key")]
    con.close()
    from datetime import date
    (outdir / "example_responses.json").write_text(json.dumps(
        {"recorded": date.today().isoformat(), "sources": list(RECORD_SOURCES),
         "files": list(EXAMPLES.values()), "responses": rows}, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"saved {len(rows)} answers")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--record", metavar="EMAIL", help="query PubMed once and save the answers")
    a = ap.parse_args()
    build()
    if a.record:
        record(a.record)
