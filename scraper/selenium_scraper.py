"""
Selenium scraper - uses installed Chrome browser.
"""

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import logging
import time
import os


class SeleniumScraper:
    """
    Scraper using Selenium with installed Chrome browser.
    """
    
    def __init__(self, headless: bool = True):
        self.headless = headless
        self.logger = logging.getLogger(f"{__name__}.SeleniumScraper")
        self.driver = None
    
    def _get_driver(self):
        """Get or create WebDriver instance."""
        if self.driver is None:
            self.logger.info("Initializing Chrome driver...")
            
            options = Options()
            
            if self.headless:
                options.add_argument('--headless=new')
            
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_argument('--disable-gpu')
            options.add_argument('--window-size=1920,1080')
            options.add_argument('--disable-extensions')
            options.add_argument('--disable-popup-blocking')
            options.add_argument('--disable-notifications')
            
            # Use webdriver-manager to auto-download chromedriver
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=options)
            self.logger.info("Chrome driver initialized successfully")
        
        return self.driver
    
    def get_rendered_html(self, url: str) -> str:
        """
        Get rendered HTML from URL.
        
        Args:
            url: URL to scrape
            
        Returns:
            Rendered HTML content
        """
        self.logger.info(f"Rendering: {url}")
        
        try:
            driver = self._get_driver()
            
            # Navigate to URL
            driver.get(url)
            self.logger.info("Page loaded")
            
            # Wait for page to load
            time.sleep(3)
            
            # Scroll to bottom to trigger lazy loading
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(1)
            driver.execute_script("window.scrollTo(0, 0);")
            time.sleep(1)
            
            # Get HTML
            html = driver.page_source
            self.logger.info(f"Rendered HTML: {len(html)} bytes")
            return html
            
        except Exception as e:
            self.logger.error(f"Selenium error: {e}")
            raise
        finally:
            # Don't close driver here, it will be closed by the caller
            pass
    
    def close(self):
        """Close the driver."""
        if self.driver:
            self.logger.info("Closing Chrome driver...")
            self.driver.quit()
            self.driver = None
            self.logger.info("Chrome driver closed")