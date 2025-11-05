"""
Test script for job filters (Keyword and AI-based).
Run this to verify the filtering system is working correctly.
"""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.utils.config import load_config
from src.utils.logger import setup_logger
from src.filters.keyword_filter import KeywordFilter
from src.filters.ai_filter import AIFilter
from src.db.database import Database

def test_filters():
    """Test keyword and AI filters."""
    
    # Setup logger
    logger = setup_logger(level="INFO")
    logger.info("=" * 60)
    logger.info("Testing Job Filters")
    logger.info("=" * 60)
    
    # Load configuration
    try:
        config = load_config()
        logger.info("✓ Configuration loaded successfully")
    except Exception as e:
        logger.error(f"✗ Failed to load configuration: {e}")
        return
    
    # Initialize database and get jobs
    try:
        db = Database(config)
        jobs = db.get_all_jobs()
        logger.info(f"✓ Loaded {len(jobs)} jobs from database")
        
        if not jobs:
            logger.warning("No jobs in database. Run test_remoteok_scraper.py first!")
            return
        
        # Convert Job objects to dictionaries
        jobs_data = [job.to_dict() for job in jobs]
        
    except Exception as e:
        logger.error(f"✗ Failed to load jobs: {e}")
        return
    
    # Test 1: Keyword Filter
    logger.info("\n" + "=" * 60)
    logger.info("Test 1: Keyword Filter")
    logger.info("=" * 60)
    
    try:
        keyword_filter = KeywordFilter(config)
        logger.info(f"✓ Keyword filter initialized")
        logger.info(f"  Required keywords: {keyword_filter.required_keywords}")
        logger.info(f"  Excluded keywords: {keyword_filter.excluded_keywords}")
        
        # Filter jobs
        filtered_jobs = keyword_filter.filter_jobs(jobs_data)
        logger.info(f"\n✓ Keyword filtering complete:")
        logger.info(f"  Input: {len(jobs_data)} jobs")
        logger.info(f"  Output: {len(filtered_jobs)} jobs")
        logger.info(f"  Pass rate: {len(filtered_jobs)/len(jobs_data)*100:.1f}%")
        
        # Show top matches
        if filtered_jobs:
            logger.info(f"\nTop 3 keyword matches:")
            sorted_jobs = sorted(filtered_jobs, key=lambda x: x.get('keyword_match_count', 0), reverse=True)
            for i, job in enumerate(sorted_jobs[:3], 1):
                logger.info(f"\n  {i}. {job['title']} at {job['company']}")
                logger.info(f"     Matches: {job.get('keyword_match_count', 0)}")
                logger.info(f"     Keywords: {', '.join(job.get('matched_keywords', [])[:5])}")
        
        # Get statistics
        stats = keyword_filter.get_statistics(jobs_data)
        logger.info(f"\nKeyword Statistics:")
        logger.info(f"  Total jobs: {stats['total_jobs']}")
        logger.info(f"  Passed: {stats['passed']}")
        logger.info(f"  Failed: {stats['failed']}")
        logger.info(f"  Avg matches: {stats['avg_matches']:.1f}")
        
        # Show keyword frequency
        logger.info(f"\nKeyword Frequency:")
        sorted_freq = sorted(stats['keyword_frequency'].items(), key=lambda x: x[1], reverse=True)
        for keyword, count in sorted_freq[:5]:
            logger.info(f"  {keyword}: {count} jobs")
        
    except Exception as e:
        logger.error(f"✗ Error in keyword filter: {e}")
        import traceback
        traceback.print_exc()
    
    # Test 2: AI Filter
    logger.info("\n" + "=" * 60)
    logger.info("Test 2: AI Filter")
    logger.info("=" * 60)
    
    try:
        ai_filter = AIFilter(config)
        
        if not ai_filter.enabled:
            logger.warning("⚠ AI filter is disabled (no API key configured)")
            logger.info("  To enable: Add your OpenAI API key to config.yaml")
            logger.info("  openai:")
            logger.info("    api_key: 'your-key-here'")
        else:
            logger.info(f"✓ AI filter initialized")
            logger.info(f"  Model: {ai_filter.model}")
            logger.info(f"  Min relevance: {ai_filter.min_relevance_score}")
            
            # Test on a subset of jobs (AI calls are expensive)
            test_jobs = filtered_jobs[:3] if filtered_jobs else jobs_data[:3]
            logger.info(f"\n  Testing on {len(test_jobs)} jobs...")
            
            ai_filtered_jobs = ai_filter.filter_jobs(test_jobs)
            
            logger.info(f"\n✓ AI filtering complete:")
            logger.info(f"  Input: {len(test_jobs)} jobs")
            logger.info(f"  Output: {len(ai_filtered_jobs)} jobs")
            
            # Show results
            if ai_filtered_jobs:
                logger.info(f"\nAI-scored jobs:")
                sorted_ai = sorted(ai_filtered_jobs, key=lambda x: x.get('relevance_score', 0), reverse=True)
                for i, job in enumerate(sorted_ai, 1):
                    score = job.get('relevance_score', 0)
                    logger.info(f"\n  {i}. {job['title']} at {job['company']}")
                    logger.info(f"     AI Score: {score:.2f}")
                    logger.info(f"     Status: {'✓ Relevant' if score >= ai_filter.min_relevance_score else '✗ Not relevant'}")
        
    except Exception as e:
        logger.error(f"✗ Error in AI filter: {e}")
        import traceback
        traceback.print_exc()
    
    # Test 3: Combined Pipeline
    logger.info("\n" + "=" * 60)
    logger.info("Test 3: Combined Filter Pipeline")
    logger.info("=" * 60)
    
    try:
        logger.info("Pipeline: All Jobs → Keyword Filter → AI Filter")
        logger.info(f"\nStep 1: {len(jobs_data)} jobs from database")
        
        # Apply keyword filter
        keyword_filtered = keyword_filter.filter_jobs(jobs_data)
        logger.info(f"Step 2: {len(keyword_filtered)} jobs after keyword filter")
        
        # Apply AI filter (if enabled and we have jobs)
        if ai_filter.enabled and keyword_filtered:
            # Only test on subset to save API calls
            test_subset = keyword_filtered[:2]
            ai_filtered = ai_filter.filter_jobs(test_subset)
            logger.info(f"Step 3: {len(ai_filtered)}/{len(test_subset)} jobs after AI filter (subset tested)")
            
            final_jobs = ai_filtered
        else:
            final_jobs = keyword_filtered
            logger.info(f"Step 3: Skipped (AI disabled or no jobs)")
        
        logger.info(f"\n✓ Final pipeline result: {len(final_jobs)} relevant jobs")
        
        # Update database with scores
        if final_jobs:
            logger.info(f"\nUpdating database with filter results...")
            updated = 0
            for job in final_jobs:
                updates = {}
                if 'keyword_match_count' in job:
                    updates['keyword_match_count'] = job['keyword_match_count']
                if 'relevance_score' in job:
                    updates['relevance_score'] = job['relevance_score']
                
                if updates:
                    db.update_job(job['job_hash'], updates)
                    updated += 1
            
            logger.info(f"✓ Updated {updated} jobs in database")
        
    except Exception as e:
        logger.error(f"✗ Error in combined pipeline: {e}")
        import traceback
        traceback.print_exc()
    
    logger.info("\n" + "=" * 60)
    logger.info("✅ Filter tests complete!")
    logger.info("=" * 60)


if __name__ == "__main__":
    test_filters()
