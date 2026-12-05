from uuid import UUID

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile

from truverion_sdk.gallery import (
    MAX_GALLERY_BYTES, GalleryError, delete_photo, enroll, list_photos, search_saved_gallery,
)
from truverion_sdk.runtime import activation_status
from truverion_sdk.search import (
    MAX_ENTRIES, MAX_IMAGE_BYTES, MAX_TOTAL_BYTES, UploadTooLarge, search_gallery,
)

app = FastAPI(title="Truverion Face Identification API", version="3.0.0")


@app.get("/health")
def health():
    status = activation_status()
    return {
        "status": "ready" if status["ready"] else "sdk_unavailable",
        "sdk_version": status["sdk_version"],
        "activation_code": status["activation_code"],
    }


def read_gallery_uploads(photos, budget):
    if len(photos) > MAX_ENTRIES:
        raise ValueError(f"Gallery supports up to {MAX_ENTRIES} photos.")
    entries = []
    for photo in photos:
        data = photo.file.read(MAX_IMAGE_BYTES + 1)
        budget -= len(data)
        if len(data) > MAX_IMAGE_BYTES or budget < 0:
            raise UploadTooLarge("The gallery or photo size exceeds the upload limit.")
        entries.append((photo.filename or "Gallery photo", data))
    return entries


@app.get("/api/gallery")
def gallery_entries(cursor: UUID | None = None, limit: int = Query(24, ge=1, le=50)):
    try:
        photos, next_cursor, total = list_photos(str(cursor) if cursor else None, limit)
        return {"photos": [{"id": p.id, "name": p.name} for p in photos],
                "next_cursor": next_cursor, "total": total}
    except GalleryError as exc:
        raise HTTPException(503, "Gallery database is unavailable.") from exc


@app.post("/api/gallery", status_code=201)
def add_gallery_entries(gallery: list[UploadFile] = File(...)):
    try:
        return {"ids": enroll(read_gallery_uploads(gallery, MAX_GALLERY_BYTES))}
    except UploadTooLarge as exc:
        raise HTTPException(413, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from exc


@app.delete("/api/gallery/{photo_id}", status_code=204)
def remove_gallery_entry(photo_id: UUID):
    try:
        removed = delete_photo(str(photo_id))
    except GalleryError as exc:
        raise HTTPException(503, "Gallery database is unavailable.") from exc
    if not removed:
        raise HTTPException(404, "Gallery photo was not found.")


@app.post("/api/search")
def search(
    probe: UploadFile = File(...),
    gallery: list[UploadFile] | None = File(None),
    threshold: float = Form(0.67, ge=0, le=1),
    top_k: int = Form(5, ge=1, le=MAX_ENTRIES),
):
    try:
        probe_bytes = probe.file.read(MAX_IMAGE_BYTES + 1)
        if len(probe_bytes) > MAX_IMAGE_BYTES:
            raise UploadTooLarge("Probe photo must be 15 MiB or smaller.")
        if gallery is not None:
            entries = read_gallery_uploads(gallery, MAX_TOTAL_BYTES - len(probe_bytes))
            return search_gallery(probe_bytes, entries, threshold, top_k)

        result, _ = search_saved_gallery(probe_bytes, threshold, top_k)
        if not result["gallery_size"]:
            raise HTTPException(409, "Enroll gallery photos before searching.")
        return result
    except UploadTooLarge as exc:
        raise HTTPException(413, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except GalleryError as exc:
        raise HTTPException(503, "Gallery database is unavailable.") from exc
    except RuntimeError as exc:
        raise HTTPException(503, "Recognition SDK could not complete the search.") from exc
