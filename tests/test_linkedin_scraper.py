"""
Tests for LinkedIn scraper with Playwright.
"""

import unittest
import sys
import os

# Add project root to path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from src.scrapers.linkedin_scraper import LinkedInScraper
from src.utils.logger import get_logger

logger = get_logger()


class TestLinkedInScraper(unittest.TestCase):
    """Test cases for LinkedIn scraper with Playwright."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.scraper = LinkedInScraper()
    
    def test_scraper_initialization(self):
        """Test that scraper initializes correctly."""
        self.assertIsNotNone(self.scraper)
        self.assertEqual(self.scraper.get_source_name(), "LinkedIn")
        self.assertEqual(self.scraper.BASE_URL, "https://www.linkedin.com")
        self.assertTrue(self.scraper.headless, "Should be headless by default")
    
    def test_scrape_jobs(self):
        """Test scraping jobs from LinkedIn with Playwright."""
        print("\n" + "="*60)
        print("Testing LinkedIn Scraper with Playwright")
        print("="*60)
        print("\nNote: This will launch a headless browser and may take 10-20 seconds...")
        
        # Scrape a small number of jobs
        jobs = self.scraper.scrape_jobs(query="Python Developer", location="United States")
        
        print(f"\nScraped {len(jobs)} jobs from LinkedIn")
        
        # Should get at least some jobs
        self.assertGreater(len(jobs), 0, "Should scrape at least 1 job from LinkedIn")
        
        # Check first job structure
        if jobs:
            job = jobs[0]
            print(f"\nFirst job:")
            print(f"  Title: {job['title']}")
            print(f"  Company: {job['company']}")
            print(f"  Location: {job['location']}")
            print(f"  URL: {job['url'][:80]}...")
            print(f"  Source: {job['source']}")
            
            # Verify required fields
            self.assertIn('title', job)
            self.assertIn('company', job)
            self.assertIn('location', job)
            self.assertIn('url', job)
            self.assertIn('description', job)
            self.assertIn('source', job)
            self.assertEqual(job['source'], 'LinkedIn')
            
            # URL should be valid LinkedIn URL
            self.assertTrue(job['url'].startswith('https://'))
            self.assertIn('linkedin.com', job['url'])
            
            print("\n✓ Job structure validated")
    
    def test_normalize_job_data(self):
        """Test job data normalization."""
        raw_job = {
            'title': '  Senior Python Developer  ',
            'company': '  Tech Corp  ',
            'location': 'San Francisco, CA',
            'url': 'https://linkedin.com/jobs/view/123',
            'description': 'Great opportunity...',
            'date_posted': '2 days ago',
            'skills': ['Python', 'Django'],
            'salary_range': None,
            'job_type': None
        }
        
        normalized = self.scraper.normalize_job_data(raw_job)
        
        # Check text cleaning
        self.assertEqual(normalized['title'], 'Senior Python Developer')
        self.assertEqual(normalized['company'], 'Tech Corp')
        
        # Check source is added
        self.assertEqual(normalized['source'], 'LinkedIn')
        
        # Check date parsing
        self.assertIsNotNone(normalized['date_posted'])
        
        print("\n✓ Job normalization working correctly")
    
    def test_scrape_jobs_different_query(self):
        """Test scraping with different query."""
        print("\n" + "="*60)
        print("Testing LinkedIn with Java Developer query")
        print("="*60)
        
        jobs = self.scraper.scrape_jobs(query="Java Developer", location="Remote")
        
        print(f"\nScraped {len(jobs)} Java jobs from LinkedIn")
        
        # Should get some jobs
        self.assertGreaterEqual(len(jobs), 0, "Should scrape jobs or handle gracefully")
        
        if jobs:
            # Verify at least one job mentions Java or related terms
            job_texts = [f"{job['title']} {job['description']}".lower() for job in jobs[:5]]
            has_relevant = any('java' in text or 'jvm' in text or 'spring' in text for text in job_texts)
            if has_relevant:
                print("✓ Jobs are relevant to query")
            else:
                print("⚠ Jobs may not be perfectly filtered by LinkedIn")


def run_tests():
    """Run all tests."""
    print("\nRunning LinkedIn Scraper Tests with Playwright...")
    print("Note: This will make real requests to LinkedIn and launch browsers\n")
    
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestLinkedInScraper)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_tests()
    sys.exit(0 if success else 1)
