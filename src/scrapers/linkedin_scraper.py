"""
LinkedIn job board scraper using Playwright.
Scrapes job listings from LinkedIn's public job postings.

Uses Playwright for browser automation to handle dynamic content
and bypass anti-scraping measures.
"""

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
from typing import List, Dict, Any, Optional
import time
import urllib.parse

from .base_scraper import BaseScraper
from ..utils.logger import get_logger

logger = get_logger()


class LinkedInScraper(BaseScraper):
    """
    Scraper for LinkedIn Jobs (https://www.linkedin.com/jobs/)
    
    Uses Playwright to scrape public job listings from LinkedIn.
    Handles dynamic content loading and anti-scraping measures.
    """
    
    BASE_URL = "https://www.linkedin.com"
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize LinkedIn scraper."""
        super().__init__(config)
        self.headless = True  # Run browser in headless mode
    
    def get_source_name(self) -> str:
        """Return source name."""
        return "LinkedIn"
    
    def scrape_jobs(self, query: Optional[str] = None, location: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Scrape jobs from LinkedIn using Playwright.
        
        Args:
            query: Search query (job title, keywords)
            location: Location filter
            
        Returns:
            List of job dictionaries
        """
        jobs = []
        
        # Use defaults if not provided
        query = query or "Software Developer"
        location = location or "United States"
        
        logger.info(f"Scraping LinkedIn for: {query} in {location}")
        
        try:
            with sync_playwright() as p:
                # Launch browser
                browser = p.chromium.launch(headless=self.headless)
                context = browser.new_context(
                    user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                )
                page = context.new_page()
                
                # Build search URL
                params = {
                    'keywords': query,
                    'location': location,
                    'sortBy': 'DD',  # Sort by date
                    'f_TPR': 'r604800'  # Last 7 days
                }
                
                search_url = f"{self.BASE_URL}/jobs/search?{urllib.parse.urlencode(params)}"
                
                logger.info(f"Navigating to: {search_url}")
                
                # Navigate to search page (use domcontentloaded instead of networkidle for faster load)
                page.goto(search_url, wait_until='domcontentloaded', timeout=60000)
                
                # Wait for job cards to load
                try:
                    page.wait_for_selector('.base-card', timeout=10000)
                except PlaywrightTimeoutError:
                    logger.warning("No job cards found on page")
                    browser.close()
                    return jobs
                
                # Scroll to load more jobs (LinkedIn lazy-loads)
                for _ in range(3):
                    page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
                    time.sleep(1)
                
                # Get all job cards
                job_cards = page.query_selector_all('.base-card')
                if not job_cards:
                    job_cards = page.query_selector_all('.job-search-card')
                
                logger.info(f"Found {len(job_cards)} job cards")
                
                # Parse each job card
                for i, card in enumerate(job_cards[:self.max_jobs]):
                    try:
                        parsed_job = self._parse_playwright_card(card, page)
                        if parsed_job:
                            normalized = self.normalize_job_data(parsed_job)
                            jobs.append(normalized)
                            
                    except Exception as e:
                        logger.warning(f"Error parsing job card {i}: {e}")
                        continue
                
                browser.close()
                logger.info(f"Successfully parsed {len(jobs)} jobs from LinkedIn")
                
        except Exception as e:
            logger.error(f"Error scraping LinkedIn with Playwright: {e}")
        
        return jobs
    
    def _parse_playwright_card(self, card: Any, page: Any) -> Optional[Dict[str, Any]]:
        """
        Parse a single job card from Playwright element.
        
        Args:
            card: Playwright element containing job data
            page: Playwright page object
            
        Returns:
            Parsed job dictionary or None if parsing fails
        """
        try:
            # Extract job URL
            link_elem = card.query_selector('a.base-card__full-link')
            if not link_elem:
                link_elem = card.query_selector('a[href*="/jobs/view/"]')
            
            url = link_elem.get_attribute('href') if link_elem else ''
            if not url:
                return None
            
            if not url.startswith('http'):
                url = f"{self.BASE_URL}{url}"
            
            # Clean URL (remove tracking parameters)
            if '?' in url:
                url = url.split('?')[0]
            
            # Extract title
            title_elem = card.query_selector('h3.base-search-card__title')
            if not title_elem:
                title_elem = card.query_selector('.base-search-card__title')
            title = title_elem.inner_text().strip() if title_elem else 'Unknown Position'
            
            # Extract company
            company_elem = card.query_selector('h4.base-search-card__subtitle')
            if not company_elem:
                company_elem = card.query_selector('.base-search-card__subtitle')
            company = company_elem.inner_text().strip() if company_elem else 'Unknown Company'
            
            # Extract location
            location_elem = card.query_selector('.job-search-card__location')
            if not location_elem:
                location_elem = card.query_selector('.base-search-card__metadata')
            location = location_elem.inner_text().strip() if location_elem else 'Unknown'
            
            # Extract date posted
            date_elem = card.query_selector('time')
            date_posted = None
            if date_elem:
                date_posted = date_elem.get_attribute('datetime')
                if not date_posted:
                    date_posted = date_elem.inner_text().strip()
            
            # Extract description snippet (if available)
            desc_elem = card.query_selector('.base-search-card__snippet')
            description = desc_elem.inner_text().strip() if desc_elem else ''
            
            return {
                'title': title,
                'company': company,
                'location': location,
                'url': url,
                'description': description,
                'date_posted': date_posted,
                'skills': [],
                'salary_range': None,
                'job_type': None
            }
            
        except Exception as e:
            logger.warning(f"Error parsing LinkedIn job card: {e}")
            return None