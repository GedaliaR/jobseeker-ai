"""Quick test of LinkedIn scraper (moved from project root).
"""
from src.scrapers.linkedin_scraper import LinkedInScraper

print("Testing LinkedIn scraper (quick)...")
s = LinkedInScraper()
print("LinkedIn scraper loaded successfully")

jobs = s.scrape_jobs("Python Developer", "United States")
print(f"Found {len(jobs)} jobs")

if jobs:
    print("\nFirst job:")
    print(f"  Title: {jobs[0]['title']}")
    print(f"  Company: {jobs[0]['company']}")
    print(f"  Location: {jobs[0]['location']}")
    print(f"  URL: {jobs[0]['url'][:80]}...")
else:
    print("No jobs found - LinkedIn may be blocking requests")
