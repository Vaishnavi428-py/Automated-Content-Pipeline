import argparse
import os
import re
# NEW IMPORTS FOR WEB REQUESTS AND IMAGE HANDLING
import requests
from io import BytesIO 
import pdfplumber
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
# from PIL import Image, ImageDraw, ImageFont # No longer needed for drawing
import shutil 

# --- Configuration and Setup ---
OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Define aesthetic constants for the automated design
DARK_THEME_BG = RGBColor(18, 26, 48)
ACCENT_COLOR = RGBColor(255, 204, 0)
MAIN_TEXT_COLOR = RGBColor(255, 255, 255)

# Define Pagination Limit
MAX_BULLETS_PER_SLIDE = 3

# --- 🎯 NEW: API & LLM INTEGRATION CONFIGURATION ---
# >>> IMPORTANT: YOU MUST REPLACE THESE PLACEHOLDERS WITH YOUR ACTUAL KEYS <<<
GOOGLE_API_KEY = "AIzaSyCpGL6hkUAb4V-yrEoeL9ZX6s0W0L-Y4Bo" # Get this from Google Cloud Console
CUSTOM_SEARCH_ENGINE_ID = "63b26d125f6374e95"  # Get this when setting up Google Custom Search

# --- 🎯 NEW: LLM/API Image Sourcing Function ---

def llm_find_and_download_image(slide_topic, slide_number):
    """
    1. Queries the Google Custom Search API for a relevant image URL.
    2. Downloads the image and saves it locally as a high-quality JPEG.
    """
    if not GOOGLE_API_KEY or not CUSTOM_SEARCH_ENGINE_ID:
        print("   -> [API ERROR] API Key or CSE ID is missing. Skipping external image search.")
        return None

    # Construct the search query
    search_term = f"Educational image of {slide_topic.split('...')[0]}"
    
    # Google Custom Search API Endpoint
    url = "https://www.googleapis.com/customsearch/v1"
    
    params = {
        'key': GOOGLE_API_KEY,
        'cx': CUSTOM_SEARCH_ENGINE_ID,
        'q': search_term,
        'searchType': 'image', # Crucial for image search
        'num': 1, # Get only the top result
        'imgSize': 'large' # Prefer large images
    }

    try:
        print(f"   -> [LLM/API] Searching for image: '{search_term}'...")
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status() # Raises HTTPError for bad responses (4xx or 5xx)
        data = response.json()

        # Check for results and get the image URL
        if 'items' in data and len(data['items']) > 0:
            image_url = data['items'][0].get('link')
            
            if image_url:
                print(f"   -> [API] Found URL: {image_url[:50]}...")
                
                # --- Download the Image ---
                image_filename = os.path.join(OUTPUT_DIR, f"web_image_{slide_number}.jpg")
                absolute_path = os.path.abspath(image_filename)

                img_response = requests.get(image_url, timeout=10)
                img_response.raise_for_status()
                
                # Use PIL to verify and save the image as a reliable JPEG
                from PIL import Image 
                img = Image.open(BytesIO(img_response.content))
                
                # Convert to RGB before saving as JPEG to prevent color space errors
                if img.mode not in ('RGB', 'L'):
                    img = img.convert('RGB')
                    
                img.save(absolute_path, "JPEG", quality=90)
                
                print(f"   -> [API] Successfully downloaded and saved image: {os.path.basename(absolute_path)}")
                return absolute_path
        
        print("   -> [API] No relevant image result found for this topic.")
        return None
        
    except requests.exceptions.RequestException as e:
        print(f"   -> [API ERROR] Request failed: {e}")
        return None
    except Exception as e:
        print(f"   -> [API ERROR] General failure during image processing: {e}")
        return None

# --- Step 1 & 2: Content Extraction (Logic remains the same) ---

def extract_content_and_summarize(pdf_path):
    """
    Extracts text and provides 4-5 bullet points.
    """
    slide_data = []
    
    try:
        with pdfplumber.open(pdf_path) as pdf:
            full_text = "\n\n".join(page.extract_text() or "" for page in pdf.pages)
    except Exception as e:
        print(f"An error occurred during PDF extraction: {e}")
        return []

    # ... (Rest of the extraction logic is the same) ...
    cleaned_text = re.sub(r'[\r\n]{3,}', '\n\n', full_text).strip()
    discussion_blocks = [p.strip() for p in cleaned_text.split('\n\n') if len(p.split()) > 50]
    
    if not discussion_blocks:
        print("Error: Could not extract enough structured text blocks from the PDF.")
        return []

    slide_counter = 1
    
    for block in discussion_blocks[:10]: # Max 10 main topics
        
        sentences = re.split(r'(?<!\w\.\w.)(?<![A-Z][a-z]\.)(?<=\.|\?)\s', block)
        
        speaker_note = sentences[0].strip()
        headline_words = speaker_note.split()[:10]
        slide_title = " ".join(headline_words).title().strip() + "..."

        bullets = [s.strip() for s in sentences[:5] if s.strip()] 
        
        # 🎯 CRUCIAL CHANGE: Call the NEW LLM image function
        image_path = llm_find_and_download_image(slide_title, slide_counter)

        slide_data.append({
            "title": slide_title,
            "all_bullets": bullets,
            "notes": speaker_note,
            "image_path": image_path # This is now a path to a real, downloaded image
        })
        slide_counter += 1

    print(f"✅ Extracted content and generated {len(slide_data)} main topics.")
    return slide_data

# --- Step 4: Slide Creation with python-pptx (UNCHANGED LOGIC) ---

def create_presentation_automatic(slide_data, output_filepath):
    """
    Generates a presentation. The image insertion logic is the same, 
    but it now inserts a real image downloaded from the web.
    """
    print("\nStarting Fully Automated PowerPoint generation (Step 4)...")
    
    prs = Presentation() 

    # ... (Aesthetics and Layout setup are the same) ...
    slide_master = prs.slide_masters[0]
    bg = slide_master.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = DARK_THEME_BG
    
    SLIDE_LAYOUT_INDEX = 1 
    slide_layout = prs.slide_layouts[SLIDE_LAYOUT_INDEX]

    for i, data in enumerate(slide_data):
        
        all_bullets = data["all_bullets"]
        bullets_remaining = all_bullets[:] 
        page_count = 1
        
        while bullets_remaining:
            
            # Pagination logic
            bullets_for_this_slide = bullets_remaining[:MAX_BULLETS_PER_SLIDE]
            bullets_remaining = bullets_remaining[MAX_BULLETS_PER_SLIDE:]
            
            slide = prs.slides.add_slide(slide_layout)
            
            # ... (Title and Text Box logic is the same) ...
            if page_count == 1:
                slide_title = data["title"]
                slide.notes_slide.notes_text = data["notes"]
            else:
                slide_title = data["title"].replace("...", "") + f" (Cont. {page_count})"
                slide.notes_slide.notes_text = ""
                
            print(f"-> Creating slide {i+1}.{page_count}: {slide_title[:40]}...")

            title_shape = slide.shapes.title
            title_shape.text = slide_title
            title_shape.text_frame.paragraphs[0].font.color.rgb = ACCENT_COLOR
            title_shape.text_frame.paragraphs[0].font.size = Pt(36)
            
            body = slide.placeholders[1]
            tf = body.text_frame
            tf.clear()
            tf.word_wrap = True
            
            for bullet in bullets_for_this_slide:
                p = tf.add_paragraph()
                p.text = bullet
                p.font.color.rgb = MAIN_TEXT_COLOR
                p.font.size = Pt(18) 

            body.left = Inches(0.5)
            body.top = Inches(1.5)
            body.width = Inches(5.0)
            body.height = Inches(5.0)

            # --- Image Insertion (Uses the downloaded file path) ---
            if page_count == 1: # Only insert the image on the first page of the topic
                image_path = data["image_path"] 
                
                left = Inches(5.5)
                top = Inches(1.5)
                width = Inches(4.0)
                height = Inches(4.0)
                
                if image_path and os.path.exists(image_path):
                    print(f"   -> [DIAGNOSTIC] Inserting file: {os.path.basename(image_path)}")
                    try:
                        slide.shapes.add_picture(image_path, left, top, width, height)
                        print(f"   -> Successfully inserted web image for slide {i+1}.{page_count}.")
                    except Exception as e:
                        # Fallback rectangle on failure
                        print(f"   -> [CRITICAL ERROR] Failed to insert picture: {e}.")
                        shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
                        shape.fill.solid()
                        shape.fill.fore_color.rgb = RGBColor(150, 0, 0)
                        shape.text = f"Image Insert Failed: {os.path.basename(image_path)}"

                elif image_path is None:
                    # Fallback for when API fails or finds no image
                    print("   -> No image file available to insert.")
                    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
                    shape.fill.solid()
                    shape.fill.fore_color.rgb = RGBColor(50, 50, 50)
                    shape.text = "No LLM Image Found"


            page_count += 1
            
    # --- Save the Final PPT ---
    prs.save(output_filepath)
    print(f"\n✅ Successfully generated fully automated presentation: {output_filepath}")

# --- Main Execution ---

def main():
    parser = argparse.ArgumentParser(description="Generate a fully automated, aesthetic PowerPoint presentation from any PDF.")
    parser.add_argument("-input", type=str, required=True, help="Path to the input PDF file.")
    args = parser.parse_args()
    input_pdf_path = args.input
    
    # Check for required modules for the new functionality
    try:
        import requests
        from PIL import Image
    except ImportError:
        print("\n--- CRITICAL MODULES MISSING ---")
        print("The new LLM image functionality requires 'requests' and 'Pillow'.")
        print("Please run: pip install requests Pillow")
        return
        
    slide_data = extract_content_and_summarize(input_pdf_path)
    
    if not slide_data:
        print("Pipeline terminated: Could not generate slide data.")
        return

    topic_name = os.path.basename(input_pdf_path).replace(".pdf", "").replace("_", " ").title()
    output_file = os.path.join(OUTPUT_DIR, f"{topic_name}_slides_LLM_Images.pptx")
    
    create_presentation_automatic(slide_data, output_file)

    print("\n-------------------------------------------------")
    print("ACTION REQUIRED: You must enter your Google API Key and CSE ID in the script to enable web image search.")

if __name__ == "__main__":
    main()