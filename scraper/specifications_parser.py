"""
Specifications parser - extracts only the specifications table/container.
"""

from typing import Dict, Optional, List
from bs4 import BeautifulSoup
from bs4.element import Tag
import logging
import re


class SpecificationsParser:
    """
    Parses only the specifications section from the DOM.
    No scripts, no JSON, no random data.
    """
    
    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.SpecificationsParser")
    
    def parse(self, soup: BeautifulSoup) -> Dict[str, str]:
        """
        Parse specifications from DOM.
        
        Args:
            soup: BeautifulSoup object
            
        Returns:
            Dictionary of specifications
        """
        specs = {}
        
        # Method 1: Find the specifications container
        container = self._find_spec_container(soup)
        if container:
            specs = self._extract_from_container(container)
            if specs:
                self.logger.info(f"Found {len(specs)} specs from container")
                return specs
        
        # Method 2: Look for spec tables
        specs = self._extract_from_tables(soup)
        if specs:
            self.logger.info(f"Found {len(specs)} specs from tables")
            return specs
        
        # Method 3: Look for key-value patterns
        specs = self._extract_key_value_pairs(soup)
        if specs:
            self.logger.info(f"Found {len(specs)} specs from key-value pairs")
            return specs
        
        self.logger.warning("No specifications found")
        return specs
    
    def _find_spec_container(self, soup: BeautifulSoup) -> Optional[Tag]:
        """
        Find the specifications container in the DOM.
        """
        selectors = [
            'div[class*="specifications"]',
            'div[class*="product-attributes"]',
            'div[class*="ProductSpecs"]',
            'div[data-testid*="spec"]',
            'div[class*="attribute"]',
            'div[class*="spec"]',
            'section[class*="spec"]',
            'div[class*="ProductAttributes"]',
            'div[class*="product-specs"]',
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                self.logger.debug(f"Found container with selector: {selector}")
                return element
        
        return None
    
    def _extract_from_container(self, container: Tag) -> Dict[str, str]:
        """
        Extract key-value pairs from the specifications container.
        """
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
            return specs
        
        # Try div structure with spec-item class
        items = container.find_all('div', class_=re.compile(r'(spec|attribute)-item'))
        if items:
            for item in items:
                key_elem = item.find(class_=re.compile(r'(key|name|label)'))
                value_elem = item.find(class_=re.compile(r'(value|desc)'))
                if key_elem and value_elem:
                    key = self._clean_text(key_elem.get_text())
                    value = self._clean_text(value_elem.get_text())
                    if key and value:
                        specs[key] = value
            return specs
        
        # Try generic div structure with two children
        items = container.find_all(['div', 'li'], recursive=True)
        for item in items:
            children = [c for c in item.children if isinstance(c, Tag)]
            if len(children) == 2:
                key = self._clean_text(children[0].get_text())
                value = self._clean_text(children[1].get_text())
                if key and value and len(key) < 50 and len(value) < 200:
                    specs[key] = value
        
        return specs
    
    def _extract_from_tables(self, soup: BeautifulSoup) -> Dict[str, str]:
        """Extract specifications from tables."""
        specs = {}
        tables = soup.find_all('table')
        
        for table in tables:
            # Check if table looks like a spec table
            if 'spec' in str(table.get('class', [])).lower() or 'attribute' in str(table.get('class', [])).lower():
                rows = table.find_all('tr')
                for row in rows:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) >= 2:
                        key = self._clean_text(cells[0].get_text())
                        value = self._clean_text(cells[1].get_text())
                        if key and value:
                            specs[key] = value
        
        return specs
    
    def _extract_key_value_pairs(self, soup: BeautifulSoup) -> Dict[str, str]:
        """
        Extract key-value pairs from the DOM.
        """
        specs = {}
        
        # Look for patterns like "key: value" or "key : value"
        elements = soup.find_all(['div', 'p', 'span', 'li'])
        
        for element in elements:
            # Skip if inside script or style
            if element.find_parent('script') or element.find_parent('style'):
                continue
            
            text = element.get_text()
            
            # Check for colon separator
            if ':' in text or '：' in text:
                lines = text.split('\n')
                for line in lines:
                    # Check if line contains a colon
                    if ':' in line or '：' in line:
                        parts = re.split(r'[:：]', line, 1)
                        if len(parts) == 2:
                            key = self._clean_text(parts[0])
                            value = self._clean_text(parts[1])
                            
                            # Filter out noise
                            if key and value and len(key) < 30 and len(value) < 200:
                                # Check if this looks like a spec
                                if any(k in key for k in ['نصب', 'جنس', 'نوع', 'تعداد', 'سازنده', 'برند', 'مناسب', 'مدل', 'ابعاد', 'وزن']):
                                    specs[key] = value
        
        return specs
    
    def _clean_text(self, text: str) -> str:
        """Clean text."""
        if not text:
            return ""
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        text = text.replace('\u200b', '').replace('\ufeff', '')
        return text