"""
Tests for Indeed scraper.
"""

import unittest
import sys
import os

# Add project root to path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from src.scrapers.indeed_scraper import IndeedScraper
from src.utils.logger import get_logger

logger = get_logger()


class TestIndeedScraper(unittest.TestCase):
    """Test cases for Indeed scraper."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.scraper = IndeedScraper()
    
    def test_scraper_initialization(self):
        """Test that scraper initializes correctly."""
        self.assertIsNotNone(self.scraper)
        self.assertEqual(self.scraper.get_source_name(), "Indeed")
        self.assertEqual(self.scraper.BASE_URL, "https://www.indeed.com")
    
    def test_scrape_jobs(self):
        """Test scraping jobs from Indeed."""
        print("\n" + "="*60)
        print("Testing Indeed Scraper")
        print("="*60)
        
        # Scrape a small number of jobs
        jobs = self.scraper.scrape_jobs(query="Python Developer", location="Remote")
        
        print(f"\nScraped {len(jobs)} jobs")
        
        # Should get at least some jobs
        self.assertGreater(len(jobs), 0, "Should scrape at least 1 job")
        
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
            self.assertEqual(job['source'], 'Indeed')
            
            # URL should be valid
            self.assertTrue(job['url'].startswith('https://'))
            
            print("\n✓ Job structure validated")
    
    def test_normalize_job_data(self):
        """Test job data normalization."""
        raw_job = {
            'title': '  Senior Python Developer  ',
            'company': '  Tech Corp  ',
            'location': 'Remote',
            'url': 'https://indeed.com/job/123',
            'description': 'Great opportunity...',
            'date_posted': '2 days ago',
            'skills': ['Python', 'Django'],
            'salary_range': '$100k - $150k',
            'job_type': 'Full-time'
        }
        
        normalized = self.scraper.normalize_job_data(raw_job)
        
        # Check text cleaning
        self.assertEqual(normalized['title'], 'Senior Python Developer')
        self.assertEqual(normalized['company'], 'Tech Corp')
        
        # Check source is added
        self.assertEqual(normalized['source'], 'Indeed')
        
        # Check date parsing
        self.assertIsNotNone(normalized['date_posted'])
        
        print("\n✓ Job normalization working correctly")


def run_tests():
    """Run all tests."""
    print("\nRunning Indeed Scraper Tests...")
    print("Note: This will make real requests to Indeed.com\n")
    
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestIndeedScraper)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_tests()
    sys.exit(0 if success else 1)
