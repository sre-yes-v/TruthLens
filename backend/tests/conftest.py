import io 
import pytest
from PIL import Image
from app import config

@pytest.fixture(autouse=True)
def temp_upload_dir(tmp_path, monkeypatch):
    """Tests never write into the real data folder"""
    monkeypatch.setattr(config, "UPLOAD_DIR", tmp_path)

def image_bytes(size=(800, 600), fmt="JPEG"):
    buf = io.BytesIO()
    Image.new("RGB", size, (10,20,30)).save(buf, fmt)
    return buf.getvalue()

def make_image(path, size=(800, 600), fmt="JPEG", exif=None, **save_kwargs):
    img = Image.new("RGB", size, (120, 140, 160))
    kwargs = dict(save_kwargs)
    if exif is not None:
        kwargs["exif"] = exif
    img.save(path, fmt, **kwargs)
    return path