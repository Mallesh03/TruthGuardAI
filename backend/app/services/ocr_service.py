import logging
from io import BytesIO

logger = logging.getLogger(__name__)

try:
    import easyocr
except ImportError:
    easyocr = None

# Fallback to pytesseract if easyocr is not installed
try:
    import pytesseract
    from PIL import Image
except ImportError:
    pytesseract = None
    Image = None


class OCRService:
    def __init__(self) -> None:
        self._reader = None
        if easyocr is not None:
            try:
                self._reader = easyocr.Reader(["en"], gpu=False, verbose=False)
                logger.info("EasyOCR reader initialized successfully")
            except Exception as exc:
                logger.warning("EasyOCR initialization failed, will try pytesseract: %s", exc)
                self._reader = None

    def extract_text(self, file_bytes: bytes) -> str:
        if not file_bytes:
            raise ValueError("file_bytes cannot be empty")

        # Try EasyOCR first (no external binary needed)
        if self._reader is not None:
            results = self._reader.readtext(file_bytes, detail=0)
            text = " ".join(results).strip()
            logger.info("EasyOCR extracted %d chars", len(text))
            return text

        # Fallback to pytesseract
        if pytesseract is not None and Image is not None:
            image = Image.open(BytesIO(file_bytes))
            text = pytesseract.image_to_string(image).strip()
            logger.info("Pytesseract extracted %d chars", len(text))
            return text

        raise RuntimeError(
            "No OCR engine available. Install easyocr (recommended) or pytesseract + Tesseract binary."
        )
