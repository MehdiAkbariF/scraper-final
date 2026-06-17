"""
Car extractor - extracts car models from specifications.
"""

from typing import List, Dict, Optional
import re


class CarExtractor:
    """
    Extracts car models from specification values.
    Only from specific fields, not from random data.
    """
    
    def __init__(self):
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
    
    def extract_from_specifications(self, specs: Dict[str, str]) -> List[str]:
        """
        Extract car models from specifications.
        
        Args:
            specs: Dictionary of specifications
            
        Returns:
            List of car models
        """
        cars = []
        
        for key, value in specs.items():
            # Check if this is a car-related field
            if any(kw in key for kw in self.car_keywords):
                extracted = self._extract_cars_from_text(value)
                cars.extend(extracted)
        
        return list(dict.fromkeys(cars))  # Remove duplicates
    
    def _extract_cars_from_text(self, text: str) -> List[str]:
        """
        Extract car models from a text string.
        
        Examples:
            "206 تیپ 2, 206 تیپ 3, 206 تیپ 1" 
            -> ["206 تیپ 2", "206 تیپ 3", "206 تیپ 1"]
            
            "پراید و رنو پی کی"
            -> ["پراید", "رنو پی کی"]
        """
        if not text:
            return []
        
        text = self._clean_text(text)
        cars = []
        
        # Check if contains "و" (and)
        if ' و ' in text:
            parts = text.split(' و ')
            for part in parts:
                part = self._clean_text(part)
                if part:
                    # Check if part contains comma separated items
                    if '،' in part or ',' in part:
                        sub_parts = re.split(r'[،,]', part)
                        cars.extend([self._clean_text(p) for p in sub_parts if self._clean_text(p)])
                    else:
                        cars.append(part)
            return cars
        
        # Check if contains comma
        if '،' in text or ',' in text:
            parts = re.split(r'[،,]', text)
            cars = [self._clean_text(p) for p in parts if self._clean_text(p)]
            return cars
        
        # Single car model
        return [text]
    
    def _clean_text(self, text: str) -> str:
        """Clean text."""
        if not text:
            return ""
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        return text
    
    def is_car_model(self, text: str) -> bool:
        """
        Check if a text string is likely a car model.
        """
        if not text or len(text) < 2:
            return False
        
        # Check for known brands
        for brand in self.car_brands:
            if brand in text:
                return True
        
        # Check for patterns like "206 تیپ 2"
        patterns = [
            r'\d+\s+تیپ\s+\d+',
            r'تیپ\s+\d+',
            r'صندوقدار',
            r'V\d+',
        ]
        
        for pattern in patterns:
            if re.search(pattern, text):
                return True
        
        return False