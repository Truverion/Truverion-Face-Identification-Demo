from __future__ import annotations
import os, sys, threading
from pathlib import Path
from typing import Any
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
ENGINE_DIR=ROOT/'engine'
ENGINE_BIN=ENGINE_DIR/'bin'
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
_VENDOR=None
_IMPORT_ERROR=None
try:
    from engine import header

    if not callable(getattr(header, 'detect_face_api', None)):
        raise ImportError('This demo requires engine.header.detect_face_api from the Linux identification SDK.')
    _VENDOR = header
except Exception as exc:
    _IMPORT_ERROR=exc
_LOCK=threading.RLock()
_ACTIVATION_RESULT=None
_ACTIVATION_MODE=None
def _decode(v: Any)->str:
    return v.decode('utf-8',errors='replace') if isinstance(v,bytes) else str(v)
def sdk_available()->bool: return _VENDOR is not None
def import_error()->str|None: return str(_IMPORT_ERROR) if _IMPORT_ERROR else None
def sdk_version()->str:
    if _VENDOR is None: return 'Unavailable'
    try: return _decode(_VENDOR.get_version())
    except Exception: return 'Unknown'
def hardware_id()->str:
    if _VENDOR is None: return 'Unavailable'
    try: return _decode(_VENDOR.get_deviceid())
    except Exception:
        try: return _decode(_VENDOR.get_device_id())
        except Exception: return 'Unavailable'
def activate_sdk(force: bool=False):
    global _ACTIVATION_RESULT,_ACTIVATION_MODE
    with _LOCK:
        if _ACTIVATION_RESULT is not None and not force:
            return _ACTIVATION_RESULT==0,_ACTIVATION_RESULT,_ACTIVATION_MODE or 'unknown'
        if _VENDOR is None: return False,None,'sdk_not_installed'
        if not ENGINE_BIN.is_dir(): return False,None,'engine_bin_missing'
        dict_path=str(ENGINE_BIN).encode('utf-8')
        online=os.environ.get('FR_LICENSE_KEY','').strip()
        offline=ROOT/'license.txt'
        ret=-1; mode='none'
        try:
            if online:
                ret=int(_VENDOR.init_sdk(dict_path,online.encode('utf-8')))
                if ret==0: mode='online'
            if ret!=0 and offline.is_file():
                ret=int(_VENDOR.init_sdk_offline(dict_path,str(offline).encode('utf-8')))
                if ret==0: mode='offline'
        except Exception: ret=-1
        _ACTIVATION_RESULT=ret; _ACTIVATION_MODE=mode
        return ret==0,ret,mode
def activation_status():
    ready,code,mode=activate_sdk()
    return {'ready':ready,'activation_code':code,'mode':mode,'sdk_installed':sdk_available(),
            'sdk_version':sdk_version(),'hardware_id':hardware_id(),
            'engine_bin_present':ENGINE_BIN.is_dir(),'license_file_present':(ROOT/'license.txt').is_file()}
def compare_images(image1: np.ndarray,image2: np.ndarray,threshold: float):
    if not 0.0<=float(threshold)<=1.0: raise ValueError('threshold must be between 0.0 and 1.0')
    ready,code,_=activate_sdk()
    if not ready: raise RuntimeError(f'SDK is not activated (code: {code}). Check SDK files and license.')
    if image1 is None or image2 is None or image1.size==0 or image2.size==0: raise ValueError('Both inputs must be valid images.')
    import time
    started=time.perf_counter()
    with _LOCK:
        result,score,bboxes,features=_VENDOR.compare_face(image1,image2,float(threshold))
    elapsed=(time.perf_counter()-started)*1000.0
    boxes=None if bboxes is None else [[int(round(float(v))) for v in box[:4]] for box in bboxes]
    vectors=None
    if features is not None:
        vectors=[None if f is None else np.asarray(f).reshape(-1).astype(float).tolist() for f in features]
    return {'result':_decode(result),'similarity':float(score) if score is not None else None,
            'face_bboxes':boxes,'face_features':vectors,'processing_time_ms':round(elapsed,3),'threshold':float(threshold)}


def extract_embedding(image: np.ndarray) -> list[float]:
    ready, _, _ = activate_sdk()
    if not ready:
        raise RuntimeError("Activate the Linux Face Identification SDK before using the gallery.")
    with _LOCK:
        faces = _VENDOR.detect_face_api(image)
        if faces is None:
            raise RuntimeError("The identification SDK could not extract a face template.")
        if not faces:
            raise ValueError("No face detected. Use a clear photo with one face.")
        template = np.asarray(faces[0]["template"])
        if template.dtype != np.uint8 or template.size != 2048:
            raise RuntimeError("The SDK returned an unsupported face template format.")
        vector = np.frombuffer(template.tobytes(), dtype="<f4")
    if not np.isfinite(vector).all() or not np.any(vector):
        raise RuntimeError("The SDK returned an invalid face embedding.")
    return vector.tolist()
