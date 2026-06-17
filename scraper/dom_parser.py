"""
DOM Parser - extracts data only from the actual DOM, not scripts.
"""

from typing import Optional, Dict, Any
from bs4 import BeautifulSoup
from bs4.element import Tag
import logging
import re


class DOMParser:
    """
    Parses only the visible DOM elements.
    No script tags, no JSON, no regex on raw HTML.
    """
    
    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.DOMParser")
    
    def parse(self, html: str) -> Dict[str, Any]:
        """
        Parse HTML and extract basic product information from DOM.
        
        Args:
            html: Rendered HTML content
            
        Returns:
            Basic product data from DOM
        """
        soup = BeautifulSoup(html, 'lxml')
        
        result = {
            "title": self._extract_title(soup),
            "brand": self._extract_brand(soup),
            "specifications": self._extract_specifications(soup)
        }
        
        return result
    
    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Extract product title from DOM."""
        # Look for h1 tags with product title
        title_selectors = [
            'h1[class*="product-title"]',
            'h1[class*="ProductTitle"]',
            'h1[class*="title"]',
            'h1'
        ]
        
        for selector in title_selectors:
            element = soup.select_one(selector)
            if element:
                text = self._clean_text(element.get_text())
                if text:
                    return text
        
        # Fallback: look for any h1
        h1 = soup.find('h1')
        if h1:
            text = self._clean_text(h1.get_text())
            if text:
                return text
        
        return ""
    
    def _extract_brand(self, soup: BeautifulSoup) -> str:
        """Extract brand from DOM."""
        brand_selectors = [
            'div[class*="brand"]',
            'div[class*="manufacturer"]',
            'span[class*="brand"]',
            'a[class*="brand"]',
            '[class*="Brand"]'
        ]
        
        for selector in brand_selectors:
            element = soup.select_one(selector)
            if element:
                text = self._clean_text(element.get_text())
                if text:
                    return text
        
        return ""
    
    def _extract_specifications(self, soup: BeautifulSoup) -> Dict[str, str]:
        """
        Extract specifications from DOM.
        Only from visible elements, not from scripts.
        """
        specs = {}
        
        # Find the specifications container
        spec_container = self._find_spec_container(soup)
        
        if spec_container:
            specs = self._extract_specs_from_container(spec_container)
        
        # If no container found, try searching for spec patterns
        if not specs:
            specs = self._search_specs_in_dom(soup)
        
        return specs
    
    def _find_spec_container(self, soup: BeautifulSoup) -> Optional[Tag]:
        """Find the specifications container in DOM."""
        container_selectors = [
            'div[class*="specifications"]',
            'div[class*="attributes"]',
            'div[class*="product-attributes"]',
            'div[class*="ProductSpecs"]',
            'div[class*="ProductAttributes"]',
            'div[class*="specs"]',
            'table[class*="spec"]',
            'section[class*="spec"]',
            '[data-testid*="spec"]'
        ]
        
        for selector in container_selectors:
            container = soup.select_one(selector)
            if container:
                return container
        
        # Look for a div containing many key-value pairs
        divs = soup.find_all('div')
        for div in divs:
            text = div.get_text()
            if ':' in text and len(text.split(':')) > 3:
                # Check if it has multiple spec items
                items = div.find_all(['div', 'span', 'li'])
                if len(items) >= 3:
                    return div
        
        return None
    
    def _extract_specs_from_container(self, container: Tag) -> Dict[str, str]:
        """Extract key-value pairs from specifications container."""
        specs = {}
        
        # Try table structure
        rows = container.find_all('tr')
        if rows:
            for row in rows:
                cells = row.find_all('td')
                if len(cells) >= 2:
                    key = self._clean_text(cells[0].get_text())
                    value = self._clean_text(cells[1].get_text())
                    if key and value:
                        specs[key] = value
        
        # Try div structure with key-value pairs
        if not rows:
            # Find items that contain key and value
            items = container.find_all(['div', 'li'], recursive=True)
            
            for item in items:
                # Try to find key and value children
                key_elem = None
                value_elem = None
                
                # Look for elements with classes indicating key/value
                children = item.find_all(recursive=False)
                for child in children:
                    if isinstance(child, Tag):
                        classes = child.get('class', [])
                        classes_str = ' '.join(classes) if classes else ''
                        text = self._clean_text(child.get_text())
                        
                        if 'key' in classes_str or 'name' in classes_str or 'label' in classes_str:
                            key_elem = child
                        elif 'value' in classes_str or 'desc' in classes_str:
                            value_elem = child
                
                if key_elem and value_elem:
                    key = self._clean_text(key_elem.get_text())
                    value = self._clean_text(value_elem.get_text())
                    if key and value:
                        specs[key] = value
        
        # If still no specs, try direct text parsing with colon
        if not specs:
            text = container.get_text()
            lines = text.split('\n')
            for line in lines:
                if ':' in line or '：' in line:
                    parts = re.split(r'[:：]', line, 1)
                    if len(parts) == 2:
                        key = self._clean_text(parts[0])
                        value = self._clean_text(parts[1])
                        if key and value:
                            specs[key] = value
        
        return specs
    
    def _search_specs_in_dom(self, soup: BeautifulSoup) -> Dict[str, str]:
        """Search for specifications throughout the DOM."""
        specs = {}
        
        # Look for patterns like "key: value" in visible text
        elements = soup.find_all(['div', 'p', 'span', 'td'])
        
        for element in elements:
            # Skip if element has script or style in ancestors
            if element.find_parent('script') or element.find_parent('style'):
                continue
            
            text = element.get_text()
            if ':' in text or '：' in text:
                # Check if it's a spec item
                lines = text.split('\n')
                for line in lines:
                    if ':' in line or '：' in line:
                        parts = re.split(r'[:：]', line, 1)
                        if len(parts) == 2:
                            key = self._clean_text(parts[0])
                            value = self._clean_text(parts[1])
                            if key and value and len(key) < 30 and len(value) < 100:
                                # Check if this looks like a spec
                                if any(k in key for k in ['نصب', 'جنس', 'نوع', 'تعداد', 'سازنده', 'برند', 'مناسب']):
                                    specs[key] = value
        
        return specs
    
    def _clean_text(self, text: str) -> str:
        """Clean text by removing extra whitespace."""
        if not text:
            return ""
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        text = text.replace('\u200b', '').replace('\ufeff', '')
        return text