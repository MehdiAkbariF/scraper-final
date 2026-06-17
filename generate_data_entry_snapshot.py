"""
Data Entry Module Snapshot Generator - Standard Library Only.
Gathers all Next.js/React code for the data-entry module into a single file.
"""

import os
from pathlib import Path

# آدرس دقیق پوشه ماژول دیتا اینتری در ادمین پنل شما
TARGET_DIR = r"c:\Users\Raven\yadakchi-admin\yadakchi-admin-panel\packages\yadakchi-admin\src\app\data-entry"

# نام فایل خروجی نهایی
OUTPUT_FILE_NAME = "data_entry_snapshot.txt"

# فرمت‌های متنی فرانت‌اند که باید استخراج شوند
INCLUDE_EXTENSIONS = {'.ts', '.tsx', '.js', '.jsx', '.json', '.css'}


def generate_tree_string(path: Path, prefix: str = "") -> str:
    """تولید متنی ساختار درختی پوشه ماژول دیتا اینتری"""
    lines = []
    if not path.exists():
        return "[Error: Path does not exist]"
        
    items = sorted(list(path.iterdir()), key=lambda x: (not x.is_dir(), x.name.lower()))
    
    for i, item in enumerate(items):
        is_last = i == len(items) - 1
        connector = "└── " if is_last else "├── "
        
        if item.is_dir():
            lines.append(f"{prefix}{connector}{item.name}/")
            new_prefix = prefix + ("    " if is_last else "│   ")
            lines.append(generate_tree_string(item, new_prefix))
        else:
            if item.suffix in INCLUDE_EXTENSIONS:
                size_kb = item.stat().st_size / 1024
                lines.append(f"{prefix}{connector}{item.name} ({size_kb:.1f} KB)")
                
    return "\n".join([line for line in lines if line])


def gather_file_contents(root_path: Path, output_file):
    """جمع‌آوری و قالب‌بندی کدهای درون ماژول دیتا اینتری"""
    for root, dirs, files in os.walk(root_path):
        for file in sorted(files):
            file_path = Path(root) / file
            if file_path.suffix in INCLUDE_EXTENSIONS:
                relative_path = file_path.relative_to(root_path)
                output_file.write(f"\n\n{'='*80}\n")
                output_file.write(f"### File: `data-entry/{relative_path}`\n")
                output_file.write(f"{'='*80}\n\n")
                
                # تعیین زبان سینتکس هایلایت
                lang = "tsx" if file_path.suffix in [".tsx", ".jsx"] else "typescript" if file_path.suffix in [".ts", ".js"] else "css"
                output_file.write(f"```{lang}\n")
                
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        output_file.write(f.read())
                except Exception as e:
                    output_file.write(f"[Error reading file: {e}]")
                    
                output_file.write("\n```\n")


def main():
    target_path = Path(TARGET_DIR)
    # ذخیره فایل خروجی در پوشه جاری اجرا
    output_path = Path(os.getcwd()) / OUTPUT_FILE_NAME
    
    if not target_path.exists():
        print(f"❌ خطا: آدرس هدف پیدا نشد. لطفاً آدرس TARGET_DIR را در کد بررسی کنید:\n{TARGET_DIR}")
        return
        
    print(f"📁 شروع اسکن دایرکتوری فرانت‌اند: {target_path}")
    
    with open(output_path, "w", encoding="utf-8") as out:
        out.write("# Yadakchi Admin Panel - Data Entry Module Snapshot\n\n")
        
        out.write("## 1. Directory Tree\n")
        out.write("```text\n")
        out.write("data-entry/\n")
        out.write(generate_tree_string(target_path, "  "))
        out.write("\n```\n")
        
        out.write("\n## 2. Source Code Contents\n")
        gather_file_contents(target_path, out)
        
    print(f"✅ با موفقیت ذخیره شد: {output_path}")
    print("📝 می‌توانید محتوای فایل تولید شده 'data_entry_snapshot.txt' را برای من بفرستید.")


if __name__ == "__main__":
    main()