import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIXTURE_PATH = ROOT / "data" / "fixtures" / "cases.json"


def corpus_fingerprint() -> str | None:
    try:
        stat = FIXTURE_PATH.stat()
    except OSError:
        return None
    digest = hashlib.blake2b(digest_size=8)
    digest.update(str(stat.st_size).encode("utf-8"))
    digest.update(str(stat.st_mtime_ns).encode("utf-8"))
    return digest.hexdigest()


def load_fixture_chunks() -> list[dict]:
    if not FIXTURE_PATH.exists():
        raise RuntimeError(f"Fixture corpus missing: {FIXTURE_PATH}")

    cases = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    chunks = []
    for case in cases:
        text = case["holding"] if case["section_type"] == "holding" else case["opinion"]
        chunks.append({
            "chunk_id": f'{case["case_id"]}-{case["section_type"]}',
            "case_id": case["case_id"],
            "citation": case["citation"],
            "court": case["court"],
            "jurisdiction": case["jurisdiction"],
            "date": case["date"],
            "subject_area": case["subject_area"],
            "section_type": case["section_type"],
            "text": text,
            "source_url": "https://case.law/search/#/cases?q=" + case["citation"].replace(" ", "%20"),
        })
    return chunks
