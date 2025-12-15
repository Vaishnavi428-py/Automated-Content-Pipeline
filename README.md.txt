Project Overview

This repository hosts a powerful content pipeline designed to automate the process of turning educational PDF documents into usable media assets:

1.	Aesthetic PowerPoint Presentation: Complete with LLM-sourced images and automatic slide pagination.
2.	Narrated Video Presentation: A fully automated video file with synthesized audio narration.


 Architecture Diagram (One-Sentence Summary)

The pipeline uses PDFplumber for text extraction, feeds the text to gTTS (for video audio) or an External API Search (for PPT images), and then uses python-pptx or FFmpeg via subprocess to assemble the final media assets.

Setup and Requirements

1. Python Environment
Create and activate a virtual environment, then install dependencies using the provided requirements.txt file:

1. Create and activate the environment
python -m venv video_env
.\video_env\Scripts\activate

 2. Install all required Python packages
pip install -r requirements.txt

2. External Dependencies (Binaries & API Keys)

+------------+------------------+-------------------------------------------------------------+---------------------------------------+
| Component  | Purpose          | Requirement                                                 | Configuration File                    |
+------------+------------------+-------------------------------------------------------------+---------------------------------------+
| FFmpeg     | Video Assembly   | Download FFmpeg binaries. Must set the Absolute Path to     | run_ffmpeg_prototype.py               |
|            |                  | ffmpeg.exe and ffprobe.exe.                                 |                                       |
+------------+------------------+-------------------------------------------------------------+---------------------------------------+
| Google API | PPT Image Search | Requires a Google API Key and Custom Search Engine ID       | run_automated_prototype_paginated.py  |
|            |                  | (CSE ID) to fetch images from the web.                      |                                       |
+------------+------------------+-------------------------------------------------------------+---------------------------------------+

________________________________________
 Execution Guide

Place your input PDF (e.g., my_topic.pdf) in the project root directory. Run both scripts from the activated environment.

1. Generate PowerPoint Presentation

This script creates the PPT, handles pagination, and inserts real images.

(video_env) > python run_automated_prototype_paginated.py -input "input_sample/Black Holes.pdf"

+------------------------------------------+---------------------------------------+
| Output File                              | Notes                                 |
+------------------------------------------+---------------------------------------+
| output/TOPIC_slides_LLM_Images.pptx      | Presentation with web-sourced visuals. |
+------------------------------------------+---------------------------------------+

2. Generate Narrated Video 

This script uses FFmpeg for reliable video assembly.

(video_env) > python run_ffmpeg_prototype.py -input "input_sample/Black Holes.pdf"

+------------------------------------------+----------------------------------------------+
| Output File                              | Notes                                        |
+------------------------------------------+----------------------------------------------+
| output/TOPIC_animated_video_ffmpeg.mp4   | Final video file with synthesized narration. |
+------------------------------------------+----------------------------------------------+
________________________________________
FFmpeg Troubleshooting History (For Developers)

The video generation pipeline required custom configuration to overcome common executable and command syntax failures when interacting with the FFmpeg binary on Windows.

+-------------------------------------------------+-------------------------------------------------------------------------------------------------+
| Problem Symptom                                 | Cause & Solution                                                                                |
+-------------------------------------------------+-------------------------------------------------------------------------------------------------+
| FileNotFoundError: [WinError 2]                 | Python's subprocess could not resolve the executable names (ffmpeg/ffprobe) from 
the system PATH. |
|                                                 | Solution: Hardcoded the absolute paths (FFMPEG_PATH/FFPROBE_PATH) directly into the 
script.     |
+-------------------------------------------------+-------------------------------------------------------------------------------------------------+
| Unable to choose an output format for 'ffmpeg'  | Misplaced or missing output filename in the command array.                                      |
|                                                 | Solution: Ensured the output path was explicitly the LAST argument in the FFmpeg 
command list.  |
+-------------------------------------------------+-------------------------------------------------------------------------------------------------+
| Command ... returned non-zero exit status 1.    | Incorrect parameter usage in ffprobe call.                                                      |
|                                                 | Solution: Cleaned the command array by removing redundant strings (like a second 'ffprobe')     |
|                                                 | after inserting the absolute path.                                                              |
+-------------------------------------------------+-------------------------------------------------------------------------------------------------+

 Sample Input and Output

To demonstrate the pipeline's capabilities, the repository includes samples:

+------------------------------------------+-----------------------+-------------------+---------------------------------------------+
| Asset                                    | Type                  | Location          | Description                                 |
+------------------------------------------+-----------------------+-------------------+---------------------------------------------+
| Black Holes.pdf                          | Input PDF             | input_sample/     | Sample document used for demonstration.     |
+------------------------------------------+-----------------------+-------------------+---------------------------------------------+
| Black Holes_slides_LLM_Images.pptx       | Output Presentation   | outputs_sample/   | Example of the final PPT output.            |
+------------------------------------------+-----------------------+-------------------+---------------------------------------------+
| Black Holes_animated_video_ffmpeg.mp4    | Output Video          | outputs_sample/   | Example of the final video output.          |
+------------------------------------------+-----------------------+-------------------+---------------------------------------------+