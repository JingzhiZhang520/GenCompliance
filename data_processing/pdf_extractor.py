"""
PDF Text Extraction
Extracts structured text from regulatory PDF documents while preserving formatting
"""

import logging
from pathlib import Path
from typing import Dict, Any, Optional
import PyPDF2
import pdfplumber
import re

logger = logging.getLogger(__name__)

class PDFExtractor:
    """Extracts text from PDF documents with structure preservation"""
    
    def __init__(self):
        self.supported_formats = ['.pdf']
    
    def extract_text_from_pdf(self, pdf_path: Path) -> Dict[str, Any]:
        """Extract text from PDF with metadata and structure preservation"""
        
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
        if pdf_path.suffix.lower() not in self.supported_formats:
            raise ValueError(f"Unsupported file format: {pdf_path.suffix}")
        
        logger.info(f"Extracting text from PDF: {pdf_path.name}")
        
        # Try pdfplumber first (better for structured documents)
        try:
            return self._extract_with_pdfplumber(pdf_path)
        except Exception as e:
            logger.warning(f"pdfplumber extraction failed: {e}")
            
            # Fallback to PyPDF2
            try:
                return self._extract_with_pypdf2(pdf_path)
            except Exception as e:
                logger.error(f"PyPDF2 extraction also failed: {e}")
                raise
    
    def _extract_with_pdfplumber(self, pdf_path: Path) -> Dict[str, Any]:
        """Extract text using pdfplumber (preserves layout better)"""
        
        extracted_data = {
            'filename': pdf_path.name,
            'total_pages': 0,
            'text': '',
            'pages': [],
            'metadata': {},
            'extraction_method': 'pdfplumber'
        }
        
        with pdfplumber.open(pdf_path) as pdf:
            extracted_data['total_pages'] = len(pdf.pages)
            extracted_data['metadata'] = pdf.metadata or {}
            
            full_text = []
            
            for page_num, page in enumerate(pdf.pages, 1):
                try:
                    # Extract text with layout preservation
                    page_text = page.extract_text()
                    
                    if page_text:
                        # Clean and structure the text
                        cleaned_text = self._clean_page_text(page_text, page_num)
                        
                        # Add page marker
                        page_marker = f"\n\n--- PAGE {page_num} ---\n\n"
                        full_text.append(page_marker + cleaned_text)
                        
                        # Store individual page data
                        extracted_data['pages'].append({
                            'page_number': page_num,
                            'text': cleaned_text,
                            'char_count': len(cleaned_text)
                        })
                    
                except Exception as e:
                    logger.warning(f"Error extracting page {page_num}: {e}")
                    continue
            
            extracted_data['text'] = '\n'.join(full_text)
        
        logger.info(f"Extracted {len(extracted_data['text'])} characters from {extracted_data['total_pages']} pages")
        return extracted_data
    
    def _extract_with_pypdf2(self, pdf_path: Path) -> Dict[str, Any]:
        """Fallback extraction using PyPDF2"""
        
        extracted_data = {
            'filename': pdf_path.name,
            'total_pages': 0,
            'text': '',
            'pages': [],
            'metadata': {},
            'extraction_method': 'PyPDF2'
        }
        
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            extracted_data['total_pages'] = len(pdf_reader.pages)
            extracted_data['metadata'] = pdf_reader.metadata or {}
            
            full_text = []
            
            for page_num, page in enumerate(pdf_reader.pages, 1):
                try:
                    page_text = page.extract_text()
                    
                    if page_text:
                        # Clean and structure the text
                        cleaned_text = self._clean_page_text(page_text, page_num)
                        
                        # Add page marker
                        page_marker = f"\n\n--- PAGE {page_num} ---\n\n"
                        full_text.append(page_marker + cleaned_text)
                        
                        # Store individual page data
                        extracted_data['pages'].append({
                            'page_number': page_num,
                            'text': cleaned_text,
                            'char_count': len(cleaned_text)
                        })
                
                except Exception as e:
                    logger.warning(f"Error extracting page {page_num}: {e}")
                    continue
            
            extracted_data['text'] = '\n'.join(full_text)
        
        logger.info(f"Extracted {len(extracted_data['text'])} characters from {extracted_data['total_pages']} pages")
        return extracted_data
    
    def _clean_page_text(self, text: str, page_num: int) -> str:
        """Clean and structure extracted text"""
        
        if not text:
            return ""
        
        # Remove excessive whitespace but preserve structure
        text = re.sub(r'\n\s*\n\s*\n', '\n\n', text)  # Max 2 consecutive newlines
        text = re.sub(r'[ \t]+', ' ', text)  # Multiple spaces to single space
        text = re.sub(r' \n', '\n', text)  # Remove trailing spaces before newlines
        
        # Fix common PDF extraction issues
        text = re.sub(r'([a-z])([A-Z])', r'\1 \2', text)  # Add space between camelCase
        text = re.sub(r'(\d+)([A-Z][a-z])', r'\1 \2', text)  # Space between number and word
        
        # Preserve section headers (all caps or numbered sections)
        text = re.sub(r'\n([A-Z][A-Z\s]{5,})\n', r'\n\n\1\n\n', text)  # ALL CAPS headers
        text = re.sub(r'\n(\d+\.\d+\s+[A-Z])', r'\n\n\1', text)  # Numbered sections
        
        # Clean up common regulatory document patterns
        text = re.sub(r'§\s*(\d+\.\d+)', r'§ \1', text)  # Fix CFR section formatting
        text = re.sub(r'(\d+)\s*CFR\s*(\d+)', r'\1 CFR \2', text)  # Fix CFR references
        
        return text.strip()
    
    def get_document_info(self, pdf_path: Path) -> Dict[str, Any]:
        """Get basic information about the PDF document"""
        
        try:
            with pdfplumber.open(pdf_path) as pdf:
                return {
                    'filename': pdf_path.name,
                    'file_size': pdf_path.stat().st_size,
                    'total_pages': len(pdf.pages),
                    'metadata': pdf.metadata or {},
                    'created_date': pdf.metadata.get('CreationDate') if pdf.metadata else None,
                    'title': pdf.metadata.get('Title') if pdf.metadata else None,
                    'author': pdf.metadata.get('Author') if pdf.metadata else None
                }
        except Exception as e:
            logger.error(f"Error getting document info: {e}")
            return {
                'filename': pdf_path.name,
                'file_size': pdf_path.stat().st_size,
                'error': str(e)
            }
    
    def validate_pdf(self, pdf_path: Path) -> bool:
        """Validate that PDF can be processed"""
        
        try:
            with pdfplumber.open(pdf_path) as pdf:
                # Check if we can access pages
                if len(pdf.pages) == 0:
                    logger.error("PDF has no pages")
                    return False
                
                # Try to extract text from first page
                first_page_text = pdf.pages[0].extract_text()
                if not first_page_text or len(first_page_text.strip()) < 10:
                    logger.warning("PDF appears to have no extractable text")
                    return False
                
                return True
                
        except Exception as e:
            logger.error(f"PDF validation failed: {e}")
            return False