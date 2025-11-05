# Scraper Layer - Current Status

This document summarizes the current scraper implementations and their status.

## Implementations and status

### RemoteOK (✅ Working)

Implementation: `src/scrapers/remoteok_scraper.py` (requests + JSON API)

Notes:
- Uses the RemoteOK public JSON API. Reliable and fast.
- Tests available: `tests/test_remoteok_scraper.py`

### Indeed (✅ Working)

Implementation: `src/scrapers/indeed_scraper.py` (requests + BeautifulSoup)

Notes:
- Scrapes dynamic pages when needed but currently uses requests & BeautifulSoup.
- Tests available: `tests/test_indeed_scraper.py`

### LinkedIn (✅ Working - Playwright)

Implementation: `src/scrapers/linkedin_scraper.py` (Playwright)

Notes:
- Uses Playwright (headless Chromium) to handle JS-heavy job listings.
- Tests available: `tests/test_linkedin_scraper.py` and quick smoke test `tests/quick/test_linkedin_quick.py`.

### WellFound / AngelList (⚠️ Implemented, site blocking issues)

Implementation: `src/scrapers/wellfound_scraper.py` (Playwright)

Notes:
- Implemented with Playwright but sometimes returns 0 jobs due to anti-scraping protections.
- Tests handle this gracefully (skips when blocked): `tests/test_wellfound_scraper.py` and `tests/quick/test_wellfound_quick.py`.

## Quick/manual tests

For convenience, quick smoke tests for Playwright and scrapers were moved to `tests/quick/`:

- `tests/quick/test_playwright_quick.py` - checks Playwright installation and can open example.com
- `tests/quick/test_linkedin_quick.py` - runs a brief LinkedIn scrape
- `tests/quick/test_wellfound_quick.py` - runs a brief WellFound scrape (may return 0 results)
- `tests/quick/test_database_quick.py` - quick DB smoke test

## Notes and recommendations

- Playwright is required for LinkedIn and WellFound scraping. Ensure browsers are installed with `playwright install chromium`.
- WellFound may require additional headless fingerprints or auth; for now code handles empty results gracefully.
- Consider adding authenticated scraping for LinkedIn if higher fidelity is required.
