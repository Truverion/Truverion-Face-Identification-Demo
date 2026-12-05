"""PostgreSQL enrollment, gallery paging, and pgvector cosine search."""

import base64
import json
import os
import time
from contextlib import contextmanager
from dataclasses import dataclass
from io import BytesIO
from uuid import uuid4

import psycopg
from PIL import Image

from truverion_sdk.images import decode_image_bytes
from truverion_sdk.runtime import extract_embedding
from truverion_sdk.search import MAX_ENTRIES, MAX_IMAGE_BYTES, UploadTooLarge

MAX_GALLERY_BYTES = 49 * 1024 * 1024
PAGE_SIZE = 24


class GalleryError(RuntimeError):
    pass


@dataclass(frozen=True)
class GalleryPhoto:
    id: str
    name: str
    preview: str


@contextmanager
def database():
    dsn = os.getenv("TRUVERION_DATABASE_URL", "dbname=truverion")
    try:
        with psycopg.connect(dsn, connect_timeout=5) as connection:
            yield connection
    except psycopg.Error as exc:
        raise GalleryError(
            "PostgreSQL gallery unavailable. Check the service, database settings and schema setup."
        ) from exc


def list_photos(cursor=None, limit=PAGE_SIZE):
    with database() as connection:
        # Keep the page and total from the same snapshot when another client enrolls.
        connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
        rows = connection.execute("""
            SELECT id, name, preview FROM face_gallery
            WHERE (%s::uuid IS NULL OR id > %s::uuid)
            ORDER BY id LIMIT %s
        """, (cursor, cursor, limit + 1)).fetchall()
        count = connection.execute("SELECT count(*) FROM face_gallery").fetchone()[0]
    photos = [GalleryPhoto(str(id_), name, preview) for id_, name, preview in rows[:limit]]
    next_cursor = photos[-1].id if len(rows) > limit else None
    return photos, next_cursor, count


def enroll(entries):
    if not 1 <= len(entries) <= MAX_ENTRIES:
        raise ValueError(f"Select between 1 and {MAX_ENTRIES} photos per batch.")
    if sum(len(data) for _, data in entries) > MAX_GALLERY_BYTES:
        raise UploadTooLarge("Use up to 49 MiB per enrollment batch.")

    rows = []
    for name, data in entries:
        if len(data) > MAX_IMAGE_BYTES:
            raise UploadTooLarge(f"{name}: use a photo of 15 MiB or smaller.")
        try:
            image = decode_image_bytes(data)
            vector = extract_embedding(image)
        except ValueError as exc:
            raise ValueError(f"{name}: {exc}") from exc
        preview = Image.fromarray(image[:, :, ::-1])
        preview.thumbnail((320, 320))
        buffer = BytesIO()
        preview.save(buffer, "JPEG", quality=80)
        rows.append((uuid4(), name, base64.b64encode(buffer.getvalue()).decode("ascii"), json.dumps(vector)))

    with database() as connection, connection.cursor() as cursor:
        cursor.executemany("""
            INSERT INTO face_gallery (id, name, preview, embedding)
            VALUES (%s, %s, %s, %s::vector)
        """, rows)
    return [str(row[0]) for row in rows]


def delete_photo(photo_id):
    with database() as connection:
        return connection.execute("DELETE FROM face_gallery WHERE id = %s::uuid", (photo_id,)).rowcount == 1


def search_saved_gallery(probe, threshold, top_k):
    if len(probe) > MAX_IMAGE_BYTES:
        raise UploadTooLarge("Probe photo must be 15 MiB or smaller.")
    if not 0 <= threshold <= 1 or not 1 <= top_k <= MAX_ENTRIES:
        raise ValueError("Use a threshold from 0 to 1 and request 1 to 50 candidates.")
    started = time.perf_counter()
    vector = extract_embedding(decode_image_bytes(probe))
    with database() as connection:
        connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
        # Rank the IDs first and fetch previews for the small result set only.
        rows = connection.execute("""
            WITH ranked AS MATERIALIZED (
                SELECT id, embedding <=> %s::vector AS distance
                FROM face_gallery
                ORDER BY distance, id LIMIT %s
            )
            SELECT g.id, g.name, g.preview, ranked.distance
            FROM ranked JOIN face_gallery g ON ranked.id = g.id
            ORDER BY ranked.distance, g.id
        """, (json.dumps(vector), top_k)).fetchall()
        count = connection.execute("SELECT count(*) FROM face_gallery").fetchone()[0]

    candidates = []
    photos = {}
    for id_, name, preview, distance in rows:
        photo = GalleryPhoto(str(id_), name, preview)
        photos[photo.id] = photo
        score = 1 - max(0.0, min(2.0, distance)) / 2
        candidates.append({
            "gallery_id": photo.id, "label": photo.name,
            "similarity": score, "meets_threshold": score > threshold,
        })
    matches = sum(candidate["meets_threshold"] for candidate in candidates)
    return ({
        "status": "match" if matches else "no_match",
        "threshold": threshold, "gallery_size": count, "match_count": matches,
        "candidates": candidates, "processing_time_ms": round((time.perf_counter() - started) * 1000, 2),
    }, photos)
