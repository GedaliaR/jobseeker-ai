"""
Tests for Resume Builder functionality.

Tests the AI-powered resume generation, template handling, and DOCX creation.
"""

import os
import sys
import unittest
from datetime import datetime
from pathlib import Path

# Add project root to path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from src.resume_builder.templates import ResumeTemplate
from src.resume_builder.resume_generator import ResumeGenerator
from src.db.models import Job
from src.utils.config import load_config


class TestResumeTemplate(unittest.TestCase):
    """Test resume template handling."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Use absolute path relative to project root
        project_root = Path(__file__).parent.parent
        self.test_output_dir = project_root / "data" / "resumes" / "test"
        self.test_output_dir.mkdir(parents=True, exist_ok=True)
        self.test_output_dir = str(self.test_output_dir)
    
    def test_template_initialization(self):
        """Test that template can be initialized."""
        template = ResumeTemplate()
        self.assertIsNotNone(template)
        self.assertIsNotNone(template.base_doc)
        print(f"✓ Template initialized successfully")
    
    def test_template_info(self):
        """Test getting template information."""
        template = ResumeTemplate()
        info = template.get_template_info()
        
        self.assertIn("path", info)
        self.assertIn("exists", info)
        self.assertIn("paragraphs", info)
        self.assertIn("sections", info)
        
        print(f"\nTemplate Info:")
        print(f"  Path: {info['path']}")
        print(f"  Exists: {info['exists']}")
        print(f"  Paragraphs: {info['paragraphs']}")
        print(f"  Sections: {info['sections']}")
    
    def test_extract_sections(self):
        """Test extracting sections from resume."""
        template = ResumeTemplate()
        sections = template.extract_sections()
        
        self.assertIsInstance(sections, dict)
        print(f"\n✓ Extracted {len(sections)} sections from resume")
        
        for section_name in sections.keys():
            print(f"  - {section_name}")
    
    def test_get_full_text(self):
        """Test getting full resume text."""
        template = ResumeTemplate()
        full_text = template.get_full_text()
        
        self.assertIsInstance(full_text, str)
        print(f"\n✓ Full resume text: {len(full_text)} characters")
    
    def test_create_from_text(self):
        """Test creating a resume from plain text."""
        template = ResumeTemplate()
        
        test_content = """John Doe
Email: john@example.com | Phone: (123) 456-7890

PROFESSIONAL SUMMARY:
Experienced software engineer with 5 years in web development.

EXPERIENCE:
Senior Developer at Tech Corp (2020-2023)
- Led development of cloud-based applications
- Mentored junior developers

SKILLS:
Python, JavaScript, React, AWS, Docker

EDUCATION:
BS in Computer Science, University of Tech (2019)
"""
        
        output_path = os.path.join(self.test_output_dir, "test_from_text.docx")
        success = template.create_from_text(test_content, output_path)
        
        self.assertTrue(success)
        self.assertTrue(os.path.exists(output_path))
        print(f"\n✓ Created resume from text at {output_path}")
    
    def test_create_tailored_resume(self):
        """Test creating a tailored resume."""
        template = ResumeTemplate()
        
        tailored_content = {
            "header": "John Doe\njohn@example.com | (123) 456-7890",
            "summary": "Python developer with expertise in web applications and cloud infrastructure.",
            "experience": "Senior Developer at Tech Corp\n- Built scalable web applications\n- Deployed on AWS",
            "skills": "Python, Django, Flask, AWS, Docker, PostgreSQL",
            "education": "BS Computer Science, University of Tech, 2019"
        }
        
        output_path = os.path.join(self.test_output_dir, "test_tailored.docx")
        success = template.create_tailored_resume(
            tailored_content,
            output_path,
            job_title="Python Developer",
            company="Test Company"
        )
        
        self.assertTrue(success)
        self.assertTrue(os.path.exists(output_path))
        print(f"\n✓ Created tailored resume at {output_path}")


class TestResumeGenerator(unittest.TestCase):
    """Test AI-powered resume generation."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Use absolute path relative to project root
        project_root = Path(__file__).parent.parent
        self.test_output_dir = project_root / "data" / "resumes" / "test"
        self.test_output_dir.mkdir(parents=True, exist_ok=True)
        self.test_output_dir = str(self.test_output_dir)
        
        # Create a sample job
        self.sample_job = Job(
            job_hash="test_" + datetime.now().strftime("%Y%m%d%H%M%S"),
            company="TechCorp Inc",
            title="Senior Python Developer",
            location="Remote",
            url="https://example.com/job/123",
            description="""We are seeking a Senior Python Developer to join our team.

Requirements:
- 5+ years of Python development experience
- Strong experience with Django or Flask
- Experience with REST APIs and microservices
- Knowledge of Docker and AWS
- Experience with PostgreSQL or MySQL
- Strong problem-solving skills

Responsibilities:
- Design and develop scalable web applications
- Work with cross-functional teams
- Mentor junior developers
- Participate in code reviews
- Deploy applications to AWS

Nice to have:
- Experience with React or Vue.js
- Knowledge of CI/CD pipelines
- Experience with Kubernetes""",
            source="test",
            date_posted=datetime.now().date(),
            skills='["Python", "Django", "Flask", "AWS", "Docker", "PostgreSQL"]'
        )
    
    def test_generator_initialization(self):
        """Test that generator initializes correctly."""
        try:
            generator = ResumeGenerator()
            self.assertIsNotNone(generator)
            self.assertIsNotNone(generator.client)
            self.assertIsNotNone(generator.template)
            print(f"✓ ResumeGenerator initialized with model: {generator.model}")
        except ValueError as e:
            print(f"⚠ Skipping test - OpenAI not configured: {e}")
            self.skipTest("OpenAI API key not configured")
    
    def test_get_statistics(self):
        """Test getting generation statistics."""
        try:
            generator = ResumeGenerator()
            stats = generator.get_statistics()
            
            self.assertIn("resumes_generated", stats)
            self.assertIn("total_cost", stats)
            self.assertIn("avg_cost_per_resume", stats)
            
            print(f"\nGenerator Statistics:")
            print(f"  Resumes Generated: {stats['resumes_generated']}")
            print(f"  Total Cost: ${stats['total_cost']}")
            print(f"  Avg Cost per Resume: ${stats['avg_cost_per_resume']}")
        except ValueError as e:
            print(f"⚠ Skipping test - OpenAI not configured: {e}")
            self.skipTest("OpenAI API key not configured")
    
    def test_generate_tailored_resume(self):
        """Test generating a tailored resume for a job (uses real OpenAI API)."""
        try:
            generator = ResumeGenerator()
            
            print(f"\n{'='*60}")
            print(f"Testing Resume Generation with OpenAI")
            print(f"{'='*60}")
            print(f"Job: {self.sample_job.title} at {self.sample_job.company}")
            print(f"Location: {self.sample_job.location}")
            print(f"\nThis will make a real API call to OpenAI...")
            
            # Generate the resume
            resume_path = generator.generate_tailored_resume(
                self.sample_job,
                self.test_output_dir
            )
            
            # Check results
            if resume_path:
                self.assertTrue(os.path.exists(resume_path))
                file_size = os.path.getsize(resume_path)
                
                print(f"\n✓ Resume generated successfully!")
                print(f"  Path: {resume_path}")
                print(f"  Size: {file_size:,} bytes")
                
                # Get statistics
                stats = generator.get_statistics()
                print(f"\n  API Usage:")
                print(f"    Cost: ${stats['total_cost']:.4f}")
                print(f"    Resumes Generated: {stats['resumes_generated']}")
            else:
                self.fail("Resume generation returned None")
        
        except ValueError as e:
            print(f"⚠ Skipping test - OpenAI not configured: {e}")
            self.skipTest("OpenAI API key not configured")
        except Exception as e:
            print(f"✗ Error during resume generation: {e}")
            raise
    
    def test_batch_generation(self):
        """Test generating multiple resumes (uses real OpenAI API)."""
        try:
            generator = ResumeGenerator()
            
            # Create multiple sample jobs
            jobs = [
                Job(
                    job_hash=f"test_batch_1_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    company="StartupCo",
                    title="Backend Engineer",
                    location="San Francisco, CA",
                    url="https://example.com/job/1",
                    description="Backend engineer role requiring Python and PostgreSQL skills.",
                    source="test",
                    date_posted=datetime.now().date(),
                    skills='["Python", "PostgreSQL", "Redis"]'
                ),
                Job(
                    job_hash=f"test_batch_2_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    company="Enterprise Corp",
                    title="DevOps Engineer",
                    location="Remote",
                    url="https://example.com/job/2",
                    description="DevOps engineer with AWS and Docker experience needed.",
                    source="test",
                    date_posted=datetime.now().date(),
                    skills='["AWS", "Docker", "Kubernetes", "Python"]'
                )
            ]
            
            print(f"\n{'='*60}")
            print(f"Testing Batch Resume Generation")
            print(f"{'='*60}")
            print(f"Generating resumes for {len(jobs)} jobs...")
            print(f"⚠ This will make {len(jobs)} API calls to OpenAI\n")
            
            # Generate batch
            results = generator.generate_batch(jobs, self.test_output_dir)
            
            # Check results
            print(f"\n✓ Batch generation complete!")
            print(f"  Successfully generated: {len(results)}/{len(jobs)} resumes")
            
            for job_hash, resume_path in results.items():
                self.assertTrue(os.path.exists(resume_path))
                print(f"  - {os.path.basename(resume_path)}")
            
            # Get statistics
            stats = generator.get_statistics()
            print(f"\n  Total API Usage:")
            print(f"    Cost: ${stats['total_cost']:.4f}")
            print(f"    Avg per resume: ${stats['avg_cost_per_resume']:.4f}")
        
        except ValueError as e:
            print(f"⚠ Skipping test - OpenAI not configured: {e}")
            self.skipTest("OpenAI API key not configured")
        except Exception as e:
            print(f"✗ Error during batch generation: {e}")
            raise


def run_tests():
    """Run all tests with detailed output."""
    print("\n" + "="*60)
    print("RESUME BUILDER TESTS")
    print("="*60)
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add template tests (no API calls)
    suite.addTests(loader.loadTestsFromTestCase(TestResumeTemplate))
    
    # Add generator tests (with API calls)
    suite.addTests(loader.loadTestsFromTestCase(TestResumeGenerator))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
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
