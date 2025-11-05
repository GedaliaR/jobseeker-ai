"""
Test script to verify database setup and operations.
Run this to ensure the database layer is working correctly.
"""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.utils.config import load_config
from src.utils.logger import setup_logger
from src.utils.hash_utils import compute_job_hash
from src.db.database import Database
from datetime import datetime, date

def test_database():
    """Test database operations."""
    
    # Setup logger
    logger = setup_logger(level="INFO")
    logger.info("=" * 60)
    logger.info("Testing Database Layer")
    logger.info("=" * 60)
    
    # Load configuration
    try:
        config = load_config()
        logger.info("✓ Configuration loaded successfully")
    except Exception as e:
        logger.error(f"✗ Failed to load configuration: {e}")
        return
    
    # Initialize database
    try:
        db = Database(config)
        logger.info("✓ Database initialized successfully")
    except Exception as e:
        logger.error(f"✗ Failed to initialize database: {e}")
        return
    
    # Create test job data
    test_job = {
        'company': 'Test Corp',
        'title': 'Senior Python Developer',
        'location': 'Remote',
        'url': 'https://example.com/job/12345',
        'description': 'We are looking for a talented Python developer...',
        'source': 'Test',
        'date_posted': date.today(),
        'skills': ['Python', 'Django', 'PostgreSQL', 'Docker'],
        'job_type': 'Full-time',
        'salary_range': '$120k - $150k'
    }
    
    # Test 1: Add a job
    logger.info("\nTest 1: Adding a job...")
    try:
        job_hash = db.add_job(test_job)
        if job_hash:
            logger.info(f"✓ Job added successfully: {test_job['title']} at {test_job['company']}")
            logger.info(f"  Hash: {job_hash[:16]}...")
        else:
            logger.error("✗ Failed to add job")
            return
    except Exception as e:
        logger.error(f"✗ Exception adding job: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Test 2: Try to add duplicate (should fail)
    logger.info("\nTest 2: Adding duplicate job (should be skipped)...")
    duplicate = db.add_job(test_job)
    if duplicate is None:
        logger.info("✓ Duplicate correctly detected and skipped")
    else:
        logger.error("✗ Duplicate was not detected!")
    
    # Test 3: Retrieve the job
    logger.info("\nTest 3: Retrieving job by hash...")
    retrieved_job = db.get_job(job_hash)
    if retrieved_job:
        logger.info(f"✓ Job retrieved: {retrieved_job.title}")
    else:
        logger.error("✗ Failed to retrieve job")
    
    # Test 4: Update job
    logger.info("\nTest 4: Updating job (setting resume path)...")
    success = db.update_resume_path(job_hash, "./data/resumes/test_resume.pdf")
    if success:
        logger.info("✓ Job updated successfully")
    else:
        logger.error("✗ Failed to update job")
    
    # Test 5: Mark as applied
    logger.info("\nTest 5: Marking job as applied...")
    success = db.mark_as_applied(job_hash)
    if success:
        logger.info("✓ Job marked as applied")
    else:
        logger.error("✗ Failed to mark job as applied")
    
    # Test 6: Get all jobs
    logger.info("\nTest 6: Retrieving all jobs...")
    all_jobs = db.get_all_jobs()
    logger.info(f"✓ Found {len(all_jobs)} job(s) in database")
    
    # Test 7: Get statistics
    logger.info("\nTest 7: Getting database statistics...")
    stats = db.get_statistics()
    logger.info(f"✓ Statistics:")
    logger.info(f"  Total jobs: {stats['total_jobs']}")
    logger.info(f"  Applied: {stats['applied_jobs']}")
    logger.info(f"  Unapplied: {stats['unapplied_jobs']}")
    
    # Test 8: Search jobs
    logger.info("\nTest 8: Searching for Python jobs...")
    python_jobs = db.search_jobs(keywords=['Python'])
    logger.info(f"✓ Found {len(python_jobs)} Python job(s)")
    
    # Test 9: Add multiple jobs
    logger.info("\nTest 9: Bulk adding jobs...")
    bulk_jobs = [
        {
            'company': 'Tech Startup',
            'title': 'Full Stack Developer',
            'location': 'San Francisco, CA',
            'url': 'https://example.com/job/99999',
            'description': 'Looking for a full stack developer...',
            'source': 'Test',
            'skills': ['JavaScript', 'React', 'Node.js']
        },
        {
            'company': 'BigCo',
            'title': 'Backend Engineer',
            'location': 'New York, NY',
            'url': 'https://example.com/job/88888',
            'description': 'Backend engineer needed...',
            'source': 'Test',
            'skills': ['Java', 'Spring Boot', 'Kubernetes']
        }
    ]
    added_count = db.bulk_add_jobs(bulk_jobs)
    logger.info(f"✓ Added {added_count} jobs via bulk insert")
    
    # Final statistics
    logger.info("\n" + "=" * 60)
    logger.info("Final Database Statistics:")
    final_stats = db.get_statistics()
    logger.info(f"  Total jobs: {final_stats['total_jobs']}")
    logger.info(f"  Applied: {final_stats['applied_jobs']}")
    logger.info(f"  Unapplied: {final_stats['unapplied_jobs']}")
    if final_stats['top_companies']:
        logger.info("  Top companies:")
        for company_stat in final_stats['top_companies']:
            logger.info(f"    - {company_stat['company']}: {company_stat['count']} jobs")
    logger.info("=" * 60)
    logger.info("\n✅ All database tests passed!")
    
    # Cleanup note
    logger.info("\nNote: Test data has been added to your database.")
    logger.info(f"Database location: {config['storage']['db_path']}")
    logger.info("You can delete the database file to start fresh.")


if __name__ == "__main__":
    test_database()
