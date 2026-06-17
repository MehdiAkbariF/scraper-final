"""
Utility functions for the Torob scraper.
"""

import json
import re
import time
import logging
import os
from typing import Dict, Any, Optional, List, Callable
from functools import wraps
from datetime import datetime


def setup_logger(name: str = "torob_scraper", log_dir: str = "logs") -> logging.Logger:
    """Setup logger with file and console handlers."""
    os.makedirs(log_dir, exist_ok=True)
    
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    
    if not logger.handlers:
        # Console handler
        console = logging.StreamHandler()
        console.setLevel(logging.INFO)
        console_format = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        console.setFormatter(console_format)
        logger.addHandler(console)
        
        # File handler
        log_file = os.path.join(log_dir, f"scraper_{datetime.now().strftime('%Y%m%d')}.log")
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_format = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(file_format)
        logger.addHandler(file_handler)
    
    return logger


def clean_text(text: str) -> str:
    """Clean text by removing extra whitespace and special characters."""
    if not text:
        return ""
    text = re.sub(r'\s+', ' ', text)
    text = text.strip()
    text = text.replace('\u200b', '').replace('\ufeff', '')
    return text


def extract_product_id_from_url(url: str) -> Optional[str]:
    """Extract product ID from Torob URL."""
    if not url:
        return None
    
    # Pattern: /p/ followed by alphanumeric, dash, or underscore
    pattern = r'/p/([a-zA-Z0-9\-_]+)'
    match = re.search(pattern, url)
    return match.group(1) if match else None


def safe_json_loads(text: str) -> Optional[Dict[Any, Any]]:
    """Safely load JSON from string."""
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return None


def find_next_data_script(html: str) -> Optional[str]:
    """Find __NEXT_DATA__ script content in HTML."""
    patterns = [
        r'<script\s+id="__NEXT_DATA__"[^>]*>(.*?)</script>',
        r'<script\s+type="application/json"\s+id="__NEXT_DATA__"[^>]*>(.*?)</script>'
    ]
    
    for pattern in patterns:
        match = re.search(pattern, html, re.DOTALL | re.IGNORECASE)
        if match:
            return match.group(1)
    return None


def find_ld_json_scripts(html: str) -> List[str]:
    """Find all application/ld+json script contents."""
    pattern = r'<script\s+type="application/ld\+json"[^>]*>(.*?)</script>'
    matches = re.findall(pattern, html, re.DOTALL)
    return matches


def split_car_models(text: str) -> List[str]:
    """Split text into individual car models."""
    if not text:
        return []
    
    text = clean_text(text)
    cars = []
    
    # Try splitting by Persian/English comma or "and"
    separators = ['،', ',', ' و ']
    
    for sep in separators:
        if sep in text:
            parts = text.split(sep)
            cars = [clean_text(p) for p in parts if clean_text(p)]
            break
    
    # If no separator found, treat as single item
    if not cars:
        cars = [text]
    
    return cars


def extract_car_models_from_text(text: str) -> List[str]:
    """Extract car models from text intelligently."""
    if not text:
        return []
    
    text = clean_text(text)
    
    # If it contains "و" (and), split by it
    if ' و ' in text:
        parts = text.split(' و ')
        cars = []
        for part in parts:
            if '،' in part or ',' in part:
                cars.extend(split_car_models(part))
            else:
                cars.append(clean_text(part))
        return [c for c in cars if c]
    
    # Split by comma
    if '،' in text or ',' in text:
        return split_car_models(text)
    
    return [text]


def is_car_model(text: str) -> bool:
    """Check if text is likely a car model."""
    if not text or len(text) < 2:
        return False
    
    from config import CAR_BRANDS
    
    # Check for known brands
    for brand in CAR_BRANDS:
        if brand in text:
            return True
    
    # Check for patterns like "206 تیپ 2"
    patterns = [
        r'\d+\s+تیپ\s+\d+',
        r'\d+\s+[A-Za-z]+',
        r'[آ-ی]+\s+\d+',
        r'[A-Za-z]+\s+\d+'
    ]
    
    for pattern in patterns:
        if re.search(pattern, text):
            return True
    
    return False


def ensure_directory(directory: str) -> None:
    """Ensure directory exists."""
    os.makedirs(directory, exist_ok=True)


def retry_on_error(max_retries: int = 3, delay: int = 2, exceptions: tuple = (Exception,)):
    """Decorator for retrying on errors."""
    def decorator(func: Callable):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_error = None
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_error = e
                    if attempt < max_retries - 1:
                        time.sleep(delay * (attempt + 1))
                        continue
                    raise last_error
            raise last_error
        return wrapper
    return decorator