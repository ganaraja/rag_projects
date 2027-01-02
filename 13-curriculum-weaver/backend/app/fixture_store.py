import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIXTURE_PATH = ROOT / "data" / "fixtures" / "records.json"


def corpus_fingerprint() -> str | None:
    """Cheap identity for the indexed corpus.

    Retrieval results are cached against this value, so any change to the corpus
    that would alter a ranking produces a new fingerprint and retires the old
    entries. Returns None when the file cannot be read, in which case callers
    should not serve cached results at all.
    """
    try:
        stat = FIXTURE_PATH.stat()
    except OSError:
        return None
    digest = hashlib.blake2b(digest_size=8)
    digest.update(str(stat.st_size).encode("utf-8"))
    # mtime_ns has nanosecond resolution, so an edit within the same second still
    # registers; a re-indexed file is never mistaken for the previous version.
    digest.update(str(stat.st_mtime_ns).encode("utf-8"))
    return digest.hexdigest()


def load_fixture_chunks() -> list[dict]:
    if not FIXTURE_PATH.exists():
        raise RuntimeError(f"Fixture corpus missing: {FIXTURE_PATH}")

    records = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    chunks = []
    for record in records:
        chunks.append({
            "chunk_id": f'{record["record_id"]}-{record["section_type"]}',
            "record_id": record["record_id"],
            "citation": record["citation"],
            "authority": record["authority"],
            "scope": record["scope"],
            "date": record["date"],
            "subject_area": record["subject_area"],
            "section_type": record["section_type"],
            "text": record["text"],
            "source_url": record["source_url"],
        })
    return chunks
