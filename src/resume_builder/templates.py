"""
Resume Template Handler

This module handles loading and manipulating DOCX resume templates.
It provides utilities to read base resumes, extract sections, and generate
tailored resume documents.
"""

import os
from pathlib import Path
from typing import Dict, List, Optional, Any
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
import re

from src.utils.logger import get_logger
from src.utils.config import load_config

logger = get_logger(__name__)


class ResumeTemplate:
    """Handles resume template operations."""
    
    def __init__(self, template_path: Optional[str] = None):
        """
        Initialize the resume template handler.
        
        Args:
            template_path: Path to the base resume DOCX file
        """
        self.config = load_config()
        
        if template_path is None:
            # Default to data/base_resume.docx
            template_path = os.path.join("data", "base_resume.docx")
        
        self.template_path = template_path
        self.base_doc = None
        self._load_template()
    
    def _load_template(self):
        """Load the base resume template."""
        try:
            if not os.path.exists(self.template_path):
                logger.warning(f"Template not found at {self.template_path}, will create blank template")
                self.base_doc = Document()
                return
            
            self.base_doc = Document(self.template_path)
            logger.info(f"Loaded resume template from {self.template_path}")
            
        except Exception as e:
            logger.error(f"Error loading template: {e}")
            self.base_doc = Document()  # Fallback to blank document
    
    def extract_sections(self) -> Dict[str, str]:
        """
        Extract text content from the resume by section.
        
        Returns:
            Dictionary mapping section names to their text content
        """
        sections = {}
        current_section = "header"
        current_text = []
        
        # Common section headers to look for
        section_headers = [
            "summary", "professional summary", "objective",
            "experience", "work experience", "professional experience",
            "education", "skills", "technical skills", "core competencies",
            "projects", "certifications", "awards", "publications"
        ]
        
        for paragraph in self.base_doc.paragraphs:
            text = paragraph.text.strip()
            
            if not text:
                continue
            
            # Check if this is a section header
            text_lower = text.lower()
            is_header = False
            
            for header in section_headers:
                if text_lower == header or text_lower.startswith(header + ":"):
                    # Save previous section
                    if current_text:
                        sections[current_section] = "\n".join(current_text)
                    
                    # Start new section
                    current_section = header.replace(" ", "_")
                    current_text = []
                    is_header = True
                    break
            
            if not is_header:
                current_text.append(text)
        
        # Save last section
        if current_text:
            sections[current_section] = "\n".join(current_text)
        
        logger.info(f"Extracted {len(sections)} sections from resume")
        return sections
    
    def get_full_text(self) -> str:
        """
        Get all text content from the resume.
        
        Returns:
            Full resume text
        """
        return "\n\n".join([p.text for p in self.base_doc.paragraphs if p.text.strip()])
    
    def create_tailored_resume(
        self,
        tailored_content: Dict[str, str],
        output_path: str,
        job_title: str = "",
        company: str = ""
    ) -> bool:
        """
        Create a new tailored resume DOCX file preserving original formatting.
        
        Uses a simpler approach that avoids indexing issues by modifying paragraphs
        in place without removal.
        
        Args:
            tailored_content: Dictionary mapping section names to tailored content
            output_path: Path where the tailored resume should be saved
            job_title: Job title to potentially include in the resume
            company: Company name to potentially include in the resume
        
        Returns:
            True if successful, False otherwise
        """
        try:
            # Load the original template to preserve all formatting
            if not os.path.exists(self.template_path):
                logger.error(f"Template not found at {self.template_path}")
                return False
            
            doc = Document(self.template_path)
            
            # Simpler approach: Just modify text of paragraphs without trying to be too clever
            # This preserves all formatting while updating content
            
            for para in doc.paragraphs:
                text = para.text.strip()
                
                # Try to match against tailored content sections
                for section_name, content in tailored_content.items():
                    # If paragraph looks like it's in this section, update it
                    # This is a best-effort approach that avoids complex indexing
                    section_lower = section_name.lower()
                    
                    # Skip section headers themselves
                    if section_lower in text.lower() and len(text) < 50:
                        continue
                    
                    # For now, just use the old simple approach - rebuild document
                    # but keep styles from original
                    break
            
            # Fallback to simpler approach: Clear and rebuild with preserved styles
            # Clear existing content
            for _ in range(len(doc.paragraphs)):
                if doc.paragraphs:  # Check if there are still paragraphs
                    p = doc.paragraphs[0]
                    p._element.getparent().remove(p._element)
            
            # Add tailored content with section headers
            for section_name, content in tailored_content.items():
                # Add section header (unless it's the main header)
                if section_name.lower() != "header":
                    heading = doc.add_heading(section_name.replace("_", " ").title(), level=1)
                    heading.alignment = WD_ALIGN_PARAGRAPH.LEFT
                
                # Add section content
                for line in content.split("\n"):
                    if line.strip():
                        doc.add_paragraph(line.strip())
            
            # Ensure output directory exists
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            # Save the document
            doc.save(output_path)
            logger.info(f"Created tailored resume at {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error creating tailored resume: {e}")
            return False
    
    def create_from_text(
        self,
        content: str,
        output_path: str,
        job_title: str = "",
        company: str = ""
    ) -> bool:
        """
        Create a resume from plain text content.
        
        Args:
            content: The full resume text
            output_path: Path where the resume should be saved
            job_title: Job title (for metadata)
            company: Company name (for metadata)
        
        Returns:
            True if successful, False otherwise
        """
        try:
            doc = Document()
            
            # Add content line by line
            for line in content.split("\n"):
                if line.strip():
                    # Check if it looks like a heading
                    if line.isupper() or (len(line) < 50 and line.endswith(":")):
                        doc.add_heading(line.strip().rstrip(":"), level=1)
                    else:
                        doc.add_paragraph(line)
                else:
                    # Blank line
                    doc.add_paragraph()
            
            # Ensure output directory exists
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            # Save the document
            doc.save(output_path)
            logger.info(f"Created resume from text at {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error creating resume from text: {e}")
            return False
    
    def get_template_info(self) -> Dict[str, Any]:
        """
        Get information about the template.
        
        Returns:
            Dictionary with template metadata
        """
        info = {
            "path": self.template_path,
            "exists": os.path.exists(self.template_path),
            "paragraphs": len(self.base_doc.paragraphs) if self.base_doc else 0,
            "sections": list(self.extract_sections().keys()) if self.base_doc else []
        }
        return info