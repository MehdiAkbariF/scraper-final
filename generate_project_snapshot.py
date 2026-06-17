"""
Project Snapshot Generator - Standard Library Only.
Generates a complete directory tree and gathers all file contents into a single file
to be used as a context prompt for development.
"""

from datetime import datetime
import os
from pathlib import Path

# دایرکتوری‌ها و فایل‌هایی که باید نادیده گرفته شوند تا فایل نهایی سبک باشد
EXCLUDE_DIRS = {
    '.git', '__pycache__', 'venv', 'env', '.env', 
    'node_modules', '.idea', '.vscode', '.pytest_cache',
    'output', 'logs', 'screenshots'
}

EXCLUDE_FILES = {
    '.DS_Store', 'Thumbs.db', 'project_snapshot.txt', 
    'generate_project_snapshot.py', 'project_prompt.txt',
    'project_tree.json'
}

# پسوندهای متنی مجاز برای استخراج محتوا
INCLUDE_EXTENSIONS = {
    '.py', '.txt', '.json', '.yaml', '.yml', 
    '.toml', '.md', '.requirements'
}


def generate_tree_string(path: Path, prefix: str = "") -> str:
    """تولید ساختار درختی دایرکتوری‌ها به صورت متنی"""
    lines = []
    items = sorted(
        [x for x in path.iterdir() if x.name not in EXCLUDE_DIRS and x.name not in EXCLUDE_FILES],
        key=lambda x: (not x.is_dir(), x.name.lower())
    )
    
    for i, item in enumerate(items):
        is_last = i == len(items) - 1
        connector = "└── " if is_last else "├── "
        
        if item.is_dir():
            lines.append(f"{prefix}{connector}{item.name}/")
            new_prefix = prefix + ("    " if is_last else "│   ")
            lines.append(generate_tree_string(item, new_prefix))
        else:
            if item.suffix in INCLUDE_EXTENSIONS or '.' not in item.name:
                size_kb = item.stat().st_size / 1024
                lines.append(f"{prefix}{connector}{item.name} ({size_kb:.1f} KB)")
                
    return "\n".join([line for line in lines if line])


def gather_file_contents(root_path: Path, output_file):
    """خواندن محتوای تمام فایل‌های مجاز و نوشتن آن‌ها در فایل نهایی"""
    for root, dirs, files in os.walk(root_path):
        # فیلتر کردن پوشه‌های نادیده گرفته شده به صورت داینامیک
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
        
        for file in sorted(files):
            if file in EXCLUDE_FILES:
                continue
                
            file_path = Path(root) / file
            if file_path.suffix in INCLUDE_EXTENSIONS or '.' not in file:
                relative_path = file_path.relative_to(root_path)
                output_file.write(f"\n\n{'='*80}\n")
                output_file.write(f"### File: `{relative_path}`\n")
                output_file.write(f"{'='*80}\n\n")
                
                # تشخیص زبان برای نمایش زیباتر در Markdown
                lang = "python" if file_path.suffix == ".py" else "json" if file_path.suffix == ".json" else "text"
                output_file.write(f"```{lang}\n")
                
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        output_file.write(f.read())
                except UnicodeDecodeError:
                    output_file.write(f"[Binary/Non-UTF8 File - Size: {file_path.stat().st_size} bytes]")
                except Exception as e:
                    output_file.write(f"[Error reading file: {e}]")
                    
                output_file.write("\n```\n")


def main():
    project_root = Path(os.getcwd())
    output_path = project_root / "project_snapshot.txt"
    
    print(f"📁 شروع اسکن پروژه در مسیر: {project_root}")
    print("⏳ در حال تولید نقشه درختی و جمع‌آوری کدها...")
    
    with open(output_path, "w", encoding="utf-8") as out:
        out.write("# Project: Digikala & Torob Scraper Workspace Snapshot\n")
        out.write(f"Generated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        
        out.write("## 1. Directory Structure\n")
        out.write("```text\n")
        out.write(f"{project_root.name}/\n")
        out.write(generate_tree_string(project_root, "  "))
        out.write("\n```\n\n")
        
        out.write("## 2. File Contents\n")
        gather_file_contents(project_root, out)
        
    print(f"✅ با موفقیت ذخیره شد: {output_path}")
    print("📝 حالا می‌توانید محتوای فایل 'project_snapshot.txt' را برای من بفرستید.")


if __name__ == "__main__":
    main()