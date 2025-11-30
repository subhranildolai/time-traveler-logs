import os
import json
import random
import asyncio
import requests
import numpy as np
import google.generativeai as genai
import edge_tts
from moviepy import *
from moviepy.video.fx import Resize, SlideIn, Colorx
from moviepy.audio.AudioClip import AudioClip

# --- CONFIGURATION ---
GEMINI_KEY = os.getenv("GEMINI_API_KEY")
OUTPUT_DIR = "assets"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# --- 1. SCRIPT GENERATION (Gemini 2.0 Flash) ---
def get_log_content():
    print(">>> Contacting Year 3042 via Gemini...")
    genai.configure(api_key=GEMINI_KEY)
    model = genai.GenerativeModel('gemini-2.0-flash-exp') # Using Flash for speed/free tier
    
    prompt = """
    You are a survivor in the year 3042. The world is analog, corrupted, and glitchy.
    Write a specific, short log entry (max 2 sentences) about a danger you see right now.
    
    Return ONLY valid JSON in this format:
    {
        "log_id": "LOG_3042_[RANDOM_DIGITS]",
        "text": "The message text here...",
        "image_prompt": "A vivid description of the scene for an AI image generator, VHS style, glitch aesthetic, dark, scary"
    }
    """
    
    response = model.generate_content(prompt)
    clean_text = response.text.replace("```json", "").replace("```", "").strip()
    return json.loads(clean_text)

# --- 2. VISUALS (Pollinations.ai) ---
def get_image(image_prompt, filename="visual.jpg"):
    print(">>> Receiving Visual Data...")
    # URL encode the prompt
    url_prompt = requests.utils.quote(f"{image_prompt} analog horror, vhs glitch, corrupted datamosh, low res, 4k texture")
    url = f"https://image.pollinations.ai/prompt/{url_prompt}?width=1080&height=1920&nologo=true"
    
    response = requests.get(url)
    path = os.path.join(OUTPUT_DIR, filename)
    with open(path, 'wb') as f:
        f.write(response.content)
    return path

# --- 3. AUDIO (Edge-TTS + Static Gen) ---
async def generate_audio(text, filename="voice.mp3"):
    print(">>> Synthesizing Pilot Voice...")
    # 'en-GB-RyanNeural' has a good monotone, almost military pilot feel
    communicate = edge_tts.Communicate(text, "en-GB-RyanNeural", pitch="+0Hz", rate="-10%")
    path = os.path.join(OUTPUT_DIR, filename)
    await communicate.save(path)
    return path

def make_static_noise(duration):
    # Generates white noise programmatically to avoid external assets
    def make_frame(t):
        return np.random.uniform(-0.1, 0.1) # Low volume static
    return AudioClip(make_frame, duration=duration, fps=44100)

# --- 4. EDITING ENGINE (MoviePy v2.0) ---
def create_video(image_path, audio_path, log_id):
    print(">>> Compiling Neural Link...")
    
    # Load Audio
    voice_clip = AudioFileClip(audio_path)
    duration = voice_clip.duration + 1.5 # Add padding
    
    # Generate Static Audio Overlay
    static_clip = make_static_noise(duration)
    final_audio = CompositeAudioClip([voice_clip, static_clip])

    # Load Image & Apply "Ken Burns" Zoom (The Algorithmic Motion)
    # In MoviePy v2.0, we use with_effects or method chaining
    image_clip = (
        ImageClip(image_path)
        .with_duration(duration)
        .with_position("center")
    )

    # Effect: Slow Zoom In (Simulates camera movement)
    # We crop a slightly smaller window and resize it up over time? 
    # Simpler approach for v2.0 stability: Just a slight scale up
    # However, standard Resize is static. Let's do a "Glitch Shake" instead.
    
    # We will create a Composite Video with the image slightly larger than screen
    # and jiggle the position randomly to simulate "tracking error"
    
    w, h = 1080, 1920
    bg = ColorClip(size=(w, h), color=(0,0,0), duration=duration)
    
    # Resize image to be slightly larger than background for shake room
    img_w = int(w * 1.1)
    img = image_clip.resized(width=img_w)
    
    # Random Shake Function
    def shake(t):
        x = (w - img_w) // 2 + random.randint(-10, 10)
        y = (h - img.h) // 2 + random.randint(-10, 10)
        return (x, y)

    img = img.with_position(shake)

    # Composite
    final = CompositeVideoClip([bg, img])
    final.audio = final_audio
    
    output_path = os.path.join(OUTPUT_DIR, f"{log_id}.mp4")
    final.write_videofile(output_path, fps=24, codec="libx264", audio_codec="aac")
    return output_path

# --- MAIN EXECUTION ---
async def main():
    try:
        data = get_log_content()
        print(f"Log ID: {data['log_id']}")
        
        img_path = get_image(data['image_prompt'])
        audio_path = await generate_audio(data['text'])
        
        video_path = create_video(img_path, audio_path, data['log_id'])
        print(f"SUCCESS: Artifact generated at {video_path}")
        
    except Exception as e:
        print(f"CRITICAL FAILURE: {e}")
        exit(1)

if __name__ == "__main__":
    asyncio.run(main())
