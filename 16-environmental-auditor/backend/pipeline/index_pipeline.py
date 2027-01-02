import asyncio
import sys
from pathlib import Path

# Allow running as `python backend/pipeline/index_pipeline.py` from the project root.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings
from app.db import get_engine
from app.embeddings import DIMENSIONS, hash_embed
from app.fixture_store import load_fixture_chunks
from qdrant_client import QdrantClient
from qdrant_client.http import models
from sqlalchemy import text


async def init_postgres(chunks: list[dict]) -> bool:
    engine = get_engine()
    if engine is None:
        return False
    try:
        async with engine.begin() as conn:
            await conn.execute(text("""
                CREATE TABLE IF NOT EXISTS record_chunks (
                    chunk_id TEXT PRIMARY KEY,
                    record_id TEXT NOT NULL,
                    citation TEXT NOT NULL,
                    authority TEXT NOT NULL,
                    scope TEXT NOT NULL,
                    decision_date TEXT NOT NULL,
                    section_type TEXT NOT NULL,
                    subject_area JSONB NOT NULL DEFAULT '[]'::jsonb,
                    text TEXT NOT NULL,
                    source_url TEXT NOT NULL
                )
            """))
            for chunk in chunks:
                await conn.execute(text("""
                    INSERT INTO record_chunks
                    (chunk_id, record_id, citation, authority, scope, decision_date, section_type, subject_area, text, source_url)
                    VALUES (:chunk_id, :record_id, :citation, :authority, :scope, :date, :section_type, CAST(:subject_area AS JSONB), :text, :source_url)
                    ON CONFLICT (chunk_id) DO UPDATE SET text=EXCLUDED.text, source_url=EXCLUDED.source_url
                """), {**chunk, "subject_area": "[" + ",".join('"'+item+'"' for item in chunk["subject_area"]) + "]", "date": chunk["date"]})
        await engine.dispose()
        return True
    except Exception as exc:
        print(f"PostgreSQL unavailable or schema init failed: {exc}")
        return False


def init_qdrant(chunks: list[dict]) -> bool:
    try:
        client = QdrantClient(url=settings.qdrant_url, timeout=3.0)
        # `recreate_collection` is deprecated; recreate explicitly so the vector
        # config is always the one this pipeline expects.
        if client.collection_exists(settings.qdrant_collection):
            client.delete_collection(settings.qdrant_collection)
        client.create_collection(
            collection_name=settings.qdrant_collection,
            vectors_config=models.VectorParams(size=DIMENSIONS, distance=models.Distance.COSINE),
        )
        points = []
        for index, chunk in enumerate(chunks):
            points.append(models.PointStruct(
                id=index + 1,
                vector=hash_embed(chunk["text"] + " " + " ".join(chunk["subject_area"])),
                payload=chunk,
            ))
        client.upsert(settings.qdrant_collection, points=points)
        return True
    except Exception as exc:
        print(f"Qdrant unavailable: {exc}")
        return False


async def main():
    chunks = load_fixture_chunks()
    postgres_ok = await init_postgres(chunks)
    qdrant_ok = init_qdrant(chunks)
    print(f"Indexed {len(chunks)} fixture chunks")
    print(f"PostgreSQL: {'ready' if postgres_ok else 'fixture fallback'}")
    print(f"Qdrant: {'ready' if qdrant_ok else 'fixture fallback'}")


if __name__ == "__main__":
    asyncio.run(main())
