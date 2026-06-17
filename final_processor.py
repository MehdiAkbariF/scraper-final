"""
Final processor for extracting structured data from Torob products.
"""

import re
import json
from typing import Dict, Any, List, Optional, Set
from scraper.utils import clean_text, extract_car_models_from_text


class FinalProcessor:
    """
    Final processor to extract clean structured data from raw scraped data.
    """
    
    def __init__(self):
        self.car_keywords = [
            "مناسب برای", "مناسب برای خودرو", "خودروهای سازگار",
            "مدل خودرو", "توضیحات مدل خودروها", "سازگار با خودرو"
        ]
        self.car_brands = [
            "پراید", "پژو", "رنو", "کیا", "هیوندای", "تویوتا", "نیسان",
            "مزدا", "فیات", "سیتروئن", "ام‌وی‌ام", "لیفان", "جک", "چری",
            "برلیانس", "سایپا", "ایران خودرو", "ب‌ام‌و", "مرسدس", "آئودی",
            "ولوو", "فولکس", "ام‌جی", "هوندا", "سوزوکی", "دایون", "لاماری"
        ]
    
    def process(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process raw data and extract structured information.
        
        Args:
            raw_data: Raw data from scraper
            
        Returns:
            Processed product data
        """
        result = {
            "url": raw_data.get("url", ""),
            "product_id": raw_data.get("product_id", ""),
            "title": "",
            "brand": "",
            "specifications": {},
            "compatible_cars": []
        }
        
        # Extract title from the data
        result["title"] = self._extract_title(raw_data)
        
        # Extract brand
        result["brand"] = self._extract_brand(raw_data)
        
        # Extract specifications
        result["specifications"] = self._extract_specifications(raw_data)
        
        # Extract compatible cars from all sources
        result["compatible_cars"] = self._extract_all_cars(raw_data)
        
        # Clean and post-process
        result = self._post_process(result)
        
        return result
    
    def _extract_title(self, data: Dict[str, Any]) -> str:
        """Extract product title."""
        title = ""
        
        # Check in different locations
        # From product name
        if "title" in data and data["title"]:
            title = data["title"]
        elif "name1" in data and data["name1"]:
            title = data["name1"]
        elif "product_name" in data and data["product_name"]:
            if isinstance(data["product_name"], list):
                title = " ".join(data["product_name"])
            else:
                title = data["product_name"]
        elif "name" in data and data["name"]:
            title = data["name"]
        
        # Try to find in nested data
        if not title and "props" in data:
            props = data["props"]
            if "pageProps" in props:
                page_props = props["pageProps"]
                if "baseProduct" in page_props:
                    base = page_props["baseProduct"]
                    title = base.get("name1", "")
                elif "product" in page_props:
                    title = page_props["product"].get("name1", "")
        
        return clean_text(title)
    
    def _extract_brand(self, data: Dict[str, Any]) -> str:
        """Extract product brand."""
        brand = ""
        
        # Check in specifications
        if "specifications" in data:
            specs = data["specifications"]
            if isinstance(specs, dict):
                for key, value in specs.items():
                    if "سازنده" in key or "برند" in key or "brand" in key.lower():
                        if value:
                            brand = value
                            break
        
        # Check in product data
        if not brand and "brand" in data and data["brand"]:
            brand = data["brand"]
        elif not brand and "manufacturer" in data and data["manufacturer"]:
            brand = data["manufacturer"]
        
        # Check in nested data
        if not brand and "props" in data:
            props = data["props"]
            if "pageProps" in props:
                page_props = props["pageProps"]
                if "baseProduct" in page_props:
                    base = page_props["baseProduct"]
                    brand = base.get("brand", "")
        
        return clean_text(brand)
    
    def _extract_specifications(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract specifications from all sources."""
        specs = {}
        
        # Try to find specifications in various locations
        spec_locations = [
            ("specifications", "specifications"),
            ("specs", "specs"),
            ("attributes", "attributes"),
            ("key_specs", "key_specs"),
            ("structural_specs", "structural_specs"),
            ("product_specs", "product_specs"),
        ]
        
        # Search in root
        for key, _ in spec_locations:
            if key in data and data[key]:
                if isinstance(data[key], dict):
                    specs.update(data[key])
                elif isinstance(data[key], list):
                    for item in data[key]:
                        if isinstance(item, dict):
                            if "key" in item and "value" in item:
                                specs[item["key"]] = item["value"]
                            elif "header" in item and "items" in item:
                                for sub_item in item.get("items", []):
                                    if isinstance(sub_item, dict):
                                        k = sub_item.get("key") or sub_item.get("name")
                                        v = sub_item.get("value")
                                        if k and v:
                                            specs[k] = v
        
        # Search in pageProps
        if "props" in data and isinstance(data["props"], dict):
            page_props = data["props"].get("pageProps", {})
            if "baseProduct" in page_props:
                base = page_props["baseProduct"]
                # Check for specs in baseProduct
                if "specifications" in base:
                    if isinstance(base["specifications"], dict):
                        specs.update(base["specifications"])
                    elif isinstance(base["specifications"], list):
                        for item in base["specifications"]:
                            if isinstance(item, dict):
                                k = item.get("key") or item.get("name")
                                v = item.get("value")
                                if k and v:
                                    specs[k] = v
                if "attributes" in base:
                    if isinstance(base["attributes"], dict):
                        specs.update(base["attributes"])
                    elif isinstance(base["attributes"], list):
                        for attr in base["attributes"]:
                            if isinstance(attr, dict):
                                k = attr.get("key") or attr.get("name")
                                v = attr.get("value")
                                if k and v:
                                    specs[k] = v
        
        # Search for specifications in the entire data as string
        data_str = json.dumps(data, ensure_ascii=False)
        
        # Look for "مناسب برای" pattern
        suitable_pattern = r'"مناسب برای"\s*[:]\s*"([^"]+)"'
        matches = re.findall(suitable_pattern, data_str)
        for match in matches:
            specs["مناسب برای"] = clean_text(match)
        
        # Look for "سازنده" pattern
        manufacturer_pattern = r'"سازنده"\s*[:]\s*"([^"]+)"'
        matches = re.findall(manufacturer_pattern, data_str)
        for match in matches:
            specs["سازنده"] = clean_text(match)
        
        # Look for "نوع" pattern
        type_pattern = r'"نوع"\s*[:]\s*"([^"]+)"'
        matches = re.findall(type_pattern, data_str)
        for match in matches:
            if "دیسکی" in match or "کاسه‌ای" in match:
                specs["نوع"] = clean_text(match)
        
        # Look for "جنس" pattern
        material_pattern = r'"جنس"\s*[:]\s*"([^"]+)"'
        matches = re.findall(material_pattern, data_str)
        for match in matches:
            specs["جنس"] = clean_text(match)
        
        # Look for "تعداد" pattern
        count_pattern = r'"تعداد"\s*[:]\s*"([^"]+)"'
        matches = re.findall(count_pattern, data_str)
        for match in matches:
            specs["تعداد"] = clean_text(match)
        
        # Look for "محل نصب" pattern
        location_pattern = r'"محل نصب"\s*[:]\s*"([^"]+)"'
        matches = re.findall(location_pattern, data_str)
        for match in matches:
            specs["محل نصب"] = clean_text(match)
        
        # Extract "سایر توضیحات" (other descriptions)
        other_desc = []
        
        # Look for "سایر توضیحات" in specs
        for key in list(specs.keys()):
            if "سایر توضیحات" in key:
                other_desc.append(specs[key])
                del specs[key]
        
        # Look for description patterns
        desc_patterns = [
            r'"توضیحات"\s*[:]\s*"([^"]+)"',
            r'"توضیح"\s*[:]\s*"([^"]+)"',
            r'"توصیف"\s*[:]\s*"([^"]+)"',
        ]
        for pattern in desc_patterns:
            matches = re.findall(pattern, data_str)
            for match in matches:
                if clean_text(match):
                    other_desc.append(clean_text(match))
        
        if other_desc:
            specs["سایر توضیحات"] = other_desc
        
        # Clean specifications
        cleaned_specs = {}
        for key, value in specs.items():
            key = clean_text(key)
            if not key:
                continue
            
            if isinstance(value, list):
                cleaned_value = [clean_text(str(v)) for v in value if clean_text(str(v))]
                if cleaned_value:
                    cleaned_specs[key] = cleaned_value
            else:
                cleaned_value = clean_text(str(value))
                if cleaned_value:
                    cleaned_specs[key] = cleaned_value
        
        return cleaned_specs
    
    def _extract_all_cars(self, data: Dict[str, Any]) -> List[str]:
        """Extract all car models from all sources."""
        cars = set()
        
        # Convert data to string for text search
        data_str = json.dumps(data, ensure_ascii=False)
        
        # 1. Extract from "مناسب برای" field
        suitable_pattern = r'"مناسب برای"\s*[:]\s*"([^"]+)"'
        matches = re.findall(suitable_pattern, data_str)
        for match in matches:
            extracted = extract_car_models_from_text(match)
            cars.update(extracted)
        
        # 2. Extract from "compatible_cars" array
        if "compatible_cars" in data:
            if isinstance(data["compatible_cars"], list):
                for item in data["compatible_cars"]:
                    if isinstance(item, str):
                        extracted = extract_car_models_from_text(item)
                        cars.update(extracted)
            elif isinstance(data["compatible_cars"], str):
                extracted = extract_car_models_from_text(data["compatible_cars"])
                cars.update(extracted)
        
        # 3. Extract from product name
        if "name1" in data:
            if "مناسب برای" in data["name1"]:
                parts = data["name1"].split("مناسب برای")
                if len(parts) > 1:
                    extracted = extract_car_models_from_text(parts[1])
                    cars.update(extracted)
        
        # 4. Extract from title
        if "title" in data and data["title"]:
            if "مناسب برای" in data["title"]:
                parts = data["title"].split("مناسب برای")
                if len(parts) > 1:
                    extracted = extract_car_models_from_text(parts[1])
                    cars.update(extracted)
        
        # 5. Search for car brands in text
        for brand in self.car_brands:
            # Find occurrences of brand followed by possible model
            pattern = rf'{brand}[^\،\،\n\r]*?(?=[\،\،\n\r]|$)'
            matches = re.findall(pattern, data_str)
            for match in matches:
                cleaned = clean_text(match)
                if cleaned and len(cleaned) > 2:
                    # Check if it's a car model
                    if any(b in cleaned for b in self.car_brands):
                        cars.add(cleaned)
        
        # 6. Search for specific car models
        car_model_patterns = [
            r'پراید\s+\d+',
            r'پراید\s+۱۳۱',
            r'رنو\s+پی\s+کی',
            r'\d+\s+تیپ\s+\d+',
            r'تیپ\s+\d+',
            r'صندوقدار\s+V\d+',
            r'V\d+[-]V\d+\s+SD',
        ]
        for pattern in car_model_patterns:
            matches = re.findall(pattern, data_str)
            for match in matches:
                cleaned = clean_text(match)
                if cleaned:
                    cars.add(cleaned)
        
        # 7. Extract from "توضیحات مدل خودروها"
        desc_pattern = r'"توضیحات مدل خودروها"\s*[:]\s*"([^"]+)"'
        matches = re.findall(desc_pattern, data_str)
        for match in matches:
            extracted = extract_car_models_from_text(match)
            cars.update(extracted)
        
        # 8. Extract from list of car models in data
        if "car_models" in data:
            if isinstance(data["car_models"], list):
                for item in data["car_models"]:
                    if isinstance(item, str):
                        extracted = extract_car_models_from_text(item)
                        cars.update(extracted)
                    elif isinstance(item, list):
                        for sub_item in item:
                            if isinstance(sub_item, str):
                                extracted = extract_car_models_from_text(sub_item)
                                cars.update(extracted)
        
        # Clean cars list
        cleaned_cars = []
        for car in cars:
            cleaned = clean_text(car)
            if cleaned and len(cleaned) > 1:
                # Remove items that are clearly not car models
                if not any(x in cleaned for x in ["price", "تومان", "url", "http"]):
                    cleaned_cars.append(cleaned)
        
        return list(dict.fromkeys(cleaned_cars))
    
    def _post_process(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Post-process the extracted data."""
        # Clean specifications
        if "specifications" in data:
            specs = data["specifications"]
            
            # Extract car models from "مناسب برای" and add to compatible_cars
            if "مناسب برای" in specs:
                value = specs["مناسب برای"]
                if isinstance(value, str):
                    cars = extract_car_models_from_text(value)
                    if cars:
                        data["compatible_cars"].extend(cars)
                        # Keep the original value as string
                        specs["مناسب برای"] = value
                    else:
                        specs["مناسب برای"] = value
                elif isinstance(value, list):
                    all_cars = []
                    for item in value:
                        if isinstance(item, str):
                            cars = extract_car_models_from_text(item)
                            all_cars.extend(cars)
                    if all_cars:
                        data["compatible_cars"].extend(all_cars)
                    specs["مناسب برای"] = value
            
            # Extract car models from "مناسب برای خودرو"
            if "مناسب برای خودرو" in specs:
                value = specs["مناسب برای خودرو"]
                if isinstance(value, str):
                    cars = extract_car_models_from_text(value)
                    if cars:
                        data["compatible_cars"].extend(cars)
                elif isinstance(value, list):
                    for item in value:
                        if isinstance(item, str):
                            cars = extract_car_models_from_text(item)
                            data["compatible_cars"].extend(cars)
            
            # Extract car models from "توضیحات مدل خودروها"
            if "توضیحات مدل خودروها" in specs:
                value = specs["توضیحات مدل خودروها"]
                if isinstance(value, str):
                    cars = extract_car_models_from_text(value)
                    if cars:
                        data["compatible_cars"].extend(cars)
                        # Keep the original value as list
                        specs["توضیحات مدل خودروها"] = cars
                elif isinstance(value, list):
                    all_cars = []
                    for item in value:
                        if isinstance(item, str):
                            cars = extract_car_models_from_text(item)
                            all_cars.extend(cars)
                    if all_cars:
                        data["compatible_cars"].extend(all_cars)
                        specs["توضیحات مدل خودروها"] = all_cars
        
        # Remove duplicates from compatible_cars
        data["compatible_cars"] = list(dict.fromkeys(data.get("compatible_cars", [])))
        
        # Clean brand
        if "brand" in data:
            data["brand"] = clean_text(data["brand"])
            # If brand is empty, try to extract from specifications
            if not data["brand"] and "specifications" in data:
                specs = data["specifications"]
                for key in ["سازنده", "برند"]:
                    if key in specs:
                        data["brand"] = clean_text(str(specs[key]))
                        break
        
        # Ensure title is clean
        if "title" in data:
            data["title"] = clean_text(data["title"])
        
        return data


def process_file(input_file: str, output_file: str = None):
    """
    Process a JSON file with raw data.
    
    Args:
        input_file: Path to input JSON file
        output_file: Path to output JSON file
    """
    import json
    import os
    
    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    processor = FinalProcessor()
    
    if isinstance(data, list):
        results = []
        for item in data:
            try:
                result = processor.process(item)
                results.append(result)
            except Exception as e:
                print(f"Error processing item: {e}")
                results.append(item)
    else:
        results = processor.process(data)
    
    if output_file is None:
        base, ext = os.path.splitext(input_file)
        output_file = f"{base}_final{ext}"
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    print(f"Processed data saved to: {output_file}")
    
    # Print summary
    if isinstance(results, list) and results:
        sample = results[0]
        print("\n" + "="*60)
        print("SAMPLE OUTPUT")
        print("="*60)
        print(f"Title: {sample.get('title', 'N/A')}")
        print(f"Brand: {sample.get('brand', 'N/A')}")
        print(f"Compatible Cars ({len(sample.get('compatible_cars', []))}):")
        for car in sample.get('compatible_cars', [])[:10]:
            print(f"  - {car}")
        print("\nSpecifications:")
        for key, value in sample.get('specifications', {}).items():
            if isinstance(value, list):
                print(f"  {key}: {', '.join(str(v) for v in value)}")
            else:
                print(f"  {key}: {value}")
        print("="*60)
    
    return results


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python final_processor.py <input_file.json> [output_file.json]")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    process_file(input_file, output_file)