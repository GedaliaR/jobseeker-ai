# Filter Layer - Complete ✅

## Overview

The filtering system analyzes scraped jobs using two methods:
1. **Keyword Filter** - Fast, rule-based matching
2. **AI Filter** - Intelligent relevance scoring using OpenAI

## What We Built

### 1. Keyword Filter (`src/filters/keyword_filter.py`)

Rule-based filtering using required and excluded keywords.

**Features**:
- ✅ Matches keywords in title, description, and skills
- ✅ Uses word boundaries (avoids partial matches)
- ✅ Case-insensitive matching
- ✅ Configurable minimum match count
- ✅ Excluded keywords (blacklist)
- ✅ Relevance scoring (0.0 to 1.0)
- ✅ Detailed statistics and keyword frequency

**How It Works**:
```python
# Searches for keywords in:
- Job title: "Senior Python Developer"
- Job description: "...experience with Python and SQL..."
- Skills tags: ["Python", "Django", "PostgreSQL"]

# Calculates:
- Match count: How many keywords found
- Matched keywords: Which ones matched
- Score: Percentage of keywords matched
```

**Example Results**:
```
✓ 9/9 jobs passed keyword filter
Top match: Senior Application Security Engineer
  - Matches: 3 keywords (Java, Python, JavaScript)
  - Score: 0.50 (3/6 keywords)

Keyword Frequency:
  - Python: 7 jobs
  - Java: 3 jobs
  - JavaScript: 2 jobs
  - Spring Boot: 1 job
```

### 2. AI Filter (`src/filters/ai_filter.py`)

OpenAI-powered intelligent relevance scoring.

**Features**:
- ✅ Compares job vs. resume using GPT-4
- ✅ Considers skills match, experience level, role fit
- ✅ Returns relevance score (0.0 to 1.0)
- ✅ Optional detailed analysis
- ✅ Graceful degradation (works without API key)
- ✅ Configurable model (gpt-4o-mini, gpt-4, etc.)

**How It Works**:
```python
# Sends prompt to OpenAI:
"Analyze how well this job matches my background"

# Includes:
- Your resume/skills
- Job title, description, requirements
- Asks for 0-1 relevance score

# Returns:
score = 0.85  # Highly relevant
```

**Configuration Required**:
```yaml
openai:
  enabled: true
  api_key: "sk-your-api-key-here"  # Get from platform.openai.com
  model: "gpt-4o-mini"  # or "gpt-4" for better quality
```

**Cost Considerations**:
- GPT-4o-mini: ~$0.0001 per job
- GPT-4: ~$0.001 per job
- For 100 jobs: $0.01-$0.10

## Configuration

In `config.yaml`:

```yaml
preferences:
  # Required keywords (OR logic - match at least one)
  keywords: 
    - "Java"
    - "Spring Boot"
    - "SQL"
    - "REST APIs"
    - "Python"
    - "JavaScript"
  
  # Excluded keywords (blacklist)
  excluded_keywords:
    - "Intern"
    - "Entry Level"
    - "Unpaid"
  
  # Minimum keyword matches required
  min_keyword_matches: 1

openai:
  enabled: true
  api_key: "YOUR_API_KEY_HERE"
  model: "gpt-4o-mini"
```

## Usage

### Keyword Filter Only

```python
from src.filters.keyword_filter import KeywordFilter
from src.utils.config import load_config

config = load_config()
keyword_filter = KeywordFilter(config)

# Filter jobs
filtered_jobs = keyword_filter.filter_jobs(jobs)
print(f"Passed: {len(filtered_jobs)}/{len(jobs)}")

# Get score for single job
score = keyword_filter.score_job(job)
print(f"Relevance: {score:.2f}")

# Get statistics
stats = keyword_filter.get_statistics(jobs)
print(f"Pass rate: {stats['pass_rate']:.1%}")
print(f"Top keyword: {max(stats['keyword_frequency'].items(), key=lambda x: x[1])}")
```

### AI Filter

```python
from src.filters.ai_filter import AIFilter

ai_filter = AIFilter(config)

# Score single job
score = ai_filter.score_job(job)
print(f"AI Relevance: {score:.2f}")

# Filter multiple jobs
relevant_jobs = ai_filter.filter_jobs(jobs)

# Get detailed analysis
analysis = ai_filter.get_detailed_analysis(job)
print(analysis)
```

### Combined Pipeline (Recommended)

```python
# 1. Apply keyword filter (fast)
keyword_filtered = keyword_filter.filter_jobs(all_jobs)

# 2. Apply AI filter to top candidates (slow but accurate)
ai_filtered = ai_filter.filter_jobs(keyword_filtered)

# 3. Update database with scores
for job in ai_filtered:
    db.update_job(job['job_hash'], {
        'keyword_match_count': job['keyword_match_count'],
        'relevance_score': job['relevance_score']
    })
```

## Test Results

### Keyword Filter
```
✅ 9/9 jobs passed (100%)
✅ Avg matches: 1.4 keywords per job
✅ Top match: 3 keywords
✅ Statistics generated
✅ Database updated with scores
```

### AI Filter
```
⚠ Requires OpenAI API key
✅ Graceful fallback when disabled
✅ Score parsing from AI response
✅ Detailed analysis available
```

## Filter Pipeline

```
┌─────────────┐
│ Raw Jobs    │
│ (from API)  │
└──────┬──────┘
       │
       ▼
┌─────────────────────────┐
│ Keyword Filter          │
│ • Required keywords     │
│ • Excluded keywords     │
│ • Fast (milliseconds)   │
└──────┬──────────────────┘
       │
       ▼
┌─────────────────────────┐
│ AI Filter (Optional)    │
│ • Resume comparison     │
│ • Intelligent scoring   │
│ • Slow (1-2s per job)   │
└──────┬──────────────────┘
       │
       ▼
┌─────────────┐
│ Relevant    │
│ Jobs        │
└─────────────┘
```

## Scoring Algorithm

### Keyword Score
```python
score = matched_keywords / total_required_keywords

# Example:
# Required: ["Python", "Django", "SQL", "Docker"]
# Matched: ["Python", "SQL"]
# Score: 2/4 = 0.50
```

### AI Score
```
AI analyzes:
1. Skills match (40%)
2. Experience level (30%)
3. Role appropriateness (20%)
4. Location/type fit (10%)

Returns: 0.0 - 1.0
```

### Combined Score (Future)
```python
final_score = (keyword_score * 0.3) + (ai_score * 0.7)
```

## Performance

| Operation | Time | Cost |
|-----------|------|------|
| Keyword filter (100 jobs) | ~50ms | Free |
| AI filter (1 job) | ~1-2s | $0.0001-$0.001 |
| AI filter (100 jobs) | ~2-3min | $0.01-$0.10 |

**Recommendation**: Use keyword filter first, then AI filter on top candidates.

## Known Issues

1. **API Key Required**: AI filter needs OpenAI API key
2. **Cost**: AI filtering can get expensive with many jobs
3. **Rate Limits**: OpenAI has rate limits (60 requests/minute for free tier)
4. **Resume Loading**: Currently uses config data; needs proper DOCX/PDF parsing

## Next Steps

1. ✅ Keyword filtering - Complete
2. ✅ AI filtering - Complete (needs API key)
3. 🔜 Resume parsing from DOCX/PDF
4. 🔜 Combined scoring algorithm
5. 🔜 Rate limiting for AI calls
6. 🔜 Caching AI responses

## Files

- `src/filters/keyword_filter.py` - Keyword-based filter (195 lines)
- `src/filters/ai_filter.py` - AI-powered filter (280 lines)
- `tests/test_filters.py` - Test suite (175 lines)

---

**Status**: ✅ Keyword filter complete and tested
**Status**: ✅ AI filter complete (needs API key to test)
**Jobs Filtered**: 9 jobs scored with keyword matching
**Database**: Updated with keyword_match_count
