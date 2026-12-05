import base64
from hashlib import sha256
from html import escape
from io import BytesIO
from pathlib import Path

import streamlit as st
from PIL import Image

from truverion_sdk.gallery import GalleryError, delete_photo, enroll, list_photos, search_saved_gallery
from truverion_sdk.images import decode_image_bytes
from truverion_sdk.runtime import activation_status
from truverion_sdk.search import MAX_ENTRIES, MAX_IMAGE_BYTES

ROOT = Path(__file__).resolve().parents[1]
st.set_page_config(
    page_title="Truverion Face Identification",
    page_icon=str(ROOT / "assets/truverion-icon.png"),
    layout="wide",
)
st.html((ROOT / "streamlit/style.css").read_text())


def photo_preview(upload):
    """Create a display-only thumbnail from an uploaded photo."""
    data = upload.getvalue()
    if len(data) > MAX_IMAGE_BYTES:
        return None
    try:
        bgr = decode_image_bytes(data)
    except ValueError:
        return None
    image = Image.fromarray(bgr[:, :, ::-1])
    image.thumbnail((420, 420))
    buffer = BytesIO()
    image.save(buffer, "JPEG", quality=82)
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def photo_tile(upload, preview, label, detail=""):
    name = escape(upload.name)
    media = (
        f'<img src="data:image/jpeg;base64,{preview}" alt="{name}" loading="lazy">'
        if preview else '<span class="photo-placeholder">Preview unavailable</span>'
    )
    return (
        f'<figure class="photo-tile"><div class="photo-media">{media}</div>'
        f'<figcaption><span class="photo-label">{label}</span>'
        f'<span class="photo-name" title="{name}">{name}</span>{detail}</figcaption></figure>'
    )


def render_results(result, probe, probe_preview, photos):
    st.subheader("Search results", anchor=False)
    status = result["status"]
    if status == "match":
        st.success(f"{result['match_count']} ranked candidate(s) met the threshold.")
    elif status == "no_match":
        st.info("No gallery photo met the similarity threshold.")
    else:
        st.warning("The SDK returned no usable scores. Check that each photo contains a clear face.")

    metrics = st.columns(3)
    metrics[0].metric("Enrolled gallery photos", result["gallery_size"])
    metrics[1].metric("Threshold", f"{result['threshold']:.2f}")
    metrics[2].metric("Search time", f"{result['processing_time_ms'] / 1000:.2f} s")

    candidates = result["candidates"]
    if candidates:
        best = candidates[0]
        best_photo = photos[best["gallery_id"]]
        st.markdown("#### Probe and top candidate")
        st.html(
            '<div class="comparison-grid">'
            + photo_tile(probe, probe_preview, "Probe")
            + photo_tile(best_photo, best_photo.preview, "Top candidate", score_detail(best))
            + "</div>"
        )
        st.markdown("#### Ranked candidates")
        tiles = []
        for rank, row in enumerate(candidates, start=1):
            photo = photos[row["gallery_id"]]
            tiles.append(photo_tile(photo, photo.preview, f"Rank {rank}", score_detail(row)))
        st.html('<div class="photo-grid">' + "".join(tiles) + "</div>")


def score_detail(row):
    meets = row["meets_threshold"]
    status = "Meets threshold" if meets else "Below threshold"
    color = "accepted" if meets else "below"
    return (
        f'<div class="photo-score"><span>Similarity <strong>{row["similarity"]:.4f}</strong></span>'
        f'<span class="decision {color}">{status}</span></div>'
    )


def store_probe_upload(widget_key):
    selected = st.session_state.get(widget_key)
    if selected is not None:
        st.session_state["probe_photo"] = selected
        st.session_state["probe_upload_version"] += 1


@st.dialog("Take a probe photo")
def capture_probe():
    st.caption("Position your face in the frame, then take a photo.")
    captured = st.camera_input(
        "Camera preview",
        key=f'probe_camera_{st.session_state["probe_camera_version"]}',
        label_visibility="collapsed",
    )
    use_col, cancel_col = st.columns(2)
    with use_col:
        if st.button("Use this photo", type="primary", disabled=captured is None):
            st.session_state["probe_photo"] = captured
            st.rerun()
    with cancel_col:
        if st.button("Cancel"):
            st.rerun()


logo = base64.b64encode((ROOT / "assets/truverion-logo.svg").read_bytes()).decode("ascii")
st.html(
    '<header class="brand-header">'
    f'<img src="data:image/svg+xml;base64,{logo}" alt="Truverion" width="164" height="28">'
    '<a href="https://docs.truverion.tech" target="_blank" rel="noopener noreferrer">'
    'About Truverion</a></header>'
)

st.title("Face Identification", anchor=False)
st.caption("Search enrolled face embeddings using one probe photo.")
status = activation_status()
if status["ready"]:
    st.html('<span class="sdk-ready">Face Identification Engine Active</span>')
else:
    st.warning("Face Identification Engine Unavailable. Check the engine files and license, then restart the demo.")

probe_col, search_col = st.columns([3, 2], gap="medium")
with probe_col, st.container(border=True, key="probe-panel"):
    upload_col, preview_col = st.columns([5, 3], gap="small")
    with upload_col:
        st.subheader("Probe photo", anchor=False)
    with upload_col, st.container(key="probe-source"):
        st.caption("Use a clear photo with one face.")
        st.session_state.setdefault("probe_upload_version", 0)
        upload_key = f'probe_upload_{st.session_state["probe_upload_version"]}'
        st.file_uploader(
            "Upload Image",
            type=["jpg", "jpeg", "png", "webp"],
            key=upload_key,
            on_change=store_probe_upload,
            args=(upload_key,),
            label_visibility="collapsed",
        )
        if st.button(
            "Open Camera", icon=":material/photo_camera:", use_container_width=True,
        ):
            st.session_state["probe_camera_version"] = st.session_state.get("probe_camera_version", 0) + 1
            capture_probe()
        probe = st.session_state.get("probe_photo")
        probe_preview = photo_preview(probe) if probe is not None else None
        if probe is not None and not probe_preview:
            st.error("Choose a readable probe photo within the upload limits.")
    with preview_col:
        if probe is not None:
            tile = photo_tile(probe, probe_preview, "Probe")
        else:
            tile = (
                '<figure class="photo-tile"><div class="photo-media">'
                '<span class="photo-placeholder">Photo preview</span></div>'
                '<figcaption><span class="photo-name">No photo selected</span></figcaption></figure>'
            )
        st.html(f'<div class="probe-preview">{tile}</div>')

with st.container(border=True):
    st.subheader("Gallery", anchor=False)
    st.caption("Enroll photos once and reuse them for future searches.")
    if message := st.session_state.pop("gallery_message", None):
        st.success(message)
    cursors = st.session_state.setdefault("gallery_pages", [None])
    try:
        gallery, next_cursor, total = list_photos(cursors[-1])
    except GalleryError as exc:
        gallery, next_cursor, total = [], None, 0
        st.error(str(exc))
    upload_version = st.session_state.get("gallery_upload_version", 0)
    with st.container(key="gallery-upload"):
        pending = st.file_uploader(
            "Upload one photo per gallery entry",
            type=["jpg", "jpeg", "png", "webp"],
            accept_multiple_files=True,
            key=f"gallery_files_{upload_version}",
        )
    if st.button("Enroll photos", disabled=not (pending and status["ready"])):
        try:
            ids = enroll([(photo.name, photo.getvalue()) for photo in pending])
        except ValueError as exc:
            st.error(str(exc))
        except RuntimeError as exc:
            st.error(str(exc))
        else:
            st.session_state["gallery_upload_version"] = upload_version + 1
            st.session_state["gallery_pages"] = [None]
            st.session_state.pop("search_result", None)
            st.session_state["gallery_message"] = f"Enrolled {len(ids)} photo(s)."
            st.rerun()

    st.caption(f"{total:,} enrolled photos · Page {len(cursors)} · Up to 50 photos per batch")
    if gallery:
        tiles = (
            photo_tile(photo, photo.preview, "Enrolled photo") for photo in gallery
        )
        st.html('<div class="photo-grid">' + "".join(tiles) + "</div>")
        with st.expander("Manage enrolled photos"):
            names = {photo.id: photo.name for photo in gallery}
            selected = st.selectbox(
                "Photo to remove", list(names), index=None,
                format_func=lambda photo_id: f"{names[photo_id]} (ID {photo_id})",
            )
            if st.button("Remove selected photo", disabled=selected is None):
                try:
                    removed = delete_photo(selected)
                except GalleryError:
                    st.error("The gallery database could not remove the photo.")
                else:
                    st.session_state["gallery_pages"] = [None]
                    st.session_state.pop("search_result", None)
                    st.session_state["gallery_message"] = (
                        "Photo removed." if removed else "That photo was already removed."
                    )
                    st.rerun()

    if len(cursors) > 1 or next_cursor is not None:
        previous_col, next_col = st.columns(2)
        if previous_col.button("Previous page", disabled=len(cursors) == 1):
            cursors.pop()
            st.rerun()
        if next_col.button("Next page", disabled=next_cursor is None):
            cursors.append(next_cursor)
            st.rerun()

search_ready = bool(status["ready"] and probe_preview and total)
with search_col, st.container(border=True, key="settings-panel"):
    st.subheader("Search settings", anchor=False)
    threshold = st.slider("Similarity threshold", 0.0, 1.0, 0.67, 0.01)
    with st.container(key="search-controls"):
        limit_col, button_col = st.columns([3, 2], gap="small", vertical_alignment="bottom")
        with limit_col:
            top_k = st.number_input("Maximum ranked results", 1, MAX_ENTRIES, 5)
        with button_col:
            submitted = st.button(
                "Search gallery", type="primary", disabled=not search_ready,
                use_container_width=True,
            )

signature = (
    probe.name, sha256(probe.getvalue()).digest(), total,
    threshold, top_k,
) if search_ready else None
saved_result = st.session_state.get("search_result")
if saved_result is not None and saved_result[0] != signature:
    del st.session_state["search_result"]

if submitted:
    st.session_state.pop("search_result", None)
    try:
        with st.spinner("Searching enrolled face embeddings…"):
            result, photos = search_saved_gallery(probe.getvalue(), threshold, top_k)
    except (ValueError, RuntimeError) as exc:
        st.error(str(exc))
    else:
        st.session_state["search_result"] = (signature, result, photos)

if "search_result" in st.session_state:
    with st.container(border=True):
        _, result, photos = st.session_state["search_result"]
        render_results(result, probe, probe_preview, photos)
