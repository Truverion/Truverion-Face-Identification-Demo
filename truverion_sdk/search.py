"""Rank the gallery with the Linux recognition SDK's native comparison score."""

import math
import time

from truverion_sdk.images import decode_image_bytes
from truverion_sdk.runtime import activation_status, compare_images

MAX_ENTRIES = 50
MAX_IMAGE_BYTES = 15 * 1024 * 1024
MAX_TOTAL_BYTES = 64 * 1024 * 1024


class UploadTooLarge(ValueError):
    pass


def search_gallery(probe, gallery, threshold=0.67, top_k=5, *, compare=compare_images):
    """Search a request-scoped gallery of (label, image bytes) pairs."""
    if not 1 <= len(gallery) <= MAX_ENTRIES:
        raise ValueError(f"Upload between 1 and {MAX_ENTRIES} gallery photos.")
    if not 1 <= top_k <= MAX_ENTRIES or not 0 <= threshold <= 1:
        raise ValueError("Use a threshold from 0 to 1 and a result count from 1 to 50.")

    images = [probe, *(data for _, data in gallery)]
    if any(len(data) > MAX_IMAGE_BYTES for data in images):
        raise UploadTooLarge("Each photo must be 15 MiB or smaller.")
    if sum(map(len, images)) > MAX_TOTAL_BYTES:
        raise UploadTooLarge("The probe and gallery together must be 64 MiB or smaller.")

    try:
        probe_image = decode_image_bytes(probe)
    except ValueError as exc:
        raise ValueError(f"Probe photo: {exc}") from exc

    if compare is compare_images and not activation_status()["ready"]:
        raise RuntimeError("Recognition SDK is unavailable. Check the engine files and license.")

    started = time.perf_counter()
    candidates, skipped = [], []
    for index, (label, data) in enumerate(gallery, start=1):
        entry = {"gallery_index": index, "label": label}
        try:
            candidate = decode_image_bytes(data)
        except ValueError as exc:
            skipped.append({**entry, "reason": str(exc)})
            continue

        comparison = compare(probe_image, candidate, threshold)
        score = comparison["similarity"]
        result = str(comparison["result"]).replace("_", " ").upper()
        if score is None or not math.isfinite(score) or "NO FACE" in result:
            skipped.append({**entry, "reason": "SDK returned no usable face score for this pair."})
            continue
        candidates.append({**entry, "similarity": score, "meets_threshold": score >= threshold})

    candidates.sort(key=lambda entry: -entry["similarity"])
    matches = [entry for entry in candidates if entry["meets_threshold"]]
    status = "match" if matches else ("no_match" if candidates else "no_usable_comparisons")
    return {
        "status": status,
        "threshold": threshold,
        "gallery_size": len(gallery),
        "scored_count": len(candidates),
        "match_count": len(matches),
        "candidates": candidates[:top_k],
        "skipped": skipped,
        "processing_time_ms": round((time.perf_counter() - started) * 1000, 2),
    }
