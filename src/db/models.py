"""
SQLAlchemy models for JobSeeker AI database.
Defines the schema for storing job postings and related data.
"""

from sqlalchemy import Column, String, Text, Date, Boolean, DateTime, Float, Integer
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime
import json

Base = declarative_base()


class Job(Base):
    """
    Job posting model with hash-based deduplication.
    
    The job_hash (SHA256) is the primary key and is computed from:
    normalized(company + title + location + url)
    """
    __tablename__ = 'jobs'

    # Primary key - SHA256 hash for deduplication
    job_hash = Column(String(64), primary_key=True, nullable=False)
    
    # Core job information
    company = Column(String(255), nullable=False, index=True)
    title = Column(String(255), nullable=False, index=True)
    location = Column(String(255), nullable=False)
    url = Column(Text, nullable=False)
    description = Column(Text, nullable=True)
    
    # Metadata
    source = Column(String(50), nullable=False)  # e.g., 'Indeed', 'LinkedIn'
    date_posted = Column(Date, nullable=True)
    date_scraped = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Skills and keywords (stored as JSON string)
    skills = Column(Text, nullable=True)  # JSON array: ["Python", "SQL", ...]
    
    # Resume and application tracking
    resume_path = Column(String(500), nullable=True)
    applied = Column(Boolean, default=False, nullable=False)
    application_date = Column(DateTime, nullable=True)
    
    # AI filtering scores
    relevance_score = Column(Float, nullable=True)  # 0.0 to 1.0
    keyword_match_count = Column(Integer, nullable=True)
    
    # Additional fields
    salary_range = Column(String(100), nullable=True)
    job_type = Column(String(50), nullable=True)  # 'Full-time', 'Contract', etc.
    notes = Column(Text, nullable=True)
    
    def __repr__(self):
        return f"<Job(hash='{self.job_hash[:8]}...', title='{self.title}', company='{self.company}')>"
    
    def to_dict(self):
        """Convert job to dictionary representation."""
        return {
            'job_hash': self.job_hash,
            'company': self.company,
            'title': self.title,
            'location': self.location,
            'url': self.url,
            'description': self.description,
            'source': self.source,
            'date_posted': self.date_posted.isoformat() if self.date_posted else None,
            'date_scraped': self.date_scraped.isoformat() if self.date_scraped else None,
            'skills': json.loads(self.skills) if self.skills else [],
            'resume_path': self.resume_path,
            'applied': self.applied,
            'application_date': self.application_date.isoformat() if self.application_date else None,
            'relevance_score': self.relevance_score,
            'keyword_match_count': self.keyword_match_count,
            'salary_range': self.salary_range,
            'job_type': self.job_type,
            'notes': self.notes
        }
    
    @staticmethod
    def from_dict(data: dict) -> 'Job':
        """Create Job instance from dictionary."""
        job = Job()
        
        # Required fields
        job.job_hash = data['job_hash']
        job.company = data['company']
        job.title = data['title']
        job.location = data['location']
        job.url = data['url']
        job.source = data['source']
        
        # Optional fields
        job.description = data.get('description')
        
        # Handle date fields (can be date objects, datetime objects, or ISO strings)
        date_posted = data.get('date_posted')
        if isinstance(date_posted, str):
            job.date_posted = datetime.fromisoformat(date_posted).date()
        elif isinstance(date_posted, datetime):
            job.date_posted = date_posted.date()
        else:
            job.date_posted = date_posted
        
        date_scraped = data.get('date_scraped', datetime.utcnow())
        if isinstance(date_scraped, str):
            job.date_scraped = datetime.fromisoformat(date_scraped)
        else:
            job.date_scraped = date_scraped
        
        # Handle skills as JSON
        skills = data.get('skills', [])
        if isinstance(skills, list):
            job.skills = json.dumps(skills)
        else:
            job.skills = skills
        
        job.resume_path = data.get('resume_path')
        job.applied = data.get('applied', False)
        job.application_date = data.get('application_date')
        job.relevance_score = data.get('relevance_score')
        job.keyword_match_count = data.get('keyword_match_count')
        job.salary_range = data.get('salary_range')
        job.job_type = data.get('job_type')
        job.notes = data.get('notes')
        
        return job