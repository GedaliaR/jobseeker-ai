"""
Hashing utilities for job deduplication.
Computes unique hashes from job postings to prevent duplicates.
"""

import hashlib
import re
from typing import Dict, Any


def normalize_text(text: str) -> str:
    """
    Normalize text by removing extra whitespace and converting to lowercase.
    
    Args:
        text: Text to normalize
        
    Returns:
        Normalized text
    """
    if not text:
        return ""
    
    # Convert to lowercase
    text = text.lower()
    
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Strip leading/trailing whitespace
    text = text.strip()
    
    return text


def compute_job_hash(job: Dict[str, Any]) -> str:
    """
    Compute a unique SHA256 hash for a job posting.
    
    Uses normalized values of: company + title + location + url
    This helps identify duplicate postings across different sources.
    
    Args:
        job: Dictionary or Job object containing job details
        
    Returns:
        SHA256 hash as hexadecimal string
        
    Example:
        >>> job = {
        ...     'company': 'Acme Corp',
        ...     'title': 'Software Engineer',
        ...     'location': 'Remote',
        ...     'url': 'https://example.com/job/123'
        ... }
        >>> hash_val = compute_job_hash(job)
        >>> len(hash_val)
        64
    """
    # Handle both dict and Job object
    if hasattr(job, 'get'):
        # It's a dict
        company = normalize_text(job.get('company', ''))
        title = normalize_text(job.get('title', ''))
        location = normalize_text(job.get('location', ''))
        url = normalize_text(job.get('url', ''))
    else:
        # It's a Job object
        company = normalize_text(getattr(job, 'company', ''))
        title = normalize_text(getattr(job, 'title', ''))
        location = normalize_text(getattr(job, 'location', ''))
        url = normalize_text(getattr(job, 'url', ''))
    
    # Combine fields into a single string
    combined = f"{company}|{title}|{location}|{url}"
    
    # Compute SHA256 hash
    hash_obj = hashlib.sha256(combined.encode('utf-8'))
    
    return hash_obj.hexdigest()


def compute_resume_hash(job_hash: str, resume_content: str) -> str:
    """
    Compute a unique hash for a tailored resume.
    
    Args:
        job_hash: Hash of the job posting
        resume_content: Content of the tailored resume
        
    Returns:
        SHA256 hash as hexadecimal string
    """
    combined = f"{job_hash}|{resume_content}"
    hash_obj = hashlib.sha256(combined.encode('utf-8'))
    
    return hash_obj.hexdigest()


def is_duplicate(job_hash: str, existing_hashes: set) -> bool:
    """
    Check if a job hash already exists in the collection.
    
    Args:
        job_hash: Hash to check
        existing_hashes: Set of existing job hashes
        
    Returns:
        True if duplicate, False otherwise
    """
    return job_hash in existing_hashes