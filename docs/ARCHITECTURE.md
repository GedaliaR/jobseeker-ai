# JobSeeker AI - System Architecture

This document provides a comprehensive overview of the JobSeeker AI system architecture, including all major components and how they work together.

---

## Table of Contents

- [Overview](#overview)
- [System Components](#system-components)
  - [1. Scraper Layer](#1-scraper-layer)
  - [2. Filter Layer](#2-filter-layer)
  - [3. Database Layer](#3-database-layer)
  - [4. Resume Builder](#4-resume-builder)
  - [5. Dashboard](#5-dashboard)
- [Data Flow](#data-flow)
- [Configuration](#configuration)

---

## Overview

JobSeeker AI is an automated job search pipeline that:
1. Scrapes jobs from multiple job boards
2. Filters jobs based on keyword and AI relevance scoring
3. Stores results in a local database
4. Generates tailored resumes for relevant positions
5. Provides a web dashboard for viewing and managing applications

---

## System Components

### 1. Scraper Layer

**Location**: `src/scrapers/`

#### Available Scrapers

| Scraper | Status | Implementation | Notes |
|---------|--------|---------------|-------|
| **RemoteOK** | ✅ Working | Requests + JSON API | Uses public API, reliable and fast |
| **Indeed** | ✅ Working | Requests + BeautifulSoup | Scrapes HTML pages |
| **LinkedIn** | ✅ Working | Playwright | Handles JS-heavy pages with headless browser |
| **WellFound** | ⚠️ Partial | Playwright | Implemented but may be blocked by anti-scraping |

#### Architecture

Each scraper extends `BaseScraper` and implements:
- `scrape()` - Main scraping method
- `_parse_job()` - Converts raw data to standardized format

**Output Format**:
```python
{
    "title": "Senior Java Developer",
    "company": "Tech Corp",
    "location": "Remote",
    "url": "https://...",
    "description": "Job description text...",
    "skills": ["Java", "Spring", "SQL"],
    "date_posted": "2025-11-13",
    "source": "linkedin"
}
```

#### Dependencies
- **Playwright scrapers** require: `playwright install chromium`
- Configured via `config.yaml` with search queries and locations

---

### 2. Filter Layer

**Location**: `src/filters/`

The filtering system uses a two-stage approach to identify relevant jobs:

#### Stage 1: Keyword Filter (`keyword_filter.py`)

**Purpose**: Fast, rule-based filtering to remove obviously irrelevant jobs

**How It Works**:
1. Searches for keywords in job title, description, and skills
2. Uses word boundaries to avoid partial matches (e.g., "Java" won't match "JavaScript")
3. **Stricter matching**: Keywords must appear in BOTH:
   - Title/skills text AND
   - Job description
4. Calculates relevance score based on match percentage

**Configuration**:
```yaml
preferences:
  keywords: ["Java", "Spring", "SQL", "JavaScript"]
  excluded_keywords: ["Intern", "Junior", "Unpaid"]
```

**Example Output**:
```
✓ 80/200 jobs passed keyword filter
Top matches:
  - Senior Java Developer (5 keywords, score: 0.83)
  - Full Stack Engineer (4 keywords, score: 0.67)
```

#### Stage 2: AI Filter (`ai_filter.py`)

**Purpose**: Intelligent relevance scoring using OpenAI GPT models

**Scoring Criteria** (Technical-focused):
1. **Technical Skills Match** (60% weight) - Programming languages, frameworks, tools
2. **Experience Level Match** (25% weight) - Years and seniority alignment  
3. **Domain/Industry Experience** (10% weight) - Relevant project experience
4. **Role Type Alignment** (5% weight) - Backend/frontend/full-stack fit

**Threshold**: `min_relevance_score = 0.75` (strict quality control)

**Configuration**:
```yaml
openai:
  enabled: true
  model: "gpt-4o-mini"
  api_key: "sk-..."
```

**Example Output**:
```
AI analyzing: Senior Java Developer
  Score: 0.87 - Strong technical match with Java, Spring, SQL
  ✓ Relevant

AI analyzing: Python Data Scientist  
  Score: 0.42 - Missing required Python and data science skills
  ✗ Not relevant
```

**Cost Estimates**:
- gpt-4o-mini: ~$0.0001 per job (~$0.01 for 100 jobs)
- System works without API key, but skips AI filtering

---

### 3. Database Layer

**Location**: `src/db/`

#### Models (`models.py`)

**Job Model** - Comprehensive job storage:

| Field | Type | Description |
|-------|------|-------------|
| `job_hash` | String (PK) | SHA256 hash of URL (prevents duplicates) |
| `company` | String | Company name |
| `title` | String | Job title |
| `location` | String | Job location |
| `url` | String | Link to job posting |
| `description` | Text | Full job description |
| `source` | String | Job board name |
| `date_posted` | Date | When job was posted |
| `date_scraped` | DateTime | When we scraped it |
| `skills` | JSON | Array of skill keywords |
| `relevance_score` | Float | AI relevance score (0.0-1.0) |
| `keyword_match_count` | Integer | Number of keywords matched |
| `resume_path` | String | Path to tailored resume |
| `applied` | Boolean | Application status |
| `application_date` | Date | When applied |
| `salary_range` | String | Salary information |
| `job_type` | String | Full-time, Contract, etc. |
| `notes` | Text | User notes |

#### Database Manager (`database.py`)

**Core Operations**:
- `add_job()` - Add single job with auto-deduplication
- `bulk_add_jobs()` - Efficiently add multiple jobs
- `job_exists()` - Check if job hash exists
- `get_job()` - Retrieve by hash
- `get_all_jobs()` - Get all jobs (with optional filters)
- `get_unapplied_jobs()` - Filter unapplied jobs
- `update_job()` - Update any fields
- `mark_as_applied()` - Mark job as applied
- `update_resume_path()` - Set tailored resume path

**Search & Query**:
- `search_jobs()` - Multi-criteria search (keywords, company, location, min_relevance)
- `get_statistics()` - Database stats (total, applied, top companies)

**Features**:
- Hash-based deduplication (no duplicate jobs)
- Context manager for safe session handling
- Supports both SQLite and PostgreSQL
- Comprehensive logging
- Session detachment for safe object usage outside transactions

---

### 4. Resume Builder

**Location**: `src/resume_builder/`

#### Components

**ResumeTemplate** (`templates.py`)
- Loads base resume from DOCX file
- Extracts sections (Header, Summary, Skills, Experience, Education)
- Creates new tailored DOCX documents
- Preserves professional formatting

**ResumeGenerator** (`resume_generator.py`)
- Uses OpenAI to analyze job descriptions
- Tailors resume sections intelligently
- Generates professional DOCX files
- Tracks generation statistics and costs

#### Workflow

```
Base Resume (DOCX) → Extract Sections → AI Analysis
                                              ↓
Job Description → Identify Requirements → Tailor Content
                                              ↓
Tailored Sections → Format as DOCX → Save Resume
```

#### Honesty Rules

The resume generator follows **strict honesty guidelines**:

**❌ NEVER**:
- Add programming languages not in original resume
- Claim experience with frameworks/tools not mentioned
- Invent projects or technical accomplishments
- Exaggerate years of experience

**✅ ALLOWED**:
- Rephrase existing bullet points
- Reorder skills by relevance
- Adjust emphasis on relevant experience
- Improve wording and clarity

#### Example Prompt Structure

```
System: You are an expert resume writer who maintains complete truthfulness 
        and NEVER fabricates technical skills...

User: Tailor this resume for a Senior Java Developer position:
      - CRITICAL: NEVER invent technical skills
      - Only rephrase and emphasize existing qualifications
      - Organize skills by relevance to this role
      
      [Base Resume Content]
      [Job Description]
```

#### Output

Resumes saved to: `data/resumes/{Company}_{Title}_{Timestamp}.docx`

---

### 5. Dashboard

**Location**: `dashboard.py`, `templates/dashboard.html`

A Flask-based web interface for viewing and managing job applications.

#### Features

- 📊 **Statistics Overview**: Total jobs, applied count, average relevance scores
- 🔍 **Search & Filter**: Search by title, company, or location
- 🎯 **Filter by Source**: Filter jobs by scraper source
- ✅ **Application Status**: Filter by applied/not applied
- 📋 **Detailed Table View**: All job details in sortable table
- 🎨 **Color-coded Scores**: Green (high), yellow (medium), red (low)
- 🔄 **Auto-refresh**: Updates every 30 seconds
- ⚡ **Background Processing**: Run scrapers from dashboard
- 📄 **Resume Generation**: Generate resumes for individual jobs
- 📥 **Export**: Download job data and resumes

#### API Endpoints

- `GET /` - Main dashboard page
- `GET /api/jobs` - Get all jobs with filters
- `GET /api/statistics` - Get database statistics
- `POST /api/run-pipeline` - Start background scraping pipeline
- `GET /api/pipeline-status/<task_id>` - Check pipeline progress
- `POST /api/generate-resume/<job_hash>` - Generate resume for job
- `GET /api/download-resume/<job_hash>` - Download resume file

#### Running the Dashboard

```bash
python dashboard.py
# Open browser to http://localhost:5000
```

---

## Data Flow

### Complete Pipeline Flow

```
1. SCRAPING
   Job Boards → Scrapers → Raw Job Data (dicts)
                               ↓
2. DATABASE STORAGE
   Raw Jobs → Hash Generation → Database (deduplication)
                               ↓
3. KEYWORD FILTERING  
   Database → Load Jobs → Keyword Filter → ~40-60% pass
                               ↓
4. AI FILTERING
   Keyword-Filtered Jobs → AI Analysis → ~30-50% pass
                               ↓
5. RESUME GENERATION
   Relevant Jobs → AI Tailoring → Tailored Resumes
                               ↓
6. UPDATE DATABASE
   Generated Resumes → Update resume_path → Ready to Apply
```

### Data Type Transitions

- **Scraper output**: `Dict[str, Any]` - Raw job dictionaries
- **Database storage**: `Job` objects via SQLAlchemy
- **Filter input**: `Job` objects (loaded from database)
- **Filter output**: `Job` objects (filtered subset)
- **Resume input**: `Job` object + base resume
- **Resume output**: `.docx` file + path stored in database

---

## Configuration

**File**: `config.yaml`

### Key Sections

```yaml
user:
  name: "Your Name"
  email: "your.email@example.com"
  base_resume_path: "./data/base_resume.docx"

preferences:
  location: "Remote"
  keywords: ["Java", "Spring", "SQL", "JavaScript"]
  excluded_keywords: ["Intern", "Junior"]
  experience_years: 4
  job_types: ["Full-time", "Contract"]

openai:
  enabled: true
  model: "gpt-4o-mini"
  api_key: "sk-..."

search_queries:
  - "Software Developer"
  - "Software Engineer"
  - "Backend Developer"

locations:
  - "Remote"
  - "United States"

scrapers:
  remoteok:
    max_jobs: 50
  indeed:
    max_jobs: 50
  linkedin:
    max_jobs: 50
    headless: true
  wellfound:
    max_jobs: 50
    headless: true

database:
  type: "sqlite"
  path: "./data/jobs.db"
```

---

## Testing

See `docs/TESTING.md` for comprehensive testing documentation.

---

## Next Steps

- See `docs/SETUP.md` for installation and setup instructions
- See `docs/FEATURES.md` for user-facing features and usage examples
- See `README.md` for project overview and quick start
