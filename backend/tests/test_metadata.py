from PIL import Image
from app.engines.metadata import analyze_metadata
from tests.conftest import make_image

def camera_exif(software=None, gps=False, captured="2026:01:04 14:22:00",modified=None):
    exif = Image.Exif()
    exif[0x010F] = "Xiaomi"
    exif[0x0110] = "Redmi Note 12"
    if software:
        exif[0x0131] = software
    if modified:
        exif[0x0132] = modified
    exif.get_ifd(0x8769)[0x9003] = captured
    if gps:
        g = exif.get_ifd(0x8825)
        g[1], g[2] = "N", (9.0, 55.0, 52.0)
        g[3], g[4] = "E", (76.0, 16.0, 2.0)
    return exif

def test_clean_camera_photo(tmp_path):
    p = make_image(tmp_path / "a.jpg", exif=camera_exif())
    r = analyze_metadata(p, "a.jpg")
    assert r["score"] == 0
    assert r["fields"]["camera"] == "Xiaomi Redmi Note 12"
    assert r["ai_clue"] == 0.1
    assert r["shared_image_flag"] is False
    assert r["gps_present"] is False

def test_gps_is_a_privacy_finding_not_a_risk_point(tmp_path):
    p = make_image(tmp_path / "a.jpg", exif=camera_exif(gps=True))
    r = analyze_metadata(p, "a.jpg")
    assert r["gps_present"] is True
    assert abs(r["fields"]["gps"]["latitude"] - 9.9311) < 0.001
    assert abs(r["fields"]["gps"]["longitude"] - 76.2672) < 0.001
    assert r["score"] == 0
    assert any(f["tag"] == "PRIVACY" for f in r["findings"])


def test_editing_software_adds_40(tmp_path):
    p = make_image(tmp_path / "a.jpg", exif=camera_exif(software="Adobe Photoshop 25.0"))
    assert analyze_metadata(p, "a.jpg")["score"] == 40


def test_editor_and_time_mismatch_give_60(tmp_path):
    exif = camera_exif(software="Adobe Photoshop 25.0", modified="2026:02:10 09:00:00")
    p = make_image(tmp_path / "a.jpg", exif=exif)
    assert analyze_metadata(p, "a.jpg")["score"] == 60


def test_ai_generator_in_software_tag(tmp_path):
    exif = Image.Exif()
    exif[0x0131] = "Stable Diffusion 1.5"
    p = make_image(tmp_path / "a.jpg", exif=exif)
    r = analyze_metadata(p, "a.jpg")
    assert r["ai_clue"] == 1.0
    assert r["score"] >= 60


def test_no_metadata_adds_15_when_not_shared(tmp_path):
    p = make_image(tmp_path / "a.jpg", size=(1234, 777))
    r = analyze_metadata(p, "holiday.jpg")
    assert r["shared_image_flag"] is False
    assert r["score"] == 15
    assert r["ai_clue"] == 0.6


def test_shared_image_flag_removes_the_15_points(tmp_path):
    p = make_image(tmp_path / "a.jpg", size=(1234, 777))
    r = analyze_metadata(p, "IMG-20260104-WA0012.jpg")
    assert r["shared_image_flag"] is True
    assert "S3" in r["flag_signals"]
    assert r["score"] == 0
    assert r["ai_clue"] == 0.3

def test_size_rule_checks_either_side(tmp_path):
    p = make_image(tmp_path / "a.jpg", size=(1080, 1350))   # Instagram portrait
    assert analyze_metadata(p, "photo.jpg")["shared_image_flag"] is True
    p2 = make_image(tmp_path / "b.jpg", size=(1234, 777))
    assert analyze_metadata(p2, "photo.jpg")["shared_image_flag"] is False

def test_camera_original_is_never_flagged(tmp_path):
    # S1 is required: a photo with camera data is not a shared copy
    p = make_image(tmp_path / "a.jpg", size=(1600, 1200), exif=camera_exif())
    r = analyze_metadata(p, "IMG-20260104-WA0012.jpg")
    assert r["shared_image_flag"] is False