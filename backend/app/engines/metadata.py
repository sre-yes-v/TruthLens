import io
import math
import re
from datetime import datetime
from pathlib import Path
from typing import Optional

from PIL import Image, ImageCms, UnidentifiedImageError

from app import config

EXIF_IFD = 0x8769
GPS_IFD = 0x8825

# Binary blobs in img.info that must never be keyword-searched
_BINARY_INFO_KEYS = {"icc_profile", "exif", "photoshop", "icc"}


class UnreadableImageError(Exception):
    """Raised when the file cannot be opened as an image."""


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def _text(value) -> Optional[str]:
    """Clean an EXIF value into a plain string (handles bytes and trailing NULs)."""
    if value is None:
        return None
    if isinstance(value, bytes):
        value = value.decode("utf-8", "ignore")
    s = str(value).replace("\x00", "").strip()
    return s or None


def _parse_exif_time(value) -> Optional[datetime]:
    s = _text(value)
    if not s:
        return None
    try:
        return datetime.strptime(s, "%Y:%m:%d %H:%M:%S")
    except (ValueError, TypeError):
        # also rejects "0000:00:00 00:00:00"
        return None


def _dms_to_degrees(dms, ref) -> Optional[float]:
    try:
        d, m, s = (float(x) for x in dms)
    except (ValueError, TypeError, ZeroDivisionError):
        return None
    if not all(math.isfinite(x) for x in (d, m, s)):  # catches nan / inf
        return None
    deg = d + m / 60 + s / 3600
    return -deg if (_text(ref) or "").upper() in ("S", "W") else deg


def _read_gps(exif) -> Optional[dict]:
    try:
        gps = exif.get_ifd(GPS_IFD)
    except Exception:
        return None
    if not gps or 2 not in gps or 4 not in gps:
        return None
    lat = _dms_to_degrees(gps[2], gps.get(1, "N"))
    lon = _dms_to_degrees(gps[4], gps.get(3, "E"))
    if lat is None or lon is None:
        return None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    if lat == 0 and lon == 0:  # "null island": empty GPS written as zeros
        return None
    return {"latitude": round(lat, 4), "longitude": round(lon, 4)}


def _color_profile(img: Image.Image, exif_ifd) -> Optional[str]:
    icc = img.info.get("icc_profile")
    if icc:
        try:
            prof = ImageCms.ImageCmsProfile(io.BytesIO(icc))
            return (ImageCms.getProfileDescription(prof) or "").strip() or "Embedded profile"
        except Exception:
            return "Embedded profile"
    if exif_ifd.get(0xA001) == 1:
        return "sRGB"
    return None


def _all_text_values(img: Image.Image, exif, exif_ifd) -> list:
    """Text values from the file's metadata, lower-cased, for keyword search.
    Binary blobs (ICC, raw EXIF) are skipped; XMP is decoded explicitly."""
    values = []

    for key, v in img.info.items():
        if str(key).lower() in _BINARY_INFO_KEYS:
            continue
        if isinstance(v, str):
            values.append(v)
        elif isinstance(v, bytes) and str(key).lower() in ("xmp", "xml:com.adobe.xmp"):
            values.append(v.decode("utf-8", "ignore"))

    # IFD0 (Software, ImageDescription, Artist, ...) and the Exif sub-IFD (UserComment, ...)
    for source in (exif, exif_ifd):
        try:
            for v in source.values():
                if isinstance(v, str):
                    values.append(v)
                elif isinstance(v, bytes):
                    # UserComment-style bytes: short and mostly text
                    if len(v) < 4096:
                        values.append(v.decode("utf-8", "ignore").replace("\x00", ""))
        except Exception:
            continue

    return [v.lower() for v in values if v]


def _contains_any(texts: list, keywords) -> Optional[str]:
    for kw in keywords:
        kw_l = str(kw).lower()
        if any(kw_l in t for t in texts):
            return kw_l
    return None


def shared_image_signals(width: int, height: int, filename: str,
                         has_camera: bool, has_capture_time: bool) -> dict:
    s1 = (not has_camera) and (not has_capture_time)
    # either side: an Instagram portrait is 1080 x 1350, so the longest side alone would miss it
    s2 = width in config.SHARED_IMAGE_SIZES or height in config.SHARED_IMAGE_SIZES
    s3 = any(re.match(p, filename or "", re.IGNORECASE) for p in config.SHARED_FILENAME_PATTERNS)
    s4 = False  # TODO: compare JPEG quantization tables with app profiles
    triggered = [name for name, on in (("S1", s1), ("S2", s2), ("S3", s3), ("S4", s4)) if on]
    flag = s1 and (s2 or s3 or s4)  # Rule: S1 and (S2 or S3 or S4)
    return {"flag": flag, "signals": triggered}


# --------------------------------------------------------------------------
# Main entry point
# --------------------------------------------------------------------------
def analyze_metadata(path: Path, original_filename: str) -> dict:
    # Everything that touches the file / lazy EXIF data happens inside this block.
    try:
        with Image.open(path) as img:
            width, height = img.size
            exif = img.getexif()
            exif_ifd = exif.get_ifd(EXIF_IFD)
            texts = _all_text_values(img, exif, exif_ifd)
            png_keys = {str(k).lower() for k in img.info.keys()}
            profile = _color_profile(img, exif_ifd)

            make = _text(exif.get(0x010F))
            model = _text(exif.get(0x0110))
            software = _text(exif.get(0x0131))
            captured_raw = _text(exif_ifd.get(0x9003))
            modified_raw = _text(exif.get(0x0132))
            has_exif = len(exif) > 0
            gps = _read_gps(exif)
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError) as e:
        raise UnreadableImageError(str(e)) from e

    has_camera = bool(make or model)
    camera = " ".join(x for x in (make, model) if x) or None
    editor = _contains_any([software.lower()] if software else [], config.EDITING_KEYWORDS)
    ai_name = _contains_any(texts, config.AI_GENERATOR_KEYWORDS)
    ai_png_chunks = bool(png_keys & set(config.AI_PNG_KEYS))
    ai_generator = bool(ai_name or ai_png_chunks)

    t_cap, t_mod = _parse_exif_time(captured_raw), _parse_exif_time(modified_raw)
    time_mismatch = bool(
        t_cap and t_mod
        and abs((t_mod - t_cap).total_seconds()) > config.TIME_MISMATCH_SECONDS
    )

    shared = shared_image_signals(width, height, original_filename, has_camera, bool(captured_raw))

    # ---- Metadata Risk Score M: add points, cap at 100
    pts = config.METADATA_POINTS
    points = []  # list of (label, value) tuples
    if ai_generator:
        points.append(("AI generator signature found", pts["ai_generator"]))
    if editor:
        points.append(("Editing software signature found", pts["editing_software"]))
    if time_mismatch:
        points.append(("Time mismatch between capture and modification", pts["time_mismatch"]))
    if not has_exif and not shared["flag"]:
        points.append(("No metadata at all", pts["no_metadata"]))
    if has_exif and not has_camera:
        points.append(("No camera information in metadata", pts["no_camera"]))
    m_score = min(100, sum(p for _, p in points))

    # ---- Metadata clue for the AI probability
    # EXIF is trivially forgeable, so even the cleanest case is never 0.
    if ai_generator:
        s_meta = 1.0
    elif shared["flag"]:
        s_meta = 0.3
    elif not has_exif:
        s_meta = 0.6
    elif has_camera and captured_raw and not (editor or time_mismatch):
        s_meta = 0.1
    else:
        s_meta = 0.2

    # ---- Findings shown in the "What this means" list
    findings = []
    if gps:
        findings.append({"tag": "PRIVACY", "text": "GPS location embedded"})
    if ai_generator:
        findings.append({"tag": "WARN", "text": "AI generator signature found in metadata"})
    findings.append(
        {"tag": "WARN", "text": f"Editing software found: {software}"}
        if editor
        else {"tag": "OK", "text": "No editing software detected in metadata"}
    )
    if time_mismatch:
        findings.append({"tag": "WARN", "text": "Capture time and modification time disagree"})
    elif t_cap:
        findings.append({"tag": "OK", "text": "Capture time is consistent"})
    if not has_exif:
        text = ("Metadata probably removed by a sharing app" if shared["flag"]
                else "Metadata absent or stripped")
        findings.append({"tag": "INFO", "text": text})

    return {
        "fields": {
            "camera": camera,
            "gps": gps,
            "captured": captured_raw,
            "editing_software": software if editor else None,
            "resolution": f"{width}x{height}",
            "color_profile": profile,
        },
        "gps_present": gps is not None,
        "findings": findings,
        "score": m_score,
        # key name kept as "findings" so the existing frontend doesn't break
        "points": [{"findings": f, "points": p} for f, p in points],
        "ai_clue": s_meta,
        "shared_image_flag": shared["flag"],
        "flag_signals": shared["signals"],
    }