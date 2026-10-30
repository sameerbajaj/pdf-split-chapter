import os
import sys
import re
import shlex
from pathlib import Path
from pypdf import PdfReader, PdfWriter

def sanitize_filename(name):
    """Sanitize the string to be safe for filenames."""
    # Remove invalid characters and replace spaces with underscores
    return re.sub(r'[<>:"/\\|?*]', '', name).strip().replace(' ', '_')

def get_abbreviation(name):
    """Generate a simple abbreviation from a filename."""
    # Remove extension
    stem = Path(name).stem
    # Split by common separators
    parts = re.split(r'[_\- \.]+', stem)
    # Take first letter of each part, up to 5 chars, or just the first 10 chars of stem if not separable
    abbr = "".join([p[0] for p in parts if p]).upper()
    if len(abbr) < 2:
        return stem[:10]
    return abbr[:10]

def preview_outline(outline, reader, level=0):
    """Recursively print the outline to show structure."""
    if not outline:
        return

    for item in outline:
        if isinstance(item, list):
            preview_outline(item, reader, level + 1)
        else:
            try:
                page_num = reader.get_destination_page_number(item)
                indent = "  " * level
                print(f"{indent}- {item.title} (Page {page_num + 1})")
            except Exception:
                continue

def get_bookmarks_for_mode(outline, reader, mode="all"):
    """
    Extracts bookmarks based on the selected mode.
    mode="all": Recursive (Parents + Children)
    mode="parent": Top-level items only
    """
    bookmarks = []

    if mode == "parent":
        # In pypdf, reader.outline is a list.
        # It contains Destination objects and lists (which are children of the preceding Destination).
        # For parent mode, we iterate the top list and only pick Destination objects.
        for item in outline:
            if not isinstance(item, list):
                try:
                    page_number = reader.get_destination_page_number(item)
                    if page_number is not None:
                        bookmarks.append((item.title, page_number))
                except Exception:
                    continue
    else:
        # Recursive extraction for "all"
        def _extract_recursive(items):
            for item in items:
                if isinstance(item, list):
                    _extract_recursive(item)
                else:
                    try:
                        page_number = reader.get_destination_page_number(item)
                        if page_number is not None:
                            bookmarks.append((item.title, page_number))
                    except Exception:
                        continue
        _extract_recursive(outline)
    
    return bookmarks

def split_pdf_by_bookmarks(pdf_path, mode=None):
    """
    mode: 'parent', 'all', or None (interactive ask)
    """
    pdf_path = Path(pdf_path).resolve()
    if not pdf_path.exists():
        print(f"Error: File not found at {pdf_path}")
        return

    try:
        reader = PdfReader(str(pdf_path))
    except Exception as e:
        print(f"Error reading PDF: {e}")
        return

    # Check for outline
    try:
        outline = reader.outline
    except AttributeError:
        print("This PDF does not appear to have an outline/bookmarks.")
        return

    if not outline:
        print("No bookmarks found in this PDF.")
        return

    # --- Interactive Preview & Mode Selection ---
    if mode is None:
        print("\n--- PDF Bookmark Preview ---")
        preview_outline(outline, reader)
        print("----------------------------\n")
        
        while True:
            choice = input("How would you like to split?\n1. Split by Parent chapters only (Top level)\n2. Split by All bookmarks (Parents & Children)\nEnter 1 or 2: ").strip()
            if choice == "1":
                mode = "parent"
                break
            elif choice == "2":
                mode = "all"
                break
            else:
                print("Invalid choice. Please enter 1 or 2.")

    print(f"\nProceeding with mode: {mode.upper()}")

    # Extract bookmarks based on mode
    bookmarks = get_bookmarks_for_mode(outline, reader, mode)

    # Sort bookmarks by page number
    bookmarks.sort(key=lambda x: x[1])

    if not bookmarks:
        print("Could not extract valid page numbers from bookmarks.")
        return

    print(f"Found {len(bookmarks)} split points.")

    # Create output directory
    abbr = get_abbreviation(pdf_path.name)
    output_dir_name = f"chapter_split_{abbr}"
    output_dir = pdf_path.parent / output_dir_name
    output_dir.mkdir(exist_ok=True)
    print(f"Output directory: {output_dir}")

    total_pages = len(reader.pages)
    
    for i, (title, start_page) in enumerate(bookmarks):
        # Determine end page
        if i + 1 < len(bookmarks):
            end_page = bookmarks[i+1][1]
        else:
            end_page = total_pages

        # If a bookmark starts on same page as next one, range is 0. 
        # In 'parent' mode, this shouldn't happen often unless parents share a page.
        if end_page <= start_page:
            continue

        writer = PdfWriter()
        for page_num in range(start_page, end_page):
            writer.add_page(reader.pages[page_num])

        safe_title = sanitize_filename(title)
        # Add index to keep order
        out_filename = f"{i+1:02d}_{safe_title}.pdf"
        out_path = output_dir / out_filename

        with open(out_path, "wb") as f:
            writer.write(f)
        
        print(f"Saved: {out_filename} (Pages {start_page+1}-{end_page})")

    print("\nSplitting complete!")


def main():
    print("PDF Chapter Splitter")
    print("--------------------")
    file_path_input = input("Please drag and drop the PDF file here (or type the path): ").strip()
    
    # Use shlex to parse shell-style arguments (handles quotes and standard escaping)
    try:
        parts = shlex.split(file_path_input)
        if not parts:
            print("No file path provided.")
            return
        file_path_str = parts[0]
    except ValueError as e:
        print(f"Warning: parsing input failed ({e}), attempting simple cleanup...")
        file_path_str = file_path_input.replace('"', '').replace("'", "")

    # Check if file exists as-is from shlex
    path_obj = Path(file_path_str)
    
    if not path_obj.exists():
        # Fallback for paths with escaped characters that shlex preserved
        cleaned_path = file_path_str.replace(r'\ ', ' ').replace(r'\(', '(').replace(r'\)', ')')
        if Path(cleaned_path).exists():
            file_path_str = cleaned_path
        
    split_pdf_by_bookmarks(file_path_str)