# 📊 JobSeeker AI Dashboard

A simple, clean web interface to view and manage your job application database.

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install flask
```
Or update all dependencies:
```bash
pip install -r requirements.txt
```

### 2. Run the Dashboard
```bash
python dashboard.py
```

### 3. Open in Browser
Navigate to: **http://localhost:5000**

## ✨ Features

### Current Features
- 📊 **Statistics Overview**: See total jobs, applied count, and average relevance scores
- 🔍 **Search & Filter**: Search by title, company, or location
- 🎯 **Filter by Source**: Filter jobs by scraper source (Indeed, LinkedIn, etc.)
- ✅ **Application Status**: Filter by applied/not applied
- 📋 **Detailed Table View**: See all job details in a sortable table
- 🎨 **Clean UI**: Modern, responsive design with color-coded relevance scores
- 🔄 **Auto-refresh**: Dashboard auto-updates every 30 seconds

### What You Can See
- Job title and company
- Location
- Source (scraper that found it)
- Relevance score (color-coded: 🟢 High, 🟡 Medium, 🔴 Low)
- Date posted
- Skills extracted
- Application status
- Direct links to job postings

## 🎯 Future Enhancements

You can easily extend this dashboard to include:
- ✏️ **Edit Jobs**: Update job details, notes, or application status
- ➕ **Add Jobs**: Manually add jobs to the database
- 🗑️ **Delete Jobs**: Remove jobs from tracking
- ▶️ **Run Scrapers**: Trigger scraping jobs directly from the UI
- 🏃 **Run Full Pipeline**: Execute the complete scrape → filter → resume generation pipeline
- 📊 **Advanced Analytics**: Charts and graphs for job trends
- 📝 **Notes & Tracking**: Add personal notes to each job
- 🔔 **Notifications**: Get alerts for new high-relevance jobs

## 🛠️ Technical Details

### Stack
- **Backend**: Flask (lightweight Python web framework)
- **Frontend**: Vanilla HTML/CSS/JavaScript (no frameworks needed!)
- **Database**: SQLAlchemy (connects to your existing SQLite database)

### API Endpoints
- `GET /` - Dashboard homepage
- `GET /api/jobs` - Fetch all jobs with optional filters
  - Query params: `source`, `applied`, `search`
- `GET /api/stats` - Get database statistics
- `GET /api/job/<job_hash>` - Get single job details

### Project Structure
```
jobseeker-ai/
├── dashboard.py          # Flask application
├── templates/
│   └── dashboard.html    # Main dashboard UI
├── data/
│   └── jobs.db          # Your SQLite database (existing)
└── src/                 # Your existing codebase
    └── db/              # Database models and operations
```

## 🔧 Configuration

The dashboard automatically uses your existing `config.yaml` database configuration. No additional setup needed!

## 💡 Usage Tips

1. **Quick Search**: Just start typing in the search box - it filters in real-time
2. **Relevance Scores**: Green scores (70%+) are highly relevant matches
3. **Direct Links**: Click the 🔗 icon to open the job posting in a new tab
4. **Source Filtering**: Use the source dropdown to see jobs from specific scrapers
5. **Status Tracking**: Use the applied filter to focus on jobs you haven't applied to yet

## 🐛 Troubleshooting

### Dashboard won't start
- Make sure Flask is installed: `pip install flask`
- Check that your database exists: `data/jobs.db`
- Verify `config.yaml` has correct database settings

### No jobs showing
- Run your scrapers first to populate the database
- Check terminal for any error messages
- Verify database path in `config.yaml`

### Port 5000 already in use
Modify `dashboard.py` line with `app.run()` to use a different port:
```python
app.run(debug=True, host='0.0.0.0', port=5001)
```

## 📞 Support

If you encounter any issues:
1. Check the terminal output for error messages
2. Verify your database has data: `python check_db.py`
3. Ensure all dependencies are installed: `pip install -r requirements.txt`

---

**Happy job hunting! 🎯**
