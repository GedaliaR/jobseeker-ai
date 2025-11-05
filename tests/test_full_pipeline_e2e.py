"""
End-to-end integration test for the full job seeker pipeline.

This test validates the complete workflow:
1. Scrape jobs from a source
2. Filter jobs using keyword + AI filters
3. Generate tailored resumes for top matches

Unlike unit tests that mock components, this tests actual integration.
"""

import os
import sys
import tempfile
import shutil
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from src.db.database import Database
from src.scrapers.remoteok_scraper import RemoteOKScraper
from src.filters.keyword_filter import KeywordFilter
from src.filters.ai_filter import AIFilter
from src.resume_builder.resume_generator import ResumeGenerator
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class TestFullPipelineE2E:
    """End-to-end integration tests for the job seeker pipeline."""
    
    @pytest.fixture
    def temp_db_path(self):
        """Create a temporary database for testing."""
        temp_dir = tempfile.mkdtemp()
        db_path = os.path.join(temp_dir, 'test_e2e.db')
        yield db_path
        # Cleanup
        shutil.rmtree(temp_dir, ignore_errors=True)
    
    @pytest.fixture
    def config(self, temp_db_path):
        """Test configuration."""
        return {
            'storage': {
                'type': 'sqlite',
                'db_path': temp_db_path
            },
            'user': {
                'name': 'Test User',
                'email': 'test@example.com'
            },
            'resume': {
                'base_resume': 'data/base_resume.docx'
            },
            'filters': {
                'keywords': ['Python', 'Java', 'Backend', 'Software Engineer'],
                'ai': {
                    'threshold': 0.4,
                    'model': 'gpt-4o-mini'
                }
            },
            'openai': {
                'model': 'gpt-4o-mini',
                'temperature': 0.7
            }
        }
    
    @pytest.fixture
    def database(self, config):
        """Initialize database."""
        return Database(config)
    
    @pytest.fixture
    def temp_resume_dir(self):
        """Create temporary directory for generated resumes."""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir, ignore_errors=True)
    
    def test_scrape_to_database_integration(self, config, database):
        """
        Test that scraped jobs are properly stored in database.
        
        Validates:
        - Scraper returns Job objects/dicts
        - Database accepts and stores them
        - Jobs can be retrieved with correct attributes
        """
        logger.info("Testing scrape → database integration...")
        
        # Scrape limited jobs
        scraper = RemoteOKScraper(config, max_jobs=3)
        jobs = scraper.scrape(query="developer")
        
        assert len(jobs) > 0, "Scraper should return at least 1 job"
        assert len(jobs) <= 3, "Scraper should respect max_jobs limit"
        
        # Add to database
        added, updated, skipped = database.bulk_add_jobs(jobs)
        
        assert added > 0, "At least one job should be added to database"
        
        # Retrieve from database
        db_jobs = database.get_all_jobs(limit=10)
        
        assert len(db_jobs) == added, "Retrieved jobs should match added count"
        
        # Validate job attributes
        for job in db_jobs:
            assert hasattr(job, 'title'), "Job should have title attribute"
            assert hasattr(job, 'company'), "Job should have company attribute"
            assert hasattr(job, 'description'), "Job should have description attribute"
            assert job.title is not None, "Job title should not be None"
            assert job.company is not None, "Job company should not be None"
        
        logger.info(f"✓ Successfully scraped {len(jobs)} jobs and stored in database")
    
    def test_database_to_filter_integration(self, config, database):
        """
        Test that database Job objects work with filters.
        
        Validates:
        - Database returns proper Job objects
        - KeywordFilter accepts Job objects
        - AIFilter accepts Job objects
        - Filters update job attributes correctly
        """
        logger.info("Testing database → filter integration...")
        
        # Scrape and add jobs
        scraper = RemoteOKScraper(config, max_jobs=5)
        jobs = scraper.scrape(query="software engineer")
        database.bulk_add_jobs(jobs)
        
        # Get jobs from database (as Job objects)
        db_jobs = database.get_all_jobs(limit=5)
        assert len(db_jobs) > 0, "Should have jobs in database"
        
        # Test keyword filter
        keyword_filter = KeywordFilter(config['filters']['keywords'])
        filtered_jobs = keyword_filter.filter_jobs(db_jobs)
        
        assert isinstance(filtered_jobs, list), "Filter should return list"
        for job in filtered_jobs:
            assert hasattr(job, 'keyword_match_count'), "Job should have keyword_match_count after filtering"
            assert job.keyword_match_count is not None, "keyword_match_count should be set"
        
        # Test AI filter (on subset to save API costs)
        ai_filter = AIFilter(config)
        scored_jobs = ai_filter.filter_jobs(db_jobs[:2])  # Only score 2 jobs
        
        assert len(scored_jobs) <= 2, "Should return at most 2 jobs"
        for job in scored_jobs:
            assert hasattr(job, 'relevance_score'), "Job should have relevance_score after AI filtering"
            assert job.relevance_score is not None, "relevance_score should be set"
            assert 0.0 <= job.relevance_score <= 1.0, "Score should be between 0 and 1"
        
        # Update database with scores
        for job in scored_jobs:
            database.update_job(job.job_hash, {
                'relevance_score': job.relevance_score,
                'keyword_match_count': job.keyword_match_count
            })
        
        # Verify scores persisted
        updated_jobs = database.search_jobs(min_relevance=0.0)
        assert len(updated_jobs) >= len(scored_jobs), "Should find scored jobs in database"
        
        logger.info(f"✓ Successfully filtered {len(scored_jobs)} jobs with keyword + AI filters")
    
    def test_filter_to_resume_integration(self, config, database, temp_resume_dir):
        """
        Test that filtered jobs can generate resumes.
        
        Validates:
        - ResumeGenerator accepts Job objects from database
        - Generated resumes are actual files
        - Resume paths are returned correctly
        """
        logger.info("Testing filter → resume generation integration...")
        
        # Scrape, filter, and score jobs
        scraper = RemoteOKScraper(config, max_jobs=3)
        jobs = scraper.scrape(query="developer")
        database.bulk_add_jobs(jobs)
        
        db_jobs = database.get_all_jobs(limit=3)
        
        # Score with AI (limit to 2 to save costs)
        ai_filter = AIFilter(config)
        scored_jobs = ai_filter.filter_jobs(db_jobs[:2])
        
        # Update database
        for job in scored_jobs:
            database.update_job(job.job_hash, {
                'relevance_score': job.relevance_score
            })
        
        # Get top scored jobs
        top_jobs = database.search_jobs(min_relevance=0.0)
        assert len(top_jobs) > 0, "Should have scored jobs"
        
        # Generate resumes
        resume_gen = ResumeGenerator(config)
        results = resume_gen.generate_batch(top_jobs[:1], temp_resume_dir)  # Generate 1 resume
        
        assert len(results) > 0, "Should generate at least 1 resume"
        
        # Validate resume files exist
        for job_hash, resume_path in results.items():
            assert os.path.exists(resume_path), f"Resume file should exist: {resume_path}"
            assert resume_path.endswith('.docx'), "Resume should be .docx file"
            
            # Check file size (should be > 0)
            file_size = os.path.getsize(resume_path)
            assert file_size > 0, "Resume file should not be empty"
        
        logger.info(f"✓ Successfully generated {len(results)} resume(s)")
    
    def test_database_search_contracts(self, config, database):
        """
        Test that Database.search_jobs() signature matches caller expectations.
        
        Validates contract between Database and Main.
        """
        logger.info("Testing Database.search_jobs() contract...")
        
        # Add test jobs
        scraper = RemoteOKScraper(config, max_jobs=3)
        jobs = scraper.scrape(query="engineer")
        database.bulk_add_jobs(jobs)
        
        # Test that search_jobs accepts min_relevance (not filters)
        try:
            results = database.search_jobs(min_relevance=0.4)
            assert isinstance(results, list), "search_jobs should return list"
        except TypeError as e:
            if 'filters' in str(e):
                pytest.fail("Database.search_jobs() should accept min_relevance parameter, not filters")
            raise
        
        # Test other parameters
        results_kw = database.search_jobs(keywords=["engineer"])
        assert isinstance(results_kw, list), "search_jobs with keywords should return list"
        
        results_company = database.search_jobs(company="Tech")
        assert isinstance(results_company, list), "search_jobs with company should return list"
        
        logger.info("✓ Database.search_jobs() contract validated")
    
    def test_full_pipeline_end_to_end(self, config, database, temp_resume_dir):
        """
        Complete end-to-end test: scrape → filter → generate resumes.
        
        This is the full integration test simulating user workflow.
        """
        logger.info("="*60)
        logger.info("RUNNING FULL E2E PIPELINE TEST")
        logger.info("="*60)
        
        # Step 1: Scrape jobs
        logger.info("Step 1: Scraping jobs...")
        scraper = RemoteOKScraper(config, max_jobs=5)
        scraped_jobs = scraper.scrape(query="software developer")
        assert len(scraped_jobs) > 0, "Should scrape at least 1 job"
        logger.info(f"  ✓ Scraped {len(scraped_jobs)} jobs")
        
        # Step 2: Store in database
        logger.info("Step 2: Storing in database...")
        added, updated, skipped = database.bulk_add_jobs(scraped_jobs)
        assert added > 0, "Should add at least 1 job to database"
        logger.info(f"  ✓ Added {added} jobs to database")
        
        # Step 3: Apply keyword filter
        logger.info("Step 3: Applying keyword filter...")
        db_jobs = database.get_all_jobs(limit=10)
        keyword_filter = KeywordFilter(config['filters']['keywords'])
        keyword_filtered = keyword_filter.filter_jobs(db_jobs)
        logger.info(f"  ✓ {len(keyword_filtered)} jobs passed keyword filter")
        
        # Step 4: Apply AI filter (limit to 2 jobs to save API costs)
        logger.info("Step 4: Applying AI filter...")
        ai_filter = AIFilter(config)
        ai_filtered = ai_filter.filter_jobs(keyword_filtered[:2])
        assert all(hasattr(j, 'relevance_score') for j in ai_filtered), "All jobs should have relevance_score"
        logger.info(f"  ✓ Scored {len(ai_filtered)} jobs with AI")
        
        # Step 5: Update database with scores
        logger.info("Step 5: Updating database with scores...")
        for job in ai_filtered:
            database.update_job(job.job_hash, {
                'relevance_score': job.relevance_score,
                'keyword_match_count': getattr(job, 'keyword_match_count', 0)
            })
        logger.info(f"  ✓ Updated {len(ai_filtered)} jobs in database")
        
        # Step 6: Get top jobs
        logger.info("Step 6: Retrieving top-scored jobs...")
        top_jobs = database.search_jobs(min_relevance=0.4)
        if len(top_jobs) == 0:
            # If no jobs above 0.4, get all scored jobs
            top_jobs = database.search_jobs(min_relevance=0.0)
        assert len(top_jobs) > 0, "Should have at least 1 scored job"
        logger.info(f"  ✓ Found {len(top_jobs)} jobs above threshold")
        
        # Step 7: Generate resumes
        logger.info("Step 7: Generating tailored resumes...")
        resume_gen = ResumeGenerator(config)
        results = resume_gen.generate_batch(top_jobs[:1], temp_resume_dir)
        assert len(results) > 0, "Should generate at least 1 resume"
        logger.info(f"  ✓ Generated {len(results)} resume(s)")
        
        # Step 8: Verify resume files
        logger.info("Step 8: Verifying resume files...")
        for job_hash, resume_path in results.items():
            assert os.path.exists(resume_path), f"Resume should exist: {resume_path}"
            file_size = os.path.getsize(resume_path)
            assert file_size > 0, "Resume should not be empty"
        logger.info(f"  ✓ All resumes verified")
        
        logger.info("="*60)
        logger.info("FULL E2E PIPELINE TEST PASSED ✓")
        logger.info("="*60)
        
        return {
            'scraped': len(scraped_jobs),
            'stored': added,
            'keyword_filtered': len(keyword_filtered),
            'ai_filtered': len(ai_filtered),
            'resumes_generated': len(results)
        }


if __name__ == '__main__':
    # Run tests with pytest
    pytest.main([__file__, '-v', '-s'])
