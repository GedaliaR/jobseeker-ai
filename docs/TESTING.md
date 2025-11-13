# Testing Guide - JobSeeker AI

Comprehensive testing documentation for the JobSeeker AI system.

---

## Table of Contents

- [Overview](#overview)
- [Test Structure](#test-structure)
- [Running Tests](#running-tests)
- [Test Categories](#test-categories)
- [Writing New Tests](#writing-new-tests)
- [Continuous Integration](#continuous-integration)
- [Troubleshooting](#troubleshooting)

---

## Overview

JobSeeker AI uses a comprehensive testing strategy to ensure quality and reliability:

1. **Unit Tests** - Test individual components in isolation
2. **Integration Tests** - Test interactions between components
3. **Contract Tests** - Validate interfaces and method signatures
4. **End-to-End Tests** - Test complete pipeline workflows
5. **Quick Tests** - Fast smoke tests for manual verification

---

## Test Structure

```
tests/
├── __init__.py
├── README.md
│
├── Unit Tests
│   ├── test_database.py         # Database operations
│   ├── test_filters.py          # Keyword and AI filters
│   ├── test_resume_builder.py  # Resume generation
│   ├── test_indeed_scraper.py  # Indeed scraper
│   ├── test_linkedin_scraper.py # LinkedIn scraper
│   ├── test_remoteok_scraper.py # RemoteOK scraper
│   └── test_wellfound_scraper.py # Wellfound scraper
│
├── Integration Tests
│   ├── test_integration.py      # Component interactions
│   ├── test_full_pipeline_e2e.py # Complete pipeline
│   └── test_contracts.py        # Interface contracts
│
├── API Tests
│   ├── test_openai_api.py       # OpenAI API connectivity
│   └── test_resume_tailoring.py # Resume tailoring quality
│
└── Quick Tests (Manual Smoke Tests)
    ├── test_database_quick.py
    ├── test_linkedin_quick.py
    ├── test_playwright_quick.py
    ├── test_wellfound_quick.py
    ├── test_resume_builder_structure.py
    └── test_resume_structure.py
```

---

## Running Tests

### Prerequisites

```bash
# Activate virtual environment
.\.venv\Scripts\Activate.ps1  # Windows
source .venv/bin/activate      # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers (for scraper tests)
playwright install chromium
```

---

### Run All Tests

```bash
# Run all tests with pytest
pytest

# With verbose output
pytest -v

# With coverage report
pytest --cov=src --cov-report=html
```

---

### Run Specific Test Categories

**Unit Tests Only**:
```bash
pytest tests/test_database.py
pytest tests/test_filters.py
pytest tests/test_resume_builder.py
```

**Scraper Tests**:
```bash
pytest tests/test_remoteok_scraper.py
pytest tests/test_indeed_scraper.py
pytest tests/test_linkedin_scraper.py
pytest tests/test_wellfound_scraper.py
```

**Integration Tests**:
```bash
pytest tests/test_integration.py
pytest tests/test_contracts.py
pytest tests/test_full_pipeline_e2e.py
```

**API Tests** (requires OpenAI key):
```bash
pytest tests/test_openai_api.py
pytest tests/test_resume_tailoring.py
```

**Quick Tests** (manual smoke tests):
```bash
python tests/quick/test_database_quick.py
python tests/quick/test_linkedin_quick.py
python tests/quick/test_playwright_quick.py
```

---

### Run Specific Tests

```bash
# Run single test file
pytest tests/test_database.py

# Run single test function
pytest tests/test_database.py::test_add_job

# Run tests matching pattern
pytest -k "database"
pytest -k "filter"
pytest -k "scraper"
```

---

## Test Categories

### 1. Unit Tests

**Purpose**: Test individual components in isolation

**Characteristics**:
- Fast execution (< 1 second per test)
- No external dependencies
- Uses mocks for external services
- Tests single function/method

**Example**:
```python
def test_keyword_filter():
    """Test keyword matching logic."""
    config = load_config()
    filter = KeywordFilter(config)
    
    job = {
        "title": "Java Developer",
        "description": "Looking for Java Spring expert",
        "skills": ["Java", "Spring"]
    }
    
    result = filter.filter_jobs([job])
    assert len(result) == 1
    assert result[0]["keyword_match_count"] > 0
```

**Run**:
```bash
pytest tests/test_filters.py -v
```

---

### 2. Integration Tests

**Purpose**: Test interactions between components

**Characteristics**:
- Tests component interfaces
- Validates data flow between layers
- Uses real database (SQLite in-memory)
- May use real APIs with limits

**Example**:
```python
def test_scraper_to_database_integration():
    """Test scraping and saving to database."""
    scraper = RemoteOKScraper(config)
    db = Database(config)
    
    # Scrape jobs
    jobs = scraper.scrape(limit=5)
    
    # Save to database
    db.bulk_add_jobs(jobs)
    
    # Verify saved
    saved_jobs = db.get_all_jobs()
    assert len(saved_jobs) >= 1
```

**Run**:
```bash
pytest tests/test_integration.py -v
```

---

### 3. Contract Tests

**Purpose**: Validate interfaces between system layers

**Why Important**:
Contract tests prevent issues like:
- Method signature mismatches
- Type errors between components
- Breaking changes in interfaces

**Example**:
```python
def test_database_search_jobs_signature():
    """Ensure search_jobs has correct parameters."""
    db = Database(config)
    
    # This should work (correct signature)
    jobs = db.search_jobs(min_relevance=0.7)
    
    # This should fail (incorrect signature)
    with pytest.raises(TypeError):
        jobs = db.search_jobs(filters={"relevance": 0.7})
```

**Run**:
```bash
pytest tests/test_contracts.py -v
```

---

### 4. End-to-End Tests

**Purpose**: Test complete pipeline workflows

**Characteristics**:
- Tests full user workflows
- Uses real components (with limits)
- Validates entire pipeline
- Slower execution (30-60 seconds)

**Example**:
```python
def test_full_pipeline_end_to_end():
    """Test complete pipeline: scrape → filter → resume."""
    # Scrape limited jobs
    scraper = RemoteOKScraper(config)
    jobs = scraper.scrape(limit=10)
    
    # Save to database
    db = Database(config)
    db.bulk_add_jobs(jobs)
    
    # Filter jobs
    keyword_filter = KeywordFilter(config)
    ai_filter = AIFilter(config)
    
    filtered = keyword_filter.filter_jobs(jobs)
    relevant = ai_filter.filter_jobs(filtered)
    
    # Generate resume for top job
    if relevant:
        resume_gen = ResumeGenerator(base_resume_path)
        resume_path = resume_gen.generate_resume(relevant[0])
        assert os.path.exists(resume_path)
```

**Run**:
```bash
pytest tests/test_full_pipeline_e2e.py -v
```

---

### 5. Quick Tests

**Purpose**: Fast manual smoke tests for development

**Characteristics**:
- Run as regular Python scripts
- Print human-readable output
- Good for debugging
- Not part of automated test suite

**Example**:
```python
# tests/quick/test_database_quick.py
from src.db.database import Database
from src.utils.config import load_config

config = load_config()
db = Database(config)

print("Testing database connection...")
stats = db.get_statistics()
print(f"✓ Total jobs: {stats['total']}")
print(f"✓ Applied: {stats['applied']}")
```

**Run**:
```bash
python tests/quick/test_database_quick.py
```

---

## Writing New Tests

### Test Template

```python
"""
Tests for [component name].

This module tests [brief description of what's being tested].
"""

import pytest
from src.[module] import [Class]
from src.utils.config import load_config


@pytest.fixture
def config():
    """Fixture to load configuration."""
    return load_config()


@pytest.fixture
def component(config):
    """Fixture to create component instance."""
    return Class(config)


class TestComponentName:
    """Test suite for ComponentName."""
    
    def test_basic_functionality(self, component):
        """Test basic functionality works."""
        result = component.method()
        assert result is not None
    
    def test_error_handling(self, component):
        """Test error handling."""
        with pytest.raises(ValueError):
            component.method(invalid_input)
    
    def test_edge_case(self, component):
        """Test edge case behavior."""
        result = component.method(edge_case_input)
        assert result == expected_output
```

---

### Best Practices

#### 1. Test Organization

```python
# Group related tests in classes
class TestDatabaseOperations:
    """Tests for database CRUD operations."""
    
    def test_add_job(self):
        pass
    
    def test_get_job(self):
        pass
    
    def test_update_job(self):
        pass
    
    def test_delete_job(self):
        pass
```

#### 2. Use Fixtures

```python
@pytest.fixture
def sample_job():
    """Create sample job for testing."""
    return {
        "title": "Java Developer",
        "company": "Test Corp",
        "location": "Remote",
        "url": "https://example.com/job",
        "description": "Test job description",
        "skills": ["Java", "Spring"]
    }

def test_with_fixture(sample_job):
    """Test using fixture."""
    assert sample_job["title"] == "Java Developer"
```

#### 3. Mock External Services

```python
from unittest.mock import Mock, patch

@patch('openai.ChatCompletion.create')
def test_ai_filter_with_mock(mock_openai):
    """Test AI filter without calling real API."""
    # Setup mock response
    mock_openai.return_value = {
        "choices": [{
            "message": {
                "content": "0.85"
            }
        }]
    }
    
    # Test with mock
    filter = AIFilter(config)
    score = filter.score_job(job)
    assert score == 0.85
```

#### 4. Test Error Conditions

```python
def test_handles_missing_field():
    """Test handling of missing required field."""
    job = {"title": "Developer"}  # Missing company
    
    with pytest.raises(ValueError, match="Missing required field"):
        validate_job(job)
```

#### 5. Use Parametrize for Multiple Cases

```python
@pytest.mark.parametrize("keyword,expected", [
    ("Java", True),
    ("Python", False),
    ("JavaScript", False),
])
def test_keyword_matching(keyword, expected):
    """Test keyword matching with various inputs."""
    job = {"description": "Looking for Java developer"}
    result = keyword in job["description"]
    assert result == expected
```

---

## Test Data

### Sample Jobs

Create reusable test data in `tests/fixtures.py`:

```python
# tests/fixtures.py

SAMPLE_JOBS = [
    {
        "title": "Senior Java Developer",
        "company": "TechCorp",
        "location": "Remote",
        "url": "https://example.com/job1",
        "description": "Java Spring SQL development",
        "skills": ["Java", "Spring", "SQL"],
        "source": "test"
    },
    {
        "title": "Python Data Scientist",
        "company": "DataCo",
        "location": "New York",
        "url": "https://example.com/job2",
        "description": "Python machine learning pandas",
        "skills": ["Python", "Pandas", "ML"],
        "source": "test"
    }
]
```

Use in tests:

```python
from tests.fixtures import SAMPLE_JOBS

def test_filtering():
    jobs = SAMPLE_JOBS
    filtered = filter_jobs(jobs)
    assert len(filtered) > 0
```

---

## Continuous Integration

### GitHub Actions

Create `.github/workflows/test.yml`:

```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v2
    
    - name: Set up Python
      uses: actions/setup-python@v2
      with:
        python-version: '3.11'
    
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        playwright install chromium
    
    - name: Run tests
      run: pytest -v --cov=src
    
    - name: Upload coverage
      uses: codecov/codecov-action@v2
```

---

## Troubleshooting

### Common Issues

#### Tests Fail Due to Missing API Key

**Error**: `OpenAI API key not configured`

**Solution**:
```python
# Skip tests requiring API key
@pytest.mark.skipif(
    not os.getenv("OPENAI_API_KEY"),
    reason="OpenAI API key not configured"
)
def test_ai_filter():
    pass
```

#### Playwright Tests Timeout

**Error**: `Timeout waiting for page load`

**Solution**:
- Increase timeout in scraper config
- Check internet connection
- Some sites block automation (expected)

#### Database Lock Errors

**Error**: `database is locked`

**Solution**:
```python
# Use in-memory database for tests
@pytest.fixture
def test_db():
    config = {"database": {"type": "sqlite", "path": ":memory:"}}
    return Database(config)
```

#### Import Errors

**Error**: `ModuleNotFoundError`

**Solution**:
```bash
# Install in development mode
pip install -e .

# Or add to PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:${PWD}"
```

---

## Coverage Reports

### Generate Coverage Report

```bash
# Run tests with coverage
pytest --cov=src --cov-report=html

# Open report
open htmlcov/index.html  # macOS
start htmlcov/index.html # Windows
```

### Coverage Goals

- **Overall**: > 80% coverage
- **Critical paths**: 100% coverage
  - Database operations
  - Data validation
  - Resume generation honesty rules
  - Hash deduplication

---

## Performance Testing

### Benchmark Tests

```python
import time

def test_scraper_performance():
    """Test scraper completes within time limit."""
    scraper = RemoteOKScraper(config)
    
    start = time.time()
    jobs = scraper.scrape(limit=50)
    duration = time.time() - start
    
    assert duration < 30  # Should complete in < 30 seconds
    assert len(jobs) > 0
```

### Load Testing

```python
def test_database_bulk_operations():
    """Test database handles bulk operations efficiently."""
    db = Database(config)
    jobs = [create_sample_job(i) for i in range(1000)]
    
    start = time.time()
    db.bulk_add_jobs(jobs)
    duration = time.time() - start
    
    assert duration < 5  # Should handle 1000 jobs in < 5 seconds
```

---

## Next Steps

- See `docs/ARCHITECTURE.md` to understand system design
- See `docs/FEATURES.md` for user-facing features
- See `docs/SETUP.md` for installation
- See `README.md` for project overview
