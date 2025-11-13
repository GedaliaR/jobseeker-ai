# Setup Guide - JobSeeker AI

Complete setup instructions for the JobSeeker AI job search automation system.

---

## Table of Contents

- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [OpenAI API Setup](#openai-api-setup)
- [Playwright Setup](#playwright-setup)
- [Verification](#verification)
- [Troubleshooting](#troubleshooting)

---

## Prerequisites

### Required
- **Python 3.9+** (3.11+ recommended)
- **pip** (Python package manager)
- **Virtual environment** (recommended)

### Optional
- **OpenAI API key** (for AI filtering and resume generation)
- **Playwright browsers** (for LinkedIn and WellFound scrapers)

---

## Installation

### 1. Clone Repository

```bash
git clone https://github.com/GedaliaR/jobseeker-ai.git
cd jobseeker-ai
```

### 2. Create Virtual Environment

**Windows (PowerShell)**:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS/Linux**:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

**Key Dependencies**:
- `sqlalchemy` - Database ORM
- `requests` - HTTP requests
- `beautifulsoup4` - HTML parsing
- `playwright` - Browser automation
- `openai` - OpenAI API client
- `python-docx` - DOCX file handling
- `flask` - Web dashboard
- `pyyaml` - Configuration parsing

---

## Configuration

### 1. Copy Configuration Template

```bash
cp config.yaml.example config.yaml
```

### 2. Edit `config.yaml`

```yaml
user:
  name: "Your Full Name"
  email: "your.email@example.com"
  base_resume_path: "./data/base_resume.docx"

preferences:
  location: "Remote"
  
  # Add YOUR skills and technologies
  keywords: 
    - "Java"
    - "Spring"
    - "SQL"
    - "JavaScript"
    # Add more relevant keywords
  
  # Filter out unwanted positions
  excluded_keywords: 
    - "Intern"
    - "Junior"
    - "Unpaid"
  
  experience_years: 4  # Your years of experience
  job_types: ["Full-time", "Contract"]

# OpenAI configuration (see OpenAI API Setup section)
openai:
  enabled: false  # Set to true after adding API key
  model: "gpt-4o-mini"
  api_key: "your-api-key-here"

# Search configuration
search_queries:
  - "Software Developer"
  - "Software Engineer"
  - "Backend Developer"
  # Add job titles you're interested in

locations:
  - "Remote"
  - "United States"
  - "New York, NY"
  # Add locations you're interested in

# Scraper limits
scrapers:
  remoteok:
    max_jobs: 50
  indeed:
    max_jobs: 50
  linkedin:
    max_jobs: 50
    headless: true  # Run browser in background
  wellfound:
    max_jobs: 50
    headless: true

# Database configuration
database:
  type: "sqlite"  # or "postgresql"
  path: "./data/jobs.db"
```

### 3. Add Your Base Resume

Place your resume at `data/base_resume.docx`

**Requirements**:
- Must be a `.docx` file (Microsoft Word format)
- Should include clear sections:
  - Header (name, contact info)
  - Summary/Objective
  - Skills
  - Experience
  - Education

**Tips**:
- Use clear section headers
- Keep formatting professional and consistent
- Include all your actual skills and technologies
- Be honest and complete

---

## OpenAI API Setup

The AI filter and resume generator use OpenAI's GPT models. This is **optional** but highly recommended for best results.

### Step 1: Get an API Key

1. Visit [platform.openai.com](https://platform.openai.com/)
2. Sign up or log in
3. Navigate to API Keys section
4. Click "Create new secret key"
5. Copy your key (starts with `sk-...`)
6. **Keep it secure** - don't share or commit to git

### Step 2: Add to Configuration

Edit `config.yaml`:

```yaml
openai:
  enabled: true
  api_key: "sk-your-actual-api-key-here"
  model: "gpt-4o-mini"  # Recommended for cost/quality balance
```

### Step 3: Test It

```bash
python tests/test_openai_api.py
```

Expected output:
```
✓ OpenAI API key is valid
✓ Successfully called API
✓ Model: gpt-4o-mini
```

### Cost Estimates

| Model | Cost per Job | 100 Jobs | Quality |
|-------|--------------|----------|---------|
| gpt-4o-mini | $0.0001 | $0.01 | Good (recommended) |
| gpt-4o | $0.0005 | $0.05 | Better |
| gpt-4 | $0.001 | $0.10 | Best |

**Recommendation**: Start with `gpt-4o-mini` for the best balance of cost and quality.

### Without API Key

The system will still work if you don't provide an API key:
- ✅ Scraping works normally
- ✅ Keyword filtering works normally  
- ✅ Jobs saved to database
- ⚠️ AI filtering will be skipped
- ⚠️ Resume generation will fail

### Rate Limits

**Free Tier** (as of 2025):
- 3 requests per minute
- 200 requests per day
- $5 free credit for new accounts

**Paid Tier**:
- Higher rate limits
- Pay-as-you-go pricing
- No daily limits

---

## Playwright Setup

Playwright is required for **LinkedIn** and **WellFound** scrapers (they use JavaScript-heavy pages).

### Step 1: Install Playwright

Already done if you ran `pip install -r requirements.txt`

### Step 2: Install Browser

```bash
playwright install chromium
```

This downloads Chromium browser (~300MB) for automation.

**Note**: This is separate from your regular Chrome/Firefox browser.

### Step 3: Test It

```bash
python tests/quick/test_playwright_quick.py
```

Expected output:
```
✓ Playwright installed
✓ Chromium browser available
✓ Successfully opened example.com
```

### Troubleshooting Playwright

**Error**: "Executable doesn't exist"
```bash
playwright install chromium --force
```

**Error**: Permission denied (Windows)
```powershell
# Run PowerShell as Administrator
Set-ExecutionPolicy RemoteSigned -Scope CurrentUser
```

**Error**: Connection timeout
- Check your internet connection
- Some websites may block automation
- Try with `headless: false` in config to see what's happening

---

## Verification

### 1. Test Individual Components

```bash
# Test database
python tests/test_database.py

# Test scrapers (quick tests)
python tests/quick/test_database_quick.py
python tests/quick/test_linkedin_quick.py

# Test filters
python tests/test_filters.py

# Test resume builder
python tests/test_resume_builder.py
```

### 2. Test Full Pipeline (Dry Run)

```bash
# Scrape 10 jobs without filtering or generating resumes
python main.py scrape --source remoteok --limit 10
```

Expected output:
```
🔍 Scraping jobs from RemoteOK...
✓ Scraped 10 jobs
✓ Saved to database
```

### 3. Test Dashboard

```bash
python dashboard.py
```

Then open browser to: **http://localhost:5000**

You should see:
- Statistics overview
- Empty or populated job table
- Search and filter controls

---

## Troubleshooting

### Import Errors

**Error**: `ModuleNotFoundError: No module named 'X'`

**Solution**:
```bash
pip install -r requirements.txt
```

Make sure virtual environment is activated!

### Database Errors

**Error**: `OperationalError: unable to open database file`

**Solution**:
```bash
# Create data directory if it doesn't exist
mkdir data
```

**Error**: `IntegrityError: UNIQUE constraint failed`

This is expected! It means a job already exists in the database (duplicate prevention working).

### OpenAI Errors

**Error**: `AuthenticationError: Invalid API key`

**Solution**:
- Check your API key in `config.yaml`
- Make sure it starts with `sk-`
- Verify it's valid at [platform.openai.com](https://platform.openai.com/)

**Error**: `RateLimitError: Rate limit exceeded`

**Solution**:
- Wait a few minutes
- Reduce the number of jobs processed at once
- Upgrade to paid tier for higher limits

### Scraper Errors

**Error**: RemoteOK returns 0 jobs

**Solution**:
- Check search queries in `config.yaml`
- Try broader keywords ("Developer" instead of "Senior Java Developer")
- Check if RemoteOK API is accessible

**Error**: LinkedIn/WellFound timeout

**Solution**:
- Increase timeout in scraper config
- Check internet connection
- Some sites may block automation (expected behavior)
- Try with `headless: false` to debug

### Resume Generation Errors

**Error**: `FileNotFoundError: base_resume.docx`

**Solution**:
```bash
# Make sure your resume is in the correct location
ls data/base_resume.docx
```

**Error**: Resume has no content

**Solution**:
- Check that OpenAI API is working
- Verify API key is valid
- Check API usage limits
- Try regenerating with a different job

---

## Next Steps

✅ **Setup Complete!** You're ready to use JobSeeker AI.

See:
- `docs/FEATURES.md` - Learn about all features and how to use them
- `docs/ARCHITECTURE.md` - Understand how the system works
- `README.md` - Quick start guide
- `QUICK_START_TESTING.md` - Test your improvements

**First Run**:
```bash
# Run full pipeline with limited jobs
python main.py full-run --source remoteok --limit 20
```

**View Results**:
```bash
python dashboard.py
# Open http://localhost:5000
```
