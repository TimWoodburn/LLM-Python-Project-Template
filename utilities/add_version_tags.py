import os
import re
import argparse
import json
from datetime import datetime
from pathlib import Path

# Configuration
PROJECT_ROOT = Path(__file__).parent.parent
DOCS_DIR = PROJECT_ROOT / "docs"
PACKAGE_JSON = PROJECT_ROOT / "package.json"

BREADCRUMB_PATTERN = re.compile(r"^\[Code Weaver\].*? > ")
VERSION_TAG_PATTERN = re.compile(r"^> \*Version: (.*?) \| Last Updated: (.*?)\*$")

def get_current_version():
    # Try git first
    try:
        import subprocess
        # Get latest tag
        result = subprocess.run(
            ["git", "describe", "--tags", "--abbrev=0"], 
            capture_output=True, 
            text=True, 
            check=True
        )
        tag = result.stdout.strip()
        # Remove 'v' prefix if present for clean version number, or keep it? 
        # The script seems to use the raw string.
        # But usually we want just the number. Let's keep it as is if it's a version string.
        if tag.startswith("v"):
            return tag[1:]
        return tag
    except Exception:
        # Fallback to package.json
        try:
            with open(PACKAGE_JSON, 'r') as f:
                data = json.load(f)
                return data.get("version", "0.0.0")
        except Exception:
            return "0.0.0"

def process_file(file_path: Path, version: str, date_str: str, check_only: bool = False) -> bool:
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
    except Exception as e:
        print(f"Error reading {file_path}: {e}")
        return False

    if not lines:
        return False

    # Check for breadcrumb on line 1 (index 0)
    has_breadcrumb = False
    breadcrumb_idx = -1
    for i in range(min(3, len(lines))):
        if BREADCRUMB_PATTERN.match(lines[i]):
            has_breadcrumb = True
            breadcrumb_idx = i
            break
            
    if not has_breadcrumb:
        # Skip files without breadcrumbs (e.g. README, or index pages might differ)
        return False

    # Construct the tag line
    tag_line = f"> *Version: {version} | Last Updated: {date_str}*\n"
    
    # Check if the next line is a version tag
    insert_idx = breadcrumb_idx + 1
    
    # Check if file has enough lines
    if len(lines) > insert_idx:
        # Check if empty line follows breadcrumb, if so, look at next
        if lines[insert_idx].strip() == "":
             insert_idx += 1
        
        if insert_idx < len(lines):
             match = VERSION_TAG_PATTERN.match(lines[insert_idx].strip())
             if match:
                 # Update existing tag
                 current_version, current_date = match.groups()
                 if current_version == version and current_date == date_str:
                     return False # No change needed
                 
                 lines[insert_idx] = tag_line
                 if not check_only:
                     with open(file_path, 'w', encoding='utf-8') as f:
                         f.writelines(lines)
                     print(f"Updated {file_path.relative_to(PROJECT_ROOT)}")
                 return True

    # Insert new tag
    # Ensure there is an empty line before and after if needed, 
    # but usually breadcrumb -> newline -> tag -> newline -> Title is good.
    # Current Common Pattern: Breadcrumb \n \n # Title
    # New Pattern: Breadcrumb \n > Version... \n \n # Title
    
    new_lines = lines[:breadcrumb_idx+1]
    
    # If immediately following is not empty, add one? 
    # Let's just enforce: Breadcrumb \n Tag \n
    
    if lines[breadcrumb_idx].strip() != "":
         # Ensure newline after breadcrumb? usually it has one.
         pass
         
    new_lines.append(tag_line)
    new_lines.append("\n") # Ensure spacing after tag
    
    # valid_content_start tells us where to append the rest
    # If we found an existing tag we would have replaced it. 
    # Here we are inserting.
    # But wait, we need to be careful not to duplicate if we missed the regex match?
    # No, we checked specific lines.
    
    # However, if there was blank lines between breadcrumb and title, simply inserting might add too many blank lines.
    # Let's clean up leading blank lines from the remainder
    remainder = lines[breadcrumb_idx+1:]
    while remainder and remainder[0].strip() == "":
        remainder.pop(0)
        
    final_lines = new_lines + remainder
    
    if not check_only:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.writelines(final_lines)
        print(f"Tagged {file_path.relative_to(PROJECT_ROOT)}")
        
    return True

def main():
    parser = argparse.ArgumentParser(description="Add Version/Date tags to documentation.")
    parser.add_argument("--version", help="Override version string (defaults to package.json)")
    parser.add_argument("--date", help="Override date string (defaults to today YYYY-MM-DD)")
    parser.add_argument("--check", action="store_true", help="Only check for updates, don't write")
    
    args = parser.parse_args()
    
    ver = args.version or get_current_version()
    date_str = args.date or datetime.now().strftime("%Y-%m-%d")
    
    print(f"Applying Version: {ver} | Date: {date_str}")
    
    count = 0
    for doc in DOCS_DIR.rglob("*.md"):
        if process_file(doc, ver, date_str, args.check):
            count += 1
            
    print(f"Processed {count} files.")

if __name__ == "__main__":
    main()
