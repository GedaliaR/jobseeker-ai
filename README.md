# 🧠 JobSeeker AI Assistant

An AI-powered pipeline that scrapes job listings, filters relevant openings for a software developer, generates tailored resumes for each, and stores the results in a searchable local or cloud database.

---

## 🚀 Overview

**JobSeeker AI** automates the early stages of your job hunt.
It performs the following tasks:

1. **Scrapes job boards** (RemoteOK, Indeed, LinkedIn, WellFound) for new listings.
2. **Filters relevant jobs** using AI-based matching against your preferred skills, stack, and experience.
3. **Generates a tailored resume** for each relevant job, rewriting bullet points and summaries using LLM-based optimization.
4. **Saves the results** — job details, tailored resume path, and application link — into a database or spreadsheet for easy manual follow-up.

---

## 🧩 Architecture

```
/jobseeker-ai
│
├── src/
│   ├── scrapers/           # job board scrapers (Playwright-based)
│   ├── filters/            # filters + relevance scoring
│   ├── resume_builder/     # AI-tailored resume generator
│   ├── db/                 # persistence layer (SQLite or Postgres)
│   └── utils/              # helpers: logging, config, rate-limiting, etc.
│
├── tests/                  # test files for all components
│   ├── test_*.py            # unit/integration tests
│   ├── quick/               # manual quick smoke tests (moved from project root)
│   │   ├── test_database_quick.py
│   │   ├── test_linkedin_quick.py
│   │   ├── test_playwright_quick.py
│   │   └── test_wellfound_quick.py
│
├── data/
│   ├── resumes/            # tailored resumes (.pdf or .docx)
│   ├── jobs.db             # SQLite database (auto-generated)
│   └── base_resume.docx    # base resume template
│
├── docs/                   # documentation
│   └── DATABASE_LAYER.md   # database implementation guide
│
├── config.yaml             # user preferences, API keys, skill keywords
├── main.py                 # orchestrator / entrypoint
├── requirements.txt        # Python dependencies
└── README.md
```

---

## ⚙️ Core Components

### 1. Job Scraper (`src/scrapers/`)

* **Mixed scraper implementations**: RemoteOK uses a public JSON API (requests), Indeed uses requests + BeautifulSoup, LinkedIn and WellFound use Playwright for JS-heavy pages. See `docs/SCRAPER_LAYER.md` for current status per source.
* Modular design: one scraper class per source (`IndeedScraper`, `RemoteOKScraper`, etc.)
* Returns structured job data:

  ```python
  {
      "title": "Java Developer",
      "company": "Acme Corp",
      "location": "Remote",
      "url": "https://...",
      "description": "We’re looking for...",
      "date_posted": "2025-10-30"
  }
  ```

### 2. Job Filter (`src/filters/`)

* Uses keyword scoring + optional LLM ranking (e.g., GPT API).
* Match against:

  * preferred skills (`Java`, `Spring Boot`, `SQL`, etc.)
  * years of experience
  * remote/hybrid preferences

### 3. Resume Builder (`src/resume_builder/`)

* Takes your **base resume** as input.
* Uses AI (e.g. OpenAI API or local LLM) to rewrite:

  * summary section
  * most relevant experience bullet points
  * project highlights
* Saves tailored versions in `/data/resumes/{job_id}.pdf`

### 4. Database Layer (`src/db/`)

Each scraped job posting is stored in the `jobs` table with a unique hash to prevent duplicates across multiple job boards.

* Local SQLite (simple) or PostgreSQL (scalable).
* Schema example (with Hash Deduplication):

| Column | Type | Description |
|--------|------|--------------|
| job_hash | TEXT (PRIMARY KEY) | SHA256 hash computed from normalized `(company + title + location + url)` |
| company | TEXT | Name of the hiring company |
| title | TEXT | Job title |
| location | TEXT | Job location |
| url | TEXT | Link to the job posting |
| source | TEXT | Origin board (LinkedIn, Indeed, etc.) |
| date_posted | DATE | When the job was listed |
| skills | TEXT[] | Extracted keywords or tags |
| resume_path | TEXT | Local or cloud path to the tailored resume |
| applied | BOOLEAN | Whether the job has been applied to |
| date_scraped | TIMESTAMP | When the job was last scraped |

### 5. Orchestrator (`main.py`)

* Runs the full pipeline:

  ```python
  def main():
      jobs = scrape_all()
      filtered = filter_jobs(jobs)
      for job in filtered:
          resume = build_resume(job)
          db.save(job, resume)
  ```

---

## 🧠 Example `config.yaml`

```yaml
user:
  name: "John Doe"
  base_resume_path: "./data/base_resume.docx"

preferences:
  location: "Remote"
  keywords: ["Java", "Spring Boot", "SQL", "REST APIs"]
  excluded_keywords: ["Intern", "Entry Level"]
  experience_years: 4

openai:
  enabled: true
  model: "gpt-4o-mini"
  api_key: "YOUR_API_KEY_HERE"

storage:
  type: "sqlite"   # or "postgres"
  db_path: "./data/jobs.db"
```

---

## 🧠 Data Flow (with Deduplication)

1. **Scraper** collects postings using Playwright and normalizes text fields (trimming, lowercasing).
2. **Hash Generator** computes a SHA256 hash of `(company + title + location + url)`.
3. Before insertion, the pipeline checks if the `job_hash` exists:
   - If **not**, insert the record.
   - If **yes**, skip (prevents duplicates from multiple sources).
4. **Relevance Filter** (via OpenAI API) checks if the posting matches your target roles or skills.
5. **Resume Tailoring** uses the model and a base resume template to generate a tailored version.
6. **Output**: Job info and resume paths saved to DB and optionally exported to Excel/CSV.

---

## 🧑‍💻 Usage

```bash
python main.py
```

Outputs new job entries with generated resumes under `/data/resumes`.

---

## 🛠️ Requirements

* Python 3.11+
* Dependencies:

  ```bash
  pip install playwright beautifulsoup4 openai pandas sqlalchemy pyyaml
  playwright install chromium
  ```

---

## 🧠 Future Ideas

* Web dashboard (SvelteKit or Streamlit) to browse and mark jobs as applied.
* Auto-email sender or application autofill (headless browser).
* AI cover letter generation.
* Cloud resume storage (S3, Google Drive, etc.)
* Alerts via email/Slack when new matches appear.

---

## 📜 License

MIT — feel free to fork, improve, or extend.