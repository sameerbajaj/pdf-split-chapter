import os
import sys
import re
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

def split_pdf_by_bookmarks(pdf_path):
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

    # Create output directory
    abbr = get_abbreviation(pdf_path.name)
    output_dir_name = f"chapter_split_{abbr}"
    output_dir = pdf_path.parent / output_dir_name
    output_dir.mkdir(exist_ok=True)
    print(f"Created output directory: {output_dir}")

    # Process outline
    # We need to flatten the outline to get a linear sequence of start pages
    # pypdf outline can contain nested lists. For this utility, we'll focus on top-level or flattened linear split.
    
    bookmarks = []

    def _extract_bookmarks(items):
        for item in items:
            if isinstance(item, list):
                _extract_bookmarks(item)
            else:
                try:
                    # pypdf Destination object has /Title and /Page
                    page_number = reader.get_destination_page_number(item)
                    if page_number is not None:
                        bookmarks.append((item.title, page_number))
                except Exception:
                    # Sometimes items are invalid or point to external links
                    continue

    _extract_bookmarks(outline)

    # Sort bookmarks by page number
    bookmarks.sort(key=lambda x: x[1])

    # Filter out duplicates (same page) if any, keeping the first title usually, 
    # but sometimes multiple chapters start on same page? Let's keep them distinct if titles differ?
    # For splitting, we usually want distinct page ranges.
    # If multiple bookmarks point to same page, it's ambiguous. We will just take the unique start pages.
    # However, user wants "split according to TOC".
    
    if not bookmarks:
        print("Could not extract valid page numbers from bookmarks.")
        return

    print(f"Found {len(bookmarks)} bookmarks.")

    total_pages = len(reader.pages)
    
    for i, (title, start_page) in enumerate(bookmarks):
        # Determine end page
        if i + 1 < len(bookmarks):
            end_page = bookmarks[i+1][1]
        else:
            end_page = total_pages

        # If a bookmark starts on same page as next one (e.g. sub-chapter), 
        # the range is 0. We skip empty ranges or just extract that single page?
        # Let's assume user wants content.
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
    print(f"Output folder: {output_dir}")


import shlex

def main():
    print("PDF Chapter Splitter")
    print("--------------------")
    file_path_input = input("Please drag and drop the PDF file here (or type the path): ").strip()
    
    # Use shlex to parse shell-style arguments (handles quotes and standard escaping)
    try:
        # split returns a list of arguments; we expect just one file path.
        # This handles cases like: /path/to/file\ name.pdf or "/path/to/file name.pdf"
        parts = shlex.split(file_path_input)
        if not parts:
            print("No file path provided.")
            return
        file_path_str = parts[0]
    except ValueError as e:
        # Fallback for simple quote stripping if shlex fails (e.g. mismatched quotes)
        print(f"Warning: parsing input failed ({e}), attempting simple cleanup...")
        file_path_str = file_path_input.replace('"', '').replace("'", "")

    # Check if file exists as-is from shlex
    path_obj = Path(file_path_str)
    
    # Logic to handle "double escaping" where terminal adds quotes AND backslashes
    # e.g. "path/to/file\ name.pdf" -> shlex keeps backslash -> path/to/file\ name.pdf
    # But filesystem wants: path/to/file name.pdf
    if not path_obj.exists():
        # Try removing backslashes used for escaping spaces/parens that might have been preserved
        # This is a heuristic: if strict path doesn't exist, try unescaping common shell chars
        cleaned_path = file_path_str.replace(r'\ ', ' ').replace(r'\(', '(').replace(r'\)', ')')
        if Path(cleaned_path).exists():
            file_path_str = cleaned_path
        
    split_pdf_by_bookmarks(file_path_str)

if __name__ == "__main__":
    main()
