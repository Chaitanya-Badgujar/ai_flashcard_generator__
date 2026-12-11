import io
import re
import pypdf

# Configurable Limits
MAX_PDF_SIZE_BYTES = 15 * 1024 * 1024  # 15 MB
MAX_PDF_PAGES = 50                     # 50 Pages
MAX_EXTRACTED_CHARS = 60000            # 60,000 characters for LLM context

class PDFProcessingError(ValueError):
    """Custom exception for PDF processing errors."""
    pass

def validate_pdf_bytes(pdf_bytes: bytes, filename: str = "document.pdf") -> None:
    """
    Validates file size and true PDF header signature (magic bytes).
    """
    if not pdf_bytes or len(pdf_bytes) == 0:
        raise PDFProcessingError("The uploaded PDF file is empty (0 bytes).")
        
    if len(pdf_bytes) > MAX_PDF_SIZE_BYTES:
        size_mb = round(len(pdf_bytes) / (1024 * 1024), 1)
        limit_mb = round(MAX_PDF_SIZE_BYTES / (1024 * 1024), 1)
        raise PDFProcessingError(f"PDF file size ({size_mb} MB) exceeds the maximum allowed limit of {limit_mb} MB.")
        
    # Check PDF magic bytes (%PDF-)
    if not pdf_bytes.startswith(b'%PDF-'):
        raise PDFProcessingError("Invalid file content: The uploaded file does not have a valid PDF header signature.")

def extract_pdf_content(pdf_bytes: bytes, filename: str = "document.pdf") -> dict:
    """
    Parses a PDF from raw bytes, validates encryption and page limits,
    extracts formatted multi-page text, and detects scanned/image PDFs.
    
    Returns:
        dict: {
            'is_scanned': bool,
            'page_count': int,
            'text': str,
            'char_count': int,
            'filename': str
        }
    """
    validate_pdf_bytes(pdf_bytes, filename)
    
    try:
        reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
    except Exception as e:
        raise PDFProcessingError(f"Corrupted or unreadable PDF: {str(e)}")
        
    # Check encryption
    if reader.is_encrypted:
        try:
            decrypted = reader.decrypt('')
            if decrypted == 0:
                raise PDFProcessingError("This PDF is password-protected. Please remove the password and re-upload.")
        except Exception:
            raise PDFProcessingError("This PDF is password-protected and cannot be read.")
            
    total_pages = len(reader.pages)
    if total_pages == 0:
        raise PDFProcessingError("The PDF document contains no pages.")
        
    if total_pages > MAX_PDF_PAGES:
        raise PDFProcessingError(
            f"The document contains {total_pages} pages, which exceeds our maximum limit of {MAX_PDF_PAGES} pages. "
            "Please upload a smaller chapter or section."
        )
        
    page_texts = []
    total_raw_chars = 0
    
    for idx, page in enumerate(reader.pages):
        page_num = idx + 1
        try:
            raw_text = page.extract_text() or ''
        except Exception:
            raw_text = ''
            
        # Clean artifacts: normalize whitespace, remove null bytes
        cleaned = re.sub(r'[\x00-\x08\x0b-\x0c\x0e-\x1f]', '', raw_text)
        cleaned = re.sub(r'[ \t]+', ' ', cleaned).strip()
        
        if cleaned:
            total_raw_chars += len(cleaned)
            page_texts.append(f"--- Page {page_num} ---\n{cleaned}\n")
            
    # Detection: Is this a scanned or image-based PDF?
    # If the document has pages but total extracted text is under 80 chars (or < 15 chars per page),
    # it is predominantly scanned pages / images without an embedded text layer.
    avg_chars_per_page = total_raw_chars / max(total_pages, 1)
    is_scanned = (total_raw_chars < 80) or (avg_chars_per_page < 15)
    
    if is_scanned:
        return {
            'is_scanned': True,
            'page_count': total_pages,
            'text': '',
            'char_count': 0,
            'filename': filename
        }
        
    combined_text = "\n".join(page_texts).strip()
    
    # If text exceeds token limits, balance across pages so later pages are not dropped
    if len(combined_text) > MAX_EXTRACTED_CHARS:
        budget_per_page = MAX_EXTRACTED_CHARS // total_pages
        condensed_pages = []
        for p_txt in page_texts:
            if len(p_txt) > budget_per_page:
                condensed_pages.append(p_txt[:budget_per_page] + "\n[...content truncated for length...]\n")
            else:
                condensed_pages.append(p_txt)
        combined_text = "\n".join(condensed_pages).strip()
        
    return {
        'is_scanned': False,
        'page_count': total_pages,
        'text': combined_text,
        'char_count': len(combined_text),
        'filename': filename
    }
