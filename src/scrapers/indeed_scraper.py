"""
Indeed job board scraper.
Scrapes job listings from indeed.com using web scraping.
"""

import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Any, Optional
import time
import urllib.parse
import urllib3

from .base_scraper import BaseScraper
from ..utils.logger import get_logger

# Suppress SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

logger = get_logger()


class IndeedScraper(BaseScraper):
    """
    Scraper for Indeed.com (https://www.indeed.com)
    
    Indeed is one of the largest job boards globally.
    Uses web scraping with BeautifulSoup for job listings.
    """
    
    BASE_URL = "https://www.indeed.com"
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize Indeed scraper."""
        super().__init__(config)
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
        })
    
    def get_source_name(self) -> str:
        """Return source name."""
        return "Indeed"
    
    def scrape_jobs(self, query: Optional[str] = None, location: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Scrape jobs from Indeed.
        
        Args:
            query: Search query (job title, keywords)
            location: Location filter
            
        Returns:
            List of job dictionaries
        """
        jobs = []
        
        # Use defaults if not provided
        query = query or "Software Developer"
        location = location or "Remote"
        
        logger.info(f"Scraping Indeed for: {query} in {location}")
        
        try:
            # Build search URL
            params = {
                'q': query,
                'l': location,
                'sort': 'date',  # Sort by date
                'fromage': '14'  # Last 14 days
            }
            
            search_url = f"{self.BASE_URL}/jobs?{urllib.parse.urlencode(params)}"
            
            # Fetch search results
            logger.info(f"Fetching: {search_url}")
            response = self.session.get(search_url, timeout=30, verify=False)
            response.raise_for_status()
            
            # Parse HTML
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Find job cards
            job_cards = soup.find_all('div', class_='job_seen_beacon')
            
            if not job_cards:
                # Try alternative selectors
                job_cards = soup.find_all('div', class_='resultContent')
                if not job_cards:
                    job_cards = soup.find_all('td', class_='resultContent')
            
            logger.info(f"Found {len(job_cards)} job cards")
            
            # Parse each job card
            for i, card in enumerate(job_cards[:self.max_jobs]):
                try:
                    parsed_job = self._parse_job_card(card)
                    if parsed_job:
                        normalized = self.normalize_job_data(parsed_job)
                        jobs.append(normalized)
                        
                    # Rate limiting
                    if (i + 1) % 10 == 0:
                        self.rate_limit(1.0)
                        
                except Exception as e:
                    logger.warning(f"Error parsing job card: {e}")
                    continue
            
            logger.info(f"Successfully parsed {len(jobs)} jobs from Indeed")
            
        except requests.RequestException as e:
            logger.error(f"Error fetching Indeed: {e}")
        except Exception as e:
            logger.error(f"Error scraping Indeed: {e}")
        
        return jobs
    
    def _parse_job_card(self, card: Any) -> Optional[Dict[str, Any]]:
        """
        Parse a single job card.
        
        Args:
            card: BeautifulSoup element containing job data
            
        Returns:
            Parsed job dictionary or None if parsing fails
        """
        try:
            # Extract job key/ID
            job_key = None
            link_elem = card.find('a', class_='jcs-JobTitle')
            if not link_elem:
                link_elem = card.find('a', href=True)
            
            if link_elem and link_elem.get('href'):
                href = link_elem['href']
                if 'jk=' in href:
                    job_key = href.split('jk=')[1].split('&')[0]
                elif '/rc/clk' in href or '/pagead/clk' in href:
                    job_key = href.split('/')[-1]
            
            if not job_key:
                logger.debug("Could not extract job key from card")
                return None
            
            # Build URL
            url = f"{self.BASE_URL}/viewjob?jk={job_key}"
            
            # Extract title
            title_elem = card.find('h2', class_='jobTitle')
            if not title_elem:
                title_elem = card.find('a', class_='jcs-JobTitle')
            title = title_elem.get_text(strip=True) if title_elem else 'Unknown Position'
            
            # Clean up title (remove "new" badges, etc.)
            title = title.replace('new', '').strip()
            
            # Extract company
            company_elem = card.find('span', {'data-testid': 'company-name'})
            if not company_elem:
                company_elem = card.find('span', class_='companyName')
            company = company_elem.get_text(strip=True) if company_elem else 'Unknown Company'
            
            # Extract location
            location_elem = card.find('div', {'data-testid': 'text-location'})
            if not location_elem:
                location_elem = card.find('div', class_='companyLocation')
            location = location_elem.get_text(strip=True) if location_elem else 'Unknown'
            
            # Extract snippet/description
            snippet_elem = card.find('div', class_='job-snippet')
            if not snippet_elem:
                snippet_elem = card.find('div', {'class': 'jobCardShelfContainer'})
            description = snippet_elem.get_text(strip=True) if snippet_elem else ''
            
            # Extract date posted
            date_elem = card.find('span', {'data-testid': 'myJobsStateDate'})
            if not date_elem:
                date_elem = card.find('span', class_='date')
            date_posted = date_elem.get_text(strip=True) if date_elem else None
            
            # Extract salary if available
            salary_elem = card.find('div', class_='salary-snippet')
            if not salary_elem:
                salary_elem = card.find('span', class_='salary')
            salary = salary_elem.get_text(strip=True) if salary_elem else None
            
            # Extract job type/tags
            metadata_items = card.find_all('div', class_='metadata')
            job_type = None
            for item in metadata_items:
                text = item.get_text(strip=True).lower()
                if 'full-time' in text:
                    job_type = 'Full-time'
                elif 'part-time' in text:
                    job_type = 'Part-time'
                elif 'contract' in text:
                    job_type = 'Contract'
            
            return {
                'title': title,
                'company': company,
                'location': location,
                'url': url,
                'description': description,
                'date_posted': date_posted,
                'salary_range': salary,
                'job_type': job_type,
                'skills': []  # Could extract from description if needed
            }
            
        except Exception as e:
            logger.warning(f"Error parsing job card: {e}")
            return None