"""
Save Torob product page HTML for analysis.
"""

from scraper.selenium_scraper import SeleniumScraper
from bs4 import BeautifulSoup
import re

def save_page_html(url: str, output_file: str = "torob_page.html"):
    """Save rendered HTML of a Torob page."""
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
        
        # Try to find key sections
        print("\n🔍 Searching for key sections...")
        
        # Find breadcrumb
        breadcrumb = soup.find('nav', class_=re.compile(r'breadcrumb'))
        if breadcrumb:
            print("✅ Breadcrumb found!")
        else:
            print("❌ Breadcrumb NOT found")
        
        # Find specifications
        specs = soup.find('div', class_=re.compile(r'specifications|attributes'))
        if specs:
            print("✅ Specifications found!")
            # Show sample
            items = specs.find_all('div', class_=re.compile(r'item'))
            print(f"   Found {len(items)} spec items")
        else:
            print("❌ Specifications NOT found")
        
        # Find gallery
        gallery = soup.find('div', class_=re.compile(r'gallery'))
        if gallery:
            print("✅ Gallery found!")
            images = gallery.find_all('img')
            print(f"   Found {len(images)} images")
        else:
            print("❌ Gallery NOT found")
        
        # Find price
        price = soup.find('div', class_=re.compile(r'price'))
        if price:
            print("✅ Price section found!")
        else:
            print("❌ Price section NOT found")
            
    else:
        print("❌ Failed to get HTML")

if __name__ == "__main__":
    url = "https://torob.com/p/0c9c0432-c59f-4718-b7a4-829468ad70b8/"
    save_page_html(url)