"""
Database manager for JobSeeker AI.
Handles all database operations with hash-based deduplication.
"""

from sqlalchemy import create_engine, or_, and_
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import IntegrityError
from typing import List, Dict, Any, Optional
from datetime import datetime, date
import os
from contextlib import contextmanager

from .models import Base, Job
from ..utils.hash_utils import compute_job_hash
from ..utils.logger import get_logger

logger = get_logger()


class Database:
    """
    Database manager with CRUD operations and deduplication.
    
    Supports both SQLite (local) and PostgreSQL (cloud).
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize database connection.
        
        Args:
            config: Configuration dictionary from config.yaml
        """
        storage_config = config.get('storage', {})
        db_type = storage_config.get('type', 'sqlite')
        
        if db_type == 'sqlite':
            db_path = storage_config.get('db_path', './data/jobs.db')
            # Create directory if it doesn't exist
            os.makedirs(os.path.dirname(db_path), exist_ok=True)
            self.db_url = f'sqlite:///{db_path}'
        elif db_type == 'postgres':
            # PostgreSQL connection string
            user = storage_config.get('user', 'postgres')
            password = storage_config.get('password', '')
            host = storage_config.get('host', 'localhost')
            port = storage_config.get('port', 5432)
            database = storage_config.get('database', 'jobseeker')
            self.db_url = f'postgresql://{user}:{password}@{host}:{port}/{database}'
        else:
            raise ValueError(f"Unsupported database type: {db_type}")
        
        # Create engine and session factory
        self.engine = create_engine(self.db_url, echo=False)
        self.SessionLocal = sessionmaker(bind=self.engine)
        
        # Create tables
        self._create_tables()
        
        logger.info(f"Database initialized: {db_type}")
    
    def _create_tables(self):
        """Create all tables if they don't exist."""
        Base.metadata.create_all(self.engine)
        logger.info("Database tables created/verified")
    
    def close(self):
        """Close database connections and dispose of engine."""
        try:
            self.engine.dispose()
            logger.info("Database connections closed")
        except Exception as e:
            logger.warning(f"Error closing database: {e}")
    
    @contextmanager
    def get_session(self) -> Session:
        """
        Context manager for database sessions.
        
        Usage:
            with db.get_session() as session:
                jobs = session.query(Job).all()
        """
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            session.close()
    
    def add_job(self, job_data: Dict[str, Any]) -> Optional[str]:
        """
        Add a new job to the database with deduplication.
        
        Args:
            job_data: Dictionary containing job information
            
        Returns:
            Job hash if added, None if duplicate
        """
        # Compute hash for deduplication
        job_hash = compute_job_hash(job_data)
        job_data['job_hash'] = job_hash
        
        # Check if job already exists
        if self.job_exists(job_hash):
            logger.debug(f"Job already exists: {job_data.get('title')} at {job_data.get('company')}")
            return None
        
        # Create Job instance
        job = Job.from_dict(job_data)
        
        with self.get_session() as session:
            try:
                session.add(job)
                session.commit()
                logger.info(f"Added job: {job_data.get('title')} at {job_data.get('company')} (hash: {job_hash[:8]}...)")
                return job_hash
            except IntegrityError:
                logger.warning(f"Duplicate job detected during insert: {job_hash[:8]}...")
                return None
    
    def bulk_add_jobs(self, jobs_data: List[Dict[str, Any]]) -> tuple:
        """
        Add multiple jobs to the database efficiently.
        
        Args:
            jobs_data: List of job dictionaries or Job objects
            
        Returns:
            Tuple of (added_count, updated_count, skipped_count)
        """
        added_count = 0
        updated_count = 0
        skipped_count = 0
        
        with self.get_session() as session:
            for job_data in jobs_data:
                # Convert Job object to dict if needed
                if isinstance(job_data, Job):
                    job_dict = job_data.to_dict()
                else:
                    job_dict = job_data
                
                # Compute hash
                job_hash = compute_job_hash(job_dict)
                job_dict['job_hash'] = job_hash
                
                # Check if exists
                existing_job = session.query(Job).filter(Job.job_hash == job_hash).first()
                
                if existing_job:
                    # Check if any fields have changed
                    has_changes = False
                    for key, value in job_dict.items():
                        if key != 'date_scraped':
                            existing_value = getattr(existing_job, key, None)
                            # Normalize skills field for comparison (list vs JSON string)
                            if key == 'skills':
                                if isinstance(value, list):
                                    import json
                                    value_normalized = json.dumps(value)
                                else:
                                    value_normalized = value
                                if existing_value != value_normalized:
                                    has_changes = True
                                    break
                            elif existing_value != value:
                                has_changes = True
                                break
                    
                    if has_changes:
                        # Update existing job (convert lists to JSON strings if needed)
                        for key, value in job_dict.items():
                            if key != 'date_scraped':  # Don't update scrape timestamp
                                # Convert list to JSON string for skills field
                                if key == 'skills' and isinstance(value, list):
                                    import json
                                    value = json.dumps(value)
                                setattr(existing_job, key, value)
                        updated_count += 1
                    else:
                        skipped_count += 1
                else:
                    # Add new job
                    job = Job.from_dict(job_dict)
                    session.add(job)
                    added_count += 1
            
            session.commit()
        
        logger.info(f"Bulk operation: {added_count} added, {updated_count} updated, {skipped_count} skipped")
        return (added_count, updated_count, skipped_count)
    
    def job_exists(self, job_hash: str) -> bool:
        """
        Check if a job with the given hash already exists.
        
        Args:
            job_hash: SHA256 hash of the job
            
        Returns:
            True if job exists, False otherwise
        """
        with self.get_session() as session:
            exists = session.query(Job).filter(Job.job_hash == job_hash).first() is not None
            return exists
    
    def get_job(self, job_hash: str) -> Optional[Job]:
        """
        Retrieve a specific job by hash.
        
        Args:
            job_hash: SHA256 hash of the job
            
        Returns:
            Job object or None if not found
        """
        with self.get_session() as session:
            job = session.query(Job).filter(Job.job_hash == job_hash).first()
            if job:
                session.expunge(job)  # Detach from session so it can be used outside
            return job
    
    def get_all_jobs(self, limit: Optional[int] = None) -> List[Job]:
        """
        Retrieve all jobs from the database.
        
        Args:
            limit: Maximum number of jobs to return
            
        Returns:
            List of Job objects
        """
        with self.get_session() as session:
            query = session.query(Job).order_by(Job.date_scraped.desc())
            if limit:
                query = query.limit(limit)
            jobs = query.all()
            for job in jobs:
                session.expunge(job)  # Detach from session
            return jobs
    
    def get_unapplied_jobs(self) -> List[Job]:
        """Get all jobs that haven't been applied to yet."""
        with self.get_session() as session:
            jobs = session.query(Job).filter(Job.applied == False).order_by(Job.relevance_score.desc()).all()
            for job in jobs:
                session.expunge(job)
            return jobs
    
    def update_job(self, job_hash: str, updates: Dict[str, Any]) -> bool:
        """
        Update a job's fields.
        
        Args:
            job_hash: SHA256 hash of the job
            updates: Dictionary of fields to update
            
        Returns:
            True if updated, False if job not found
        """
        with self.get_session() as session:
            job = session.query(Job).filter(Job.job_hash == job_hash).first()
            if not job:
                logger.warning(f"Job not found for update: {job_hash[:8]}...")
                return False
            
            for key, value in updates.items():
                if hasattr(job, key):
                    setattr(job, key, value)
            
            session.commit()
            logger.info(f"Updated job: {job_hash[:8]}...")
            return True
    
    def mark_as_applied(self, job_hash: str) -> bool:
        """
        Mark a job as applied.
        
        Args:
            job_hash: SHA256 hash of the job
            
        Returns:
            True if marked, False if job not found
        """
        return self.update_job(job_hash, {
            'applied': True,
            'application_date': datetime.utcnow()
        })
    
    def update_resume_path(self, job_hash: str, resume_path: str) -> bool:
        """
        Update the resume path for a job.
        
        Args:
            job_hash: SHA256 hash of the job
            resume_path: Path to the tailored resume
            
        Returns:
            True if updated, False if job not found
        """
        return self.update_job(job_hash, {'resume_path': resume_path})
    
    def search_jobs(
        self,
        keywords: Optional[List[str]] = None,
        company: Optional[str] = None,
        location: Optional[str] = None,
        min_relevance: Optional[float] = None
    ) -> List[Job]:
        """
        Search jobs with various filters.
        
        Args:
            keywords: Search in title and description
            company: Filter by company name
            location: Filter by location
            min_relevance: Minimum relevance score
            
        Returns:
            List of matching Job objects
        """
        with self.get_session() as session:
            query = session.query(Job)
            
            # Keyword search
            if keywords:
                conditions = []
                for keyword in keywords:
                    conditions.append(Job.title.ilike(f'%{keyword}%'))
                    conditions.append(Job.description.ilike(f'%{keyword}%'))
                query = query.filter(or_(*conditions))
            
            # Company filter
            if company:
                query = query.filter(Job.company.ilike(f'%{company}%'))
            
            # Location filter
            if location:
                query = query.filter(Job.location.ilike(f'%{location}%'))
            
            # Relevance filter
            if min_relevance is not None:
                query = query.filter(Job.relevance_score >= min_relevance)
            
            jobs = query.order_by(Job.date_scraped.desc()).all()
            for job in jobs:
                session.expunge(job)
            return jobs
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get database statistics.
        
        Returns:
            Dictionary with various statistics
        """
        with self.get_session() as session:
            from sqlalchemy import func
            
            total_jobs = session.query(Job).count()
            applied_jobs = session.query(Job).filter(Job.applied == True).count()
            unapplied_jobs = total_jobs - applied_jobs
            with_resume = session.query(Job).filter(Job.resume_path != None).count()
            
            # Average scores
            avg_relevance = session.query(func.avg(Job.relevance_score)).scalar() or 0.0
            avg_keyword = session.query(func.avg(Job.keyword_match_count)).scalar() or 0.0
            
            # Jobs by source
            by_source = dict(session.query(
                Job.source,
                func.count(Job.job_hash)
            ).group_by(Job.source).all())
            
            # Get top companies
            top_companies = session.query(
                Job.company,
                func.count(Job.job_hash).label('count')
            ).group_by(Job.company).order_by(func.count(Job.job_hash).desc()).limit(5).all()
            
            return {
                'total_jobs': total_jobs,
                'applied': applied_jobs,
                'unapplied_jobs': unapplied_jobs,
                'with_resume': with_resume,
                'avg_relevance_score': avg_relevance,
                'avg_keyword_matches': avg_keyword,
                'by_source': by_source,
                'top_companies': [{'company': c, 'count': cnt} for c, cnt in top_companies]
            }
    
    def delete_job(self, job_hash: str) -> bool:
        """
        Delete a job from the database.
        
        Args:
            job_hash: SHA256 hash of the job
            
        Returns:
            True if deleted, False if job not found
        """
        with self.get_session() as session:
            job = session.query(Job).filter(Job.job_hash == job_hash).first()
            if not job:
                return False
            
            session.delete(job)
            session.commit()
            logger.info(f"Deleted job: {job_hash[:8]}...")
            return True
    
    def clear_all_jobs(self) -> int:
        """
        Delete all jobs from the database.
        
        Returns:
            Number of jobs deleted
        """
        with self.get_session() as session:
            count = session.query(Job).count()
            session.query(Job).delete()
            session.commit()
            logger.warning(f"Cleared all {count} jobs from database")
            return count