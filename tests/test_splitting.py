import os
import shutil
from pathlib import Path
from reportlab.pdfgen import canvas
from pdf_split_chapter.main import split_pdf_by_bookmarks

def create_test_pdf(filename):
    """Creates a dummy PDF with 10 pages and bookmarks."""
    c = canvas.Canvas(filename)
    
    # Page 1 - Chapter 1
    c.drawString(100, 700, "Content for Chapter 1")
    # key, text
    c.bookmarkPage("ch1")
    c.addOutlineEntry("Chapter 1", "ch1")
    c.showPage()
    
    # Page 2 - Chapter 1 continued
    c.drawString(100, 700, "More content for Chapter 1")
    c.showPage()
    
    # Page 3 - Chapter 2
    c.drawString(100, 700, "Content for Chapter 2")
    c.bookmarkPage("ch2")
    c.addOutlineEntry("Chapter 2", "ch2")
    c.showPage()
    
    # Page 4 - Chapter 3
    c.drawString(100, 700, "Content for Chapter 3")
    c.bookmarkPage("ch3")
    c.addOutlineEntry("Chapter 3", "ch3")
    c.showPage()

    c.save()

def test_splitting():
    test_pdf_name = "Test_Book_Example.pdf"
    
    # Clean up previous run
    if os.path.exists(test_pdf_name):
        os.remove(test_pdf_name)
    
    # Create dummy PDF
    print(f"Creating dummy PDF: {test_pdf_name}")
    create_test_pdf(test_pdf_name)
    
    # Run the splitter
    print("Running splitter...")
    split_pdf_by_bookmarks(test_pdf_name)
    
    # Verify output
    expected_dir = Path(f"chapter_split_TBE") # TBE from Test_Book_Example
    
    if not expected_dir.exists():
        print(f"FAILED: Output directory {expected_dir} was not created.")
        exit(1)
        
    files = sorted(list(expected_dir.glob("*.pdf")))
    print(f"Generated files: {[f.name for f in files]}")
    
    # We expect 3 chapters
    # Chapter 1: Pages 1-2 (2 pages)
    # Chapter 2: Page 3 (1 page)
    # Chapter 3: Page 4 (1 page)
    
    if len(files) != 3:
        print(f"FAILED: Expected 3 files, got {len(files)}")
        exit(1)

    expected_names = ["01_Chapter_1.pdf", "02_Chapter_2.pdf", "03_Chapter_3.pdf"]
    for i, f in enumerate(files):
        if f.name != expected_names[i]:
            print(f"WARNING: File name mismatch. Got {f.name}, expected {expected_names[i]}")

    print("SUCCESS: PDF split verification passed.")
    
    # Cleanup
    # shutil.rmtree(expected_dir)
    # os.remove(test_pdf_name)

if __name__ == "__main__":
    test_splitting()
