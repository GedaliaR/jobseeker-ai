"""
Wellfound (formerly AngelList) job board scraper using Playwright.
Scrapes startup job listings from wellfound.com.

Uses Playwright for browser automation to handle dynamic content
and bypass anti-scraping measures.
"""

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
from typing import List, Dict, Any, Optional
import time
import json

from .base_scraper import BaseScraper
from ..utils.logger import get_logger

logger = get_logger()


class WellfoundScraper(BaseScraper):
    """
    Scraper for Wellfound (https://wellfound.com)
    
    Wellfound (formerly AngelList Talent) focuses on startup jobs.
    Uses Playwright to scrape their job listings.
    """
    
    BASE_URL = "https://wellfound.com"
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize Wellfound scraper."""
        super().__init__(config)
        self.headless = True  # Run browser in headless mode
    
    def get_source_name(self) -> str:
        """Return source name."""
        return "Wellfound"
    
    def scrape_jobs(self, query: Optional[str] = None, location: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Scrape jobs from Wellfound using Playwright.
        
        Args:
            query: Search query (job title, keywords)
            location: Location filter (Wellfound focuses on remote/startup jobs)
            
        Returns:
            List of job dictionaries
        """
        jobs = []
        
        # Use defaults if not provided
        query = query or "Software Engineer"
        
        logger.info(f"Scraping Wellfound for: {query}")
        
        try:
            with sync_playwright() as p:
                # Launch browser
                browser = p.chromium.launch(headless=self.headless)
                context = browser.new_context(
                    user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                )
                page = context.new_page()
                
                # Build search URL - try role-based first
                role_slug = query.lower().replace(' ', '-')
                search_url = f"{self.BASE_URL}/role/r/{role_slug}"
                
                logger.info(f"Navigating to: {search_url}")
                
                # Navigate to search page
                try:
                    page.goto(search_url, wait_until='networkidle', timeout=30000)
                except:
                    # Fallback to main jobs page
                    logger.info("Role-based URL failed, trying main jobs page")
                    search_url = f"{self.BASE_URL}/jobs"
                    page.goto(search_url, wait_until='networkidle', timeout=30000)
                
                # Wait for content to load
                time.sleep(3)
                
                # Scroll to load more jobs (Wellfound lazy-loads)
                for _ in range(3):
                    page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
                    time.sleep(1)
                
                # Get all job cards - Wellfound uses various selectors
                job_cards = page.query_selector_all('[data-test="JobSearchResult"]')
                if not job_cards:
                    job_cards = page.query_selector_all('.styles_jobListing__FOH7X')
                if not job_cards:
                    job_cards = page.query_selector_all('div[class*="jobListing"]')
                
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
                logger.info(f"Successfully parsed {len(jobs)} jobs from Wellfound")
                
        except Exception as e:
            logger.error(f"Error scraping Wellfound with Playwright: {e}")
        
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
            link_elem = card.query_selector('a[href*="/jobs/"]')
            if not link_elem:
                link_elem = card.query_selector('a')
            
            url = link_elem.get_attribute('href') if link_elem else ''
            if not url:
                return None
            
            if not url.startswith('http'):
                url = f"{self.BASE_URL}{url}"
            
            # Extract title
            title_elem = card.query_selector('h2')
            if not title_elem:
                title_elem = card.query_selector('[class*="title"]')
            if not title_elem:
                title_elem = card.query_selector('a')
            title = title_elem.inner_text().strip() if title_elem else 'Unknown Position'
            
            # Extract company
            company_elem = card.query_selector('[class*="company"]')
            if not company_elem:
                company_elem = card.query_selector('h3')
            company = company_elem.inner_text().strip() if company_elem else 'Unknown Company'
            
            # Extract location
            location_elem = card.query_selector('[class*="location"]')
            if not location_elem:
                location_elem = card.query_selector('[class*="Location"]')
            location = location_elem.inner_text().strip() if location_elem else 'Remote'
            
            # Extract description snippet
            desc_elem = card.query_selector('p')
            if not desc_elem:
                desc_elem = card.query_selector('[class*="description"]')
            description = desc_elem.inner_text().strip() if desc_elem else ''
            
            return {
                'title': title,
                'company': company,
                'location': location,
                'url': url,
                'description': description,
                'date_posted': None,
                'skills': [],
                'salary_range': None,
                'job_type': None
            }
            
        except Exception as e:
            logger.warning(f"Error parsing Wellfound job card: {e}")
            return None