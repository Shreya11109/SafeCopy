from io import BytesIO
from PIL import Image, ImageOps, UnidentifiedImageError
from uuid import uuid4
MAX_BYTES=5*1024*1024
def validate_upload(image_bytes):
    if not isinstance(image_bytes,bytes) or not image_bytes: raise ValueError("Image is empty")
    if len(image_bytes)>MAX_BYTES: raise ValueError("Image exceeds 5 MiB")
    try:
        with Image.open(BytesIO(image_bytes)) as im:
            if im.format not in ("PNG","JPEG"): raise ValueError("Only PNG and JPEG are allowed")
            if im.width<1 or im.height<1 or im.width>12000 or im.height>12000: raise ValueError("Invalid image dimensions")
            im.verify()
        with Image.open(BytesIO(image_bytes)) as im:
            im.load(); fixed=ImageOps.exif_transpose(im).convert("RGBA")
            out=BytesIO(); fixed.save(out,format="PNG",optimize=True)
            return out.getvalue()
    except ValueError: raise
    except (UnidentifiedImageError,OSError,SyntaxError) as e: raise ValueError("Corrupted image") from e
def new_document_id(): return str(uuid4())

def validate_png(data):
    if not isinstance(data,bytes): raise ValueError("PNG payload must be bytes")
    try:
        with Image.open(BytesIO(data)) as im:
            if im.format!="PNG": raise ValueError("Expected PNG")
            im.verify()
        with Image.open(BytesIO(data)) as im: im.load()
    except ValueError: raise
    except Exception as e: raise ValueError("Invalid PNG") from e
    return data
