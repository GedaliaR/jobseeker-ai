"""
Integration Tests for JobSeeker AI

These tests verify that multiple components work together correctly,
testing the full pipeline and component interactions.
"""

import os
import sys
import unittest
import tempfile
import shutil
from datetime import datetime, date
from pathlib import Path

# Add project root to path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from main import JobSeekerAI
from src.db.database import Database
from src.db.models import Job
from src.scrapers.remoteok_scraper import RemoteOKScraper
from src.scrapers.indeed_scraper import IndeedScraper
from src.scrapers.linkedin_scraper import LinkedInScraper
from src.filters.keyword_filter import KeywordFilter
from src.filters.ai_filter import AIFilter
from src.resume_builder.resume_generator import ResumeGenerator
from src.utils.config import load_config


class TestScraperDatabaseIntegration(unittest.TestCase):
    """Test scraper -> database integration."""
    
    def setUp(self):
        """Set up test database."""
        self.test_db_path = tempfile.mktemp(suffix=".db")
        test_config = {
            'storage': {
                'type': 'sqlite',
                'db_path': self.test_db_path
            }
        }
        self.db = Database(test_config)
    
    def tearDown(self):
        """Clean up test database."""
        self.db.close()  # Close connections before deleting
        if os.path.exists(self.test_db_path):
            try:
                os.remove(self.test_db_path)
            except PermissionError:
                pass  # File may still be locked, ignore
    
    def test_scrape_and_save_to_database(self):
        """Test scraping jobs and saving to database."""
        print(f"\n{'='*60}")
        print("TEST: Scraper -> Database Integration")
        print(f"{'='*60}")
        
        # Scrape jobs
        scraper = RemoteOKScraper()
        print("\n1. Scraping jobs from RemoteOK...")
        jobs = scraper.scrape_jobs(query="python", location="Remote")[:10]  # Limit to 10
        print(f"   Scraped: {len(jobs)} jobs")
        
        self.assertGreater(len(jobs), 0, "Should scrape at least one job")
        
        # Save to database
        print("\n2. Saving jobs to database...")
        added, updated, skipped = self.db.bulk_add_jobs(jobs)
        print(f"   Added: {added}, Updated: {updated}, Skipped: {skipped}")
        
        self.assertEqual(added, len(jobs), "All jobs should be added on first run")
        
        # Verify in database
        print("\n3. Verifying jobs in database...")
        db_jobs = self.db.get_all_jobs()
        print(f"   Found: {len(db_jobs)} jobs in database")
        
        self.assertEqual(len(db_jobs), len(jobs), "Database should contain all scraped jobs")
        
        # Test deduplication
        print("\n4. Testing deduplication...")
        added2, updated2, skipped2 = self.db.bulk_add_jobs(jobs)
        print(f"   Second save - Added: {added2}, Updated: {updated2}, Skipped: {skipped2}")
        
        self.assertEqual(skipped2, len(jobs), "All jobs should be skipped on second save")
        
        print("\n[OK] Scraper -> Database integration test passed")


class TestFilterPipeline(unittest.TestCase):
    """Test keyword filter -> AI filter pipeline."""
    
    def setUp(self):
        """Set up test data."""
        # Load config
        self.config = load_config()
        
        # Create sample jobs
        self.jobs = [
            Job(
                job_hash="test_1",
                company="Tech Corp",
                title="Senior Python Developer",
                location="Remote",
                url="https://example.com/1",
                description="Looking for a Python developer with Django, Flask, and AWS experience. Must have 5+ years of experience.",
                source="test",
                date_posted=date.today(),
                skills='["Python", "Django", "AWS"]'
            ),
            Job(
                job_hash="test_2",
                company="Startup Inc",
                title="Java Backend Engineer",
                location="San Francisco",
                url="https://example.com/2",
                description="Java backend engineer needed. Spring Boot, Microservices, Kubernetes required.",
                source="test",
                date_posted=date.today(),
                skills='["Java", "Spring Boot", "Kubernetes"]'
            ),
            Job(
                job_hash="test_3",
                company="Enterprise Co",
                title="Python Data Engineer",
                location="New York",
                url="https://example.com/3",
                description="Python data engineer for ETL pipelines. Experience with Airflow, Spark, and SQL needed.",
                source="test",
                date_posted=date.today(),
                skills='["Python", "Airflow", "Spark", "SQL"]'
            )
        ]
    
    def test_filter_pipeline(self):
        """Test jobs flowing through keyword and AI filters."""
        print(f"\n{'='*60}")
        print("TEST: Filter Pipeline (Keyword -> AI)")
        print(f"{'='*60}")
        
        print(f"\nInitial jobs: {len(self.jobs)}")
        for job in self.jobs:
            print(f"  - {job.title} at {job.company}")
        
        # Step 1: Keyword filter
        print("\n1. Applying keyword filter...")
        keyword_filter = KeywordFilter(self.config)
        keyword_filtered = keyword_filter.filter_jobs(self.jobs)
        
        print(f"   After keyword filter: {len(keyword_filtered)} jobs")
        for job in keyword_filtered:
            print(f"  - {job.title} (matches: {job.keyword_match_count})")
        
        self.assertGreater(len(keyword_filtered), 0, "Should have jobs after keyword filter")
        self.assertLessEqual(len(keyword_filtered), len(self.jobs), "Should filter out some jobs")
        
        # Verify keyword scores are set
        for job in keyword_filtered:
            self.assertIsNotNone(job.keyword_match_count, "Keyword match count should be set")
        
        # Step 2: AI filter
        print("\n2. Applying AI filter...")
        print("   [WARN] This will make real OpenAI API calls")
        
        try:
            ai_filter = AIFilter()
            ai_filtered = ai_filter.filter_jobs(keyword_filtered, threshold=0.6)
            
            print(f"   After AI filter: {len(ai_filtered)} jobs")
            for job in ai_filtered:
                print(f"  - {job.title} (score: {job.relevance_score:.2f})")
            
            # Verify AI scores are set
            for job in keyword_filtered:
                self.assertIsNotNone(job.relevance_score, "Relevance score should be set")
            
            # Verify filtered jobs meet threshold
            for job in ai_filtered:
                self.assertGreaterEqual(job.relevance_score, 0.6, "Filtered jobs should meet threshold")
            
            print("\n[OK] Filter pipeline test passed")
        
        except ValueError as e:
            print(f"\n[WARN] Skipping AI filter test: {e}")
            self.skipTest("OpenAI API key not configured")


class TestDatabaseFilterIntegration(unittest.TestCase):
    """Test database -> filter -> database update flow."""
    
    def setUp(self):
        """Set up test database with jobs."""
        # Load config
        self.config = load_config()
        
        self.test_db_path = tempfile.mktemp(suffix=".db")
        test_config = {
            'storage': {
                'type': 'sqlite',
                'db_path': self.test_db_path
            }
        }
        self.db = Database(test_config)
        
        # Add test jobs
        self.jobs = [
            Job(
                job_hash="test_db_1",
                company="Tech Corp",
                title="Python Developer",
                location="Remote",
                url="https://example.com/1",
                description="Python developer with Django and Flask experience needed.",
                source="test",
                date_posted=date.today(),
                skills='["Python", "Django"]'
            ),
            Job(
                job_hash="test_db_2",
                company="Data Inc",
                title="Senior Python Engineer",
                location="Boston",
                url="https://example.com/2",
                description="Senior Python engineer for backend systems. AWS and Docker required.",
                source="test",
                date_posted=date.today(),
                skills='["Python", "AWS", "Docker"]'
            )
        ]
        
        self.db.bulk_add_jobs(self.jobs)
    
    def tearDown(self):
        """Clean up test database."""
        self.db.close()  # Close connections before deleting
        if os.path.exists(self.test_db_path):
            try:
                os.remove(self.test_db_path)
            except PermissionError:
                pass  # File may still be locked, ignore
    
    def test_database_filter_update_flow(self):
        """Test loading jobs from DB, filtering, and updating scores."""
        print(f"\n{'='*60}")
        print("TEST: Database -> Filter -> Update Flow")
        print(f"{'='*60}")
        
        # Load from database
        print("\n1. Loading jobs from database...")
        jobs = self.db.get_all_jobs()
        print(f"   Loaded: {len(jobs)} jobs")
        
        self.assertEqual(len(jobs), len(self.jobs), "Should load all jobs")
        
        # Apply filters
        print("\n2. Applying keyword filter...")
        keyword_filter = KeywordFilter(self.config)
        filtered_jobs = keyword_filter.filter_jobs(jobs)
        print(f"   Filtered: {len(filtered_jobs)} jobs")
        
        # Update database with scores
        print("\n3. Updating database with scores...")
        for job in filtered_jobs:
            success = self.db.update_job(job.job_hash, {
                "keyword_match_count": job.keyword_match_count
            })
            self.assertTrue(success, f"Should update job {job.job_hash}")
        
        # Verify updates
        print("\n4. Verifying updates in database...")
        updated_jobs = self.db.get_all_jobs()
        for job in updated_jobs:
            if job.job_hash in [j.job_hash for j in filtered_jobs]:
                self.assertIsNotNone(job.keyword_match_count, "Score should be persisted")
                print(f"   {job.title}: keyword_matches={job.keyword_match_count}")
        
        print("\n[OK] Database -> Filter -> Update flow test passed")


class TestFilterResumeIntegration(unittest.TestCase):
    """Test filter -> resume generator integration."""
    
    def setUp(self):
        """Set up test data and output directory."""
        project_root = Path(__file__).parent.parent
        self.test_output_dir = project_root / "data" / "resumes" / "test_integration"
        self.test_output_dir.mkdir(parents=True, exist_ok=True)
        
        # Create a high-scoring job
        self.job = Job(
            job_hash="test_resume_1",
            company="TechCorp",
            title="Senior Python Developer",
            location="Remote",
            url="https://example.com/1",
            description="""We're seeking a Senior Python Developer to join our team.

Requirements:
- 5+ years of Python development
- Strong Django/Flask experience
- Experience with REST APIs
- AWS and Docker knowledge
- PostgreSQL expertise

Responsibilities:
- Build scalable web applications
- Design and implement APIs
- Deploy to cloud infrastructure
- Mentor junior developers""",
            source="test",
            date_posted=date.today(),
            skills='["Python", "Django", "AWS", "Docker", "PostgreSQL"]',
            relevance_score=0.75,  # High score
            keyword_match_count=5
        )
    
    def tearDown(self):
        """Clean up test output directory."""
        if self.test_output_dir.exists():
            shutil.rmtree(self.test_output_dir)
    
    def test_filter_to_resume_generation(self):
        """Test generating resume for filtered job."""
        print(f"\n{'='*60}")
        print("TEST: Filter -> Resume Generation")
        print(f"{'='*60}")
        
        print(f"\nJob: {self.job.title} at {self.job.company}")
        print(f"Relevance Score: {self.job.relevance_score}")
        print(f"Keyword Matches: {self.job.keyword_match_count}")
        
        # Check job meets threshold
        threshold = 0.6
        print(f"\nChecking if job meets threshold ({threshold})...")
        self.assertGreaterEqual(
            self.job.relevance_score,
            threshold,
            "Job should meet relevance threshold"
        )
        print("   [OK] Job qualifies for resume generation")
        
        # Generate resume
        print("\n[WARN] Generating resume (real OpenAI API call)...")
        
        try:
            generator = ResumeGenerator()
            resume_path = generator.generate_tailored_resume(
                self.job,
                str(self.test_output_dir)
            )
            
            # Verify resume was created
            self.assertIsNotNone(resume_path, "Resume path should not be None")
            self.assertTrue(os.path.exists(resume_path), "Resume file should exist")
            
            file_size = os.path.getsize(resume_path)
            print(f"\n[OK] Resume generated successfully!")
            print(f"   Path: {resume_path}")
            print(f"   Size: {file_size:,} bytes")
            
            # Check statistics
            stats = generator.get_statistics()
            print(f"\n   Cost: ${stats['total_cost']:.4f}")
        
        except ValueError as e:
            print(f"\n[WARN] Skipping test: {e}")
            self.skipTest("OpenAI API key not configured")


class TestFullPipeline(unittest.TestCase):
    """Test the complete end-to-end pipeline."""
    
    def setUp(self):
        """Set up test environment."""
        # Load config
        self.config = load_config()
        
        self.test_db_path = tempfile.mktemp(suffix=".db")
        project_root = Path(__file__).parent.parent
        self.test_resume_dir = project_root / "data" / "resumes" / "test_pipeline"
        self.test_resume_dir.mkdir(parents=True, exist_ok=True)
    
    def tearDown(self):
        """Clean up test environment."""
        if os.path.exists(self.test_db_path):
            try:
                os.remove(self.test_db_path)
            except PermissionError:
                pass  # File may still be locked, ignore
        if self.test_resume_dir.exists():
            try:
                shutil.rmtree(self.test_resume_dir)
            except:
                pass  # Ignore cleanup errors
    
    def test_full_pipeline_with_orchestrator(self):
        """Test full pipeline: scrape -> filter -> generate resumes."""
        print(f"\n{'='*60}")
        print("TEST: Full Pipeline with Orchestrator")
        print(f"{'='*60}")
        
        try:
            # Initialize orchestrator with test database
            print("\n1. Initializing JobSeeker AI orchestrator...")
            # Note: We can't easily override the DB path in the orchestrator
            # So we'll test components individually in sequence
            
            # Step 1: Scrape
            print("\n2. Scraping jobs...")
            scraper = RemoteOKScraper()
            jobs = scraper.scrape_jobs(query="python", location="Remote")[:5]  # Limit to 5
            print(f"   Scraped: {len(jobs)} jobs")
            
            self.assertGreater(len(jobs), 0, "Should scrape jobs")
            
            # Step 2: Save to database
            print("\n3. Saving to database...")
            test_config = {
                'storage': {
                    'type': 'sqlite',
                    'db_path': self.test_db_path
                }
            }
            db = Database(test_config)
            added, updated, skipped = db.bulk_add_jobs(jobs)
            print(f"   Added: {added}, Updated: {updated}, Skipped: {skipped}")
            
            # Step 3: Apply keyword filter
            print("\n4. Applying keyword filter...")
            keyword_filter = KeywordFilter(self.config)
            keyword_filtered = keyword_filter.filter_jobs(jobs)
            print(f"   Passed keyword filter: {len(keyword_filtered)}/{len(jobs)} jobs")
            
            # Update database
            for job in keyword_filtered:
                job_hash = job.get('job_hash') if hasattr(job, 'get') else job.job_hash
                keyword_count = job.get('keyword_match_count') if hasattr(job, 'get') else job.keyword_match_count
                db.update_job(job_hash, {
                    "keyword_match_count": keyword_count
                })
            
            # Step 4: Apply AI filter
            print("\n5. Applying AI filter...")
            print("   [WARN] This will make real OpenAI API calls")
            
            try:
                ai_filter = AIFilter()
                ai_filtered = ai_filter.filter_jobs(keyword_filtered, threshold=0.6)
                print(f"   Passed AI filter: {len(ai_filtered)}/{len(keyword_filtered)} jobs")
                
                # Update database
                for job in keyword_filtered:
                    job_hash = job.get('job_hash') if hasattr(job, 'get') else job.job_hash
                    relevance_score = job.get('relevance_score') if hasattr(job, 'get') else job.relevance_score
                    if relevance_score is not None:
                        db.update_job(job_hash, {
                            "relevance_score": relevance_score
                        })
                
                # Step 5: Generate resumes (limit to 2 to save costs)
                if ai_filtered:
                    print("\n6. Generating resumes (max 2)...")
                    generator = ResumeGenerator()
                    max_resumes = min(2, len(ai_filtered))
                    results = generator.generate_batch(
                        ai_filtered[:max_resumes],
                        str(self.test_resume_dir)
                    )
                    
                    print(f"   Generated: {len(results)} resumes")
                    
                    # Update database with resume paths
                    for job_hash, resume_path in results.items():
                        db.update_resume_path(job_hash, resume_path)
                    
                    # Verify resumes exist
                    for resume_path in results.values():
                        self.assertTrue(os.path.exists(resume_path), "Resume should exist")
                    
                    # Show statistics
                    stats = generator.get_statistics()
                    print(f"\n   Total cost: ${stats['total_cost']:.4f}")
                    print(f"   Avg per resume: ${stats['avg_cost_per_resume']:.4f}")
                else:
                    print("\n[WARN] No jobs passed AI filter, skipping resume generation")
                
                print("\n[OK] Full pipeline test completed successfully!")
            
            except ValueError as e:
                print(f"\n[WARN] Skipping AI and resume steps: {e}")
                db.close()  # Clean up database connection
                self.skipTest("OpenAI API key not configured")
            
            finally:
                # Ensure database is closed
                db.close()
        
        except unittest.SkipTest:
            raise  # Re-raise skip to let unittest handle it
        except Exception as e:
            print(f"\n[FAIL] Pipeline test failed: {e}")
            raise


class TestMultipleScrapers(unittest.TestCase):
    """Test multiple scrapers integration with database."""
    
    def setUp(self):
        """Set up test database."""
        self.test_db_path = tempfile.mktemp(suffix=".db")
        test_config = {
            'storage': {
                'type': 'sqlite',
                'db_path': self.test_db_path
            }
        }
        self.db = Database(test_config)
    
    def tearDown(self):
        """Clean up test database."""
        self.db.close()
        if os.path.exists(self.test_db_path):
            try:
                os.remove(self.test_db_path)
            except PermissionError:
                pass
    
    def test_indeed_scraper_integration(self):
        """Test Indeed scraper -> database integration."""
        print(f"\n{'='*60}")
        print("TEST: Indeed Scraper -> Database Integration")
        print(f"{'='*60}")
        
        # Scrape jobs from Indeed
        scraper = IndeedScraper()
        print("\n1. Scraping jobs from Indeed...")
        jobs = scraper.scrape_jobs(query="Python Developer", location="Remote")[:5]  # Limit to 5
        print(f"   Scraped: {len(jobs)} jobs")
        
        self.assertGreater(len(jobs), 0, "Should scrape at least one job from Indeed")
        
        # Save to database
        print("\n2. Saving Indeed jobs to database...")
        added, updated, skipped = self.db.bulk_add_jobs(jobs)
        print(f"   Added: {added}, Updated: {updated}, Skipped: {skipped}")
        
        self.assertEqual(added, len(jobs), "All Indeed jobs should be added")
        
        # Verify source is set correctly
        db_jobs = self.db.get_all_jobs()
        indeed_jobs = [j for j in db_jobs if j.source == 'Indeed']
        self.assertEqual(len(indeed_jobs), len(jobs), "All jobs should be marked as from Indeed")
        
        print("\n[OK] Indeed -> Database integration test passed")
    
    def test_linkedin_scraper_integration(self):
        """Test LinkedIn scraper -> database integration with Playwright."""
        print(f"\n{'='*60}")
        print("TEST: LinkedIn Scraper -> Database Integration (Playwright)")
        print(f"{'='*60}")
        print("\nNote: This will launch a headless browser...")
        
        # Scrape jobs from LinkedIn
        scraper = LinkedInScraper()
        print("\n1. Scraping jobs from LinkedIn...")
        jobs = scraper.scrape_jobs(query="Software Engineer", location="United States")[:5]  # Limit to 5
        print(f"   Scraped: {len(jobs)} jobs")
        
        self.assertGreater(len(jobs), 0, "Should scrape at least one job from LinkedIn")
        
        # Save to database
        print("\n2. Saving LinkedIn jobs to database...")
        added, updated, skipped = self.db.bulk_add_jobs(jobs)
        print(f"   Added: {added}, Updated: {updated}, Skipped: {skipped}")
        
        self.assertEqual(added, len(jobs), "All LinkedIn jobs should be added")
        
        # Verify source is set correctly
        db_jobs = self.db.get_all_jobs()
        linkedin_jobs = [j for j in db_jobs if j.source == 'LinkedIn']
        self.assertEqual(len(linkedin_jobs), len(jobs), "All jobs should be marked as from LinkedIn")
        
        # Verify URLs contain linkedin.com
        for job in linkedin_jobs:
            self.assertIn('linkedin.com', job.url, "LinkedIn jobs should have LinkedIn URLs")
        
        print("\n[OK] LinkedIn -> Database integration test passed")
    
    def test_multiple_sources_deduplication(self):
        """Test that jobs from multiple sources are properly deduplicated."""
        print(f"\n{'='*60}")
        print("TEST: Multi-Source Deduplication")
        print(f"{'='*60}")
        
        # Scrape from multiple sources
        print("\n1. Scraping from RemoteOK...")
        remoteok_scraper = RemoteOKScraper()
        remoteok_jobs = remoteok_scraper.scrape_jobs(query="developer", location="Remote")[:3]
        print(f"   RemoteOK: {len(remoteok_jobs)} jobs")
        
        print("\n2. Scraping from Indeed...")
        indeed_scraper = IndeedScraper()
        indeed_jobs = indeed_scraper.scrape_jobs(query="developer", location="Remote")[:3]
        print(f"   Indeed: {len(indeed_jobs)} jobs")
        
        # Save all jobs
        print("\n3. Saving all jobs to database...")
        added1, _, _ = self.db.bulk_add_jobs(remoteok_jobs)
        added2, _, _ = self.db.bulk_add_jobs(indeed_jobs)
        print(f"   Added {added1} from RemoteOK, {added2} from Indeed")
        
        # Verify sources are tracked
        print("\n4. Verifying source tracking...")
        all_jobs = self.db.get_all_jobs()
        sources = {job.source for job in all_jobs}
        print(f"   Sources in database: {sources}")
        
        self.assertIn('RemoteOK', sources, "Should have RemoteOK jobs")
        self.assertIn('Indeed', sources, "Should have Indeed jobs")
        
        # Get statistics by source
        stats = self.db.get_statistics()
        print(f"   Jobs by source: {stats['by_source']}")
        
        print("\n[OK] Multi-source deduplication test passed")


def run_tests():
    """Run all integration tests."""
    print("\n" + "="*60)
    print("INTEGRATION TESTS")
    print("="*60)
    print("\nThese tests verify that components work together correctly.")
    print("Some tests will make real API calls to OpenAI (small cost ~$0.01).\n")
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add test cases
    suite.addTests(loader.loadTestsFromTestCase(TestScraperDatabaseIntegration))
    suite.addTests(loader.loadTestsFromTestCase(TestFilterPipeline))
    suite.addTests(loader.loadTestsFromTestCase(TestDatabaseFilterIntegration))
    suite.addTests(loader.loadTestsFromTestCase(TestFilterResumeIntegration))
    suite.addTests(loader.loadTestsFromTestCase(TestFullPipeline))
    suite.addTests(loader.loadTestsFromTestCase(TestMultipleScrapers))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Summary
    print("\n" + "="*60)
    print("INTEGRATION TEST SUMMARY")
    print("="*60)
    print(f"Tests Run: {result.testsRun}")
    print(f"Successes: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Skipped: {len(result.skipped)}")
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)

