"""
Main entry point for Torob scraper.
"""

import json
import sys
import os
import logging
from datetime import datetime
from bs4 import BeautifulSoup
import re

from scraper.selenium_scraper import SeleniumScraper
from scraper.torob_parser import TorobParser
from models.product import Product
from config import OUTPUT_DIR, LOG_DIR


def setup_logging():
    """Setup logging."""
    os.makedirs(LOG_DIR, exist_ok=True)
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(os.path.join(LOG_DIR, f"torob_{datetime.now().strftime('%Y%m%d')}.log"), encoding='utf-8'),
            logging.StreamHandler()
        ]
    )


def extract_product_id(url: str) -> str:
    """Extract product ID from Torob URL."""
    match = re.search(r'/p/([a-zA-Z0-9\-_]+)', url)
    if match:
        return match.group(1)
    return ""


def scrape_product(url: str) -> dict:
    """Scrape a single Torob product."""
    logger = logging.getLogger(__name__)
    logger.info(f"Scraping: {url}")
    
    scraper = None
    try:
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
    
    soup = BeautifulSoup(html, 'lxml')
    
    # Parse using Torob parser
    parser = TorobParser()
    parsed_data = parser.parse(soup)
    
    # Build product
    product = Product()
    product.url = url
    product.product_id = extract_product_id(url)
    product.title = parsed_data.get("title", "")
    product.brand = parsed_data.get("brand", "")
    
    # Set all extracted data
    product.specifications = parsed_data.get("specifications", {})
    product.description = parsed_data.get("description", "")
    product.short_description = parsed_data.get("short_description", "")
    product.main_image = parsed_data.get("main_image", "")
    product.images = parsed_data.get("images", [])
    product.price = parsed_data.get("price", {})
    product.breadcrumb = parsed_data.get("breadcrumb", [])
    product.compatible_cars = parsed_data.get("compatible_cars", [])
    
    # Add SEO data
    if "seo" in parsed_data:
        product.seo = parsed_data["seo"]
    
    return product.to_dict()


def main():
    """Main entry point."""
    setup_logging()
    
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python main.py -u <url>")
        print("  python main.py -f <urls_file>")
        print("\nExample:")
        print("  python main.py -u \"https://torob.com/p/0c9c0432-c59f-4718-b7a4-829468ad70b8/\"")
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
    
    results = []
    for i, url in enumerate(urls, 1):
        print(f"[{i}/{len(urls)}] Scraping: {url[:80]}...")
        try:
            data = scrape_product(url)
            if data and data.get('title'):
                results.append(data)
                print(f"✅ Title: {data.get('title', 'N/A')[:60]}")
                print(f"   Brand: {data.get('brand', 'N/A')}")
                print(f"   Specifications: {len(data.get('specifications', {}))}")
                print(f"   Images: {len(data.get('images', {}).get('all', []))}")
                print(f"   Breadcrumb: {len(data.get('breadcrumb', []))} items")
                print(f"   Compatible Cars: {len(data.get('compatible_cars', []))}")
                print(f"   Price: {data.get('price', {}).get('current_price', 'N/A')} تومان")
                
                if data.get('breadcrumb'):
                    print(f"   Breadcrumb path: {' > '.join([b['name'] for b in data['breadcrumb']])}")
                
                if data.get('compatible_cars'):
                    print(f"   Cars: {', '.join(data['compatible_cars'][:5])}")
                
                specs = data.get('specifications', {})
                if specs:
                    print("   Sample specs:")
                    for key, value in list(specs.items())[:3]:
                        print(f"     - {key}: {value}")
            else:
                print(f"❌ No data extracted")
        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()
    
    if results:
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        json_file = os.path.join(OUTPUT_DIR, f"torob_{timestamp}.json")
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        print(f"\n✅ JSON saved: {json_file}")
        
        # Save CSV
        try:
            import pandas as pd
            flat_data = []
            for item in results:
                flat = {
                    'product_id': item.get('product_id', ''),
                    'title': item.get('title', ''),
                    'brand': item.get('brand', ''),
                    'price': item.get('price', {}).get('current_price', ''),
                    'images_count': len(item.get('images', {}).get('all', [])),
                    'compatible_cars': ', '.join(item.get('compatible_cars', [])),
                }
                specs = item.get('specifications', {})
                for key, value in specs.items():
                    flat[key] = value
                flat_data.append(flat)
            
            df = pd.DataFrame(flat_data)
            csv_file = os.path.join(OUTPUT_DIR, f"torob_{timestamp}.csv")
            df.to_csv(csv_file, index=False, encoding='utf-8-sig')
            print(f"✅ CSV saved: {csv_file}")
        except ImportError:
            pass
    else:
        print("\n❌ No data scraped!")
    
    print(f"\n✅ Done! {len(results)} products scraped.")


if __name__ == "__main__":
    main()