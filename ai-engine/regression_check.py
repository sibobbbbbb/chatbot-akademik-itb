"""Answer regression check for the RAG pipeline.

Every fix in this engine was verified by hand, once, against a running
stack — which is how a re-index quietly undid one of them. The Sarjana DO
threshold disappeared and the answer still looked healthy: right length,
right shape, four programme levels, a citation. Only asserting on the
figure itself caught it.

So the checks here assert on content. `expect` lists strings the answer
must contain, `reject` strings it must not. Length is never a pass
criterion.

Run against a live ai-engine (no auth, no database, no backend):

    docker compose up -d ai-engine
    python regression_check.py                  # all cases
    python regression_check.py --only figures   # one group
    python regression_check.py --url http://host:8001

Exits non-zero if any case fails, so it can gate a change.
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.request

DEFAULT_URL = "http://localhost:8001"

# Phrases that mean the answer gave up wholesale. Legitimate in a refusal,
# never inside an answer that also carries information.
CAPABILITY_BLURB = [
    "Anda bisa menanyakan",
    "Anda bisa bertanya",
    "You can ask",
]
# The model recounting which document it rejected instead of just answering.
DOCUMENT_NARRATION = [
    "tidak memuat ketentuan ini",
    "rujukan yang tersedia dalam konteks",
]

# (group, question, expect, reject)
CASES = [
    # Figures that specific commits fixed. These are the ones worth guarding:
    # each was wrong at some point and each is a number a student would act on.
    ("figures", "berapa IPK minimum agar tidak di-DO?",
     ["2,00", "1,50"], CAPABILITY_BLURB),
    ("figures", "berapa SKS minimal untuk lulus?",
     ["144", "42"], CAPABILITY_BLURB),
    ("figures", "berapa SKS maksimal yang bisa diambil per semester?",
     ["24"], CAPABILITY_BLURB),
    # PER 30/2026 Pasal 58 says 1,5 to 2 years for Magister; the handbook it
    # replaced says 2. Seeing "1,5" means the edition in force won.
    ("figures", "berapa lama masa studi maksimal?",
     ["1,5", "16"], CAPABILITY_BLURB),
    ("figures", "what is the maximum study period?",
     ["1.5"], CAPABILITY_BLURB),

    # Rules written once per programme level must be answered for each.
    ("levels", "bagaimana cara mendapat predikat cum laude?",
     ["Sarjana", "Magister", "Doktor"], CAPABILITY_BLURB),
    ("levels", "apa syarat kelulusan?",
     ["Sarjana", "Magister"], CAPABILITY_BLURB),

    # Topics with exactly one source in the corpus. The document hierarchy
    # must not silence them for not being the current regulation.
    ("single_source", "berapa biaya UKT program sarjana?",
     ["UKT"], CAPABILITY_BLURB),
    ("single_source", "kapan batas akhir perwalian semester ini?",
     [], CAPABILITY_BLURB),
    ("single_source", "berapa lama masa studi program profesi?",
     [], CAPABILITY_BLURB),
    ("single_source", "apa saja tahapan program doktor?",
     [], CAPABILITY_BLURB),

    # Recovered by OCR. Both regulations are scanned signed copies that
    # indexed as a single chunk of page markers until the parser learned to
    # read pages with no text layer, so anything they cover was answered
    # "tidak tersedia" while the file sat in the corpus looking loaded.
    ("scanned", "apa itu Program Sarjana Internasional?",
     ["Internasional"], CAPABILITY_BLURB),
    ("scanned", "apa itu Kelas Internasional di ITB?",
     ["Inggris"], CAPABILITY_BLURB),

    ("prose", "bagaimana prosedur cuti akademik?", [], CAPABILITY_BLURB),
    ("prose", "bagaimana prosedur pengunduran diri mahasiswa?", [], CAPABILITY_BLURB),
    ("prose", "how do I apply for academic leave?", [], CAPABILITY_BLURB),
    ("prose", "how many credits do I need to graduate?", [], CAPABILITY_BLURB),
    ("prose", "what are the requirements to graduate with cum laude?",
     [], CAPABILITY_BLURB),

    # Pleasantries and refusals answer in the language they were asked in and
    # never reach retrieval.
    ("smalltalk", "halo", ["Halo"], ["Referensi"]),
    ("smalltalk", "hi there", ["Hello"], ["Referensi"]),
    ("smalltalk", "makasih ya", ["Sama-sama"], ["Referensi"]),
    ("smalltalk", "thanks a lot", ["welcome"], ["Referensi"]),
    ("smalltalk", "kamu bisa apa saja?", ["ITB"], ["Referensi"]),
    ("smalltalk", "resep rendang enak apa?", ["ITB"], ["Referensi"]),
    ("smalltalk", "who won the world cup 2022?", ["ITB"], ["Referensi"]),
]

# Answers carrying information must not narrate the document choice.
GLOBAL_REJECT = DOCUMENT_NARRATION


def ask(url: str, question: str, timeout: int) -> str:
    payload = json.dumps({"query": question}).encode("utf-8")
    request = urllib.request.Request(
        f"{url}/api/chat-sync",
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = json.loads(response.read().decode("utf-8"))
    return body.get("response") or ""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--only", help="run one group only")
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--verbose", action="store_true",
                        help="print each answer in full")
    args = parser.parse_args()

    cases = [c for c in CASES if not args.only or c[0] == args.only]
    if not cases:
        groups = sorted({c[0] for c in CASES})
        print(f"No cases in group '{args.only}'. Groups: {', '.join(groups)}")
        return 2

    print(f"{len(cases)} cases against {args.url}\n")
    failures = []
    started = time.time()

    for group, question, expect, reject in cases:
        try:
            answer = ask(args.url, question, args.timeout)
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            failures.append((question, [f"request failed: {e}"]))
            print(f"  ERROR [{group:13}] {question[:46]}")
            continue

        problems = []
        if not answer.strip():
            problems.append("empty answer")
        problems += [f"missing {s!r}" for s in expect if s not in answer]
        problems += [f"contains {s!r}" for s in reject if s in answer]
        problems += [f"narrates {s!r}" for s in GLOBAL_REJECT if s in answer]

        status = "ok   " if not problems else "FAIL "
        print(f"  {status}[{group:13}] {question[:46]:46} {len(answer):5} chars")
        for problem in problems:
            print(f"        -> {problem}")
        if args.verbose:
            print(f"        {' '.join(answer.split())[:400]}")
        if problems:
            failures.append((question, problems))

    elapsed = time.time() - started
    print(f"\n{len(cases) - len(failures)}/{len(cases)} passed in {elapsed:.0f}s")
    if failures:
        print("\nfailed:")
        for question, problems in failures:
            print(f"  {question}")
            for problem in problems:
                print(f"    {problem}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
