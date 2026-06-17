"""
Torob Search Scraper - High-Performance API-driven Implementation.
Upgraded with dynamic pagination to crawl thousands of products automatically.
"""

import os
import sys

# =========================================================================
# بخش تصحیح مسیر برای شناسایی فایل config.py در سطح ریشه پروژه
# =========================================================================
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)
# =========================================================================

import json
import logging
import urllib.parse
import urllib.request
import math
from datetime import datetime
from dotenv import load_dotenv

# بررسی دسترسی به کتابخانه اختیاری دیتابیس
try:
    from pymongo import MongoClient
    HAS_PYMONGO = True
except ImportError:
    HAS_PYMONGO = False

# ایمپورت کردن تنظیمات از پوشه ریشه پروژه
from config import OUTPUT_DIR, LOG_DIR

# تنظیم لاگر استاندارد پروژه
logger = logging.getLogger("torob_search")


def setup_search_logging():
    """تنظیمات اولیه ثبت گزارش (لاگ) سیستم"""
    os.makedirs(LOG_DIR, exist_ok=True)
    if not logger.handlers:
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(os.path.join(LOG_DIR, f"torob_search_{datetime.now().strftime('%Y%m%d')}.log"), encoding='utf-8'),
                logging.StreamHandler()
            ]
        )


class TorobSearchScraper:
    def __init__(self):
        setup_search_logging()
        load_dotenv()
        
        self.site_name = "torob"
        self.output_dir = OUTPUT_DIR
        os.makedirs(self.output_dir, exist_ok=True)
        
        # مشخصات اتصال به MongoDB
        self.mongo_uri = os.getenv("MONGO_URI")
        self.db_name = "yadakchi_scraper_db"
        
        logger.info("اسکرپر موتور جستجوی API دسکتاپ ترب با موفقیت راه‌اندازی شد.")

    @staticmethod
    def clean_price(price_val) -> int:
        """اطمینان از عددی بودن فرمت قیمت دریافتی از API"""
        if price_val is None:
            return 0
        try:
            return int(price_val)
        except (ValueError, TypeError):
            return 0

    def save_to_mongodb(self, data: list, collection_name: str):
        """ذخیره تفاضلی داده‌ها در دیتابیس MongoDB"""
        if not HAS_PYMONGO:
            logger.warning("کتابخانه pymongo نصب نیست. فرآیند ذخیره در MongoDB نادیده گرفته شد.")
            return

        if not self.mongo_uri:
            logger.warning("آدرس اتصال به دیتابیس (MONGO_URI) تعریف نشده است. عملیات ذخیره دیتابیس لغو شد.")
            return

        try:
            client = MongoClient(self.mongo_uri, serverSelectionTimeoutMS=5000)
            db = client[self.db_name]
            collection = db[collection_name]
            client.server_info()
            
            inserted_count = 0
            updated_count = 0
            price_changes_count = 0
            current_time_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            for item in data:
                existing_item = collection.find_one({"url": item["url"]})
                
                if existing_item:
                    old_price = existing_item.get("cleaned_price", 0)
                    new_price = item.get("cleaned_price", 0)
                    
                    update_data = {
                        "title": item["title"],
                        "raw_price": item["raw_price"],
                        "cleaned_price": new_price,
                        "last_checked": current_time_str,
                        "source": self.site_name,
                        "product_id": item.get("product_id")
                    }
                    
                    if old_price != new_price and new_price > 0:
                        price_history_entry = {
                            "price": old_price,
                            "date": existing_item.get("last_checked", current_time_str)
                        }
                        collection.update_one(
                            {"url": item["url"]},
                            {
                                "$set": update_data,
                                "$push": {"price_history": price_history_entry}
                            }
                        )
                        price_changes_count += 1
                        logger.info(f"تغییر قیمت رصد شد: '{item['title'][:40]}' -> از {old_price:,} به {new_price:,}")
                    else:
                        collection.update_one(
                            {"url": item["url"]},
                            {"$set": update_data}
                        )
                        updated_count += 1
                else:
                    new_item = {
                        "title": item["title"],
                        "raw_price": item["raw_price"],
                        "cleaned_price": item["cleaned_price"],
                        "url": item["url"],
                        "product_id": item.get("product_id"),
                        "source": self.site_name,
                        "query": item.get("query", ""),
                        "last_checked": current_time_str,
                        "price_history": [],
                        "created_at": current_time_str
                    }
                    
                    collection.insert_one(new_item)
                    inserted_count += 1
            
            logger.info(f"پایش تفاضلی دیتابیس پایان یافت. [جدید: {inserted_count}] [بروزرسانی: {updated_count}] [تغییر قیمت: {price_changes_count}]")
            client.close()
            
        except Exception as e:
            logger.error(f"خطا در پایش تفاضلی MongoDB: {e}")

    def scrape_products(self, query: str, max_results: int = 500) -> list:
        """
        جستجوی داینامیک و هوشمند محصولات تا زمان دریافت سقف کالاها یا اتمام نتایج کلمه کلیدی
        """
        extracted_data = []
        logger.info(f"درخواست جستجو به API دسکتاپ ترب برای عبارت: '{query}' (سقف درخواستی: {max_results} کالا)")
        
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
        
        encoded_query = urllib.parse.quote(query)
        page = 0
        total_available = None
        
        while True:
            api_url = (
                f"https://api.torob.com/v4/base-product/search/?"
                f"page={page}&"
                f"sort=popularity&"
                f"size=24&"
                f"query={encoded_query}&"
                f"_search_landing=header&"
                f"q={encoded_query}&"
                f"source=next_desktop"
            )
            
            logger.info(f"فراخوانی صفحه {page + 1} از API اصلی دسکتاپ...")
            
            try:
                req = urllib.request.Request(api_url, headers=headers)
                with urllib.request.urlopen(req, timeout=15) as response:
                    if response.status == 200:
                        response_data = json.loads(response.read().decode('utf-8'))
                        
                        # استخراج تعداد کل کارهای موجود در موتور ترب برای این عبارت در صفحه اول
                        if total_available is None:
                            total_available = response_data.get("count", 0)
                            logger.info(f"تعداد کل محصولات موجود در ترب برای این عبارت: {total_available:,} کالا")
                            if total_available == 0:
                                break
                        
                        results = response_data.get("results", [])
                        if not results:
                            logger.info("صفحات نتایج به پایان رسید.")
                            break
                            
                        logger.info(f"تعداد {len(results)} کالا از صفحه {page + 1} دریافت شد.")
                        
                        for item in results:
                            # اگر تعداد کارهای استخراج شده به سقف کاربر رسید متوقف شو
                            if len(extracted_data) >= max_results:
                                logger.info(f"سقف تعداد کارهای درخواستی ({max_results}) تکمیل گردید.")
                                break
                                
                            title = item.get("name1") or item.get("name2")
                            if not title:
                                continue
                                
                            raw_price_val = item.get("price")
                            cleaned_price = self.clean_price(raw_price_val)
                            
                            if cleaned_price == 0:
                                continue
                                
                            raw_price = f"{cleaned_price:,} تومان"
                            
                            product_id = item.get("random_key")
                            if not product_id:
                                continue
                                
                            absolute_path = item.get("web_client_absolute_url")
                            if absolute_path:
                                full_url = f"https://torob.com{absolute_path}"
                            else:
                                full_url = f"https://torob.com/p/{product_id}/"
                            
                            extracted_data.append({
                                "title": title,
                                "raw_price": raw_price,
                                "cleaned_price": cleaned_price,
                                "url": full_url,
                                "product_id": product_id,
                                "query": query.strip().lower()
                            })
                            
                        # بررسی شرط پایان بر اساس سقف درخواستی کاربر
                        if len(extracted_data) >= max_results:
                            break
                            
                        # بررسی شرط پایان بر اساس تعداد کل موجود در ترب
                        if len(extracted_data) >= total_available:
                            logger.info("تمامی کارهای موجود برای این عبارت با موفقیت پایش شد.")
                            break
                            
                        page += 1
                    else:
                        logger.error(f"خطای ارتباط با سرور ترب: کد وضعیت {response.status}")
                        break
                        
            except Exception as e:
                logger.error(f"خطا در فراخوانی وب‌سرویس اصلی ترب در صفحه {page + 1}: {e}")
                break
                
        # ذخیره خروجی‌ها
        if extracted_data:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # ذخیره فایل JSON محلی
            json_file = os.path.join(self.output_dir, f"torob_search_{timestamp}.json")
            with open(json_file, "w", encoding="utf-8") as f:
                json.dump(extracted_data, f, ensure_ascii=False, indent=2)
            logger.info(f"نتایج نهایی جستجوی ترب ({len(extracted_data)} محصول) ذخیره شد: {json_file}")
            
            # ذخیره فایل CSV به کمک Pandas (در صورت وجود)
            try:
                import pandas as pd
                df = pd.DataFrame(extracted_data)
                csv_file = os.path.join(self.output_dir, f"torob_search_{timestamp}.csv")
                df.to_csv(csv_file, index=False, encoding="utf-8-sig")
                logger.info(f"خروجی فایل CSV ثبت شد: {csv_file}")
            except ImportError:
                pass
            
            # ذخیره تغییرات به صورت تفاضلی در پایگاه داده
            self.save_to_mongodb(extracted_data, "torob_search_results")
        else:
            logger.warning("پاسخ وب‌سرویس ترب خالی بود.")
            
        return extracted_data


if __name__ == "__main__":
    # تعریف پیش‌فرض کلمات کلیدی برای پایش انبوه
    queries_to_crawl = ["لنت جلو پراید", "میز تلویزیون", "مانیتور سامسونگ"]
    
    # دریافت عبارت تکی از آرگومان ترمینال در صورت وجود
    if len(sys.argv) > 1:
        queries_to_crawl = [" ".join(sys.argv[1:])]
        
    scraper = TorobSearchScraper()
    
    for idx, single_query in enumerate(queries_to_crawl, 1):
        print(f"\n({idx}/{len(queries_to_crawl)}) شروع پایش کلمه: {single_query}")
        # پایش داینامیک تا سقف ۵۰۰ محصول برای هر کلمه کلیدی
        results = scraper.scrape_products(single_query, max_results=500)
        print(f"نتیجه: {len(results)} محصول با موفقیت ذخیره شد.")