"""
Test to verify that generated resumes are actually tailored to specific jobs.

This reads a generated resume and checks that it contains job-specific content.
"""

import sys
from pathlib import Path
import os

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from docx import Document
from src.db.database import Database
import yaml


def test_resume_is_tailored():
    """Test that generated resumes contain job-specific content."""
    
    # Load config
    with open('config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    # Get database
    db = Database(config)
    
    # Get a scored job
    jobs = db.search_jobs(min_relevance=0.4)
    if not jobs:
        jobs = db.search_jobs(min_relevance=0.0)
    
    if not jobs:
        print("❌ No scored jobs in database to test against")
        return False
    
    job = jobs[0]
    print(f"\n Testing resume for: {job.title} at {job.company}")
    print(f"  Job description preview: {job.description[:150]}...")
    
    # Find matching resume file
    company_slug = job.company.replace(' ', '_').replace('&', 'and')
    title_slug = job.title.replace(' ', '_')[:50]
    
    resume_dir = 'data/resumes'
    matching_files = []
    
    for filename in os.listdir(resume_dir):
        if filename.endswith('.docx') and not filename.startswith('test'):
            if company_slug.lower() in filename.lower() or title_slug.lower() in filename.lower():
                matching_files.append(os.path.join(resume_dir, filename))
    
    if not matching_files:
        print(f"❌ No resume file found matching: {company_slug} or {title_slug}")
        return False
    
    # Get most recent matching file
    resume_path = max(matching_files, key=os.path.getmtime)
    print(f"\n✓ Found resume: {os.path.basename(resume_path)}")
    
    # Read resume content
    try:
        doc = Document(resume_path)
        resume_text = '\n'.join([para.text for para in doc.paragraphs])
        print(f"\n✓ Resume length: {len(resume_text)} characters")
        
        # Check if resume contains job-specific keywords
        job_keywords = []
        description_words = job.description.lower().split()
        
        # Extract potential keywords (words longer than 4 chars, not too common)
        common_words = {'with', 'that', 'this', 'have', 'from', 'will', 'your', 'about', 'work', 'team', 'company'}
        for word in description_words:
            clean_word = word.strip('.,!?;:()[]{}\"\'')
            if len(clean_word) > 4 and clean_word not in common_words:
                if clean_word not in job_keywords:
                    job_keywords.append(clean_word)
                if len(job_keywords) >= 20:  # Get first 20 keywords
                    break
        
        # Check how many keywords appear in resume
        matches = []
        for keyword in job_keywords[:20]:
            if keyword in resume_text.lower():
                matches.append(keyword)
        
        match_ratio = len(matches) / len(job_keywords) if job_keywords else 0
        
        print(f"\n✓ Job keywords found in resume: {len(matches)}/{len(job_keywords)} ({match_ratio*100:.1f}%)")
        print(f"  Matched keywords: {', '.join(matches[:10])}")
        
        # Load base resume for comparison
        base_doc = Document(config.get('resume', {}).get('base_resume', 'data/base_resume.docx'))
        base_text = '\n'.join([para.text for para in base_doc.paragraphs])
        
        # Check if generated resume is different from base
        if resume_text.strip() == base_text.strip():
            print("\n❌ Generated resume is IDENTICAL to base resume - not tailored!")
            return False
        
        # Calculate similarity (rough check)
        common_chars = sum(1 for a, b in zip(resume_text, base_text) if a == b)
        similarity = common_chars / max(len(resume_text), len(base_text))
        
        print(f"\n✓ Resume similarity to base: {similarity*100:.1f}%")
        
        if similarity > 0.95:
            print("⚠️  WARNING: Resume is very similar to base (> 95%) - minimal tailoring")
            return False
        
        if match_ratio > 0.1:  # At least 10% of keywords
            print(f"\n✅ SUCCESS: Resume appears to be tailored (contains {match_ratio*100:.1f}% of job keywords)")
            return True
        else:
            print(f"\n⚠️  WARNING: Resume contains few job keywords ({match_ratio*100:.1f}%) - may not be well-tailored")
            return False
        
    except Exception as e:
        print(f"\n❌ Error reading resume: {e}")
        return False


if __name__ == '__main__':
    success = test_resume_is_tailored()
    sys.exit(0 if success else 1)
