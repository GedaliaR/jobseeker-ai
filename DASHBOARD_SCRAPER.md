# Dashboard Scraper Integration

## Overview
The JobSeeker AI dashboard now includes a full scraper pipeline interface! Users can scrape jobs, configure settings, and monitor progress in real-time directly from the web UI.

## New Features

### 1. Scrape for Jobs Button
Located in the dashboard header, this button opens a settings modal to configure and launch the scraping pipeline.

### 2. Scraper Settings Modal
A clean modal popup that allows users to configure:
- **Job Board Source**: Choose from RemoteOK, Indeed, LinkedIn, or Wellfound
- **Maximum Jobs**: Set how many jobs to scrape (1-500)
- **AI Relevance Threshold**: Set the minimum relevance score (0.0-1.0)

### 3. Real-Time Progress Tracking
When the pipeline runs, a blocking modal displays:
- **Progress Bar**: Visual progress from 0-100%
- **Progress Spinner**: Animated loading indicator
- **Live Status Messages**: Real-time updates showing what stage the pipeline is at:
  - "Scraping jobs from {SOURCE}..."
  - "Filtering jobs using keywords..."
  - "Filtering jobs using AI..."
  - "{X} jobs passed keyword filter"
  - "{X} jobs passed AI filter"

### 4. Completion Summary
When the pipeline completes, the modal shows:
- Total jobs scraped
- Total jobs that passed filters
- Threshold used
- Close button to refresh the dashboard

## Technical Implementation

### Backend (dashboard.py)

#### New Data Structures
```python
pipeline_tasks = {}  # Stores task status/progress by task_id
```

#### New API Endpoints

1. **GET /api/scraper/config**
   - Returns available sources and default configuration
   - Used to populate the settings modal

2. **POST /api/scraper/start**
   - Accepts: source, limit, threshold
   - Generates unique task_id
   - Launches background thread to run pipeline
   - Returns task_id for status polling

3. **GET /api/scraper/status/<task_id>**
   - Returns current status of running pipeline
   - Frontend polls this every second for updates
   - Returns: status, progress (0-100), message, results, error

#### Background Pipeline Execution
```python
def run_pipeline_background(task_id, source, limit, threshold)
```
- Runs in separate thread (non-blocking)
- Updates task status at each stage
- Handles errors gracefully
- Stores final results in pipeline_tasks dict

**Pipeline Stages:**
1. Initialize (5% progress)
2. Scrape jobs (10-40%)
3. Keyword filtering (50-60%)
4. AI filtering (65-95%)
5. Complete (100%)

### Frontend (dashboard.html)

#### New UI Components

1. **Scraper Button** (header)
   - Gradient purple styling matching dashboard theme
   - Hover effect with subtle lift
   - Opens settings modal

2. **Settings Modal**
   - Centered overlay with backdrop blur
   - Form with 3 configuration fields
   - Validation (number ranges, required fields)
   - Submit button triggers pipeline

3. **Progress Modal**
   - Blocking modal (can't close by clicking outside)
   - Animated progress bar with percentage
   - Spinning loader
   - Live message updates
   - Results summary when complete

#### JavaScript Functions

- `openScraperModal()`: Show settings modal
- `closeScraperModal()`: Hide settings modal
- `closeProgressModal()`: Hide progress modal and refresh dashboard
- `pollProgress(taskId)`: Poll status endpoint every 1 second
- Form submit handler: Send settings and start pipeline

## User Workflow

1. **Open Settings**
   ```
   User clicks "🔍 Scrape for Jobs" button
   → Settings modal appears
   ```

2. **Configure Pipeline**
   ```
   User selects:
   - Source: RemoteOK
   - Limit: 50 jobs
   - Threshold: 0.6
   → Clicks "Start Scraping"
   ```

3. **Monitor Progress**
   ```
   Settings modal closes
   → Progress modal appears
   → Shows real-time updates:
     - "Scraping jobs from REMOTEOK..." (10%)
     - "Scraped 50 jobs" (40%)
     - "Filtering jobs using keywords..." (50%)
     - "32 jobs passed keyword filter" (60%)
     - "Filtering jobs using AI..." (65%)
     - "15 jobs passed AI filter" (95%)
     - "Pipeline completed successfully!" (100%)
   ```

4. **View Results**
   ```
   Spinner disappears
   → Results summary shows:
     - Jobs Scraped: 50
     - Jobs Filtered: 15
     - Threshold Used: 0.6
   → Click "Close & Refresh"
   → Dashboard updates with new jobs
   ```

## Benefits

### For Users
- **No Terminal Required**: Everything runs from the web interface
- **Visual Feedback**: See exactly what's happening in real-time
- **Error Handling**: Clear error messages if something fails
- **Easy Configuration**: Simple form with helpful hints
- **Immediate Results**: Dashboard auto-refreshes after completion

### For Development
- **Async Execution**: Pipeline runs in background, doesn't block Flask
- **Task Management**: UUID-based task tracking for multiple concurrent runs
- **Progress Granularity**: 10+ progress update points for smooth UX
- **Error Recovery**: Graceful error handling and status reporting

## Architecture Notes

### Threading Model
- Main Flask app runs in primary thread
- Each pipeline execution spawns daemon thread
- Threads communicate via shared `pipeline_tasks` dict
- Thread-safe for read/write operations

### Polling Strategy
- Frontend polls every 1 second
- Efficient: small JSON payloads (~100 bytes)
- Automatic cleanup: stops polling on completion/error
- Could be upgraded to WebSockets for even better UX

### Progress Calculation
Progress is deterministic based on pipeline stage:
- 0-5%: Initialization
- 10-40%: Scraping (bulk of time)
- 50-60%: Keyword filtering (fast)
- 65-95%: AI filtering (moderate, depends on job count)
- 100%: Complete

## Future Enhancements (Ideas)

- [ ] Save/load scraper presets
- [ ] Schedule recurring scrapes
- [ ] Email notifications when pipeline completes
- [ ] Pause/cancel running pipeline
- [ ] WebSocket for real-time updates (vs polling)
- [ ] Multi-source scraping in one run
- [ ] Download scraped data as CSV/JSON
- [ ] View pipeline history/logs

## Testing

To test the new feature:

1. Start the dashboard:
   ```bash
   python dashboard.py
   ```

2. Open browser to `http://localhost:5000`

3. Click "🔍 Scrape for Jobs"

4. Configure settings and submit

5. Watch the progress modal update in real-time

6. Verify results appear in dashboard after completion

## Troubleshooting

**Modal doesn't close:**
- Progress modal intentionally blocks during execution
- Use "Close & Refresh" button after completion

**Pipeline stuck:**
- Check terminal for errors
- Task timeout: None implemented (add if needed)
- Restart dashboard if thread hangs

**No progress updates:**
- Check browser console for fetch errors
- Verify Flask server is running
- Check if task_id is valid

**Import errors:**
- Ensure `main.py` and `JobSeekerAI` class are accessible
- Background thread imports `JobSeekerAI` at runtime
