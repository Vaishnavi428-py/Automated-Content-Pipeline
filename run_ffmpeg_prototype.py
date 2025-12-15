import argparse
import os
import re
import pdfplumber
from gtts import gTTS # Text-to-Speech Library
from PIL import Image, ImageDraw, ImageFont 
import subprocess # Used for FFmpeg execution

# --- Configuration and Setup ---
OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

FFPROBE_PATH = r"C:\FFmpeg\ffmpeggg\bin\ffprobe.exe" # <--- REPLACE THIS
FFMPEG_PATH = r"C:\FFmpeg\ffmpeggg\bin\ffmpeg.exe"


# Define aesthetic constants
MAIN_TEXT_COLOR = (255, 255, 255) 
ACCENT_COLOR = (255, 204, 0)     
BACKGROUND_COLOR = (18, 26, 48)  

# Video settings
VIDEO_WIDTH = 1280
VIDEO_HEIGHT = 720
FPS = 24
DURATION_FALLBACK = 3.0 # Fallback time in seconds if audio fails

# --- Content Extraction (Steps 1 & 2 remain the same) ---

def extract_content_and_summarize(pdf_path):
    """
    Extracts text and provides structured data for video assembly.
    """
    print("Step 1 & 2: Extracting and summarizing content...")
    slide_data = []
    
    try:
        with pdfplumber.open(pdf_path) as pdf:
            full_text = "\n\n".join(page.extract_text() or "" for page in pdf.pages)
    except Exception as e:
        print(f"An error occurred during PDF extraction: {e}")
        return []

    cleaned_text = re.sub(r'[\r\n]{3,}', '\n\n', full_text).strip()
    discussion_blocks = [p.strip() for p in cleaned_text.split('\n\n') if len(p.split()) > 50]
    
    if not discussion_blocks:
        print("Error: Could not extract enough structured text blocks from the PDF.")
        return []

    slide_counter = 1
    
    for block in discussion_blocks[:10]: 
        
        sentences = re.split(r'(?<!\w\.\w.)(?<![A-Z][a-z]\.)(?<=\.|\?)\s', block)
        
        speaker_note = " ".join(sentences[:3]).strip()
        headline_words = sentences[0].split()[:10]
        slide_title = " ".join(headline_words).title().strip() + "..."

        bullets = [sentences[0].strip()[:80].strip() + "...", 
                   sentences[1].strip()[:80].strip() + "..."] if len(sentences) >= 2 else [sentences[0].strip()[:100].strip() + "..."]
        
        # 3. Automated Image Creation 
        image_path = create_illustrative_image(slide_title, slide_counter, bullets) # Pass bullets for drawing
        audio_path = generate_narration_audio(speaker_note, slide_counter)

        slide_data.append({
            "title": slide_title,
            "bullets": bullets,
            "narration": speaker_note,
            "image_path": image_path,
            "audio_path": audio_path
        })
        slide_counter += 1

    print(f"✅ Extracted content and generated {len(slide_data)} video segments.")
    return slide_data

# --- Step 3: Programmatic Image Creation (Slightly improved drawing) ---

def create_illustrative_image(slide_topic, slide_number, bullets):
    """
    Creates the static image frame for the video segment using Pillow.
    """
    image_filename = f"visual_{slide_number}_{slide_topic.replace(' ', '_')}.png"
    image_path = os.path.join(OUTPUT_DIR, image_filename)
    absolute_path = os.path.abspath(image_path) 

    if os.path.exists(absolute_path):
        return absolute_path

    # Create the base canvas (Video resolution 1280x720)
    img = Image.new('RGB', (VIDEO_WIDTH, VIDEO_HEIGHT), color=BACKGROUND_COLOR) 
    d = ImageDraw.Draw(img)
    
    try:
        font_title = ImageFont.truetype("arial.ttf", 40)
        font_bullet = ImageFont.truetype("arial.ttf", 28)
    except IOError:
        font_title = ImageFont.load_default()
        font_bullet = ImageFont.load_default()
        
    # --- Drawing Logic ---
    
    # Title
    d.text((50, 50), slide_topic, fill=ACCENT_COLOR, font=font_title)
    d.line([50, 100, 600, 100], fill=ACCENT_COLOR, width=3)

    # Bullet Points (Left Side)
    bullet_y = 150
    for bullet in bullets:
        d.ellipse([50, bullet_y, 60, bullet_y + 10], fill=ACCENT_COLOR) # Bullet icon
        d.text((80, bullet_y), bullet, fill=MAIN_TEXT_COLOR, font=font_bullet)
        bullet_y += 50
    
    # Simple Visual (Right Side)
    visual_x = 650
    visual_y = 100
    d.ellipse([visual_x, visual_y, visual_x + 500, visual_y + 500], outline=ACCENT_COLOR, width=5)
    d.text((visual_x + 100, visual_y + 200), "VISUAL", fill=MAIN_TEXT_COLOR, font=font_title)

    img.save(absolute_path, "PNG") 
    return absolute_path

# --- Step 4: Text-to-Speech Narration (Same gTTS logic) ---

def generate_narration_audio(text, slide_number):
    """
    Converts the slide's narration text into a high-quality MP3 audio file using gTTS.
    """
    audio_filename = os.path.join(OUTPUT_DIR, f"narration_{slide_number}.mp3")
    
    if os.path.exists(audio_filename):
        return audio_filename
        
    try:
        print(f"   -> Generating audio for segment {slide_number}...")
        tts = gTTS(text=text, lang='en')
        tts.save(audio_filename)
        return audio_filename
    except Exception as e:
        print(f"   -> ERROR generating audio for segment {slide_number}: {e}")
        return None 

# --- Step 5: Video Assembly (FFmpeg/Subprocess) ---

def get_audio_duration(audio_path):
    """
    Uses FFprobe (part of FFmpeg) to accurately get the duration of an audio file.
    """
    try:
        # Command to use ffprobe to get duration in seconds
        cmd = [
            FFPROBE_PATH,
            '-v', 'error', '-show_entries', 'format=duration', 
            '-of', 'default=noprint_wrappers=1:nokey=1', audio_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return float(result.stdout.strip())
    except Exception as e:
        print(f"   -> WARNING: Could not determine audio duration using FFprobe. {e}")
        return DURATION_FALLBACK # Use fallback duration

def create_slide_video(image_path, audio_path, segment_id):
    """
    Creates a single video segment MP4 file by combining a static image and audio 
    using a direct FFmpeg command via subprocess.
    """
    temp_clip_path = os.path.join(OUTPUT_DIR, f"temp_clip_{segment_id}.mp4")
    
    # 1. Determine duration
    duration = get_audio_duration(audio_path)
    
    # 2. FFmpeg command to combine image and audio
    cmd = [

        FFMPEG_PATH,
        'ffmpeg', 
        '-y',               # Overwrite output file without asking
        '-loop', '1', 
        '-i', image_path,
        '-i', audio_path,
        '-c:v', 'libx264',
        '-t', str(duration), # Explicitly set duration to audio length
        '-tune', 'stillimage',
        '-c:a', 'aac',
        '-b:a', '192k',
        '-pix_fmt', 'yuv420p',
        '-s', f'{VIDEO_WIDTH}x{VIDEO_HEIGHT}', # Set resolution
        '-r', str(FPS),      # Set framerate
        temp_clip_path
    ]

    try:
        # Execute the FFmpeg command
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        print(f"   -> Segment {segment_id} created successfully. Duration: {duration:.2f}s")
        return temp_clip_path, duration
    except subprocess.CalledProcessError as e:
        print(f"   -> FAILED to create segment {segment_id} with FFmpeg (Error Code {e.returncode}).")
        print("     -> Check if FFmpeg is installed and in your system PATH.")
        print(f"     -> Command output: {e.stderr}")
        return None, 0

def assemble_final_video(slide_data, topic_name):
    """
    Concatenates all individual video segments into the final MP4 video using FFmpeg concat protocol.
    """
    print("\nStep 5: Assembling final video clips...")
    
    segment_files = []
    total_duration = 0
    
    for i, data in enumerate(slide_data):
        if data["audio_path"] and os.path.exists(data["audio_path"]):
            image_path = data["image_path"]
            audio_path = data["audio_path"]
            
            # Create individual video segment
            segment_path, duration = create_slide_video(image_path, audio_path, i+1)
            
            if segment_path:
                segment_files.append(segment_path)
                total_duration += duration
        else:
            print(f"   -> Skipping segment {i+1} due to missing audio/image files.")

    if not segment_files:
        print("Pipeline terminated: No video clips could be created for final assembly.")
        return

    # Create a text file listing all segments for FFmpeg concat protocol
    concat_list_path = os.path.join(OUTPUT_DIR, "concat_list.txt")
    with open(concat_list_path, 'w') as f:
        for file in segment_files:
            f.write(f"file '{os.path.abspath(file)}'\n") # Use absolute path for safety

    # FFmpeg command for concatenation
    output_file = os.path.join(OUTPUT_DIR, f"{topic_name}_animated_video_ffmpeg.mp4")
    
    concat_cmd = [
        FFMPEG_PATH,
        'ffmpeg', 
        '-f', 'concat', 
        '-safe', '0',      # Required for concatenation with file paths
        '-i', concat_list_path, 
        '-c', 'copy', 
        output_file
    ]

    print("\nExecuting final concatenation...")
    try:
        subprocess.run(concat_cmd, check=True, capture_output=True, text=True)
        print(f"\nTotal video duration: {total_duration:.2f} seconds.")
        if not (30 <= total_duration <= 90):
            print("⚠️ WARNING: Final video duration is outside the target 30-90 second range.")
        
        print(f"\n✅ Video pipeline complete. Final video saved to: {os.path.abspath(output_file)}")
        
        # Cleanup temporary files
        for file in segment_files:
            os.remove(file)
        os.remove(concat_list_path)
        print("   -> Temporary files cleaned up.")
        
    except subprocess.CalledProcessError as e:
        print(f"\n   -> FAILED during final concatenation (Error Code {e.returncode}).")
        print("     -> Check FFmpeg installation and file permissions.")
        print(f"     -> Command output: {e.stderr}")
        
# --- Main Execution ---

def main():
    parser = argparse.ArgumentParser(description="Generate a fully automated, animated video from any PDF.")
    parser.add_argument("-input", type=str, required=True, help="Path to the input PDF file.")
    args = parser.parse_args()
    input_pdf_path = args.input
    
    slide_data = extract_content_and_summarize(input_pdf_path)
    
    if not slide_data:
        print("Pipeline terminated: Could not generate slide data.")
        return

    topic_name = os.path.basename(input_pdf_path).replace(".pdf", "").replace("_", " ").title()
    assemble_final_video(slide_data, topic_name)

if __name__ == "__main__":
    main()