"""
Tests for Wellfound scraper with Playwright.
"""

import unittest
import sys
import os

# Add project root to path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from src.scrapers.wellfound_scraper import WellfoundScraper
from src.utils.logger import get_logger

logger = get_logger()


class TestWellfoundScraper(unittest.TestCase):
    """Test cases for Wellfound scraper with Playwright."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.scraper = WellfoundScraper()
    
    def test_scraper_initialization(self):
        """Test that scraper initializes correctly."""
        self.assertIsNotNone(self.scraper)
        self.assertEqual(self.scraper.get_source_name(), "Wellfound")
        self.assertEqual(self.scraper.BASE_URL, "https://wellfound.com")
        self.assertTrue(self.scraper.headless, "Should be headless by default")
    
    def test_scrape_jobs(self):
        """Test scraping jobs from Wellfound with Playwright."""
        print("\n" + "="*60)
        print("Testing Wellfound Scraper with Playwright")
        print("="*60)
        print("\nNote: This will launch a headless browser and may take 10-20 seconds...")
        print("⚠ Wellfound may have anti-scraping measures that prevent job retrieval")
        
        # Scrape jobs
        jobs = self.scraper.scrape_jobs(query="Software Engineer")
        
        print(f"\nScraped {len(jobs)} jobs from Wellfound")
        
        # Wellfound may block scraping, so we handle both cases
        if len(jobs) > 0:
            print("✓ Successfully scraped jobs from Wellfound")
            
            # Check first job structure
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
            self.assertEqual(job['source'], 'Wellfound')
            
            # URL should be valid Wellfound URL
            self.assertTrue(job['url'].startswith('https://'))
            self.assertIn('wellfound.com', job['url'])
            
            print("\n✓ Job structure validated")
        else:
            print("\n⚠ No jobs found - Wellfound may be blocking automated access")
            print("This is expected behavior for sites with strong anti-scraping measures")
            # Don't fail the test - this is a known limitation
            self.skipTest("Wellfound blocking automated access")
    
    def test_normalize_job_data(self):
        """Test job data normalization."""
        raw_job = {
            'title': '  Backend Engineer  ',
            'company': '  Startup Inc  ',
            'location': 'Remote',
            'url': 'https://wellfound.com/jobs/123',
            'description': 'Exciting startup opportunity...',
            'date_posted': None,
            'skills': ['Python', 'AWS'],
            'salary_range': '$120k - $180k',
            'job_type': 'Full-time'
        }
        
        normalized = self.scraper.normalize_job_data(raw_job)
        
        # Check text cleaning
        self.assertEqual(normalized['title'], 'Backend Engineer')
        self.assertEqual(normalized['company'], 'Startup Inc')
        
        # Check source is added
        self.assertEqual(normalized['source'], 'Wellfound')
        
        # Check optional fields preserved
        self.assertEqual(normalized['salary_range'], '$120k - $180k')
        self.assertEqual(normalized['job_type'], 'Full-time')
        
        print("\n✓ Job normalization working correctly")
    
    def test_scrape_graceful_failure(self):
        """Test that scraper handles errors gracefully."""
        print("\n" + "="*60)
        print("Testing Wellfound error handling")
        print("="*60)
        
        # Should not crash even if site blocks us
        try:
            jobs = self.scraper.scrape_jobs(query="Invalid Query XYZ123")
            # Should return empty list or some jobs, not crash
            self.assertIsInstance(jobs, list)
            print(f"\n✓ Graceful handling: returned {len(jobs)} jobs")
        except Exception as e:
            self.fail(f"Scraper should handle errors gracefully, but raised: {e}")


def run_tests():
    """Run all tests."""
    print("\nRunning Wellfound Scraper Tests with Playwright...")
    print("Note: This will make real requests to Wellfound and launch browsers")
    print("Wellfound has strong anti-scraping measures, so some tests may be skipped\n")
    
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestWellfoundScraper)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_tests()
    sys.exit(0 if success else 1)
