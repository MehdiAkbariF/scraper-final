"""
Configuration for Torob scraper.
"""

# URLs
BASE_URL = "https://torob.com"

# Playwright settings
PLAYWRIGHT_HEADLESS = True
PLAYWRIGHT_TIMEOUT = 60000  # milliseconds
PLAYWRIGHT_NAVIGATION_TIMEOUT = 30000

# Output settings
OUTPUT_DIR = "output"
LOG_DIR = "logs"

# Car model keywords (for extraction from specifications)
CAR_KEYWORDS = [
    "مناسب برای خودرو",
    "مناسب برای",
    "خودروهای سازگار",
    "مدل خودرو",
    "توضیحات مدل خودروها"
]