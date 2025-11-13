# Features Guide - JobSeeker AI

Complete guide to all user-facing features and how to use them.

---

## Table of Contents

- [Command Line Interface](#command-line-interface)
- [Web Dashboard](#web-dashboard)
- [Resume Generation](#resume-generation)
- [Job Management](#job-management)
- [Advanced Features](#advanced-features)

---

## Command Line Interface

### Basic Commands

#### Full Pipeline Run

Run the complete pipeline (scrape → filter → generate resumes):

```bash
python main.py full-run
```

**Options**:
```bash
# Limit scraping to specific source
python main.py full-run --source linkedin

# Limit number of jobs
python main.py full-run --limit 50

# Verbose output
python main.py full-run -v

# Combine options
python main.py full-run --source remoteok --limit 20 -v
```

**What It Does**:
1. Scrapes jobs from all configured sources (or specified source)
2. Applies keyword filtering
3. Applies AI filtering (if OpenAI enabled)
4. Generates tailored resumes for relevant jobs
5. Saves everything to database

**Expected Output**:
```
🔍 SCRAPING JOBS FROM REMOTEOK
✓ Scraped 50 jobs

🔑 APPLYING KEYWORD FILTER
✓ 32/50 jobs passed keyword filter

🤖 APPLYING AI FILTER
Analyzing: Senior Java Developer (Score: 0.87) ✓
Analyzing: Python Data Scientist (Score: 0.42) ✗
✓ 15/32 jobs passed AI filter

📝 GENERATING RESUMES
✓ Generated resume: TechCorp_Senior_Java_Developer_20251113_143022.docx
✓ Generated 15 tailored resumes

✅ Pipeline complete!
```

---

#### Scrape Only

Scrape jobs without filtering or generating resumes:

```bash
python main.py scrape
```

**Options**:
```bash
# Specific source
python main.py scrape --source linkedin

# Limit jobs
python main.py scrape --limit 100

# Don't save to database
python main.py scrape --no-save
```

**Use Cases**:
- Quick test of scrapers
- Build up job database for later filtering
- Check which jobs are available

---

#### Filter Only

Filter jobs already in database:

```bash
python main.py filter
```

**Options**:
```bash
# Custom AI threshold (default: 0.75)
python main.py filter --threshold 0.8

# Skip AI filter (keyword only)
python main.py filter --keyword-only
```

**Use Cases**:
- Re-filter jobs with different settings
- Apply filters to previously scraped jobs
- Test filter configurations

---

#### Generate Resumes

Generate resumes for filtered jobs:

```bash
python main.py generate-resumes
```

**Options**:
```bash
# Only for jobs scoring above threshold
python main.py generate-resumes --min-score 0.8

# Regenerate existing resumes
python main.py generate-resumes --force
```

**Use Cases**:
- Generate resumes after filtering
- Regenerate resumes with updated base resume
- Create resumes for specific score range

---

#### Database Stats

View database statistics:

```bash
python main.py stats
```

**Output**:
```
📊 DATABASE STATISTICS
━━━━━━━━━━━━━━━━━━━━━━
Total jobs: 156
Applied: 12 (7.7%)
Unapplied: 144 (92.3%)

Average relevance: 0.79

Top Companies:
  1. TechCorp Inc - 8 jobs
  2. StartupCo - 6 jobs
  3. Enterprise LLC - 5 jobs

Top Skills:
  1. Java - 45 jobs
  2. SQL - 38 jobs
  3. Spring - 32 jobs
```

---

#### List Jobs

List jobs with filters:

```bash
python main.py list-jobs
```

**Options**:
```bash
# Only relevant jobs (AI score ≥ 0.75)
python main.py list-jobs --filter relevant

# Only unapplied jobs
python main.py list-jobs --filter unapplied

# Only applied jobs
python main.py list-jobs --filter applied

# Limit results
python main.py list-jobs --limit 10
```

---

### Advanced CLI Usage

#### Chain Commands (PowerShell)

```powershell
# Scrape then filter
python main.py scrape --limit 50; python main.py filter

# Get stats after full run
python main.py full-run --limit 20; python main.py stats
```

#### Export Data

```bash
# Export to JSON (not implemented yet, use dashboard)
python dashboard.py
# Then use web interface to export
```

---

## Web Dashboard

### Starting the Dashboard

```bash
python dashboard.py
```

Then open browser to: **http://localhost:5000**

---

### Dashboard Features

#### 📊 Statistics Overview

**Location**: Top of dashboard

**Shows**:
- Total jobs in database
- Number applied vs. unapplied
- Average relevance score
- Score distribution (high/medium/low)

**Updates**: Automatically every 30 seconds

---

#### 🔍 Search & Filter

**Location**: Search bar and filter controls

**Search by**:
- Job title
- Company name
- Location
- Skills

**Filter by**:
- Source (RemoteOK, Indeed, LinkedIn, WellFound, All)
- Application Status (All, Applied, Not Applied)
- Relevance Score (slider or input)

**Example**:
```
Search: "Senior Java"
Source: LinkedIn
Status: Not Applied
Min Score: 0.8

Results: 5 jobs
```

---

#### 📋 Jobs Table

**Location**: Main content area

**Columns**:
- Title (clickable to job posting)
- Company
- Location
- Source (badge)
- Relevance Score (color-coded)
- Posted Date
- Skills (tags)
- Application Status
- Actions

**Color Coding**:
- 🟢 Green (0.8 - 1.0): Excellent match
- 🟡 Yellow (0.6 - 0.79): Good match
- 🔴 Red (< 0.6): Weak match

**Actions**:
- 📄 Generate Resume
- ✅ Mark as Applied
- 🗑️ Delete Job
- 📝 Edit Notes

---

#### ⚡ Background Pipeline

**Location**: "Run Pipeline" button

**Features**:
- Run scraping pipeline without blocking browser
- Real-time progress updates
- See results immediately when complete
- Cancel running pipeline

**How to Use**:
1. Click "Run Pipeline"
2. Select source and limit (optional)
3. Click "Start"
4. Watch progress bar
5. Review results when complete

**Progress Display**:
```
Scraping: 25/50 jobs (50%)
Filtering: 15/25 jobs passed
Generating resumes: 8/15 complete
```

---

#### 📄 Resume Management

**Generate Resume for Single Job**:
1. Find job in table
2. Click "Generate Resume" button
3. Wait for completion (~10-30 seconds)
4. Resume path appears in table
5. Click path to download

**Download Resume**:
- Click resume filename in "Resume" column
- File downloads to browser

**Regenerate Resume**:
- Click "Generate Resume" again
- Confirms before overwriting

---

#### 📊 Export & Import

**Export Jobs** (CSV):
1. Click "Export" button
2. Select fields to export
3. Downloads CSV file

**Export includes**:
- All job fields
- Relevance scores
- Application status
- Resume paths

**Use Cases**:
- Track applications in spreadsheet
- Backup job data
- Share with job coach/recruiter

---

#### 🎯 Application Tracking

**Mark as Applied**:
1. Find job in table
2. Click "Mark Applied" button
3. Status updates to ✅ Applied
4. Application date recorded

**Filter Applied Jobs**:
1. Use "Status" filter
2. Select "Applied"
3. See all applications

**View Application History**:
- Sort by application date
- See how many applications per week
- Track response rates (manual notes)

---

### Dashboard Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `/` | Focus search box |
| `Escape` | Clear search |
| `r` | Refresh data |
| `p` | Run pipeline |
| `↑/↓` | Navigate table rows |
| `Enter` | Open selected job link |

---

## Resume Generation

### Automated Resume Generation

**During Full Run**:
```bash
python main.py full-run
```
Automatically generates resumes for all jobs passing AI filter (score ≥ 0.75).

**Standalone**:
```bash
python main.py generate-resumes
```
Generates resumes for relevant jobs without resumes.

---

### Manual Resume Generation

**From Dashboard**:
1. Open dashboard
2. Find specific job
3. Click "Generate Resume"
4. Download when complete

**From CLI** (coming soon):
```bash
python main.py generate-resume --job-hash <hash>
```

---

### Resume Output

**Location**: `data/resumes/`

**Filename Format**: `{Company}_{Title}_{Timestamp}.docx`

**Example**: `TechCorp_Senior_Java_Developer_20251113_143022.docx`

---

### Resume Customization

Resumes are tailored to each job by:
1. **Summary**: Emphasizes relevant experience for the role
2. **Skills**: Reordered by relevance to job requirements
3. **Experience**: Bullet points rephrased to highlight matching projects
4. **Keywords**: Natural integration of job posting keywords

**What's Preserved** (never changed):
- Your actual skills and technologies
- Work history (companies, dates, titles)
- Education (degrees, schools, dates)
- Contact information
- Professional certifications

---

### Quality Assurance

Every generated resume:
- ✅ Maintains professional formatting
- ✅ Only uses skills from base resume
- ✅ Never invents experience or projects
- ✅ Preserves truthfulness
- ✅ Includes all required sections
- ✅ Compatible with ATS systems

---

## Job Management

### Adding Jobs Manually

**From Dashboard** (coming soon):
1. Click "Add Job" button
2. Fill in job details
3. Save to database

**From CLI** (not implemented):
```bash
python main.py add-job --url "https://..." --title "Senior Developer"
```

---

### Updating Jobs

**From Dashboard**:
1. Click "Edit" button on job
2. Update fields
3. Save changes

**Fields you can edit**:
- Notes (your observations)
- Application status
- Resume path (if generated manually)
- Relevance score (manual override)

---

### Deleting Jobs

**From Dashboard**:
1. Click "Delete" button on job
2. Confirm deletion
3. Job removed from database

**Bulk Delete** (not implemented):
```bash
python main.py delete-jobs --source remoteok --older-than 30
```

---

### Search & Query

**From Dashboard**:
- Use search box for text search
- Use filters for structured queries
- Combine search and filters

**From CLI**:
```bash
# Search by company
python main.py list-jobs --company "TechCorp"

# Search by keyword
python main.py list-jobs --keyword "Java"

# Search by location
python main.py list-jobs --location "Remote"
```

---

## Advanced Features

### Custom Configurations

Edit `config.yaml` to customize:

**Search Queries**:
```yaml
search_queries:
  - "Java Developer"
  - "Backend Engineer"
  - "Full Stack Developer"
```

**Locations**:
```yaml
locations:
  - "Remote"
  - "New York, NY"
  - "San Francisco, CA"
```

**Filter Settings**:
```yaml
preferences:
  keywords: ["Java", "Spring", "SQL"]
  excluded_keywords: ["Intern", "Junior"]
  experience_years: 4
```

---

### Database Queries

Use Python to query database directly:

```python
from src.db.database import Database
from src.utils.config import load_config

config = load_config()
db = Database(config)

# Get high-scoring jobs
with db.get_session() as session:
    jobs = db.search_jobs(min_relevance=0.85)
    for job in jobs:
        print(f"{job.title} at {job.company} - {job.relevance_score}")
```

---

### Integration with Other Tools

**Export to Notion/Airtable**:
1. Export CSV from dashboard
2. Import to Notion/Airtable
3. Track applications there

**Integration with Email**:
- Use resume paths to attach to emails
- Use job URLs for application links

**Calendar Integration**:
- Export application dates
- Set reminders for follow-ups

---

### Batch Operations

**Scrape Multiple Sources**:
```bash
for source in remoteok indeed linkedin; do
    python main.py scrape --source $source --limit 50
done
```

**Generate All Missing Resumes**:
```bash
python main.py generate-resumes --force
```

**Backup Database**:
```bash
cp data/jobs.db data/jobs_backup_$(date +%Y%m%d).db
```

---

## Tips & Best Practices

### Scraping
- Start with smaller limits (20-50 jobs) to test
- Use specific search queries for better results
- Check scrapers individually before full run
- RemoteOK and Indeed are most reliable

### Filtering
- Adjust keyword list to match your actual skills
- Use excluded_keywords to remove unwanted positions
- Set realistic AI threshold (0.75 is good starting point)
- Review filtered jobs periodically and adjust

### Resume Generation
- Keep base resume updated with latest experience
- Review generated resumes before sending
- Customize resume manually if needed for special applications
- Track which resume versions get best results

### Application Tracking
- Mark jobs as applied immediately
- Add notes about application (date sent, contact, etc.)
- Export regularly for backup
- Use dashboard to prioritize high-scoring jobs

---

## Next Steps

- See `docs/ARCHITECTURE.md` to understand how everything works
- See `docs/SETUP.md` for installation and configuration
- See `docs/TESTING.md` for testing and quality assurance
- See `README.md` for project overview
