# Resume Builder Layer

## Overview

The Resume Builder layer is responsible for generating tailored resumes for specific job postings using AI. It analyzes job descriptions, identifies key requirements, and customizes your base resume to highlight the most relevant skills and experiences for each position.

## Architecture

### Components

1. **ResumeTemplate** (`templates.py`)
   - Handles DOCX file operations
   - Extracts sections from base resume
   - Creates new tailored DOCX documents
   - Manages document formatting

2. **ResumeGenerator** (`resume_generator.py`)
   - Uses OpenAI to analyze job descriptions
   - Tailors resume sections intelligently
   - Generates professional DOCX files
   - Tracks generation statistics and costs

### Workflow

```
Base Resume (DOCX) → Template Loader → Section Extraction
                                              ↓
Job Description → AI Analysis → Tailored Content Generation
                                              ↓
                        Tailored Sections → DOCX Creation
                                              ↓
                                    Output Resume File
```

## Features

### 1. Template Handling

- **Load Base Resume**: Reads your base resume from `data/base_resume.docx`
- **Section Extraction**: Automatically identifies sections (Summary, Experience, Skills, Education, etc.)
- **Format Preservation**: Maintains professional formatting in output documents
- **Flexible Output**: Creates properly formatted DOCX files

### 2. AI-Powered Tailoring

- **Job Analysis**: AI analyzes job description to identify key requirements
- **Relevance Matching**: Highlights skills and experiences most relevant to the position
- **Keyword Integration**: Naturally incorporates important keywords from job posting
- **Truth Preservation**: Never fabricates experience or skills
- **Professional Tone**: Maintains professional writing quality

### 3. Batch Processing

- **Multiple Resumes**: Generate resumes for multiple jobs in one run
- **Cost Tracking**: Monitor OpenAI API costs per resume
- **Progress Reporting**: Real-time feedback on generation progress
- **Error Handling**: Gracefully handles API failures

## Usage

### Basic Usage

```python
from src.resume_builder.resume_generator import ResumeGenerator
from src.db.database import DatabaseManager
from src.db.models import Job

# Initialize generator
generator = ResumeGenerator()

# Load a job from database
db = DatabaseManager()
job = db.get_job("job_hash_here")

# Generate tailored resume
resume_path = generator.generate_tailored_resume(
    job=job,
    output_dir="data/resumes"
)

print(f"Resume created: {resume_path}")
```

### Batch Generation

```python
from src.resume_builder.resume_generator import ResumeGenerator
from src.db.database import DatabaseManager

# Initialize
generator = ResumeGenerator()
db = DatabaseManager()

# Get relevant jobs (e.g., those that passed AI filter)
jobs = db.search_jobs(filters={"relevance_score": (">=", 0.6)})

# Generate resumes for all
results = generator.generate_batch(
    jobs=jobs,
    output_dir="data/resumes"
)

# Update database with resume paths
for job_hash, resume_path in results.items():
    db.update_resume_path(job_hash, resume_path)

# Check statistics
stats = generator.get_statistics()
print(f"Generated {stats['resumes_generated']} resumes")
print(f"Total cost: ${stats['total_cost']:.4f}")
print(f"Avg cost: ${stats['avg_cost_per_resume']:.4f}")
```

### Template Operations

```python
from src.resume_builder.templates import ResumeTemplate

# Load template
template = ResumeTemplate("data/base_resume.docx")

# Get template information
info = template.get_template_info()
print(f"Sections: {info['sections']}")

# Extract sections
sections = template.extract_sections()
for name, content in sections.items():
    print(f"\n{name.upper()}")
    print(content)

# Get full text
full_text = template.get_full_text()
print(f"Resume length: {len(full_text)} characters")
```

## Configuration

In `config.yaml`:

```yaml
openai:
  api_key: "your-api-key-here"
  model: "gpt-4o-mini"  # Recommended for cost/quality balance
  max_tokens: 2000      # Enough for full resume
```

## AI Prompting Strategy

### Prompt Structure

The AI prompt is carefully designed to:

1. **Analyze Job Requirements**
   - Extract key skills and qualifications
   - Identify must-have vs nice-to-have requirements
   - Understand company culture and role expectations

2. **Tailor Content**
   - Emphasize relevant experience
   - Highlight matching skills
   - Reorder achievements by relevance
   - Use job description keywords naturally

3. **Preserve Integrity**
   - Never fabricate experience
   - Maintain truthful information
   - Keep professional tone
   - Respect original content structure

### Example Prompt Flow

```
1. Job Analysis:
   "Analyze this job description and identify:
   - Required technical skills
   - Desired experience level
   - Key responsibilities
   - Cultural fit indicators"

2. Resume Tailoring:
   "Given this base resume and job requirements:
   - Emphasize most relevant experiences
   - Highlight matching skills
   - Rewrite summary for this specific role
   - Use appropriate keywords"

3. Output Formatting:
   "Format the tailored resume with sections:
   HEADER, SUMMARY, EXPERIENCE, SKILLS, EDUCATION"
```

## File Naming Convention

Generated resumes use this naming pattern:

```
{Company}_{JobTitle}_{Timestamp}.docx
```

Example: `TechCorp_Senior_Python_Developer_20231031_143022.docx`

This ensures:
- Easy identification of which job the resume targets
- No filename conflicts
- Chronological tracking

## Cost Analysis

With `gpt-4o-mini`:

- **Input Cost**: $0.15 per 1M tokens (~$0.0003 per resume)
- **Output Cost**: $0.60 per 1M tokens (~$0.0012 per resume)
- **Average Total**: ~$0.0015 per resume

### Cost Optimization Tips

1. **Use gpt-4o-mini**: 10x cheaper than GPT-4, excellent quality
2. **Limit Description Length**: Truncate to 2000 chars to reduce input tokens
3. **Batch Processing**: Reduces overhead
4. **Cache Base Resume**: Template is loaded once and reused

### Example Costs

- **10 resumes**: ~$0.015 ($0.01)
- **100 resumes**: ~$0.15 ($0.15)
- **1000 resumes**: ~$1.50 ($1.50)

## Database Integration

The Resume Builder integrates with the database layer:

```python
from src.db.database import DatabaseManager

db = DatabaseManager()

# After generating resume
resume_path = generator.generate_tailored_resume(job, "data/resumes")

# Update database
if resume_path:
    db.update_resume_path(job.job_hash, resume_path)
    print(f"Database updated with resume path")
```

Jobs table includes:
- `resume_path`: Path to generated resume
- `applied`: Boolean flag for application status
- `application_date`: When application was submitted

## Error Handling

The Resume Builder includes robust error handling:

```python
try:
    resume_path = generator.generate_tailored_resume(job, "data/resumes")
    
    if resume_path:
        print(f"Success: {resume_path}")
    else:
        print("Generation failed - check logs")
        
except ValueError as e:
    print(f"Configuration error: {e}")
except Exception as e:
    print(f"Unexpected error: {e}")
```

Common issues:
- **Missing API Key**: Configure in `config.yaml`
- **Invalid Base Resume**: Check `data/base_resume.docx` exists
- **Network Issues**: OpenAI API connectivity
- **Rate Limits**: Implement delays between requests

## Testing

Run the test suite:

```bash
python tests/test_resume_builder.py
```

Tests include:

1. **Template Tests** (No API calls)
   - Template initialization
   - Section extraction
   - Document creation
   - Format preservation

2. **Generator Tests** (Uses OpenAI API)
   - Resume generation for single job
   - Batch generation
   - Cost tracking
   - Statistics reporting

⚠️ **Note**: Some tests make real OpenAI API calls and will incur small costs (~$0.003 per test run).

## Best Practices

### 1. Base Resume Quality

Your base resume should:
- Be comprehensive and detailed
- Include all relevant experience
- Use clear section headers
- Be well-formatted in DOCX

### 2. Reviewing Generated Resumes

Always review AI-generated resumes:
- Check for accuracy
- Verify tone and style
- Ensure keywords are natural
- Confirm formatting is correct

### 3. Customization

For best results:
- Keep base resume updated
- Include diverse experiences
- Use action verbs
- Quantify achievements

### 4. Version Control

- Save generated resumes with descriptive names
- Keep track of which resume was sent where
- Update database after submitting applications

## Future Enhancements

Potential improvements:

1. **Cover Letter Generation**: Generate matching cover letters
2. **PDF Export**: Convert DOCX to PDF automatically
3. **Multi-Format Support**: Support more resume formats
4. **A/B Testing**: Generate multiple versions for comparison
5. **Style Templates**: Multiple visual templates to choose from
6. **Skills Highlighting**: Automatic skills section optimization
7. **LinkedIn Integration**: Import profile data
8. **Grammar Check**: Integrate with language tools

## Troubleshooting

### Issue: "OpenAI API key not configured"

**Solution**: Add your API key to `config.yaml`:
```yaml
openai:
  api_key: "sk-..."
```

### Issue: "Template not found"

**Solution**: Ensure `data/base_resume.docx` exists or provide custom path:
```python
generator = ResumeGenerator(template_path="path/to/resume.docx")
```

### Issue: "SSL Certificate Error"

**Solution**: The code includes SSL bypass for environments with certificate issues. This is handled automatically.

### Issue: High API costs

**Solution**:
- Use `gpt-4o-mini` instead of `gpt-4`
- Truncate job descriptions
- Cache results when possible
- Review `max_tokens` setting

## Support

For issues or questions:
1. Check the logs in `logs/` directory
2. Review test output for specific errors
3. Verify configuration in `config.yaml`
4. Ensure all dependencies are installed

## Summary

The Resume Builder layer provides:
- ✅ AI-powered resume customization
- ✅ Professional DOCX output
- ✅ Batch processing capabilities
- ✅ Cost tracking and optimization
- ✅ Database integration
- ✅ Comprehensive error handling
- ✅ Easy-to-use API

It's the final piece that turns filtered job listings into actionable applications by creating tailored resumes that highlight your most relevant qualifications for each position.
