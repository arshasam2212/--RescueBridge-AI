import io
import re

import pytest
from PIL import Image

from app import create_app


@pytest.fixture
def app(tmp_path):
    return create_app({"DATABASE_PATH": str(tmp_path / "t.db"), "TESTING": True, "SECRET_KEY": "test",
                       "GEMINI_API_KEY": "", "RATE_LIMIT_PER_MIN": 1000})


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def token(client):
    html = client.get("/").get_data(as_text=True)
    return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)


@pytest.fixture
def cfg(app):
    return app.config


def make_png(size=(40, 30), exif=False) -> bytes:
    img = Image.new("RGB", size, (200, 20, 20))
    buf = io.BytesIO()
    if exif:
        ex = Image.Exif()
        ex[0x010F] = "SecretPhoneMaker"  # Make tag
        ex[0x8825] = {1: "N", 2: (28.0, 36.0, 0.0)}  # GPS IFD
        img.save(buf, format="JPEG", exif=ex)
    else:
        img.save(buf, format="PNG")
    return buf.getvalue()
