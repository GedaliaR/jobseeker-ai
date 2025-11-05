"""
RemoteOK job board scraper.
Scrapes remote job listings from remoteok.com using their JSON API.
"""

import requests
from typing import List, Dict, Any, Optional
import re
import time

from .base_scraper import BaseScraper
from ..utils.logger import get_logger

logger = get_logger()


class RemoteOKScraper(BaseScraper):
    """
    Scraper for RemoteOK.com (https://remoteok.com)
    
    RemoteOK is a job board focused on remote positions.
    It has a clean, table-based layout that's easy to scrape.
    """
    
    BASE_URL = "https://remoteok.com"
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize RemoteOK scraper."""
        super().__init__(config)
        self.headless = True
    
    def get_source_name(self) -> str:
        """Return source name."""
        return "RemoteOK"
    
    def scrape_jobs(self, query: Optional[str] = None, location: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Scrape jobs from RemoteOK using their JSON API.
        
        Args:
            query: Search query (used to filter results)
            location: Location filter (RemoteOK is all remote)
            
        Returns:
            List of job dictionaries
        """
        jobs = []
        
        # RemoteOK has a public JSON API
        api_url = f"{self.BASE_URL}/api"
        
        logger.info(f"Scraping RemoteOK API: {api_url}")
        
        try:
            # Set headers to mimic browser
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Accept': 'application/json',
            }
            
            # Make request (verify=False to bypass SSL issues in some environments)
            response = requests.get(api_url, headers=headers, timeout=30, verify=False)
            response.raise_for_status()
            
            # Parse JSON
            data = response.json()
            
            # RemoteOK returns array of job objects
            if not isinstance(data, list):
                logger.error("Unexpected API response format")
                return jobs
            
            logger.info(f"Retrieved {len(data)} jobs from API")
            
            # Filter and parse jobs
            for job_data in data:  # Check ALL jobs, limit after filtering
                try:
                    # Skip if not a valid job posting
                    if not isinstance(job_data, dict):
                        continue
                    
                    # Filter by query if provided
                    if query:
                        job_text = f"{job_data.get('position', '')} {job_data.get('description', '')} {' '.join(job_data.get('tags', []))}".lower()
                        if query.lower() not in job_text:
                            continue
                    
                    parsed_job = self._parse_api_job(job_data)
                    if parsed_job:
                        normalized = self.normalize_job_data(parsed_job)
                        jobs.append(normalized)
                        
                        # Stop if we've reached max_jobs
                        if len(jobs) >= self.max_jobs:
                            break
                        
                except Exception as e:
                    logger.warning(f"Error parsing job: {e}")
                    continue
            
            logger.info(f"Successfully parsed {len(jobs)} jobs")
            
        except requests.RequestException as e:
            logger.error(f"Error fetching RemoteOK API: {e}")
        except Exception as e:
            logger.error(f"Error scraping RemoteOK: {e}")
        
        return jobs
    
    def _parse_api_job(self, job_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Parse a job from RemoteOK's API response.
        
        Args:
            job_data: Raw job dictionary from API
            
        Returns:
            Parsed job dictionary or None if parsing fails
        """
        try:
            # Get job ID
            job_id = job_data.get('id')
            if not job_id:
                return None
            
            # Build URL - RemoteOK uses /l/{id} for short links (just the numeric ID)
            # The slug format /l/{slug} doesn't work properly
            url = f"{self.BASE_URL}/l/{job_id}"
            
            # Get basic fields
            title = job_data.get('position', 'Unknown Position')
            company = job_data.get('company', 'Unknown Company')
            
            # Location info
            location_parts = []
            if job_data.get('location'):
                location_parts.append(job_data['location'])
            if job_data.get('region'):
                location_parts.append(job_data['region'])
            location = ', '.join(location_parts) if location_parts else 'Remote'
            
            # Description
            description = job_data.get('description', '')
            if not description:
                description = f"Remote {title} position at {company}"
            
            # Skills/tags
            tags = job_data.get('tags', [])
            skills = [tag for tag in tags if tag] if isinstance(tags, list) else []
            
            # Date posted (epoch timestamp)
            date_posted = None
            if job_data.get('date'):
                try:
                    from datetime import datetime
                    timestamp = int(job_data['date'])
                    date_posted = datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d')
                except:
                    pass
            
            # Salary
            salary = None
            if job_data.get('salary_min') and job_data.get('salary_max'):
                salary = f"${job_data['salary_min']}k - ${job_data['salary_max']}k"
            elif job_data.get('salary'):
                salary = job_data['salary']
            
            # Job type
            job_type = 'Full-time'
            if job_data.get('type'):
                job_type = job_data['type']
            
            return {
                'title': title,
                'company': company,
                'location': location,
                'url': url,
                'description': description,
                'date_posted': date_posted,
                'skills': skills,
                'salary_range': salary,
                'job_type': job_type
            }
            
        except Exception as e:
            logger.warning(f"Error parsing API job: {e}")
            return None