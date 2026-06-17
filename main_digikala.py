"""
Main entry point for Digikala scraper.
"""

import json
import sys
import os
import logging
from datetime import datetime
from bs4 import BeautifulSoup
import re

from scraper.selenium_scraper import SeleniumScraper
from scraper.digikala_parser import DigikalaParser
from models.product import Product
from config import OUTPUT_DIR, LOG_DIR


def setup_logging():
    """Setup logging."""
    os.makedirs(LOG_DIR, exist_ok=True)
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(os.path.join(LOG_DIR, f"digikala_{datetime.now().strftime('%Y%m%d')}.log"), encoding='utf-8'),
            logging.StreamHandler()
        ]
    )


def extract_product_id(url: str) -> str:
    """Extract product ID from Digikala URL."""
    match = re.search(r'/dkp-(\d+)', url)
    if match:
        return match.group(1)
    return ""


def get_product_title(soup: BeautifulSoup) -> str:
    """Extract product title from Digikala page."""
    title_elem = soup.find('h1', {'data-testid': 'pdp-title'})
    if title_elem:
        title = title_elem.get_text().strip()
        if title:
            return title
    
    meta_title = soup.find('meta', {'property': 'og:title'})
    if meta_title:
        content = meta_title.get('content', '')
        if content:
            return content
    
    return ""


def get_product_brand(soup: BeautifulSoup) -> str:
    """Extract product brand from Digikala page."""
    brand_links = soup.find_all('a', href=re.compile(r'/brand/'))
    for link in brand_links:
        brand = link.get_text().strip()
        if brand and len(brand) < 20:
            return brand
    return ""


def scrape_product(url: str) -> dict:
    """Scrape a single Digikala product."""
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
    
    # Parse everything using Digikala parser
    parser = DigikalaParser()
    parsed_data = parser.parse(soup)
    
    # Build product
    product = Product()
    product.url = url
    product.product_id = extract_product_id(url)
    product.title = get_product_title(soup)
    product.brand = get_product_brand(soup)
    
    # If brand not found, try from SEO
    if not product.brand and parsed_data.get('seo', {}).get('product_brand'):
        product.brand = parsed_data['seo']['product_brand']
    
    # Set all extracted data
    product.specifications = parsed_data.get("specifications", {})
    product.description = parsed_data.get("description", "")
    product.short_description = parsed_data.get("short_description", "")
    product.main_image = parsed_data.get("main_image", "")
    product.images = parsed_data.get("images", [])
    product.price = parsed_data.get("price", {})
    product.breadcrumb = parsed_data.get("breadcrumb", [])
    product.seo = parsed_data.get("seo", {})
    product.compatible_cars = []
    
    # Content sections
    product.introduction = parsed_data.get("introduction", "")
    product.expert_review = parsed_data.get("expert_review", "")
    product.summary = parsed_data.get("summary", "")
    product.content_sections = parsed_data.get("content_sections", {})
    
    return product.to_dict()


def main():
    """Main entry point."""
    setup_logging()
    
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python main_digikala.py -u <url>")
        print("  python main_digikala.py -f <urls_file>")
        print("\nExample:")
        print("  python main_digikala.py -u \"https://www.digikala.com/product/dkp-1840568/...\"")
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
    print(f"DIGIKALA SCRAPER (Selenium)")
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
                print(f"   Description: {len(data.get('description', ''))} characters")
                print(f"   Images: {len(data.get('images', {}).get('all', []))}")
                print(f"   Price: {data.get('price', {}).get('current_price', 'N/A')} تومان")
                print(f"   Breadcrumb: {len(data.get('breadcrumb', []))} items")
                print(f"   SEO Title: {data.get('seo', {}).get('title', 'N/A')[:50]}")
                print(f"   Introduction: {len(data.get('introduction', ''))} characters")
                print(f"   Expert Review: {len(data.get('expert_review', ''))} characters")
                print(f"   Summary: {len(data.get('summary', ''))} characters")
                
                if data.get('breadcrumb'):
                    print(f"   Breadcrumb path: {' > '.join([b['name'] for b in data['breadcrumb']])}")
                
                specs = data.get('specifications', {})
                if specs:
                    print("   Sample specs:")
                    for key, value in list(specs.items())[:3]:
                        print(f"     - {key}: {value}")
                
                if data.get('introduction'):
                    print(f"   Introduction preview: {data.get('introduction', '')[:100]}...")
            else:
                print(f"❌ No data extracted")
        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()
    
    if results:
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        json_file = os.path.join(OUTPUT_DIR, f"digikala_{timestamp}.json")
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
                    'description': item.get('description', '')[:200] + '...' if len(item.get('description', '')) > 200 else item.get('description', ''),
                    'introduction': item.get('introduction', '')[:100] + '...' if len(item.get('introduction', '')) > 100 else item.get('introduction', ''),
                }
                specs = item.get('specifications', {})
                for key, value in specs.items():
                    flat[key] = value
                flat_data.append(flat)
            
            df = pd.DataFrame(flat_data)
            csv_file = os.path.join(OUTPUT_DIR, f"digikala_{timestamp}.csv")
            df.to_csv(csv_file, index=False, encoding='utf-8-sig')
            print(f"✅ CSV saved: {csv_file}")
        except ImportError:
            pass
    else:
        print("\n❌ No data scraped!")
    
    print(f"\n✅ Done! {len(results)} products scraped.")


if __name__ == "__main__":
    main()