"""
Test script for RemoteOK scraper.
Run this to verify the scraper is working correctly.
"""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.utils.config import load_config
from src.utils.logger import setup_logger
from src.scrapers.remoteok_scraper import RemoteOKScraper
from src.db.database import Database

def test_remoteok_scraper():
    """Test RemoteOK scraper functionality."""
    
    # Setup logger
    logger = setup_logger(level="INFO")
    logger.info("=" * 60)
    logger.info("Testing RemoteOK Scraper")
    logger.info("=" * 60)
    
    # Load configuration
    try:
        config = load_config()
        logger.info("✓ Configuration loaded successfully")
    except Exception as e:
        logger.error(f"✗ Failed to load configuration: {e}")
        return
    
    # Initialize scraper
    try:
        scraper = RemoteOKScraper(config)
        logger.info(f"✓ RemoteOK scraper initialized")
        logger.info(f"  Source: {scraper.get_source_name()}")
        logger.info(f"  Max jobs: {scraper.max_jobs}")
    except Exception as e:
        logger.error(f"✗ Failed to initialize scraper: {e}")
        return
    
    # Test 1: Scrape Python jobs
    logger.info("\n" + "=" * 60)
    logger.info("Test 1: Scraping Python Developer jobs")
    logger.info("=" * 60)
    
    try:
        jobs = scraper.scrape_jobs(query="Python", location="Remote")
        logger.info(f"✓ Scraped {len(jobs)} jobs")
        
        if jobs:
            # Display first 3 jobs
            logger.info("\nFirst 3 jobs:")
            for i, job in enumerate(jobs[:3], 1):
                logger.info(f"\n  Job {i}:")
                logger.info(f"    Title: {job['title']}")
                logger.info(f"    Company: {job['company']}")
                logger.info(f"    Location: {job['location']}")
                logger.info(f"    URL: {job['url']}")
                logger.info(f"    Skills: {', '.join(job['skills'][:5]) if job['skills'] else 'None'}")
                if job.get('salary_range'):
                    logger.info(f"    Salary: {job['salary_range']}")
        else:
            logger.warning("No jobs found")
    except Exception as e:
        logger.error(f"✗ Error scraping jobs: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Test 2: Save to database
    if jobs:
        logger.info("\n" + "=" * 60)
        logger.info("Test 2: Saving jobs to database")
        logger.info("=" * 60)
        
        try:
            db = Database(config)
            logger.info("✓ Database initialized")
            
            # Add jobs to database
            added_count = 0
            duplicate_count = 0
            
            for job in jobs:
                job_hash = db.add_job(job)
                if job_hash:
                    added_count += 1
                else:
                    duplicate_count += 1
            
            logger.info(f"✓ Added {added_count} new jobs to database")
            logger.info(f"  Skipped {duplicate_count} duplicates")
            
            # Get statistics
            stats = db.get_statistics()
            logger.info(f"\nDatabase Statistics:")
            logger.info(f"  Total jobs: {stats['total_jobs']}")
            logger.info(f"  Applied: {stats['applied_jobs']}")
            logger.info(f"  Unapplied: {stats['unapplied_jobs']}")
            
        except Exception as e:
            logger.error(f"✗ Error saving to database: {e}")
            import traceback
            traceback.print_exc()
    
    # Test 3: Scrape all configured queries
    logger.info("\n" + "=" * 60)
    logger.info("Test 3: Scraping all configured queries")
    logger.info("=" * 60)
    logger.info(f"  Queries: {scraper.search_queries}")
    logger.info(f"  Locations: {scraper.locations}")
    
    try:
        all_jobs = scraper.scrape_all_queries()
        logger.info(f"✓ Total jobs scraped: {len(all_jobs)}")
    except Exception as e:
        logger.error(f"✗ Error in scrape_all_queries: {e}")
        import traceback
        traceback.print_exc()
    
    logger.info("\n" + "=" * 60)
    logger.info("✅ RemoteOK scraper tests complete!")
    logger.info("=" * 60)


if __name__ == "__main__":
    test_remoteok_scraper()
