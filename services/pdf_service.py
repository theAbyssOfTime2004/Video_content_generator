"""
PDF Processing Service
Handles PDF text extraction and preprocessing
"""
import re
from typing import List, Optional
from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter

from config import settings, Constants
from utils.logger import get_logger
from utils.exceptions import PDFProcessingError
from utils.validation import validate_pdf

logger = get_logger(__name__)


class PDFService:
    """Service for PDF processing operations"""

    def __init__(self, max_pages: Optional[int] = None):
        """
        Initialize PDF service

        Args:
            max_pages: Maximum number of pages to process (default from config)
        """
        self.max_pages = max_pages or (settings.max_pdf_pages if settings else 10)
        logger.info(f"PDFService initialized with max_pages={self.max_pages}")

    def extract_text(self, pdf_path: str, max_pages: Optional[int] = None) -> str:
        """
        Extract text from PDF file

        Args:
            pdf_path: Path to PDF file
            max_pages: Override default max pages

        Returns:
            Extracted text from PDF

        Raises:
            PDFProcessingError: If extraction fails
        """
        try:
            # Validate PDF first
            validate_pdf(pdf_path)

            max_pages = max_pages or self.max_pages

            logger.info(f"Extracting text from PDF: {pdf_path} (max {max_pages} pages)")

            # Load PDF
            loader = PyPDFLoader(pdf_path)
            pages = loader.load()

            # Limit to max pages
            pages = pages[:max_pages]

            if not pages:
                raise PDFProcessingError(
                    "No pages could be extracted from PDF",
                    {"pdf_path": pdf_path}
                )

            # Combine text from all pages
            combined_text = ' '.join(page.page_content for page in pages)

            logger.info(f"Extracted {len(pages)} pages, {len(combined_text)} characters")

            return combined_text

        except PDFProcessingError:
            raise
        except Exception as e:
            raise PDFProcessingError(
                f"Failed to extract text from PDF: {str(e)}",
                {"pdf_path": pdf_path, "error": str(e)}
            )

    def preprocess_text(self, text: str) -> str:
        """
        Preprocess extracted text (clean, normalize)

        Args:
            text: Raw extracted text

        Returns:
            Preprocessed text
        """
        logger.debug("Preprocessing text")

        # Convert to lowercase
        text = text.lower()

        # Normalize whitespace
        text = ' '.join(text.split())

        # Remove special characters (keep alphanumeric and spaces)
        text = re.sub(r'[^\w\s]', '', text)

        # Remove extra whitespace again
        text = ' '.join(text.split())

        logger.debug(f"Preprocessed text length: {len(text)} characters")

        return text

    def chunk_text(
        self,
        text: str,
        chunk_size: int = 1000,
        chunk_overlap: int = 200
    ) -> List[str]:
        """
        Split text into chunks for processing

        Args:
            text: Input text
            chunk_size: Size of each chunk
            chunk_overlap: Overlap between chunks

        Returns:
            List of text chunks
        """
        logger.debug(f"Chunking text (size={chunk_size}, overlap={chunk_overlap})")

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
        )

        chunks = splitter.split_text(text)

        logger.info(f"Split text into {len(chunks)} chunks")

        return chunks

    def process_pdf(
        self,
        pdf_path: str,
        preprocess: bool = True,
        max_pages: Optional[int] = None
    ) -> str:
        """
        Complete PDF processing pipeline

        Args:
            pdf_path: Path to PDF file
            preprocess: Whether to preprocess text
            max_pages: Override default max pages

        Returns:
            Processed text

        Raises:
            PDFProcessingError: If processing fails
        """
        logger.info(f"Processing PDF: {pdf_path}")

        try:
            # Extract text
            text = self.extract_text(pdf_path, max_pages)

            # Preprocess if requested
            if preprocess:
                text = self.preprocess_text(text)

            logger.info(f"PDF processing completed: {len(text)} characters")

            return text

        except Exception as e:
            raise PDFProcessingError(
                f"PDF processing failed: {str(e)}",
                {"pdf_path": pdf_path}
            )


__all__ = ["PDFService"]
