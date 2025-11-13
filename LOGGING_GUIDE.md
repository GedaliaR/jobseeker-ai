# Logging Guide

## How to Enable Logging

### Default (INFO level - recommended)
```powershell
python main.py full-run
```
Shows: Key events, progress, results

### Verbose (DEBUG level - see everything)
```powershell
python main.py full-run --verbose
# or
python main.py full-run -v
```
Shows: All details including why jobs are filtered out

### With File Logging
```powershell
python main.py full-run --verbose --log-file
```
Logs will be saved to `./logs/jobseeker_YYYYMMDD_HHMMSS.log`

## What You'll See

### INFO Level (Default)
- ✅ Component initialization
- ✅ Scraping progress
- ✅ Filter pass/fail counts
- ✅ AI scores and decisions
- ✅ Resume generation results

### DEBUG Level (--verbose)
- ✅ Everything from INFO level
- ✅ Individual job filtering decisions
- ✅ Why each job was filtered out
- ✅ Excluded keyword matches
- ✅ API call details

## Example Output

```
[2025-11-06 19:05:55] INFO - KeywordFilter initialized with 28 required keywords, 4 excluded keywords
[2025-11-06 19:05:55] INFO - AIFilter initialized with model: gpt-4o-mini
[2025-11-06 19:05:57] INFO - Retrieved 100 jobs from API
[2025-11-06 19:06:05] DEBUG - Filtered out: Sales Manager - only 0 keyword matches
[2025-11-06 19:06:05] DEBUG - Found excluded keyword: junior
[2025-11-06 19:06:05] INFO - Keyword filter: 12/52 jobs passed
[2025-11-06 19:06:09] INFO - AI analyzing job 1/12: Software Engineer
[2025-11-06 19:06:09] INFO -   ✗ Not relevant (score: 0.70)
[2025-11-06 19:06:19] INFO -   ✓ Relevant (score: 0.75)
```

## Color Coding

The logs are color-coded for easy reading:
- 🟦 **DEBUG**: Cyan - Detailed diagnostic info
- 🟩 **INFO**: Green - Normal operations
- 🟨 **WARNING**: Yellow - Potential issues
- 🟥 **ERROR**: Red - Errors
- 🟪 **CRITICAL**: Magenta - Critical failures

## Available for All Commands

Logging works with any command:
```powershell
python main.py scrape --verbose
python main.py filter --verbose
python main.py generate-resumes --verbose
python main.py full-run --verbose
python main.py stats
python main.py list-jobs --verbose
```

## Tips

### See Filtering Decisions
Always use `--verbose` when testing filters to see why jobs pass or fail:
```powershell
python main.py full-run --verbose --max-resumes 3
```

### Save Logs for Later
Use `--log-file` to keep a permanent record:
```powershell
python main.py full-run --verbose --log-file
# Check ./logs/ for the log file
```

### Quick Test Run
Limit jobs and use verbose to see the system in action:
```powershell
python main.py full-run --limit 20 --max-resumes 2 --verbose
```

## What the Improvements Show in Logs

### Before Fixes
```
INFO - Keyword filter: 39/52 jobs passed (75%)
INFO -   ✓ Relevant (score: 0.62)  ← Too lenient!
```

### After Fixes
```
INFO - Keyword filter: 12/52 jobs passed (23%)  ← Much stricter!
INFO -   ✗ Not relevant (score: 0.70)  ← Higher bar!
INFO -   ✓ Relevant (score: 0.75)  ← Only strong matches!
```

## Troubleshooting

### No Logs Appearing?
Make sure you ran the command correctly and logging is set up:
```powershell
python main.py full-run --verbose
```

### Too Much Output?
Remove `--verbose` for cleaner output:
```powershell
python main.py full-run
```

### Want to Grep Logs?
Use file logging and search:
```powershell
python main.py full-run --verbose --log-file
# Then in another terminal:
Get-Content ./logs/jobseeker_*.log | Select-String "✓ Relevant"
```
