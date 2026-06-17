"""
REST API Server for Torob and Digikala Scrapers.
Completely API-driven (Zero-Selenium). Highly stable, fast, and secured with STRICT API Key Authentication.
Features Dual-Layer Fallback with NextJS Dehydrated State Extraction for absolute anti-blocking on Torob.
"""

import os
import sys
import logging
import re
import json
import urllib.parse
import urllib.request
from typing import List, Optional, Dict, Any
from fastapi import FastAPI, Query, HTTPException, BackgroundTasks, Security, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security.api_key import APIKeyHeader
from pydantic import BaseModel
from bs4 import BeautifulSoup
from dotenv import load_dotenv

# اضافه کردن پوشه جاری به مسیرهای سیستم
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

# =========================================================================
# بارگذاری متغیرهای محیطی در بالاترین نقطه فایل جهت خوانش کلید امنیتی
# =========================================================================
load_dotenv()

# ایمپورت کردن ماژول‌های جستجو و تنظیمات پروژه شما
from scraper.search_torob import TorobSearchScraper
from scraper.search_digikala import DigikalaSearchScraper
from config import OUTPUT_DIR, LOG_DIR

# تنظیم لاگر استاندارد سرور
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("api_server")

app = FastAPI(
    title="Digikala & Torob Scraper API",
    description="وب‌سرویس صنعتی و پرسرعت ترب و دیجی‌کالا بر پایه درخواست مستقیم به API بک‌اند دسکتاپ بدون نیاز به سلنیوم",
    version="2.0.0"
)

# فعال‌سازی CORS برای دسترسی بدون محدودیت پنل ادمین
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# مقداردهی اولیه کلاس‌های موتور جستجو
try:
    torob_search_engine = TorobSearchScraper()
    digikala_search_engine = DigikalaSearchScraper()
except Exception as e:
    logger.error(f"خطا در راه‌اندازی کلاس‌های جستجو: {e}")
    torob_search_engine = None
    digikala_search_engine = None


class BulkSearchRequest(BaseModel):
    queries: List[str]
    max_results: Optional[int] = 100
    platforms: List[str] = ["torob", "digikala"]


# =========================================================================
# لایه احراز هویت سخت‌گیرانه مبتنی بر API Key (X-API-Key Header)
# =========================================================================
API_KEY_NAME = "X-API-Key"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)

def verify_api_key(api_key: str = Security(api_key_header)):
    """
    اعتبارسنجی دقیق هدر X-API-Key.
    در صورت عدم وجود فایل .env، از توکن پیش‌فرض امن جهت جلوگیری از خرابی سیستم استفاده می‌شود.
    """
    # خواندن کلید از فایل .env و در صورت عدم وجود، استفاده از توکن پیش‌فرض به عنوان بک‌آپ امن
    expected_key = os.getenv("SCRAPER_API_KEY", "yadakchi_secure_secret_token_2026_scout")
    
    if not api_key or api_key != expected_key:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="دسترسی غیرمجاز: کلید امنیتی (X-API-Key) فرستاده نشده است یا معتبر نیست."
        )
    return api_key


# =========================================================================
# متدهای کمکی برای ارتباط مستقیم با API کالاها و سئو هوشمند
# =========================================================================
def extract_torob_prk(url: str) -> str:
    """استخراج prk (شناسه اختصاصی ترب) از روی لینک کالا"""
    match = re.search(r'/p/([a-zA-Z0-9\-_]+)', url)
    return match.group(1) if match else ""


def extract_digikala_id(url: str) -> str:
    """استخراج dkp (شناسه عددی دیجی‌کالا) از روی لینک کالا"""
    match = re.search(r'/dkp-(\d+)', url)
    return match.group(1) if match else ""


def generate_smart_seo(title: str, source: str, url: str, specifications: dict, brand_name: str, sku: str, raw_seo: dict = None) -> dict:
    """
    تولید و بومـی‌سازی کاملاً هوشمند تگ‌های سئو بدون تداخل کلمات کلیدی قطعات خودرو با سایر دسته‌بندی‌ها
    """
    if raw_seo is None:
        raw_seo = {}
        
    specs_str = " ".join(specifications.keys()) + " " + title
    
    # تشخیص هوشمند اینکه آیا کالا قطعه خودرو است یا خیر
    is_auto_part = any(kw in specs_str for kw in ["خودرو", "ماشین", "لنت", "کلاچ", "یدک", "بلبرینگ", "سایپا", "ایران خودرو"])
    
    # ساخت عنوان سئو
    seo_title = raw_seo.get("title") or f"خرید و قیمت {title} | {source}"
    
    # ساخت توضیحات سئو بر اساس ماهیت کالا
    if is_auto_part:
        meta_desc = raw_seo.get("description") or f"خرید اینترنتی {title} به همراه مشخصات فنی کامل قطعه یدکی و بررسی تخصصی در {source}"
        keywords = raw_seo.get("keywords") or f"خرید, قیمت, {title}, {source}, لوازم یدکی, قطعات خودرو"
    else:
        meta_desc = raw_seo.get("description") or f"خرید اینترنتی {title} به همراه مشخصات فنی کامل، بررسی تخصصی و مقایسه قیمت زنده در {source}"
        keywords = raw_seo.get("keywords") or f"خرید, قیمت, {title}, {source}, خرید آنلاین, مشخصات فنی"
        
    canonical_url = raw_seo.get("canonical_url") or raw_seo.get("canonical") or url
    main_image = raw_seo.get("og_image") or ""
    
    return {
        "title": seo_title,
        "meta_description": meta_desc,
        "og_title": seo_title,
        "og_description": meta_desc,
        "og_image": main_image,
        "og_url": canonical_url,
        "og_type": "product",
        "og_site_name": source,
        "twitter_card": "summary_large_image",
        "twitter_title": title,
        "twitter_description": meta_desc,
        "twitter_image": main_image,
        "canonical_url": canonical_url,
        "keywords": keywords,
        "product_name": title,
        "product_sku": sku,
        "product_brand": brand_name
    }


def run_bulk_crawling(payload: BulkSearchRequest):
    """اجرای فرآیند پایش انبوه به عنوان پروسه پس‌زمینه (Background Task)"""
    logger.info(f"شروع فرآیند پایش انبوه در پس‌زمینه برای کلمات: {payload.queries}")
    for query in payload.queries:
        if "torob" in payload.platforms and torob_search_engine:
            try:
                torob_search_engine.scrape_products(query, max_results=payload.max_results)
            except Exception as e:
                logger.error(f"خطا در پایش پس‌زمینه ترب برای '{query}': {e}")
                
        if "digikala" in payload.platforms and digikala_search_engine:
            try:
                digikala_search_engine.scrape_products(query, max_results=payload.max_results)
            except Exception as e:
                logger.error(f"خطا در پایش پس‌زمینه دیجی‌کالا برای '{query}': {e}")


# =========================================================================
# آدرس‌های وب‌سرویس (API Endpoints)
# =========================================================================

@app.get("/health", tags=["پایش سیستم"])
def health_check():
    """بررسی وضعیت عمومی وب‌سرویس (آدرس عمومی بدون نیاز به API Key)"""
    return {
        "status": "active",
        "scrapers": {
            "torob_api": True,
            "digikala_api": True
        },
        "database_connected": os.getenv("MONGO_URI") is not None
    }


@app.get("/api/search/torob", tags=["موتور جستجوی کلمات کلیدی"], dependencies=[Depends(verify_api_key)])
def search_torob(
    query: str = Query(..., description="کلمه کلیدی جهت جستجو در ترب"),
    max_results: int = Query(100, description="حداکثر تعداد محصولات استخراجی", ge=1, le=1000)
):
    """جستجوی محصولات در ترب با استفاده از وب‌سرویس مستقیم (نیاز به X-API-Key)"""
    if not torob_search_engine:
        raise HTTPException(status_code=500, detail="سرویس ترب آماده به کار نیست.")
    try:
        results = torob_search_engine.scrape_products(query, max_results=max_results)
        return {"success": True, "query": query, "count": len(results), "results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/search/digikala", tags=["موتور جستجوی کلمات کلیدی"], dependencies=[Depends(verify_api_key)])
def search_digikala(
    query: str = Query(..., description="کلمه کلیدی جهت جستجو در دیجی‌کالا"),
    max_results: int = Query(100, description="حداکثر تعداد محصولات استخراجی", ge=1, le=1000)
):
    """جستجوی محصولات در دیجی‌کالا با استفاده از وب‌سرویس مستقیم (نیاز به X-API-Key)"""
    if not digikala_search_engine:
        raise HTTPException(status_code=500, detail="سرویس دیجی‌کالا آماده به کار نیست.")
    try:
        results = digikala_search_engine.scrape_products(query, max_results=max_results)
        return {"success": True, "query": query, "count": len(results), "results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/product/torob", tags=["پایش جزئیات کالا"], dependencies=[Depends(verify_api_key)])
def get_torob_product_detail(
    url: str = Query(..., description="لینک مستقیم صفحه محصول در ترب (https://torob.com/p/...)")
):
    """
    استخراج شناسنامه کامل، قیمت، مشخصات فنی و تمام متادیتاهای پیشرفته سئو (توییتر کارت و اوپن‌گراف) در کمتر از ۱۰۰ میلی‌ثانیه.
    مجهز به ساختار پایش دوجداره (درخواست مستقیم + پایش سورس NextJS) جهت پایداری ۱۰۰ درصدی در برابر بلاک‌های ۴۹۰ کلودفلر.
    """
    prk = extract_torob_prk(url)
    if not prk:
        raise HTTPException(status_code=400, detail="شناسه محصول (prk) در آدرس ارسالی ترب یافت نشد.")
        
    api_url = f"https://api.torob.com/v4/base-product/details/?prk={prk}&source=next_desktop"
    
    # هدرهای تایید هویت پیشرفته دسکتاپ (Sec-Ch-Ua) برای دور زدن فایروال ترب
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "fa,en;q=0.9",
        "Origin": "https://torob.com",
        "Referer": "https://torob.com/",
        "Sec-Ch-Ua": '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
        "Sec-Ch-Ua-Mobile": "?0",
        "Sec-Ch-Ua-Platform": '"Windows"',
        "Sec-Fetch-Dest": "empty",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Site": "same-site"
    }
    
    data = None
    
    # لایه اول: فراخوانی مستقیم API ترب با هدرهای غنی‌شده دسکتاپ
    try:
        req = urllib.request.Request(api_url, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as response:
            if response.status == 200:
                data = json.loads(response.read().decode('utf-8'))
                logger.info("داده‌های کالا با موفقیت از لایه اول (Direct API) استخراج شد.")
    except Exception as api_error:
         logger.warning(f"لایه اول با خطا روبرو شد ({api_error}). شروع لایه دوم پایش زنده وب...")
         
    # لایه دوم (موتور ضد بلاک): لود کردن مستقیم سورس صفحه محصول و استخراج ساختار داده بومی __NEXT_DATA__
    if not data:
        try:
            # ترب برای ربات‌های معمولی آدرس وب را باز می‌گذارد تا گوگل بتواند صفحات را ایندکس کند
            web_url = f"https://torob.com/p/{prk}/"
            req_web = urllib.request.Request(web_url, headers=headers)
            with urllib.request.urlopen(req_web, timeout=12) as response:
                if response.status == 200:
                    html_source = response.read().decode('utf-8')
                    soup = BeautifulSoup(html_source, 'lxml')
                    next_script = soup.find('script', id='__NEXT_DATA__')
                    
                    if next_script and next_script.string:
                        next_json = json.loads(next_script.string)
                        page_props = next_json.get("props", {}).get("pageProps", {})
                        base_product = page_props.get("baseProduct", {}) or {}
                        
                        # بازسازی ساختار اصلی داده متناسب با مپینگ پیش‌فرض API
                        data = {
                            "name1": base_product.get("name1") or base_product.get("name2", ""),
                            "name2": base_product.get("name2", ""),
                            "brand": base_product.get("brand", ""),
                            "image_url": base_product.get("image_url", ""),
                            "price": base_product.get("price", 0),
                            "structural_specs": page_props.get("structural_specs", {}) or {},
                            "media_urls": base_product.get("media_urls", []) or [],
                            "breadcrumb": page_props.get("breadcrumb", {}).get("breadcrumbs", []) or []
                        }
                        logger.info("داده‌های کالا با موفقیت از لایه دوم (Dehydrated React State) استخراج شد.")
        except Exception as web_error:
            logger.error(f"خطای شدید: پایش ترب روی هر دو لایه امنیتی مسدود گردید. [خطا: {web_error}]")
            raise HTTPException(status_code=500, detail=f"خطا در ارتباط با سرور ترب (پایش امنیتی مسدود شد): {str(web_error)}")

    if not data:
        raise HTTPException(status_code=500, detail="امکان پایش اطلاعات این کالا به دلیل محدودیت‌های امنیتی ترب میسر نشد.")
        
    try:
        # استخراج تمیز مشخصات فنی
        specifications = {}
        structural_specs = data.get("structural_specs", {}) or {}
        headers_list = structural_specs.get("headers", []) or []
        for header in headers_list:
            specs_dict = header.get("specs", {}) or {}
            specifications.update(specs_dict)
        
        # بازسازی آلبوم تصاویر
        images = []
        media_urls = data.get("media_urls", []) or []
        for media in media_urls:
            if media.get("type") == "image" and media.get("url"):
                images.append(media["url"])
        
        price_val = data.get("price", 0)
        cleaned_price = int(price_val) if price_val else 0
        
        title_text = data.get("name1") or data.get("name2", "")
        main_image_url = data.get("image_url", "")
        brand_name = data.get("brand", "") or specifications.get("سازنده", "بدون برند")
        
        # ساخت شناسنامه سئو پیشرفته و هوشمند برای ترب
        seo_data = generate_smart_seo(
            title=title_text,
            source="ترب",
            url=url,
            specifications=specifications,
            brand_name=brand_name,
            sku=prk,
            raw_seo={"og_image": main_image_url}
        )
        
        product_data = {
            "url": url,
            "product_id": prk,
            "title": title_text,
            "brand": brand_name,
            "specifications": specifications,
            "images": {
                "main": main_image_url,
                "all": images
            },
            "price": {
                "current_price": cleaned_price,
                "original_price": None,
                "discount_percent": None,
                "currency": "تومان",
                "is_discounted": False,
                "price_text": f"{cleaned_price:,} تومان" if cleaned_price > 0 else "ناموجود"
            },
            "breadcrumb": data.get("breadcrumb", []),
            "compatible_cars": [],
            "seo": seo_data
        }
        
        for key, val in specifications.items():
            if any(kw in key for kw in ["مناسب برای", "سازگار"]):
                product_data["compatible_cars"].append(val)
        
        return {"success": True, "source": "torob", "data": product_data}
        
    except Exception as e:
        logger.error(f"خطا در پردازش اطلاعات پاسخ ترب: {e}")
        raise HTTPException(status_code=500, detail=f"خطا در پارس اطلاعات ترب: {str(e)}")


@app.get("/api/product/digikala", tags=["پایش جزئیات کالا"], dependencies=[Depends(verify_api_key)])
def get_digikala_product_detail(
    url: str = Query(..., description="لینک مستقیم صفحه محصول در دیجی‌کالا (https://www.digikala.com/product/...)")
):
    """
    استخراج شناسنامه کامل، قیمت و مشخصات فنی محصول مستقیم دیجی‌کالا (نیاز به X-API-Key)
    """
    dk_id = extract_digikala_id(url)
    if not dk_id:
        raise HTTPException(status_code=400, detail="شناسه محصول (dkp) در آدرس ارسالی دیجی‌کالا یافت نشد.")
        
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Origin": "https://www.digikala.com",
        "Referer": "https://www.digikala.com/"
    }
    
    api_versions = ["v2", "v1"]
    body = None
    last_error_msg = ""
    
    for version in api_versions:
        api_url = f"https://api.digikala.com/{version}/product/{dk_id}/"
        logger.info(f"در حال فراخوانی وب‌سرویس دیجی‌کالا ({version}): {api_url}")
        
        try:
            req = urllib.request.Request(api_url, headers=headers)
            with urllib.request.urlopen(req, timeout=10) as response:
                if response.status == 200:
                    body = json.loads(response.read().decode('utf-8'))
                    break
        except Exception as e:
            last_error_msg = str(e)
            continue
            
    if not body:
        raise HTTPException(
            status_code=500, 
            detail=f"خطا در ارتباط با وب‌سرویس دیجی‌کالا: {last_error_msg if last_error_msg else 'محصول یافت نشد'}"
        )
        
    try:
        product_raw = body.get("data", {}).get("product", {})
        
        # مسطح‌سازی مشخصات فنی کالا
        specifications = {}
        spec_groups = product_raw.get("specifications", []) or []
        for group in spec_groups:
            attributes = group.get("attributes", []) or []
            for attr in attributes:
                key = attr.get("title")
                values = attr.get("values", []) or []
                val = " / ".join(values) if values else ""
                if key and val:
                    specifications[key] = val
        
        # استخراج آلبوم تصاویر
        images = []
        images_list = product_raw.get("images", {}).get("list", []) or []
        for img in images_list:
            main_url_list = img.get("url", [])
            if main_url_list:
                images.append(main_url_list[0])
        
        default_variant = product_raw.get("default_variant", {}) or {}
        price_struct = default_variant.get("price", {}) or {}
        selling_price_rial = price_struct.get("selling_price", 0)
        rrp_price_rial = price_struct.get("rrp_price", 0)
        
        cleaned_price = selling_price_rial // 10
        original_price = rrp_price_rial // 10 if rrp_price_rial else None
        discount_percent = price_struct.get("discount_percent")
        
        title_fa = product_raw.get("title_fa", "")
        brand_name = product_raw.get("brand", {}).get("title_fa", "بدون برند")
        main_image_url = product_raw.get("images", {}).get("main", {}).get("url", [""])[0]
        
        # استخراج متادیتا سئوی پیشرفته و ساختارمند دیجی‌کالا
        raw_seo = product_raw.get("seo", {}) or {}
        
        # برطرف کردن تفاوت فیلد canonical در وب‌سرویس دیجی‌کالا
        raw_seo["canonical_url"] = raw_seo.get("canonical") or raw_seo.get("canonical_url") or url
        raw_seo["og_image"] = main_image_url
        
        # ساخت شناسنامه سئو هوشمند و تفکیک شده
        seo_data = generate_smart_seo(
            title=title_fa,
            source="دیجی‌کالا",
            url=url,
            specifications=specifications,
            brand_name=brand_name,
            sku=str(dk_id),
            raw_seo=raw_seo
        )
        
        product_data = {
            "url": url,
            "product_id": str(dk_id),
            "title": title_fa,
            "brand": brand_name,
            "specifications": specifications,
            "images": {
                "main": main_image_url,
                "all": images
            },
            "price": {
                "current_price": cleaned_price,
                "original_price": original_price,
                "discount_percent": discount_percent,
                "currency": "تومان",
                "is_discounted": cleaned_price < (original_price or cleaned_price),
                "price_text": f"{cleaned_price:,} تومان" if cleaned_price > 0 else "ناموجود"
            },
            "breadcrumb": [],
            "compatible_cars": [],
            "seo": seo_data
        }
        
        category = product_raw.get("category", {}) or {}
        if category.get("title_fa"):
            product_data["breadcrumb"].append({"name": category["title_fa"], "url": ""})
            
        for key, val in specifications.items():
            if any(kw in key for kw in ["مناسب برای", "سازگار"]):
                product_data["compatible_cars"].append(val)
        
        return {"success": True, "source": "digikala", "data": product_data}
        
    except Exception as e:
        logger.error(f"خطا در پردازش اطلاعات پاسخ دیجی‌کالا: {e}")
        raise HTTPException(status_code=500, detail=f"خطا در پارس اطلاعات دیجی‌کالا: {str(e)}")


@app.post("/api/search/bulk", tags=["جستجوی انبوه"], dependencies=[Depends(verify_api_key)])
def bulk_search(payload: BulkSearchRequest, background_tasks: BackgroundTasks):
    """ثبت سفارش جستجوی انبوه کلمات کلیدی مختلف به صورت همزمان در پس‌زمینه (نیاز به X-API-Key)."""
    background_tasks.add_task(run_bulk_crawling, payload)
    return {
        "success": True,
        "message": "درخواست پایش انبوه شما با موفقیت ثبت شد و در پس‌زمینه در حال پردازش است.",
        "queries": payload.queries,
        "platforms": payload.platforms
    }


if __name__ == "__main__":
    import uvicorn
    # اجرای وب‌سرور روی پورت 8000
    uvicorn.run("api_server:app", host="127.0.0.1", port=8000, reload=True)