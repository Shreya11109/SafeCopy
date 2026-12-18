from io import BytesIO
import pytest
from PIL import Image
from frontend.upload import validate_upload
def image(fmt="PNG"):
 b=BytesIO(); Image.new("RGB",(4,3)).save(b,fmt); return b.getvalue()
def test_valid_png(): assert Image.open(BytesIO(validate_upload(image()))).format=="PNG"
def test_valid_jpeg(): assert Image.open(BytesIO(validate_upload(image("JPEG")))).format=="PNG"
def test_invalid_format():
 with pytest.raises(ValueError): validate_upload(b"bad")
def test_over_5mib():
 with pytest.raises(ValueError): validate_upload(image()+b"x"*(5*1024*1024))
def test_corrupted():
 with pytest.raises(ValueError): validate_upload(b"\x89PNGbroken")
