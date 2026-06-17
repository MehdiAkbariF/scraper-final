"""
Generate an HTML report from Torob scraped data.
"""

import json
import re
from datetime import datetime
from typing import Dict, Any, List, Optional


def clean_text(text: str) -> str:
    """Clean text by removing extra whitespace."""
    if not text:
        return ""
    text = re.sub(r'\s+', ' ', text)
    text = text.strip()
    text = text.replace('\u200b', '').replace('\ufeff', '')
    return text


def extract_car_models(text: str) -> List[str]:
    """Extract car models from text."""
    if not text:
        return []
    
    text = clean_text(text)
    cars = []
    
    # Look for car brands
    brands = ["پراید", "پژو", "رنو", "کیا", "هیوندای", "تویوتا", "نیسان", 
              "مزدا", "فیات", "سیتروئن", "ام‌وی‌ام", "لیفان", "جک", "چری",
              "برلیانس", "سایپا", "ایران خودرو", "ب‌ام‌و", "مرسدس"]
    
    for brand in brands:
        if brand in text:
            # Extract the full car model
            pattern = rf'{brand}[^\،\،\n\r]*?(?=[\،\،\n\r]|$)'
            matches = re.findall(pattern, text)
            for match in matches:
                cleaned = clean_text(match)
                if cleaned and len(cleaned) > 2:
                    cars.append(cleaned)
    
    # Look for specific patterns
    patterns = [
        r'\d+\s+تیپ\s+\d+',
        r'تیپ\s+\d+',
        r'صندوقدار\s+V\d+',
        r'V\d+[-]V\d+\s+SD',
        r'پراید\s+\d+',
        r'رنو\s+پی\s+کی',
    ]
    
    for pattern in patterns:
        matches = re.findall(pattern, text)
        for match in matches:
            cleaned = clean_text(match)
            if cleaned:
                cars.append(cleaned)
    
    # Remove duplicates
    return list(dict.fromkeys(cars))


def extract_specifications(data: Dict[str, Any]) -> Dict[str, Any]:
    """Extract specifications from data."""
    specs = {}
    
    # Convert to string for searching
    data_str = json.dumps(data, ensure_ascii=False)
    
    # Look for specifications
    spec_patterns = {
        "سازنده": r'"سازنده"\s*[:]\s*"([^"]+)"',
        "برند": r'"برند"\s*[:]\s*"([^"]+)"',
        "نوع": r'"نوع"\s*[:]\s*"([^"]+)"',
        "جنس": r'"جنس"\s*[:]\s*"([^"]+)"',
        "تعداد": r'"تعداد"\s*[:]\s*"([^"]+)"',
        "محل نصب": r'"محل نصب"\s*[:]\s*"([^"]+)"',
        "مناسب برای": r'"مناسب برای"\s*[:]\s*"([^"]+)"',
    }
    
    for key, pattern in spec_patterns.items():
        matches = re.findall(pattern, data_str)
        for match in matches:
            cleaned = clean_text(match)
            if cleaned and len(cleaned) > 1:
                specs[key] = cleaned
                break
    
    # Look for product name
    if "name1" in data and data["name1"]:
        if "مناسب برای" in data["name1"]:
            parts = data["name1"].split("مناسب برای")
            if len(parts) > 1 and "سازنده" not in specs:
                # Try to extract brand from name
                brand_match = re.search(r'پارس\s+لنت', data["name1"])
                if brand_match:
                    specs["سازنده"] = "پارس لنت"
    
    return specs


def generate_html_report(data: List[Dict[str, Any]]) -> str:
    """Generate HTML report from data."""
    
    # First, calculate stats
    total_products = len(data)
    total_cars = 0
    total_specs = 0
    brands = set()
    
    product_cards = []
    
    for item in data:
        # Extract basic info
        title = item.get("title", "")
        if not title:
            if "name1" in item and item["name1"]:
                title = item["name1"]
            else:
                title = "محصول بدون عنوان"
        
        title = clean_text(title)[:100]
        
        # Extract brand
        brand = ""
        if "brand" in item and item["brand"]:
            brand = item["brand"]
        elif "سازنده" in item.get("specifications", {}):
            brand = item["specifications"]["سازنده"]
        elif "برند" in item.get("specifications", {}):
            brand = item["specifications"]["برند"]
        
        if brand:
            brands.add(brand)
        
        # Extract specifications
        specs = extract_specifications(item)
        
        # Extract car models
        cars = []
        
        # From specs
        if "مناسب برای" in specs:
            cars.extend(extract_car_models(specs["مناسب برای"]))
        
        # From compatible_cars
        if "compatible_cars" in item:
            for car in item["compatible_cars"]:
                if isinstance(car, str):
                    extracted = extract_car_models(car)
                    cars.extend(extracted)
        
        # Remove duplicates
        cars = list(dict.fromkeys(cars))
        total_cars += len(cars)
        total_specs += len(specs)
        
        # Build car tags HTML
        car_tags = "".join([f'<span class="car-tag">{car}</span> ' for car in cars[:10]])
        if len(cars) > 10:
            car_tags += f'<span class="car-tag">+{len(cars)-10} مورد دیگر</span>'
        
        # Build specifications HTML
        specs_html = ""
        for key, value in specs.items():
            if key in ["سازنده", "برند"]:
                continue
            specs_html += f'''
                <div class="spec-item">
                    <span class="key">{key}</span>
                    <span class="value">{value}</span>
                </div>
            '''
        
        url = item.get("url", "")
        product_id = item.get("product_id", "")
        
        # Create product card using f-string
        card = f"""
            <div class="product-card">
                <div class="product-header">
                    <div class="title">{title}</div>
                    <div class="brand">🏷️ {brand if brand else 'بدون برند'}</div>
                </div>
                <div class="product-body">
                    <div class="section">
                        <div class="section-title">🔧 مشخصات فنی</div>
                        {specs_html if specs_html else '<div style="color: #7f8c8d; font-size: 14px;">مشخصاتی یافت نشد</div>'}
                    </div>
                    
                    <div class="section">
                        <div class="section-title">🚗 خودروهای سازگار ({len(cars)})</div>
                        {car_tags if car_tags else '<div style="color: #7f8c8d; font-size: 14px;">خودروی سازگاری یافت نشد</div>'}
                    </div>
                    
                    <div class="url">
                        🔗 <a href="{url}" target="_blank">{url[:80]}...</a>
                        <br>
                        🆔 شناسه: {product_id}
                    </div>
                </div>
            </div>
        """
        
        product_cards.append(card)
    
    # Build the complete HTML
    html = f"""
    <!DOCTYPE html>
    <html dir="rtl" lang="fa">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>گزارش محصولات ترب</title>
        <style>
            * {{
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }}
            
            body {{
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
                padding: 20px;
                direction: rtl;
            }}
            
            .container {{
                max-width: 1400px;
                margin: 0 auto;
            }}
            
            .header {{
                background: white;
                padding: 30px;
                border-radius: 15px;
                box-shadow: 0 10px 30px rgba(0,0,0,0.1);
                margin-bottom: 30px;
                text-align: center;
            }}
            
            .header h1 {{
                color: #2c3e50;
                font-size: 28px;
                margin-bottom: 10px;
            }}
            
            .header .subtitle {{
                color: #7f8c8d;
                font-size: 16px;
            }}
            
            .stats {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                gap: 20px;
                margin-bottom: 30px;
            }}
            
            .stat-card {{
                background: white;
                padding: 20px;
                border-radius: 10px;
                box-shadow: 0 5px 15px rgba(0,0,0,0.08);
                text-align: center;
            }}
            
            .stat-card .number {{
                font-size: 32px;
                font-weight: bold;
                color: #3498db;
            }}
            
            .stat-card .label {{
                color: #7f8c8d;
                font-size: 14px;
                margin-top: 5px;
            }}
            
            .product-grid {{
                display: grid;
                grid-template-columns: repeat(auto-fill, minmax(400px, 1fr));
                gap: 25px;
            }}
            
            .product-card {{
                background: white;
                border-radius: 15px;
                box-shadow: 0 5px 20px rgba(0,0,0,0.08);
                overflow: hidden;
                transition: transform 0.3s ease, box-shadow 0.3s ease;
            }}
            
            .product-card:hover {{
                transform: translateY(-5px);
                box-shadow: 0 10px 30px rgba(0,0,0,0.15);
            }}
            
            .product-header {{
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                padding: 20px;
                color: white;
            }}
            
            .product-header .title {{
                font-size: 18px;
                font-weight: bold;
                margin-bottom: 5px;
            }}
            
            .product-header .brand {{
                font-size: 14px;
                opacity: 0.9;
            }}
            
            .product-body {{
                padding: 20px;
            }}
            
            .product-body .section {{
                margin-bottom: 15px;
            }}
            
            .product-body .section-title {{
                font-weight: bold;
                color: #2c3e50;
                font-size: 14px;
                margin-bottom: 8px;
                border-bottom: 2px solid #ecf0f1;
                padding-bottom: 5px;
            }}
            
            .product-body .spec-item {{
                display: flex;
                justify-content: space-between;
                padding: 5px 0;
                border-bottom: 1px solid #f5f5f5;
                font-size: 14px;
            }}
            
            .product-body .spec-item .key {{
                color: #7f8c8d;
                font-weight: 500;
            }}
            
            .product-body .spec-item .value {{
                color: #2c3e50;
                font-weight: 600;
            }}
            
            .product-body .car-tag {{
                display: inline-block;
                background: #e8f4fd;
                color: #2980b9;
                padding: 4px 12px;
                border-radius: 20px;
                font-size: 13px;
                margin: 3px 5px 3px 0;
            }}
            
            .product-body .url {{
                font-size: 12px;
                color: #7f8c8d;
                word-break: break-all;
                margin-top: 10px;
                padding: 10px;
                background: #f8f9fa;
                border-radius: 5px;
            }}
            
            .product-body .url a {{
                color: #3498db;
                text-decoration: none;
            }}
            
            .product-body .url a:hover {{
                text-decoration: underline;
            }}
            
            .no-data {{
                text-align: center;
                padding: 40px;
                color: #7f8c8d;
                font-size: 18px;
            }}
            
            @media (max-width: 600px) {{
                .product-grid {{
                    grid-template-columns: 1fr;
                }}
                
                .header h1 {{
                    font-size: 22px;
                }}
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🚗 گزارش محصولات استخراج شده از ترب</h1>
                <div class="subtitle">تعداد کل محصولات: {total_products} | تاریخ: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</div>
            </div>
            
            <div class="stats">
                <div class="stat-card">
                    <div class="number">{total_products}</div>
                    <div class="label">کل محصولات</div>
                </div>
                <div class="stat-card">
                    <div class="number">{total_cars}</div>
                    <div class="label">خودروهای سازگار</div>
                </div>
                <div class="stat-card">
                    <div class="number">{total_specs}</div>
                    <div class="label">مشخصات فنی</div>
                </div>
                <div class="stat-card">
                    <div class="number">{len(brands)}</div>
                    <div class="label">برندهای مختلف</div>
                </div>
            </div>
            
            <div class="product-grid">
                {''.join(product_cards) if product_cards else '<div class="no-data">هیچ محصولی یافت نشد</div>'}
            </div>
        </div>
    </body>
    </html>
    """
    
    return html


def process_file(input_file: str, output_file: str = None):
    """Process JSON file and generate HTML report."""
    
    # Load data
    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Generate HTML
    html = generate_html_report(data)
    
    # Save HTML
    if output_file is None:
        output_file = input_file.replace('.json', '_report.html')
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(html)
    
    print(f"✅ گزارش HTML تولید شد: {output_file}")
    print(f"📊 تعداد محصولات: {len(data)}")
    
    # Open in browser
    import os
    import webbrowser
    abs_path = os.path.abspath(output_file)
    webbrowser.open(f'file://{abs_path}')
    print(f"🌐 گزارش در مرورگر باز شد")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python generate_report.py <input_file.json> [output_file.html]")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    process_file(input_file, output_file)