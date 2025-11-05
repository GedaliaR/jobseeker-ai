"""Quick test of Wellfound scraper (moved from project root).
"""
from src.scrapers.wellfound_scraper import WellfoundScraper

print("Testing Wellfound scraper (quick)...")
s = WellfoundScraper()
print("Wellfound scraper loaded successfully")

jobs = s.scrape_jobs("Software Engineer")
print(f"Found {len(jobs)} jobs")

if jobs:
    print("\nFirst job:")
    print(f"  Title: {jobs[0]['title']}")
    print(f"  Company: {jobs[0]['company']}")
    print(f"  Location: {jobs[0]['location']}")
    print(f"  URL: {jobs[0]['url'][:80]}...")
else:
    print("No jobs found - Wellfound may have changed their structure")
