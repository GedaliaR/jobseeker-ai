"""
Base scraper class for all job board scrapers.
Provides common functionality and interface.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from datetime import datetime, date
import time
import re
from ..utils.logger import get_logger

logger = get_logger()


class BaseScraper(ABC):
    """
    Abstract base class for job board scrapers.
    
    All scraper implementations should inherit from this class
    and implement the required methods.
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the scraper.
        
        Args:
            config: Optional configuration dictionary
        """
        self.config = config or {}
        self.max_jobs = self.config.get('scraping', {}).get('max_jobs_per_source', 50)
        self.search_queries = self.config.get('scraping', {}).get('search_queries', ['Software Developer'])
        self.locations = self.config.get('scraping', {}).get('locations', ['Remote'])
        self.source_name = self.get_source_name()
        
    @abstractmethod
    def scrape_jobs(self, query: Optional[str] = None, location: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Scrape jobs from the job board.
        
        Args:
            query: Search query (job title, keywords)
            location: Location filter
            
        Returns:
            List of job dictionaries
        """
        pass
    
    @abstractmethod
    def get_source_name(self) -> str:
        """
        Get the name of the job board source.
        
        Returns:
            Source name (e.g., 'Indeed', 'LinkedIn', 'RemoteOK')
        """
        pass
    
    def normalize_job_data(self, job: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize job data to standard format.
        
        Args:
            job: Raw job dictionary
            
        Returns:
            Normalized job dictionary
        """
        normalized = {
            'company': self._clean_text(job.get('company', 'Unknown')),
            'title': self._clean_text(job.get('title', 'Unknown Position')),
            'location': self._clean_text(job.get('location', 'Unknown')),
            'url': job.get('url', ''),
            'description': self._clean_text(job.get('description', '')),
            'source': self.source_name,
            'date_posted': self._parse_date(job.get('date_posted')),
            'skills': job.get('skills', []),
            'salary_range': job.get('salary_range'),
            'job_type': job.get('job_type'),
        }
        
        return normalized
    
    def _clean_text(self, text: str) -> str:
        """
        Clean and normalize text.
        
        Args:
            text: Raw text
            
        Returns:
            Cleaned text
        """
        if not text:
            return ""
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Strip leading/trailing whitespace
        text = text.strip()
        
        return text
    
    def _parse_date(self, date_str: Optional[str]) -> Optional[date]:
        """
        Parse date string to date object.
        
        Args:
            date_str: Date string (e.g., '2 days ago', '2025-10-30')
            
        Returns:
            date object or None
        """
        if not date_str:
            return None
        
        try:
            # Try ISO format first
            return datetime.fromisoformat(date_str).date()
        except (ValueError, TypeError):
            pass
        
        # Parse relative dates
        today = date.today()
        date_str_lower = date_str.lower()
        
        if 'today' in date_str_lower or 'just now' in date_str_lower:
            return today
        
        if 'yesterday' in date_str_lower:
            from datetime import timedelta
            return today - timedelta(days=1)
        
        # Parse "X days ago", "X weeks ago", etc.
        match = re.search(r'(\d+)\s+(day|week|month)s?\s+ago', date_str_lower)
        if match:
            number = int(match.group(1))
            unit = match.group(2)
            
            from datetime import timedelta
            if unit == 'day':
                return today - timedelta(days=number)
            elif unit == 'week':
                return today - timedelta(weeks=number)
            elif unit == 'month':
                return today - timedelta(days=number * 30)
        
        # If parsing fails, return today's date
        logger.warning(f"Could not parse date: {date_str}, using today's date")
        return today
    
    def _extract_skills(self, text: str, keywords: List[str]) -> List[str]:
        """
        Extract skills/keywords from text.
        
        Args:
            text: Job description or title
            keywords: List of keywords to search for
            
        Returns:
            List of matched skills
        """
        if not text:
            return []
        
        text_lower = text.lower()
        matched_skills = []
        
        for keyword in keywords:
            if keyword.lower() in text_lower:
                matched_skills.append(keyword)
        
        return matched_skills
    
    def rate_limit(self, delay: float = 2.0):
        """
        Add delay between requests to avoid rate limiting.
        
        Args:
            delay: Delay in seconds
        """
        time.sleep(delay)
    
    def scrape_all_queries(self) -> List[Dict[str, Any]]:
        """
        Scrape jobs for all configured queries and locations.
        
        Returns:
            Combined list of all scraped jobs
        """
        all_jobs = []
        
        for query in self.search_queries:
            for location in self.locations:
                logger.info(f"Scraping {self.source_name}: {query} in {location}")
                try:
                    jobs = self.scrape_jobs(query=query, location=location)
                    all_jobs.extend(jobs)
                    logger.info(f"Found {len(jobs)} jobs for {query} in {location}")
                    self.rate_limit()
                except Exception as e:
                    logger.error(f"Error scraping {query} in {location}: {e}")
        
        # Remove duplicates based on URL
        unique_jobs = self._deduplicate_by_url(all_jobs)
        logger.info(f"Total unique jobs from {self.source_name}: {len(unique_jobs)}")
        
        return unique_jobs[:self.max_jobs]
    
    def _deduplicate_by_url(self, jobs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Remove duplicate jobs based on URL.
        
        Args:
            jobs: List of job dictionaries
            
        Returns:
            List of unique jobs
        """
        seen_urls = set()
        unique_jobs = []
        
        for job in jobs:
            url = job.get('url', '')
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique_jobs.append(job)
        
        return unique_jobs