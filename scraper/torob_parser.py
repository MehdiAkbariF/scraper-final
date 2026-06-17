"""
Parser for Torob product pages.
Extracts: title, brand, specifications, images, price, breadcrumb, compatible cars, SEO.
Based on actual DOM structure analysis.
"""

from typing import Dict, Optional, List, Any
from bs4 import BeautifulSoup
from bs4.element import Tag
import logging
import re
import json


class TorobParser:
    """
    Parser for Torob product pages.
    """
    
    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.TorobParser")
        self.car_keywords = [
            "مناسب برای خودرو",
            "مناسب برای",
            "خودروهای سازگار",
            "توضیحات مدل خودروها",
            "مدل خودرو"
        ]
        self.car_brands = [
            "پراید", "پژو", "رنو", "کیا", "هیوندای", "تویوتا", "نیسان",
            "مزدا", "فیات", "سیتروئن", "ام‌وی‌ام", "لیفان", "جک", "چری",
            "برلیانس", "سایپا", "ایران خودرو", "ب‌ام‌و", "مرسدس", "آئودی",
            "ولوو", "فولکس", "ام‌جی", "هوندا", "سوزوکی", "دایون", "لاماری"
        ]
    
    def parse(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """
        Parse Torob product page and extract all data.
        """
        result = {
            "title": "",
            "brand": "",
            "specifications": {},
            "images": [],
            "main_image": "",
            "price": {},
            "breadcrumb": [],
            "compatible_cars": [],
            "description": "",
            "short_description": "",
            "seo": {}
        }
        
        # Extract title
        result["title"] = self._extract_title(soup)
        
        # Extract brand
        result["brand"] = self._extract_brand(soup)
        
        # Extract specifications
        result["specifications"] = self._extract_specifications(soup)
        
        # Extract images
        result["main_image"], result["images"] = self._extract_images(soup)
        
        # Extract price
        result["price"] = self._extract_price(soup)
        
        # Extract breadcrumb
        result["breadcrumb"] = self._extract_breadcrumb(soup)
        
        # Extract compatible cars from specifications
        result["compatible_cars"] = self._extract_compatible_cars(result["specifications"])
        
        # Extract SEO data
        result["seo"] = self._extract_seo(soup)
        result["description"] = result["seo"].get("description", "")
        result["short_description"] = result["seo"].get("meta_description", "")
        
        self.logger.info(f"Extracted: {len(result['specifications'])} specs, {len(result['images'])} images, {len(result['breadcrumb'])} breadcrumbs, {len(result['compatible_cars'])} cars")
        
        return result
    
    def _extract_title(self, soup: BeautifulSoup) -> str:
        """
        Extract product title from Torob.
        """
        # Try h1 with Showcase name
        h1 = soup.find('h1', class_=re.compile(r'Showcase_name__hrttI'))
        if h1:
            title = self._clean_text(h1.get_text())
            if title:
                return title
        
        # Try any h1
        h1 = soup.find('h1')
        if h1:
            title = self._clean_text(h1.get_text())
            if title:
                return title
        
        # Try meta tags
        meta_title = soup.find('meta', {'property': 'og:title'})
        if meta_title:
            content = meta_title.get('content', '')
            if content:
                return self._clean_text(content)
        
        # Try title tag
        title_tag = soup.find('title')
        if title_tag:
            content = title_tag.get_text()
            if content:
                # Remove the suffix "| ترب" if present
                content = content.replace('| ترب', '').strip()
                return content
        
        return ""
    
    def _extract_brand(self, soup: BeautifulSoup) -> str:
        """
        Extract brand from Torob.
        """
        # Method 1: From specifications
        specs = self._extract_specifications(soup)
        if "سازنده" in specs:
            return specs["سازنده"]
        if "برند" in specs:
            return specs["برند"]
        
        # Method 2: From breadcrumb
        brand_in_breadcrumb = self._extract_brand_from_breadcrumb(soup)
        if brand_in_breadcrumb:
            return brand_in_breadcrumb
        
        # Method 3: From JSON-LD
        script_tags = soup.find_all('script', type='application/ld+json')
        for script in script_tags:
            try:
                data = json.loads(script.string) if script.string else {}
                if isinstance(data, dict) and 'brand' in data:
                    brand = data['brand']
                    if isinstance(brand, dict) and 'name' in brand:
                        return brand['name']
                    elif isinstance(brand, str):
                        return brand
            except:
                pass
        
        # Method 4: From product name (sometimes brand is in the name)
        title = self._extract_title(soup)
        for brand in ['پارس', 'لنت پارس', 'ادون', 'سامسونگ', 'شیائومی']:
            if brand in title:
                return brand
        
        return ""
    
    def _extract_brand_from_breadcrumb(self, soup: BeautifulSoup) -> str:
        """
        Extract brand from breadcrumb.
        """
        breadcrumb_items = soup.find_all('a', class_=re.compile(r'breadcrumb_breadItem__fWr4l'))
        
        # Look for brand in breadcrumb (usually the last one before product)
        for item in breadcrumb_items:
            text = self._clean_text(item.get_text())
            # Check if it contains brand indicators
            if any(kw in text for kw in ['برند', 'سازنده', 'لنت', 'پارس', 'ادون']):
                # Check if it's a brand link (contains /b/)
                href = item.get('href', '')
                if '/b/' in href:
                    return text
        
        # If no brand found, try to get from the last breadcrumb item
        if breadcrumb_items:
            last_item = breadcrumb_items[-1]
            text = self._clean_text(last_item.get_text())
            if text and not any(x in text for x in ['ترب', 'خودرو', 'لوازم', 'سیستم', 'لنت ترمز']):
                return text
        
        return ""
    
    def _extract_specifications(self, soup: BeautifulSoup) -> Dict[str, str]:
        """
        Extract technical specifications from Torob.
        """
        specs = {}
        
        # Method 1: From structural_specs in script
        script_tags = soup.find_all('script', id='__NEXT_DATA__')
        for script in script_tags:
            try:
                data = json.loads(script.string) if script.string else {}
                if isinstance(data, dict):
                    # Navigate to structural_specs
                    page_props = data.get('props', {}).get('pageProps', {})
                    if 'structural_specs' in page_props:
                        structural_specs = page_props['structural_specs']
                        headers = structural_specs.get('headers', [])
                        for header in headers:
                            if header.get('header') == 'مشخصات کلی':
                                spec_items = header.get('specs', {})
                                specs.update(spec_items)
                    # Also check key_specs
                    if 'key_specs' in page_props:
                        for key_spec in page_props['key_specs']:
                            if key_spec.get('header') == 'مشخصات کلیدی':
                                items = key_spec.get('items', [])
                                for item in items:
                                    if 'key' in item and 'value' in item:
                                        key = item['key']
                                        value = ', '.join(item['value']) if isinstance(item['value'], list) else item['value']
                                        specs[key] = value
            except:
                pass
        
        # Method 2: From DOM - Key Specs
        if not specs:
            key_specs_container = soup.find('div', class_=re.compile(r'key-specs-container'))
            if key_specs_container:
                items = key_specs_container.find_all('div', class_=re.compile(r'keys-values'))
                for item in items:
                    spans = item.find_all('span')
                    if len(spans) >= 2:
                        key = self._clean_text(spans[0].get_text())
                        value = self._clean_text(spans[1].get_text())
                        if key and value:
                            specs[key] = value
        
        # Method 3: From DOM - Detail specs
        detail_containers = soup.find_all('div', class_=re.compile(r'detail-title'))
        for container in detail_containers:
            key = self._clean_text(container.get_text())
            # Find the corresponding value
            parent = container.parent
            if parent:
                value_elem = parent.find('div', class_=re.compile(r'detail-value'))
                if value_elem:
                    value = self._clean_text(value_elem.get_text())
                    if key and value:
                        specs[key] = value
        
        return specs
    
    def _extract_images(self, soup: BeautifulSoup) -> tuple:
        """
        Extract main image and all gallery images from Torob.
        """
        main_image = ""
        all_images = []
        seen_urls = set()
        
        # Method 1: From gallery
        gallery = soup.find('div', class_=re.compile(r'imageGallery_cells__BiEV2'))
        if gallery:
            cells = gallery.find_all('div', class_=re.compile(r'imageGallery_cell__q_n_P'))
            for cell in cells:
                img = cell.find('img')
                if img:
                    src = img.get('src', '')
                    if src and 'image.torob.com' in src:
                        clean_src = self._clean_image_url(src)
                        if clean_src and clean_src not in seen_urls:
                            all_images.append(clean_src)
                            seen_urls.add(clean_src)
                            if not main_image:
                                main_image = clean_src
        
        # Method 2: From main image
        if not all_images:
            main_img_container = soup.find('div', class_=re.compile(r'imageGallery_imageBorder__JZVXC'))
            if main_img_container:
                img = main_img_container.find('img')
                if img:
                    src = img.get('src', '')
                    if src and 'image.torob.com' in src:
                        clean_src = self._clean_image_url(src)
                        if clean_src and clean_src not in seen_urls:
                            main_image = clean_src
                            all_images.append(clean_src)
                            seen_urls.add(clean_src)
        
        # Method 3: From media_urls in script
        if not all_images:
            script_tags = soup.find_all('script', id='__NEXT_DATA__')
            for script in script_tags:
                try:
                    data = json.loads(script.string) if script.string else {}
                    if isinstance(data, dict):
                        base_product = data.get('props', {}).get('pageProps', {}).get('baseProduct', {})
                        media_urls = base_product.get('media_urls', [])
                        for media in media_urls:
                            if media.get('type') == 'image':
                                url = media.get('url', '')
                                if url and 'image.torob.com' in url:
                                    clean_src = self._clean_image_url(url)
                                    if clean_src and clean_src not in seen_urls:
                                        all_images.append(clean_src)
                                        seen_urls.add(clean_src)
                                        if not main_image:
                                            main_image = clean_src
                except:
                    pass
        
        # Method 4: Try meta tags
        if not all_images:
            og_image = soup.find('meta', {'property': 'og:image'})
            if og_image:
                src = og_image.get('content', '')
                if src and 'image.torob.com' in src:
                    clean_src = self._clean_image_url(src)
                    if clean_src and clean_src not in seen_urls:
                        main_image = clean_src
                        all_images.append(clean_src)
                        seen_urls.add(clean_src)
        
        if not main_image and all_images:
            main_image = all_images[0]
        
        return main_image, all_images
    
    def _clean_image_url(self, url: str) -> str:
        """Clean image URL to get the base image URL."""
        if not url:
            return ""
        # Remove query parameters and size suffixes
        if '_/' in url:
            url = url.split('_/')[0]
        if '?' in url:
            url = url.split('?')[0]
        # Remove size suffixes like _/280x280.jpg
        url = re.sub(r'_\d+x\d+\.\w+$', '', url)
        return url
    
    def _extract_price(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """
        Extract price information from Torob.
        """
        price_data = {
            "current_price": None,
            "original_price": None,
            "discount_percent": None,
            "currency": "تومان",
            "is_discounted": False,
            "price_text": ""
        }
        
        # Method 1: From buy box
        buy_box = soup.find('div', class_=re.compile(r'Showcase_buy_box__q4cpD'))
        if buy_box:
            price_elem = buy_box.find('div', class_=re.compile(r'Showcase_buy_box_text__otYW_'))
            if price_elem:
                price_text = self._clean_text(price_elem.get_text())
                price_data["price_text"] = price_text
                price_data["current_price"] = self._parse_price(price_text)
        
        # Method 2: From cheapest seller
        cheapest_seller = soup.find('div', class_=re.compile(r'Showcase_cheapest_seller__TJpf9'))
        if cheapest_seller:
            price_elem = cheapest_seller.find('div', class_=re.compile(r'Showcase_buy_box_text__otYW_'))
            if price_elem:
                price_text = self._clean_text(price_elem.get_text())
                if price_text and 'تومان' in price_text:
                    price_data["price_text"] = price_text
                    price_data["current_price"] = self._parse_price(price_text)
        
        # Method 3: From Showcase price
        showcase_price = soup.find('div', class_=re.compile(r'Showcase_price__HqsHJ'))
        if showcase_price:
            price_elem = showcase_price.find('div', class_=re.compile(r'Showcase_price_text__3trn_'))
            if price_elem:
                price_text = self._clean_text(price_elem.get_text())
                if price_text and 'تومان' in price_text:
                    price_data["price_text"] = price_text
                    price_data["current_price"] = self._parse_price(price_text)
        
        # Method 4: From JSON-LD
        if not price_data["current_price"]:
            script_tags = soup.find_all('script', type='application/ld+json')
            for script in script_tags:
                try:
                    data = json.loads(script.string) if script.string else {}
                    if isinstance(data, dict) and 'offers' in data:
                        offers = data['offers']
                        if isinstance(offers, dict):
                            if 'lowPrice' in offers:
                                price_data["current_price"] = int(offers['lowPrice']) // 10
                            elif 'price' in offers:
                                price_data["current_price"] = int(offers['price']) // 10
                except:
                    pass
        
        # Method 5: From baseProduct
        if not price_data["current_price"]:
            script_tags = soup.find_all('script', id='__NEXT_DATA__')
            for script in script_tags:
                try:
                    data = json.loads(script.string) if script.string else {}
                    if isinstance(data, dict):
                        base_product = data.get('props', {}).get('pageProps', {}).get('baseProduct', {})
                        if 'price' in base_product:
                            price_data["current_price"] = base_product['price']
                            if 'price_text' in base_product:
                                price_data["price_text"] = base_product['price_text']
                except:
                    pass
        
        return price_data
    
    def _parse_price(self, price_text: str) -> int:
        """Parse price string to integer."""
        if not price_text:
            return 0
        # Remove commas, spaces, and non-digit characters
        cleaned = re.sub(r'[^\d]', '', price_text)
        if cleaned:
            return int(cleaned)
        return 0
    
    def _extract_breadcrumb(self, soup: BeautifulSoup) -> List[Dict[str, str]]:
        """
        Extract breadcrumb navigation from Torob.
        """
        breadcrumb = []
        
        # Find breadcrumb
        breadcrumb_container = soup.find('div', class_=re.compile(r'breadcrumb_breadcrumbs__f_HV2'))
        if not breadcrumb_container:
            breadcrumb_container = soup.find('nav', class_=re.compile(r'breadcrumb'))
        
        if breadcrumb_container:
            items = breadcrumb_container.find_all('a', class_=re.compile(r'breadcrumb_breadItem__fWr4l'))
            
            for item in items:
                name = self._clean_text(item.get_text())
                if name:
                    url = item.get('href', '')
                    if url:
                        if url.startswith('/'):
                            url = f"https://torob.com{url}"
                        breadcrumb.append({
                            "name": name,
                            "url": url
                        })
        
        # If no breadcrumb found, try from JSON-LD
        if not breadcrumb:
            script_tags = soup.find_all('script', type='application/ld+json')
            for script in script_tags:
                try:
                    data = json.loads(script.string) if script.string else {}
                    if isinstance(data, dict):
                        if data.get('@type') == 'BreadcrumbList':
                            items = data.get('itemListElement', [])
                            for item in items:
                                if isinstance(item, dict):
                                    name = item.get('name', '')
                                    url = item.get('item', {}).get('@id', '')
                                    if name:
                                        breadcrumb.append({
                                            "name": name,
                                            "url": url
                                        })
                except:
                    pass
        
        return breadcrumb
    
    def _extract_compatible_cars(self, specs: Dict[str, str]) -> List[str]:
        """
        Extract compatible cars from specifications.
        """
        cars = []
        
        for key, value in specs.items():
            if any(kw in key for kw in self.car_keywords):
                if isinstance(value, str):
                    extracted = self._extract_cars_from_text(value)
                    cars.extend(extracted)
                elif isinstance(value, list):
                    for item in value:
                        if isinstance(item, str):
                            extracted = self._extract_cars_from_text(item)
                            cars.extend(extracted)
        
        # Clean and remove duplicates
        cleaned_cars = []
        for car in cars:
            car = car.strip()
            if car and len(car) > 1:
                cleaned_cars.append(car)
        
        return list(dict.fromkeys(cleaned_cars))
    
    def _extract_cars_from_text(self, text: str) -> List[str]:
        """
        Extract car models from a text string.
        """
        if not text:
            return []
        
        text = self._clean_text(text)
        cars = []
        
        # Check if contains "و" (and)
        if ' و ' in text:
            parts = text.split(' و ')
            for part in parts:
                part = part.strip()
                if part:
                    if '،' in part or ',' in part:
                        sub_parts = re.split(r'[،,]', part)
                        cars.extend([p.strip() for p in sub_parts if p.strip()])
                    else:
                        cars.append(part)
            return cars
        
        # Check if contains comma
        if '،' in text or ',' in text:
            parts = re.split(r'[،,]', text)
            cars = [p.strip() for p in parts if p.strip()]
            return cars
        
        # Check if it contains car brands
        for brand in self.car_brands:
            if brand in text:
                pattern = rf'{brand}[^\،\،\n\r]*?(?=[\،\،\n\r]|$)'
                matches = re.findall(pattern, text)
                for match in matches:
                    cleaned = match.strip()
                    if cleaned:
                        cars.append(cleaned)
                return cars
        
        return [text]
    
    def _extract_seo(self, soup: BeautifulSoup) -> Dict[str, str]:
        """
        Extract all SEO information from Torob.
        """
        seo = {
            "title": "",
            "meta_description": "",
            "og_title": "",
            "og_description": "",
            "og_image": "",
            "og_url": "",
            "og_type": "",
            "twitter_card": "",
            "twitter_title": "",
            "twitter_description": "",
            "twitter_image": "",
            "canonical_url": "",
            "keywords": ""
        }
        
        # Title
        title_tag = soup.find('title')
        if title_tag:
            seo["title"] = self._clean_text(title_tag.get_text())
        
        # Meta description
        meta_desc = soup.find('meta', {'name': 'description'})
        if meta_desc:
            seo["meta_description"] = self._clean_text(meta_desc.get('content', ''))
        
        # Keywords
        meta_keywords = soup.find('meta', {'name': 'keywords'})
        if meta_keywords:
            seo["keywords"] = self._clean_text(meta_keywords.get('content', ''))
        
        # OG tags
        og_title = soup.find('meta', {'property': 'og:title'})
        if og_title:
            seo["og_title"] = self._clean_text(og_title.get('content', ''))
        
        og_desc = soup.find('meta', {'property': 'og:description'})
        if og_desc:
            seo["og_description"] = self._clean_text(og_desc.get('content', ''))
        
        og_image = soup.find('meta', {'property': 'og:image'})
        if og_image:
            seo["og_image"] = self._clean_text(og_image.get('content', ''))
        
        og_url = soup.find('meta', {'property': 'og:url'})
        if og_url:
            seo["og_url"] = self._clean_text(og_url.get('content', ''))
        
        og_type = soup.find('meta', {'property': 'og:type'})
        if og_type:
            seo["og_type"] = self._clean_text(og_type.get('content', ''))
        
        # Twitter tags
        twitter_card = soup.find('meta', {'name': 'twitter:card'})
        if twitter_card:
            seo["twitter_card"] = self._clean_text(twitter_card.get('content', ''))
        
        twitter_title = soup.find('meta', {'name': 'twitter:title'})
        if twitter_title:
            seo["twitter_title"] = self._clean_text(twitter_title.get('content', ''))
        
        twitter_desc = soup.find('meta', {'name': 'twitter:description'})
        if twitter_desc:
            seo["twitter_description"] = self._clean_text(twitter_desc.get('content', ''))
        
        twitter_image = soup.find('meta', {'name': 'twitter:image'})
        if twitter_image:
            seo["twitter_image"] = self._clean_text(twitter_image.get('content', ''))
        
        # Canonical URL
        canonical = soup.find('link', {'rel': 'canonical'})
        if canonical:
            seo["canonical_url"] = canonical.get('href', '')
        
        return seo
    
    def _clean_text(self, text: str) -> str:
        """Clean text."""
        if not text:
            return ""
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        text = text.replace('\u200b', '').replace('\ufeff', '')
        return text