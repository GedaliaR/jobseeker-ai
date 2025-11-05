"""
Quick smoke test for the database layer (moved from project root).
Run this script to manually exercise DB add/retrieve/update flows.
"""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.utils.config import load_config
from src.utils.logger import setup_logger
from src.utils.hash_utils import compute_job_hash
from src.db.database import Database
from datetime import date


def test_database():
    logger = setup_logger(level="INFO")
    logger.info("Testing Database Layer (quick)")

    config = load_config()
    db = Database(config)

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

    job_hash = db.add_job(test_job)
    logger.info(f"Added job hash: {job_hash}")

    retrieved = db.get_job(job_hash)
    logger.info(f"Retrieved: {retrieved.title} at {retrieved.company}")


if __name__ == '__main__':
    test_database()
