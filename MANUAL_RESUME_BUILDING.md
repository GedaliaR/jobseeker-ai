# Manual Resume Building Feature

## Overview
This update adds manual resume building capabilities to the JobSeeker AI dashboard, allowing you to build tailored resumes on-demand instead of automatically during the full pipeline. This saves both OpenAI API tokens and processing time until you're confident about the filtering accuracy.

## Changes Made

### 1. Modified Pipeline Behavior (`main.py`)
- **Full Pipeline (`full-run` command)**: No longer automatically generates resumes
- Resume generation step is now **skipped** with a message indicating manual building is available
- The `generate-resumes` command is still available for batch resume generation if needed

### 2. New Dashboard API Endpoints (`dashboard.py`)

#### Build Resume Endpoint
- **Route**: `POST /api/jobs/<job_hash>/build-resume`
- **Purpose**: Generate a tailored resume for a specific job
- **Response**: Returns success status, resume path, and API cost
- **Updates**: Automatically saves resume path to database

#### Preview Resume Endpoint
- **Route**: `GET /api/jobs/<job_hash>/resume`
- **Purpose**: Serve the resume file for preview/download
- **Response**: Returns the DOCX file for viewing in browser or download

### 3. Dashboard UI Enhancements (`templates/dashboard.html`)

#### New Buttons in Actions Column
1. **📄 Build Resume** button
   - Triggers resume generation for that specific job
   - Shows loading spinner during generation
   - Displays cost and success message
   - Enables preview button after successful build
   - Confirms before building to prevent accidental token usage

2. **👁️ Preview** button
   - Opens the generated resume in a new browser tab
   - Disabled (grayed out) if no resume exists yet
   - Automatically enabled after resume is built

3. Existing buttons remain:
   - Mark Applied
   - Delete

## Usage

### Running the Full Pipeline (Without Resume Generation)
```bash
python main.py full-run --source remoteok --limit 10 --threshold 0.6
```
This will:
1. Scrape jobs from the specified source
2. Filter jobs using keyword and AI filters
3. **Skip** automatic resume generation (saves tokens!)

### Using the Dashboard
1. Start the dashboard:
   ```bash
   python dashboard.py
   ```

2. Navigate to `http://localhost:5000`

3. For each job you want to build a resume:
   - Click **📄 Build Resume** button in the Actions column
   - Confirm the action (reminder about token usage)
   - Wait for generation (button shows spinner)
   - Success message shows file path and cost

4. To preview a built resume:
   - Click **👁️ Preview** button (enabled after building)
   - Resume opens in a new tab for review

### Manual Batch Resume Generation (Optional)
If you still want to batch generate resumes via CLI:
```bash
python main.py generate-resumes --min-score 0.7 --max 5
```

## Benefits

### Token Savings
- Only build resumes for jobs you've manually reviewed and approved
- No wasted tokens on false positives from unreliable filtering

### Time Savings
- Skip AI resume generation during scraping/filtering runs
- Full pipeline runs much faster

### Better Control
- Review job details before committing to resume generation
- Build resumes selectively based on your judgment
- Track exact cost per resume in real-time

### Workflow Flexibility
- Run scraping/filtering frequently without cost concerns
- Build resumes when you're ready to apply
- Preview resumes directly in browser

## Technical Details

### Resume Generation Flow
1. User clicks "Build Resume" button
2. Frontend sends POST request to `/api/jobs/<job_hash>/build-resume`
3. Backend fetches job from database
4. `ResumeGenerator.generate_tailored_resume()` creates tailored resume
5. Resume path saved to database
6. Cost and path returned to frontend
7. Preview button automatically enabled

### Resume Preview Flow
1. User clicks "Preview" button
2. Frontend opens new tab to `/api/jobs/<job_hash>/resume`
3. Backend fetches job and resume path from database
4. File served with proper MIME type for browser display
5. Browser renders or downloads DOCX file

## Future Enhancements (Potential)
- [ ] Bulk select jobs and build multiple resumes
- [ ] Queue system for background resume generation
- [ ] Resume regeneration/refresh capability
- [ ] Side-by-side comparison of original vs tailored resume
- [ ] Export resume statistics and costs

## Rollback Instructions
If you need to restore automatic resume generation:
1. Open `main.py`
2. Find the `full_run` method (around line 322)
3. Uncomment the original resume generation code:
   ```python
   # Step 3: Generate resumes
   resume_paths = self.generate_resumes(
       jobs=filtered_jobs,
       max_resumes=max_resumes,
       update_db=True
   )
   ```
4. Remove the skip message lines
