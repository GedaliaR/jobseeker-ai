"""Test Playwright installation (moved from project root).
"""
from playwright.sync_api import sync_playwright

print("Testing Playwright installation (quick)...")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto("https://example.com")
    title = page.title()
    print(f"Playwright working! Page title: {title}")
    browser.close()

print("Playwright quick test done.")
