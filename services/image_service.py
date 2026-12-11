import io
import PIL
from PIL import Image

# Configurable Limits
MAX_IMAGE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB
ALLOWED_MIME_TYPES = {'image/jpeg', 'image/png', 'image/webp'}
ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}
MIN_DIMENSION = 50
MAX_DIMENSION = 8000

class ImageProcessingError(ValueError):
    """Custom exception for image processing and validation errors."""
    pass

def detect_image_mime(header: bytes) -> str | None:
    """Detects MIME type from binary magic bytes."""
    if len(header) < 12:
        return None
        
    if header.startswith(b'\xff\xd8\xff'):
        return 'image/jpeg'
    if header.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'image/png'
    if header.startswith(b'RIFF') and header[8:12] == b'WEBP':
        return 'image/webp'
    return None

def validate_image_bytes(image_bytes: bytes, filename: str = "notes.jpg") -> dict:
    """
    Validates image file size, magic bytes signature, format, and dimensions.
    
    Returns:
        dict: {
            'mime_type': str,
            'format': str,
            'width': int,
            'height': int,
            'size_bytes': int,
            'filename': str
        }
    """
    if not image_bytes or len(image_bytes) == 0:
        raise ImageProcessingError("The uploaded image file is empty (0 bytes).")
        
    if len(image_bytes) > MAX_IMAGE_SIZE_BYTES:
        size_mb = round(len(image_bytes) / (1024 * 1024), 1)
        limit_mb = round(MAX_IMAGE_SIZE_BYTES / (1024 * 1024), 1)
        raise ImageProcessingError(f"Image file size ({size_mb} MB) exceeds the maximum allowed limit of {limit_mb} MB.")
        
    mime_type = detect_image_mime(image_bytes[:16])
    if not mime_type or mime_type not in ALLOWED_MIME_TYPES:
        raise ImageProcessingError(
            "Unsupported or invalid image format. Please upload a valid JPG, PNG, or WEBP image."
        )
        
    try:
        with Image.open(io.BytesIO(image_bytes)) as img:
            width, height = img.size
            img_format = img.format
            
            if width < MIN_DIMENSION or height < MIN_DIMENSION:
                raise ImageProcessingError(
                    f"Image resolution ({width}x{height}) is too small. Please upload a legible image of study notes or textbook pages."
                )
                
            if width > MAX_DIMENSION or height > MAX_DIMENSION:
                raise ImageProcessingError(
                    f"Image resolution ({width}x{height}) exceeds maximum supported limits ({MAX_DIMENSION}x{MAX_DIMENSION})."
                )
                
            return {
                'mime_type': mime_type,
                'format': img_format,
                'width': width,
                'height': height,
                'size_bytes': len(image_bytes),
                'filename': filename
            }
    except ImageProcessingError:
        raise
    except Exception as e:
        raise ImageProcessingError(f"Corrupted or unreadable image file: {str(e)}")
