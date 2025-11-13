"""
AI-Powered Resume Generator

This module uses OpenAI to tailor resumes to specific job descriptions.
It analyzes job requirements and customizes resume sections to highlight
the most relevant experience, skills, and achievements.
"""

import os
import re
import json
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from openai import OpenAI
import httpx
import warnings

from src.utils.logger import get_logger
from src.utils.config import load_config
from src.resume_builder.templates import ResumeTemplate
from src.db.models import Job

logger = get_logger(__name__)

# Suppress SSL warnings
warnings.filterwarnings('ignore', message='.*urllib3.*')


class ResumeGenerator:
    """Generates tailored resumes using AI."""
    
    def __init__(self, template_path: Optional[str] = None):
        """
        Initialize the resume generator.
        
        Args:
            template_path: Path to the base resume DOCX file
        """
        self.config = load_config()
        self.template = ResumeTemplate(template_path)
        
        # Initialize OpenAI client with SSL bypass
        api_key = self.config.get("openai", {}).get("api_key")
        if not api_key or api_key == "YOUR_API_KEY_HERE":
            raise ValueError("OpenAI API key not configured in config.yaml")
        
        # Create httpx client with SSL verification disabled
        http_client = httpx.Client(verify=False)
        self.client = OpenAI(api_key=api_key, http_client=http_client)
        
        self.model = self.config.get("openai", {}).get("model", "gpt-4o-mini")
        self.max_tokens = self.config.get("openai", {}).get("max_tokens", 2000)
        
        # Statistics
        self.total_cost = 0.0
        self.resumes_generated = 0
        
        logger.info(f"ResumeGenerator initialized with model: {self.model}")
    
    def generate_tailored_resume(
        self,
        job: Job,
        output_dir: str = "data/resumes"
    ) -> Optional[str]:
        """
        Generate a tailored resume for a specific job.
        
        Args:
            job: Job object containing job details
            output_dir: Directory to save the generated resume
        
        Returns:
            Path to the generated resume file, or None if failed
        """
        try:
            logger.info(f"Generating tailored resume for job: {job.title} at {job.company}")
            
            # Extract base resume content
            base_sections = self.template.extract_sections()
            base_text = self.template.get_full_text()
            
            # Generate tailored sections using AI
            tailored_sections = self._tailor_sections(
                base_sections=base_sections,
                base_text=base_text,
                job=job
            )
            
            if not tailored_sections:
                logger.error("Failed to generate tailored content")
                return None
            
            # Create output filename
            safe_title = re.sub(r'[^\w\s-]', '', job.title).strip().replace(' ', '_')
            safe_company = re.sub(r'[^\w\s-]', '', job.company).strip().replace(' ', '_')
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{safe_company}_{safe_title}_{timestamp}.docx"
            output_path = os.path.join(output_dir, filename)
            
            # Create the tailored resume document
            success = self.template.create_tailored_resume(
                tailored_content=tailored_sections,
                output_path=output_path,
                job_title=job.title,
                company=job.company
            )
            
            if success:
                self.resumes_generated += 1
                logger.info(f"Successfully generated resume: {output_path}")
                return output_path
            else:
                return None
            
        except Exception as e:
            logger.error(f"Error generating tailored resume: {e}")
            return None
    
    def _tailor_sections(
        self,
        base_sections: Dict[str, str],
        base_text: str,
        job: Job
    ) -> Optional[Dict[str, str]]:
        """
        Use AI to tailor resume sections to the job.
        
        Args:
            base_sections: Dictionary of base resume sections
            base_text: Full text of base resume
            job: Job object with job details
        
        Returns:
            Dictionary of tailored sections, or None if failed
        """
        try:
            prompt = self._build_tailoring_prompt(base_text, job)
            
            logger.info("Requesting AI to tailor resume sections...")
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert resume writer who tailors resumes to specific job descriptions. You MUST maintain complete truthfulness and NEVER fabricate technical skills, programming languages, frameworks, tools, or specific experience. You may only rephrase and emphasize existing qualifications to highlight relevance. Think of yourself as an honest editor, not an embellisher."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                max_tokens=self.max_tokens,
                temperature=0.5  # Lower temperature for more conservative, truthful output
            )
            
            # Track cost
            usage = response.usage
            input_cost = (usage.prompt_tokens / 1_000_000) * 0.15  # gpt-4o-mini input
            output_cost = (usage.completion_tokens / 1_000_000) * 0.60  # gpt-4o-mini output
            total_cost = input_cost + output_cost
            self.total_cost += total_cost
            
            logger.info(f"API call completed. Tokens: {usage.total_tokens}, Cost: ${total_cost:.4f}")
            
            # Parse the response
            content = response.choices[0].message.content
            logger.debug(f"AI Response preview (first 500 chars): {content[:500]}")
            
            tailored_sections = self._parse_tailored_response(content, base_sections)
            
            # Log which sections were successfully parsed
            parsed_sections = [k for k in tailored_sections if tailored_sections[k] != base_sections.get(k)]
            if parsed_sections:
                logger.info(f"Successfully tailored sections: {', '.join(parsed_sections)}")
            else:
                logger.warning("No sections were tailored - AI response may not match expected format")
            
            return tailored_sections
            
        except Exception as e:
            logger.error(f"Error tailoring sections: {e}")
            return None
    
    def _build_tailoring_prompt(self, base_resume: str, job: Job) -> str:
        """
        Build the prompt for AI resume tailoring.
        
        Args:
            base_resume: Full text of the base resume
            job: Job object with job details
        
        Returns:
            Prompt string
        """
        prompt = f"""I need you to tailor a resume for a specific job opening. Your task is to:

1. Analyze the job description and identify key requirements
2. Rewrite the resume sections to highlight the most relevant skills and experiences
3. **CRITICAL RULE**: NEVER invent, add, or claim technical skills, programming languages, frameworks, tools, or specific project experience that are NOT in the original resume
4. You MAY rephrase and emphasize existing experience to align with job requirements
5. You MAY adjust soft skill descriptors (e.g., "team player", "detail-oriented") to match job language
6. Use keywords from the job description ONLY when they genuinely match existing skills
7. Keep the same overall structure and formatting style

**WHAT YOU MUST NOT DO:**
- ❌ Add programming languages not in the original resume (e.g., if resume has Java, don't add Python)
- ❌ Claim experience with frameworks/tools not mentioned in original (e.g., don't add React if not there)
- ❌ Invent specific projects or technical accomplishments
- ❌ Exaggerate years of experience with specific technologies
- ❌ Add certifications or education not actually earned

**WHAT YOU CAN DO:**
- ✓ Rephrase existing bullet points to emphasize relevance to this job
- ✓ Reorder skills to prioritize the most relevant ones for this position
- ✓ Adjust professional summary to highlight applicable experience
- ✓ Use job-specific terminology for soft skills and work style descriptions
- ✓ Emphasize relevant projects from the original resume

**Job Details:**
- Title: {job.title}
- Company: {job.company}
- Location: {job.location}

**Job Description:**
{job.description[:2000]}  # Truncate to 2000 chars to save tokens

**Base Resume:**
{base_resume}

**Instructions:**
You MUST format your response EXACTLY as follows, with each section clearly labeled:

HEADER:
[Contact information and name - keep EXACTLY from original]

SUMMARY:
[Write 2-3 sentences tailored professional summary highlighting EXISTING relevant experience for this role - DO NOT invent experience]

SKILLS:
[List ONLY skills from the original resume, organized by category and ordered by relevance to this position - DO NOT add new technical skills]

EXPERIENCE:
[Work experience section with bullet points REPHRASED to emphasize achievements relevant to this job - DO NOT invent new roles or projects]

EDUCATION:
[Education section - keep EXACTLY from original]

PROJECTS:
[Relevant projects if applicable - ONLY include projects from original resume]

CRITICAL: Start each section with its label (HEADER:, SUMMARY:, etc.) on its own line. Do NOT use markdown formatting, bullet points, or other formatting symbols in the section labels. Just use the exact labels shown above."""
        
        return prompt
    
    def _parse_tailored_response(
        self,
        content: str,
        base_sections: Dict[str, str]
    ) -> Dict[str, str]:
        """
        Parse the AI response into structured sections.
        
        Args:
            content: AI response text
            base_sections: Original resume sections (for fallback)
        
        Returns:
            Dictionary of tailored sections
        """
        sections = {}
        current_section = None
        current_content = []
        
        # Section headers to look for in the response
        section_patterns = {
            r'^HEADER:': 'header',
            r'^SUMMARY:': 'summary',
            r'^PROFESSIONAL SUMMARY:': 'summary',
            r'^EXPERIENCE:': 'experience',
            r'^WORK EXPERIENCE:': 'experience',
            r'^SKILLS:': 'skills',
            r'^TECHNICAL SKILLS:': 'skills',
            r'^EDUCATION:': 'education',
            r'^PROJECTS:': 'projects',
            r'^CERTIFICATIONS:': 'certifications'
        }
        
        lines = content.split('\n')
        
        for line in lines:
            line_stripped = line.strip()
            
            # Check if this line is a section header
            is_header = False
            for pattern, section_name in section_patterns.items():
                if re.match(pattern, line_stripped, re.IGNORECASE):
                    # Save previous section
                    if current_section and current_content:
                        sections[current_section] = '\n'.join(current_content).strip()
                    
                    # Start new section
                    current_section = section_name
                    current_content = []
                    is_header = True
                    break
            
            if not is_header and current_section:
                if line_stripped:  # Skip empty lines
                    current_content.append(line_stripped)
        
        # Save last section
        if current_section and current_content:
            sections[current_section] = '\n'.join(current_content).strip()
        
        # Fallback to base sections if any section is missing
        for key in base_sections:
            if key not in sections:
                sections[key] = base_sections[key]
                logger.warning(f"Section '{key}' not found in AI response, using base content")
        
        return sections
    
    def get_statistics(self) -> Dict:
        """
        Get statistics about resume generation.
        
        Returns:
            Dictionary with statistics
        """
        return {
            "resumes_generated": self.resumes_generated,
            "total_cost": round(self.total_cost, 4),
            "avg_cost_per_resume": round(self.total_cost / max(1, self.resumes_generated), 4)
        }
    
    def generate_batch(
        self,
        jobs: List[Job],
        output_dir: str = "data/resumes"
    ) -> Dict[str, str]:
        """
        Generate tailored resumes for multiple jobs.
        
        Args:
            jobs: List of Job objects
            output_dir: Directory to save resumes
        
        Returns:
            Dictionary mapping job hashes to resume file paths
        """
        results = {}
        
        for i, job in enumerate(jobs, 1):
            logger.info(f"Processing job {i}/{len(jobs)}: {job.title} at {job.company}")
            
            resume_path = self.generate_tailored_resume(job, output_dir)
            if resume_path:
                results[job.job_hash] = resume_path
            else:
                logger.warning(f"Failed to generate resume for job {job.job_hash}")
        
        stats = self.get_statistics()
        logger.info(f"Batch complete: {stats['resumes_generated']}/{len(jobs)} resumes generated")
        logger.info(f"Total cost: ${stats['total_cost']}")
        
        return results