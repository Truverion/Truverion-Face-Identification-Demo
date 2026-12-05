import io

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_PIXELS = 20_000_000


def decode_image_bytes(data: bytes) -> np.ndarray:
    """Respect EXIF orientation and return a contiguous BGR image for the SDK."""
    if not data:
        raise ValueError("The uploaded image is empty.")
    try:
        with Image.open(io.BytesIO(data)) as source:
            if source.width * source.height > MAX_PIXELS:
                raise ValueError("Use a photo of 20 megapixels or smaller.")
            rgb = np.asarray(ImageOps.exif_transpose(source).convert("RGB"))
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValueError("The uploaded file could not be decoded as a supported photo.") from exc
    return np.ascontiguousarray(rgb[:, :, ::-1])
