"""
Parser for Digikala product pages.
Extracts: specifications, description, images, price, breadcrumb, and SEO.
"""

from typing import Dict, Optional, List, Any
from bs4 import BeautifulSoup
from bs4.element import Tag
import logging
import re
import json


class DigikalaParser:
    """
    Parser for Digikala product pages.
    """
    
    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.DigikalaParser")
    
    def parse(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """
        Parse Digikala product page and extract all data.
        
        Args:
            soup: BeautifulSoup object
            
        Returns:
            Dictionary containing all product data
        """
        result = {
            "url": "",
            "product_id": "",
            "title": "",
            "brand": "",
            "specifications": {},
            "images": {
                "main": "",
                "all": []
            },
            "price": {},
            "breadcrumb": [],
            "compatible_cars": [],
            "description": "",
            "short_description": "",
            "seo": {}
        }
        
        # Extract URL
        result["url"] = self._extract_url(soup)
        
        # Extract product ID
        result["product_id"] = self._extract_product_id(soup)
        
        # Extract title
        result["title"] = self._extract_title(soup)
        
        # Extract brand
        result["brand"] = self._extract_brand(soup)
        
        # Extract specifications
        result["specifications"] = self._extract_specifications(soup)
        
        # Extract description
        result["description"] = self._extract_description(soup)
        result["short_description"] = self._extract_short_description(soup)
        
        # Extract images
        main_image, all_images = self._extract_images(soup)
        result["images"]["main"] = main_image
        result["images"]["all"] = all_images
        
        # Extract price
        result["price"] = self._extract_price(soup)
        
        # Extract breadcrumb
        result["breadcrumb"] = self._extract_breadcrumb(soup)
        
        # Extract SEO data
        result["seo"] = self._extract_seo(soup)
        
        self.logger.info(f"Extracted: {len(result['specifications'])} specs, {len(result['images']['all'])} images")
        
        return result
    
    def _extract_url(self, soup: BeautifulSoup) -> str:
        """Extract product URL."""
        # Try canonical URL first
        canonical = soup.find('link', {'rel': 'canonical'})
        if canonical:
            return canonical.get('href', '')
        
        # Try og:url
        og_url = soup.find('meta', {'property': 'og:url'})
        if og_url:
            return og_url.get('content', '')
        
        return ""
    
    def _extract_product_id(self, soup: BeautifulSoup) -> str:
        """Extract product ID."""
        # Try JSON-LD
        script_tags = soup.find_all('script', type='application/ld+json')
        for script in script_tags:
            try:
                data = json.loads(script.string) if script.string else {}
                if isinstance(data, dict):
                    if data.get('@type') == 'Product':
                        return str(data.get('sku', ''))
                    elif 'sku' in data:
                        return str(data.get('sku', ''))
                    elif 'mpn' in data:
                        return str(data.get('mpn', ''))
            except:
                pass
        
        # Try from URL
        url = self._extract_url(soup)
        if url:
            match = re.search(r'dkp-(\d+)', url)
            if match:
                return match.group(1)
        
        return ""
    
    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Extract product title."""
        # Try h1
        h1 = soup.find('h1', {'data-testid': 'pdp-title'})
        if h1:
            return self._clean_text(h1.get_text())
        
        # Try og:title
        og_title = soup.find('meta', {'property': 'og:title'})
        if og_title:
            return self._clean_text(og_title.get('content', ''))
        
        # Try title tag
        title_tag = soup.find('title')
        if title_tag:
            title = self._clean_text(title_tag.get_text())
            # Remove common suffixes
            title = re.sub(r'\s*[-|]\s*(قیمت و خرید|خرید|فروش|دیجی‌کالا).*$', '', title)
            return title
        
        return ""
    
    def _extract_brand(self, soup: BeautifulSoup) -> str:
        """Extract brand name."""
        # Try JSON-LD
        script_tags = soup.find_all('script', type='application/ld+json')
        for script in script_tags:
            try:
                data = json.loads(script.string) if script.string else {}
                if isinstance(data, dict):
                    if data.get('@type') == 'Product' and 'brand' in data:
                        brand = data['brand']
                        if isinstance(brand, dict):
                            return brand.get('name', '')
                        return str(brand)
                    elif 'brand' in data:
                        brand = data['brand']
                        if isinstance(brand, dict):
                            return brand.get('name', '')
                        return str(brand)
            except:
                pass
        
        # Try breadcrumb
        breadcrumb = self._extract_breadcrumb(soup)
        for item in breadcrumb:
            if 'سامسونگ' in item.get('name', '') or 'Samsung' in item.get('name', ''):
                return item['name']
        
        # Try from title
        title = self._extract_title(soup)
        if title:
            brands = ['سامسونگ', 'Samsung', 'اپل', 'Apple', 'شیائومی', 'Xiaomi', 'هوآوی', 'Huawei', 
                     'ال جی', 'LG', 'سونی', 'Sony', 'ایسوس', 'Asus', 'ایسر', 'Acer', 'لنوو', 'Lenovo']
            for brand in brands:
                if brand in title:
                    return brand
        
        return ""
    
    def _extract_specifications(self, soup: BeautifulSoup) -> Dict[str, str]:
        """Extract technical specifications."""
        specs = {}
        
        # Find specifications section by ID
        spec_section = soup.find('div', id='specification')
        if not spec_section:
            spec_section = soup.find('section', id='specification')
        
        if not spec_section:
            # Try to find by class
            spec_section = soup.find('section', class_=re.compile(r'PdpProductContent__sectionBorder__pGBa2'))
        
        if not spec_section:
            self.logger.warning("Specifications section not found")
            return specs
        
        # Find all spec items
        spec_items = spec_section.find_all('div', class_=re.compile(r'SpecificationAttribute__valuesBox__JRijw'))
        
        if not spec_items:
            # Try alternative structure
            spec_items = spec_section.find_all('div', class_=re.compile(r'w-full flex last'))
        
        for item in spec_items:
            # Extract key
            key_elem = item.find('p', class_=re.compile(r'SpecificationAttribute__value__tKYxv'))
            if not key_elem:
                key_elem = item.find('p', class_=re.compile(r'text-neutral-500'))
            
            # Extract value
            value_elem = item.find('div', class_=re.compile(r'border-complete-b'))
            if not value_elem:
                value_elem = item.find('div', class_=re.compile(r'grow'))
            
            if key_elem and value_elem:
                key = self._clean_text(key_elem.get_text())
                
                # Extract all values (including items with bullet points)
                value_parts = []
                value_paragraphs = value_elem.find_all('p', class_=re.compile(r'text-body-1'))
                
                if value_paragraphs:
                    for p in value_paragraphs:
                        text = self._clean_text(p.get_text())
                        if text:
                            # Remove bullet points and clean
                            text = re.sub(r'^\s*[•●◦▪▸›]\s*', '', text)
                            value_parts.append(text)
                    value = ' / '.join(value_parts)
                else:
                    value = self._clean_text(value_elem.get_text())
                    # Remove bullet points
                    value = re.sub(r'^\s*[•●◦▪▸›]\s*', '', value)
                
                if key and value and not self._is_noise(key):
                    specs[key] = value
        
        return specs
    
    def _extract_description(self, soup: BeautifulSoup) -> str:
        """Extract product description."""
        descriptions = []
        
        # Try to get from product description section
        desc_section = soup.find('div', class_=re.compile(r'text-body-1 text-neutral-800'))
        if desc_section:
            text = self._clean_text(desc_section.get_text())
            if text and len(text) > 50:
                descriptions.append(text)
        
        # Try to get from article
        article = soup.find('article')
        if article:
            text = self._clean_text(article.get_text())
            if text and len(text) > 100:
                descriptions.append(text)
        
        # Try meta description
        if not descriptions:
            meta_desc = soup.find('meta', {'name': 'description'})
            if meta_desc:
                content = self._clean_text(meta_desc.get('content', ''))
                if content and len(content) > 50:
                    descriptions.append(content)
        
        # Remove duplicates
        if descriptions:
            seen = set()
            unique_desc = []
            for desc in descriptions:
                key = desc[:100]
                if key not in seen:
                    seen.add(key)
                    unique_desc.append(desc)
            return "\n\n".join(unique_desc)
        
        return ""
    
    def _extract_short_description(self, soup: BeautifulSoup) -> str:
        """Extract short description from meta tags."""
        meta_desc = soup.find('meta', {'name': 'description'})
        if meta_desc:
            content = meta_desc.get('content', '')
            if content:
                return self._clean_text(content)
        
        og_desc = soup.find('meta', {'property': 'og:description'})
        if og_desc:
            content = og_desc.get('content', '')
            if content:
                return self._clean_text(content)
        
        twitter_desc = soup.find('meta', {'name': 'twitter:description'})
        if twitter_desc:
            content = twitter_desc.get('content', '')
            if content:
                return self._clean_text(content)
        
        return ""
    
    def _extract_images(self, soup: BeautifulSoup) -> tuple:
        """Extract main image and all gallery images."""
        main_image = ""
        all_images = []
        seen_urls = set()
        
        # 1. Extract main image
        main_image_container = soup.find('div', class_=re.compile(r'flex relative'))
        if main_image_container:
            img = main_image_container.find('img')
            if img:
                src = img.get('src', '')
                if src and 'dkstatics-public.digikala.com' in src:
                    clean_src = self._clean_image_url(src)
                    if clean_src and clean_src not in seen_urls:
                        main_image = clean_src
                        seen_urls.add(clean_src)
                        all_images.append(clean_src)
        
        # 2. Extract gallery images
        gallery_container = soup.find('div', class_=re.compile(r'flex items-center mt-5 mb-3'))
        if gallery_container:
            gallery_items = gallery_container.find_all('div', class_=re.compile(r'cursor-pointer'))
            for item in gallery_items:
                img = item.find('img')
                if img:
                    src = img.get('src', '')
                    if src and 'dkstatics-public.digikala.com' in src:
                        clean_src = self._clean_image_url(src)
                        if clean_src and clean_src not in seen_urls:
                            all_images.append(clean_src)
                            seen_urls.add(clean_src)
        
        # 3. Try JSON-LD
        if not all_images:
            script_tags = soup.find_all('script', type='application/ld+json')
            for script in script_tags:
                try:
                    data = json.loads(script.string) if script.string else {}
                    if isinstance(data, dict) and 'image' in data:
                        images = data['image']
                        if isinstance(images, list):
                            for img in images:
                                if img and 'dkstatics-public.digikala.com' in img:
                                    clean_src = self._clean_image_url(img)
                                    if clean_src and clean_src not in seen_urls:
                                        all_images.append(clean_src)
                                        seen_urls.add(clean_src)
                                        if not main_image:
                                            main_image = clean_src
                        elif isinstance(images, str) and 'dkstatics-public.digikala.com' in images:
                            clean_src = self._clean_image_url(images)
                            if clean_src and clean_src not in seen_urls:
                                main_image = clean_src
                                all_images.append(clean_src)
                                seen_urls.add(clean_src)
                except:
                    pass
        
        if not main_image and all_images:
            main_image = all_images[0]
        
        return main_image, all_images
    
    def _clean_image_url(self, url: str) -> str:
        """Clean image URL to get the base image URL."""
        if not url:
            return ""
        if '?' in url:
            url = url.split('?')[0]
        return url
    
    def _extract_price(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract price information."""
        price_data = {
            "current_price": None,
            "original_price": None,
            "discount_percent": None,
            "currency": "تومان",
            "is_discounted": False,
            "price_text": ""
        }
        
        buy_box = soup.find('div', {'data-testid': 'buy-box'})
        if not buy_box:
            buy_box = soup.find('div', class_=re.compile(r'BuyBoxFooter__actionWrapper'))
        
        if buy_box:
            current_price_elem = buy_box.find('span', {'data-testid': 'price-final'})
            if current_price_elem:
                current_text = self._clean_text(current_price_elem.get_text())
                price_data["current_price"] = self._parse_price(current_text)
                price_data["price_text"] = current_text
            
            original_price_elem = buy_box.find('span', {'data-testid': 'price-no-discount'})
            if original_price_elem:
                original_text = self._clean_text(original_price_elem.get_text())
                price_data["original_price"] = self._parse_price(original_text)
            
            discount_elem = buy_box.find('span', {'data-testid': 'price-discount-percent'})
            if discount_elem:
                discount_text = self._clean_text(discount_elem.get_text())
                if discount_text:
                    price_data["discount_percent"] = discount_text.replace('٪', '').strip()
        
        if not price_data["current_price"]:
            script_tags = soup.find_all('script', type='application/ld+json')
            for script in script_tags:
                try:
                    data = json.loads(script.string) if script.string else {}
                    if isinstance(data, dict) and 'offers' in data:
                        offers = data['offers']
                        if isinstance(offers, dict):
                            if 'price' in offers:
                                price_data["current_price"] = int(offers['price'])
                            if 'priceCurrency' in offers:
                                price_data["currency"] = offers['priceCurrency']
                except:
                    pass
        
        if price_data["current_price"] and price_data["original_price"]:
            price_data["is_discounted"] = True
        
        return price_data
    
    def _parse_price(self, price_text: str) -> int:
        """Parse price string to integer."""
        if not price_text:
            return 0
        cleaned = re.sub(r'[^\d]', '', price_text)
        if cleaned:
            return int(cleaned)
        return 0
    
    def _extract_breadcrumb(self, soup: BeautifulSoup) -> List[Dict[str, str]]:
        """Extract breadcrumb navigation."""
        breadcrumb = []
        
        # Try JSON-LD first (most reliable)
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
                                if name and name not in [b['name'] for b in breadcrumb]:
                                    breadcrumb.append({"name": name, "url": url})
                    elif '@graph' in data:
                        for graph_item in data['@graph']:
                            if graph_item.get('@type') == 'BreadcrumbList':
                                items = graph_item.get('itemListElement', [])
                                for item in items:
                                    if isinstance(item, dict):
                                        name = item.get('name', '')
                                        url = item.get('item', {}).get('@id', '')
                                        if name and name not in [b['name'] for b in breadcrumb]:
                                            breadcrumb.append({"name": name, "url": url})
            except:
                pass
        
        if breadcrumb:
            return breadcrumb
        
        # Try HTML breadcrumb
        nav = soup.find('nav', class_=re.compile(r'breadcrumb'))
        if not nav:
            nav = soup.find('div', class_=re.compile(r'breadcrumb'))
        
        if nav:
            links = nav.find_all('a')
            for link in links:
                name = self._clean_text(link.get_text())
                name = name.replace('/', '').strip()
                if name and name not in [item['name'] for item in breadcrumb]:
                    url = link.get('href', '')
                    if url:
                        if url.startswith('/'):
                            url = f"https://www.digikala.com{url}"
                        breadcrumb.append({"name": name, "url": url})
        
        return breadcrumb
    
    def _extract_seo(self, soup: BeautifulSoup) -> Dict[str, str]:
        """Extract all SEO information from Digikala."""
        seo = {
            "title": "",
            "meta_description": "",
            "og_title": "",
            "og_description": "",
            "og_image": "",
            "og_url": "",
            "og_type": "",
            "og_site_name": "",
            "twitter_card": "",
            "twitter_title": "",
            "twitter_description": "",
            "twitter_image": "",
            "canonical_url": "",
            "keywords": "",
            "product_name": "",
            "product_sku": "",
            "product_brand": ""
        }
        
        title_tag = soup.find('title')
        if title_tag:
            seo["title"] = self._clean_text(title_tag.get_text())
        
        meta_desc = soup.find('meta', {'name': 'description'})
        if meta_desc:
            seo["meta_description"] = self._clean_text(meta_desc.get('content', ''))
        
        meta_keywords = soup.find('meta', {'name': 'keywords'})
        if meta_keywords:
            seo["keywords"] = self._clean_text(meta_keywords.get('content', ''))
        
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
        
        og_site_name = soup.find('meta', {'property': 'og:site_name'})
        if og_site_name:
            seo["og_site_name"] = self._clean_text(og_site_name.get('content', ''))
        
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
        
        canonical = soup.find('link', {'rel': 'canonical'})
        if canonical:
            seo["canonical_url"] = canonical.get('href', '')
        
        script_tags = soup.find_all('script', type='application/ld+json')
        for script in script_tags:
            try:
                data = json.loads(script.string) if script.string else {}
                if isinstance(data, dict):
                    if data.get('@type') == 'Product':
                        seo["product_name"] = data.get('name', '')
                        seo["product_sku"] = data.get('sku', '')
                        if 'brand' in data and isinstance(data['brand'], dict):
                            seo["product_brand"] = data['brand'].get('name', '')
                    elif 'name' in data and 'sku' in data:
                        seo["product_name"] = data.get('name', '')
                        seo["product_sku"] = data.get('sku', '')
            except:
                pass
        
        return seo
    
    def _is_noise(self, key: str) -> bool:
        """Check if a key is noise."""
        noise_patterns = [
            'مشاهده', 'بیشتر', 'خرید', 'افزودن', 'سبد', 'ارسال',
            'فروشنده', 'دیجی‌کالا', 'گارانتی', 'ضمانت', 'بازگشت',
            'امتیاز', 'نظر', 'دیدگاه', 'پرسش', 'سوال', 'پاسخ',
            'عملکرد', 'رضایت', 'تامین', 'تعهد', 'مرجوعی',
            'پلاس', 'سرویس', 'پشتیبانی', 'عضویت',
        ]
        
        key_lower = key.lower()
        for pattern in noise_patterns:
            if pattern in key_lower:
                return True
        
        if len(key) < 2 or len(key) > 50:
            return True
        
        return False
    
    def _clean_text(self, text: str) -> str:
        """Clean text."""
        if not text:
            return ""
        # Replace multiple spaces with single space
        text = re.sub(r'\s+', ' ', text)
        # Remove zero-width characters
        text = text.replace('\u200b', '').replace('\ufeff', '')
        # Strip leading/trailing whitespace
        text = text.strip()
        return text