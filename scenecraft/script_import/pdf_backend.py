"""Locate PyMuPDF under its current name (``pymupdf``) or its legacy one (``fitz``)."""


def load_pymupdf():
    """Return the PyMuPDF module, or None when it is not installed."""
    try:
        import pymupdf

        return pymupdf
    except ImportError:
        pass
    try:
        import fitz

        return fitz
    except ImportError:
        return None
