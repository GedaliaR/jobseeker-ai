# Tests Directory

This directory contains all test files for the JobSeeker AI project.

## Running Tests

### Run All Tests
```bash
python -m pytest tests/
```

### Run Specific Test File
```bash
python tests/test_database.py
```

### Run with Coverage
```bash
python -m pytest tests/ --cov=src --cov-report=html
```

## Test Files

- `test_database.py` - Database layer tests (models, CRUD operations, deduplication)
- `test_scrapers.py` - Web scraper tests (coming soon)
- `test_filters.py` - Job filtering tests (coming soon)
- `test_resume_builder.py` - Resume generation tests (coming soon)
- `test_utils.py` - Utility function tests (coming soon)

## Test Structure

Each test file should:
1. Import necessary modules and fixtures
2. Set up test data/fixtures
3. Test individual functions/methods
4. Clean up after tests (if needed)

## Best Practices

- Use descriptive test names (e.g., `test_add_job_with_duplicate_detection`)
- Test both success and failure cases
- Mock external dependencies (API calls, file I/O)
- Keep tests isolated and independent
- Use fixtures for common setup/teardown
