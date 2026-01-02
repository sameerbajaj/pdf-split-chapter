import os
import shutil
from pathlib import Path
from reportlab.pdfgen import canvas
# We will import the main module inside the test to allow reloading/updating
from pdf_split_chapter.main import split_pdf_by_bookmarks, get_bookmarks_for_mode

def create_nested_test_pdf(filename):
    """Creates a dummy PDF with nested bookmarks (Parent -> Child)."""
    c = canvas.Canvas(filename)
    
    # Page 1 - Chapter 1 (Parent)
    c.drawString(100, 700, "Content for Chapter 1 (Parent)")
    key_ch1 = c.bookmarkPage("ch1")
    c.addOutlineEntry("Chapter 1", "ch1")
    c.showPage()
    
    # Page 2 - Section 1.1 (Child)
    c.drawString(100, 700, "Content for Section 1.1 (Child)")
    key_ch1_1 = c.bookmarkPage("ch1_1")
    # Nest under Chapter 1 (level 1) - reportlab handles nesting by 'level' param in addOutlineEntry?
    # Actually reportlab addOutlineEntry(title, key, level=0, closed=None)
    # 0 is top level. 1 is child.
    c.addOutlineEntry("Section 1.1", "ch1_1", level=1)
    c.showPage()
    
    # Page 3 - Chapter 2 (Parent)
    c.drawString(100, 700, "Content for Chapter 2")
    c.bookmarkPage("ch2")
    c.addOutlineEntry("Chapter 2", "ch2", level=0)
    c.showPage()

    c.save()

def test_nested_splitting():
    test_pdf_name = "Test_Nested_Book.pdf"
    
    # Clean up previous run
    if os.path.exists(test_pdf_name):
        os.remove(test_pdf_name)
    
    print(f"Creating dummy PDF with nested bookmarks: {test_pdf_name}")
    create_nested_test_pdf(test_pdf_name)
    
    # --- Test Case 1: Parent Only ---
    print("\n--- Testing Parent Only Mode ---")
    # We need to simulate the user choice. Since we can't easily mock input in this simple script 
    # without changing main, we will test the logic function directly if possible, 
    # or rely on main exposing a 'mode' param (which I will add).
    
    # I'll modify split_pdf_by_bookmarks to accept a 'mode' argument.
    split_pdf_by_bookmarks(test_pdf_name, mode="parent")
    
    expected_dir_parent = Path(f"chapter_split_TNB_parent") # I'll need to adjust output dir naming to avoid collision or clean up
    # actually current code uses "chapter_split_{abbr}". It overwrites or merges.
    # To differentiate for this test, I might rely on manual inspection or check file counts.
    # Let's assume the script will handle output dir cleanly or I clean it.
    
    expected_dir = Path("chapter_split_TNB")
    if expected_dir.exists():
        shutil.rmtree(expected_dir)
        
    split_pdf_by_bookmarks(test_pdf_name, mode="parent")
    
    files = sorted(list(expected_dir.glob("*.pdf")))
    print(f"Parent Mode Generated files: {[f.name for f in files]}")
    
    # Expectation: 
    # 1. Chapter 1 (Pages 1-2, includes Sec 1.1)
    # 2. Chapter 2 (Page 3)
    # Total 2 files.
    
    if len(files) != 2:
        print(f"FAILED (Parent Mode): Expected 2 files, got {len(files)}")
        # exit(1) 
    else:
        print("SUCCESS (Parent Mode)")

    # Cleanup for next test
    shutil.rmtree(expected_dir)

    # --- Test Case 2: All (Child) Mode ---
    print("\n--- Testing All Mode ---")
    split_pdf_by_bookmarks(test_pdf_name, mode="all")
    
    files = sorted(list(expected_dir.glob("*.pdf")))
    print(f"All Mode Generated files: {[f.name for f in files]}")
    
    # Expectation:
    # 1. Chapter 1 (Page 1)
    # 2. Section 1.1 (Page 2)
    # 3. Chapter 2 (Page 3)
    # Total 3 files.
    
    if len(files) != 3:
        print(f"FAILED (All Mode): Expected 3 files, got {len(files)}")
        # exit(1)
    else:
         print("SUCCESS (All Mode)")

    # Cleanup
    # shutil.rmtree(expected_dir)
    # os.remove(test_pdf_name)

if __name__ == "__main__":
    test_nested_splitting()
