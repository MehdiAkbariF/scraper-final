"""
Save Digikala product page HTML for analysis.
"""

from scraper.selenium_scraper import SeleniumScraper
from bs4 import BeautifulSoup
import re

def save_page_html(url: str, output_file: str = "digikala_page.html"):
    """Save rendered HTML of a Digikala page."""
    print(f"Fetching: {url}")
    
    scraper = SeleniumScraper(headless=True)
    html = scraper.get_rendered_html(url)
    scraper.close()
    
    if html:
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html)
        print(f"✅ HTML saved to: {output_file}")
        print(f"   Size: {len(html)} bytes")
        
        # Also save prettified version for easier reading
        soup = BeautifulSoup(html, 'lxml')
        with open(output_file.replace('.html', '_pretty.html'), 'w', encoding='utf-8') as f:
            f.write(soup.prettify())
        print(f"✅ Pretty HTML saved to: {output_file.replace('.html', '_pretty.html')}")
    else:
        print("❌ Failed to get HTML")

if __name__ == "__main__":
    url = "https://www.digikala.com/product/dkp-18861860/%D9%85%D8%A7%D9%86%DB%8C%D8%AA%D9%88%D8%B1-27-%D8%A7%DB%8C%D9%86%DA%86-%D8%B3%D8%A7%D9%85%D8%B3%D9%88%D9%86%DA%AF-%D9%85%D8%AF%D9%84-essential-monitor-s3-s30gd-ls27d300gamxue/?product_id=18861860&variant_id=65706424"
    save_page_html(url)