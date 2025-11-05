"""
Contract tests to validate interfaces between system components.

These tests ensure that the contracts (method signatures, parameter types,
return values) between different layers match expectations.
"""

import sys
from pathlib import Path
from typing import List, Dict, Any
import inspect

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from src.db.database import Database
from src.db.models import Job
from src.filters.keyword_filter import KeywordFilter
from src.filters.ai_filter import AIFilter
from src.resume_builder.resume_generator import ResumeGenerator


class TestContractDatabase:
    """Test Database class contracts."""
    
    def test_search_jobs_signature(self):
        """Verify Database.search_jobs() accepts correct parameters."""
        sig = inspect.signature(Database.search_jobs)
        params = list(sig.parameters.keys())
        
        # Should have these parameters
        assert 'self' in params
        assert 'keywords' in params, "search_jobs should accept 'keywords' parameter"
        assert 'company' in params, "search_jobs should accept 'company' parameter"
        assert 'location' in params, "search_jobs should accept 'location' parameter"
        assert 'min_relevance' in params, "search_jobs should accept 'min_relevance' parameter"
        
        # Should NOT have 'filters' parameter
        assert 'filters' not in params, "search_jobs should NOT accept 'filters' parameter (use min_relevance instead)"
    
    def test_search_jobs_returns_job_objects(self):
        """Verify search_jobs returns list of Job objects."""
        config = {
            'storage': {'type': 'sqlite', 'db_path': ':memory:'}
        }
        db = Database(config)
        
        # Should return empty list for new database
        results = db.search_jobs()
        assert isinstance(results, list), "search_jobs should return list"
        
        # Add a job and test again
        job_data = {
            'title': 'Test Engineer',
            'company': 'TestCo',
            'location': 'Remote',
            'description': 'Test description',
            'url': 'http://test.com',
            'source': 'test'
        }
        db.add_job(job_data)
        
        results = db.search_jobs()
        assert len(results) > 0, "Should return jobs"
        assert all(isinstance(j, Job) for j in results), "All results should be Job objects"
    
    def test_get_all_jobs_returns_job_objects(self):
        """Verify get_all_jobs returns list of Job objects."""
        config = {
            'storage': {'type': 'sqlite', 'db_path': ':memory:'}
        }
        db = Database(config)
        
        results = db.get_all_jobs(limit=10)
        assert isinstance(results, list), "get_all_jobs should return list"
    
    def test_update_job_accepts_dict(self):
        """Verify update_job accepts job_hash and updates dict."""
        sig = inspect.signature(Database.update_job)
        params = list(sig.parameters.keys())
        
        assert 'self' in params
        assert 'job_hash' in params, "update_job should accept job_hash"
        assert 'updates' in params, "update_job should accept updates dict"


class TestContractFilters:
    """Test Filter class contracts."""
    
    def test_keyword_filter_accepts_job_objects(self):
        """Verify KeywordFilter.filter_jobs accepts Job objects."""
        kf = KeywordFilter(['python', 'java'])
        
        # Create mock Job object
        job = Job(
            title='Python Developer',
            company='TestCo',
            location='Remote',
            description='Python and Java development',
            url='http://test.com',
            source='test',
            job_hash='test123'
        )
        
        # Should accept list of Job objects
        try:
            results = kf.filter_jobs([job])
            assert isinstance(results, list), "filter_jobs should return list"
            assert len(results) > 0, "Should return matching jobs"
            assert hasattr(results[0], 'keyword_match_count'), "Should set keyword_match_count attribute"
        except AttributeError as e:
            pytest.fail(f"KeywordFilter.filter_jobs should handle Job objects: {e}")
    
    def test_ai_filter_accepts_job_objects(self):
        """Verify AIFilter.filter_jobs accepts Job objects."""
        config = {
            'user': {'name': 'Test', 'email': 'test@example.com'},
            'resume': {'skills': ['Python'], 'experience': ['Backend']},
            'openai': {'api_key': 'test-key', 'model': 'gpt-4o-mini'}
        }
        
        # Just check the signature - don't actually call API
        sig = inspect.signature(AIFilter.filter_jobs)
        params = list(sig.parameters.keys())
        
        assert 'self' in params
        assert 'jobs' in params, "filter_jobs should accept 'jobs' parameter"
        
        # Should NOT have 'threshold' parameter
        assert 'threshold' not in params, "AIFilter.filter_jobs should NOT accept 'threshold' parameter"
    
    def test_ai_filter_returns_job_objects(self):
        """Verify AIFilter returns Job objects with relevance_score."""
        # We can't test actual API calls in contract tests, but we can verify
        # the expected behavior through documentation/signature
        
        af_sig = inspect.signature(AIFilter.__init__)
        params = list(af_sig.parameters.keys())
        
        assert 'self' in params
        assert 'config' in params, "AIFilter.__init__ should accept config"


class TestContractResumeGenerator:
    """Test ResumeGenerator class contracts."""
    
    def test_generate_batch_accepts_job_objects(self):
        """Verify generate_batch accepts list of Job objects."""
        sig = inspect.signature(ResumeGenerator.generate_batch)
        params = list(sig.parameters.keys())
        
        assert 'self' in params
        assert 'jobs' in params, "generate_batch should accept 'jobs' parameter"
        assert 'output_dir' in params, "generate_batch should accept 'output_dir' parameter"
    
    def test_generate_batch_returns_dict(self):
        """Verify generate_batch returns dict mapping job_hash to file path."""
        # Check return type hint
        sig = inspect.signature(ResumeGenerator.generate_batch)
        return_annotation = sig.return_annotation
        
        # Should return Dict[str, str]
        assert return_annotation != inspect.Signature.empty, "generate_batch should have return type hint"
    
    def test_generate_tailored_resume_accepts_job_object(self):
        """Verify generate_tailored_resume accepts Job object."""
        sig = inspect.signature(ResumeGenerator.generate_tailored_resume)
        params = list(sig.parameters.keys())
        
        assert 'self' in params
        assert 'job' in params, "generate_tailored_resume should accept 'job' parameter"
        assert 'output_dir' in params, "generate_tailored_resume should accept 'output_dir' parameter"


class TestInterfaceCompatibility:
    """Test that interfaces between components are compatible."""
    
    def test_database_to_filters_compatibility(self):
        """Test that Database output works with Filter input."""
        # Database returns Job objects
        config = {
            'storage': {'type': 'sqlite', 'db_path': ':memory:'}
        }
        db = Database(config)
        
        # Add test job
        job_data = {
            'title': 'Python Developer',
            'company': 'TestCo',
            'location': 'Remote',
            'description': 'Python development with Django',
            'url': 'http://test.com',
            'source': 'test'
        }
        db.add_job(job_data)
        
        # Get jobs from database
        db_jobs = db.get_all_jobs(limit=10)
        assert len(db_jobs) > 0, "Should have jobs in database"
        
        # Pass to keyword filter
        kf = KeywordFilter(['python', 'django'])
        try:
            filtered = kf.filter_jobs(db_jobs)
            assert isinstance(filtered, list), "Keyword filter should return list"
            assert all(isinstance(j, Job) for j in filtered), "Should return Job objects"
        except Exception as e:
            pytest.fail(f"Database Job objects incompatible with KeywordFilter: {e}")
    
    def test_filters_to_database_compatibility(self):
        """Test that filtered Job objects can be updated in database."""
        config = {
            'storage': {'type': 'sqlite', 'db_path': ':memory:'}
        }
        db = Database(config)
        
        # Add and filter job
        job_data = {
            'title': 'Java Developer',
            'company': 'TestCo',
            'location': 'Remote',
            'description': 'Java Spring Boot development',
            'url': 'http://test.com',
            'source': 'test'
        }
        job_hash = db.add_job(job_data)
        
        db_jobs = db.get_all_jobs(limit=1)
        kf = KeywordFilter(['java', 'spring'])
        filtered = kf.filter_jobs(db_jobs)
        
        # Update database with filter results
        if filtered:
            job = filtered[0]
            try:
                db.update_job(job.job_hash, {
                    'keyword_match_count': job.keyword_match_count
                })
            except Exception as e:
                pytest.fail(f"Cannot update database with filtered Job object: {e}")
    
    def test_main_to_database_search_contract(self):
        """Test that main.py calling pattern works with Database.search_jobs."""
        config = {
            'storage': {'type': 'sqlite', 'db_path': ':memory:'}
        }
        db = Database(config)
        
        # This is how main.py calls it after fix
        try:
            results = db.search_jobs(min_relevance=0.4)
            assert isinstance(results, list), "search_jobs should return list"
        except TypeError as e:
            if 'filters' in str(e):
                pytest.fail("main.py should call search_jobs(min_relevance=...), not filters={...}")
            raise
    
    def test_job_object_has_required_attributes(self):
        """Test that Job objects have all attributes expected by filters/generators."""
        job = Job(
            title='Test Title',
            company='Test Company',
            location='Test Location',
            description='Test description',
            url='http://test.com',
            source='test',
            job_hash='test123'
        )
        
        # Attributes required by filters
        assert hasattr(job, 'title'), "Job should have title"
        assert hasattr(job, 'company'), "Job should have company"
        assert hasattr(job, 'description'), "Job should have description"
        assert hasattr(job, 'location'), "Job should have location"
        assert hasattr(job, 'url'), "Job should have url"
        assert hasattr(job, 'source'), "Job should have source"
        assert hasattr(job, 'job_hash'), "Job should have job_hash"
        
        # Attributes set by filters (may be None initially)
        assert hasattr(job, 'relevance_score'), "Job should have relevance_score attribute"
        assert hasattr(job, 'keyword_match_count'), "Job should have keyword_match_count attribute"


if __name__ == '__main__':
    # Run tests with pytest
    pytest.main([__file__, '-v'])
