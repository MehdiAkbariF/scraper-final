"""
Main entry point using Selenium.
"""

import json
import sys
import os
import logging
from datetime import datetime
from bs4 import BeautifulSoup
import re

from scraper.selenium_scraper import SeleniumScraper
from scraper.specifications_parser import SpecificationsParser
from scraper.car_extractor import CarExtractor
from models.product import Product
from config import OUTPUT_DIR, LOG_DIR


def setup_logging():
    """Setup logging."""
    os.makedirs(LOG_DIR, exist_ok=True)
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(os.path.join(LOG_DIR, f"scraper_{datetime.now().strftime('%Y%m%d')}.log"), encoding='utf-8'),
            logging.StreamHandler()
        ]
    )


def extract_product_id(url: str) -> str:
    """Extract product ID from URL."""
    if '/p/' in url:
        parts = url.split('/p/')[1].split('/')
        return parts[0] if parts else ""
    return ""


def scrape_product(url: str) -> dict:
    """
    Scrape a single product using Selenium.
    """
    logger = logging.getLogger(__name__)
    logger.info(f"Scraping: {url}")
    
    scraper = None
    try:
        # Step 1: Get rendered HTML
        scraper = SeleniumScraper(headless=True)
        html = scraper.get_rendered_html(url)
    except Exception as e:
        logger.error(f"Error getting HTML: {e}")
        return {}
    finally:
        if scraper:
            scraper.close()
    
    if not html:
        logger.error(f"Failed to get HTML for: {url}")
        return {}
    
    # Step 2: Parse with BeautifulSoup
    soup = BeautifulSoup(html, 'lxml')
    
    # Step 3: Extract specifications using the specialized parser
    spec_parser = SpecificationsParser()
    specs = spec_parser.parse(soup)
    
    # Step 4: Extract car models
    car_extractor = CarExtractor()
    cars = car_extractor.extract_from_specifications(specs)
    
    # Step 5: Build product
    product = Product()
    product.url = url
    product.product_id = extract_product_id(url)
    
    # Extract title from DOM
    title_selectors = [
        'h1[class*="product-title"]',
        'h1[class*="ProductTitle"]',
        'h1[class*="title"]',
        'h1'
    ]
    
    for selector in title_selectors:
        title_elem = soup.select_one(selector)
        if title_elem:
            product.title = title_elem.get_text().strip()
            break
    
    # If no title found, try any h1
    if not product.title:
        h1 = soup.find('h1')
        if h1:
            product.title = h1.get_text().strip()
    
    # Extract brand
    brand_selectors = [
        'div[class*="brand"]',
        'span[class*="brand"]',
        'a[class*="brand"]',
        'div[class*="manufacturer"]'
    ]
    
    for selector in brand_selectors:
        elem = soup.select_one(selector)
        if elem:
            product.brand = elem.get_text().strip()
            break
    
    # If brand not found, try to get from specs
    if not product.brand:
        for key in ['سازنده', 'برند', 'manufacturer']:
            if key in specs:
                product.brand = specs[key]
                break
    
    product.specifications = specs
    
    # Only keep cars that are actually car models
    product.compatible_cars = [c for c in cars if car_extractor.is_car_model(c)]
    
    return product.to_dict()


def main():
    """Main entry point."""
    setup_logging()
    
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python main_selenium.py -u <url>")
        print("  python main_selenium.py -f <urls_file>")
        print("\nExample:")
        print("  python main_selenium.py -u \"https://torob.com/p/0c9c0432-c59f-4718-b7a4-829468ad70b8/\"")
        sys.exit(1)
    
    urls = []
    
    if sys.argv[1] == '-u' and len(sys.argv) > 2:
        urls.append(sys.argv[2])
    elif sys.argv[1] == '-f' and len(sys.argv) > 2:
        if not os.path.exists(sys.argv[2]):
            print(f"Error: File not found: {sys.argv[2]}")
            sys.exit(1)
        with open(sys.argv[2], 'r', encoding='utf-8') as f:
            urls = [line.strip() for line in f if line.strip() and not line.startswith('#')]
    else:
        print("Invalid arguments. Use -u for single URL or -f for file.")
        sys.exit(1)
    
    print(f"\n{'='*60}")
    print(f"TOROB SCRAPER (Selenium)")
    print(f"{'='*60}")
    print(f"URLs: {len(urls)}")
    print(f"Output: {OUTPUT_DIR}")
    print(f"{'='*60}\n")
    
    # Scrape
    results = []
    for i, url in enumerate(urls, 1):
        print(f"[{i}/{len(urls)}] Scraping: {url}")
        try:
            data = scrape_product(url)
            if data and data.get('title'):
                results.append(data)
                print(f"✅ Title: {data.get('title', 'N/A')[:60]}")
                print(f"   Brand: {data.get('brand', 'N/A')}")
                print(f"   Specifications: {len(data.get('specifications', {}))}")
                print(f"   Cars: {len(data.get('compatible_cars', []))}")
                if data.get('compatible_cars'):
                    print(f"   Cars list: {', '.join(data['compatible_cars'][:5])}")
            else:
                print(f"❌ No data extracted")
        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()
    
    # Save results
    if results:
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Save JSON
        json_file = os.path.join(OUTPUT_DIR, f"products_{timestamp}.json")
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        print(f"\n✅ JSON saved: {json_file}")
        
        # Save CSV if pandas is available
        try:
            import pandas as pd
            flat_data = []
            for item in results:
                flat = {
                    'product_id': item.get('product_id', ''),
                    'title': item.get('title', ''),
                    'brand': item.get('brand', ''),
                    'compatible_cars': ', '.join(item.get('compatible_cars', [])),
                }
                specs = item.get('specifications', {})
                for key, value in specs.items():
                    flat[key] = value
                flat_data.append(flat)
            
            df = pd.DataFrame(flat_data)
            csv_file = os.path.join(OUTPUT_DIR, f"products_{timestamp}.csv")
            df.to_csv(csv_file, index=False, encoding='utf-8-sig')
            print(f"✅ CSV saved: {csv_file}")
        except ImportError:
            pass
    else:
        print("\n❌ No data scraped!")
    
    print(f"\n✅ Done! {len(results)} products scraped.")


if __name__ == "__main__":
    main()