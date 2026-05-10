import os
import re
import time
import wave
import glob
import subprocess
import psutil
import cv2
from dotenv import load_dotenv
from google import genai

load_dotenv()
from google.genai import types
from google.genai.types import GenerateContentConfig, Modality
from PIL import Image
from io import BytesIO
from moviepy import ImageClip, AudioFileClip, VideoFileClip
from moviepy import TextClip, CompositeVideoClip, VideoClip, ColorClip
import numpy as np
from moviepy import ImageClip, AudioFileClip, concatenate_videoclips
from moviepy import TextClip, CompositeVideoClip
from PIL import Image, ImageDraw, ImageFont
import textwrap
# from moviepy.video.tools import transfx




# Initialize Gemini client
def initialize_client():
    return genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))

# Story template
STORY = """
Say a low whisper: “Under the silver glow of the city’s neon haze, she lingered at the bar—every breath a promise of midnight secrets.”
Say rising passion: “Her fingertips danced along the crystal rim of her glass, tracing invisible lines of longing in the cool air.”
Say allure: “With a slow, knowing smile, she met his gaze—an unspoken dare shimmering between them like candlelight.”
Say firm invitation: “She beckoned him closer, voice velvet and honeyed: ‘Come feel the warmth where night surrenders to desire.’”
Say heartbeat rhythm: “Their pulses synced to the beat of distant music—each thump a step deeper into temptation’s embrace.”
Say soft confession: “‘I’ve been waiting for someone fearless enough to chase the stars with me,’ she breathed against his ear.”
Say slow surrender: “Their shadows melted into one as lips met—gentle at first, then fierce as embers igniting wildfire.”
Say reverent hush: “In that charged silence, time paused—two souls entwined on the edge of dawn’s promise.”
Say rising dawn: “When the sky blushed with first light, they parted—forever changed by a night written in whispers and flame.”
"""

# Audio generation functions
def save_wave_file(filename, pcm, channels=1, rate=24000, sample_width=2):
    with wave.open(filename, "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(sample_width)
        wf.setframerate(rate)
        wf.writeframes(pcm)

def generate_audio(client, story_text, output_dir="Audio"):
    os.makedirs(output_dir, exist_ok=True)
    wav_path = os.path.join(output_dir, "Mahabharat.wav")
    
    response = client.models.generate_content(
        model="gemini-2.5-flash-preview-tts",
        contents=story_text,
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                        voice_name='Algenib'
                    )
                )
            )
        )
    )
    
    audio_data = response.candidates[0].content.parts[0].inline_data.data
    save_wave_file(wav_path, audio_data)
    print(f"Audio generated: {wav_path}")
    return wav_path

# Image generation functions
def parse_story(story_text):
    sentences = []
    for line in story_text.strip().split('\n'):
        if not line.strip():
            continue
        clean_line = re.sub(r'^Say [^:]+: ?[“"]?', '', line).strip('”"')
        word_count = len(clean_line.split())
        sentences.append((clean_line, word_count))
    return sentences

def generate_image_prompts(client, sentence, full_story, sentence_idx, num_variations=3):
    # Create context with the full story
    context = f"""
    You are generating an image for a mythological cinematic scene based on the following sentence:

        "{sentence}"

    This is part of a larger story about the Mahabharata epic:

    --- FULL STORY CONTEXT ---
    {full_story}
    --- END CONTEXT ---

    The current scene is sentence #{sentence_idx} in the narrative. 
    Your image should be consistent with both the specific sentence and the overall story.
    
    Now output **only** the final image prompt—do not repeat the sentence or add any explanations.
    
    ---
    
    **Image Prompt:**
    
    “A hyper‑realistic, 4K, square (1:1) cinematic painting of a mythic scene.  
    **Central Figure:** A young Indian heroine in three‑quarter view, lit by dramatic chiaroscuro. Her skin glows warm‑amber under cinematic key lighting; soft fill reveals subtle contours of her cheekbones and collarbone. Her long, wavy black hair—streaked with silver—flows free, caught mid‑motion. Her expression is fierce awe: wide, kohl‑lined eyes and slightly parted lips.  
    **Costume & Jewelry:** She wears a deep maroon silk choli embroidered with gold thread in floral motifs; a matching brocade sari sash drapes across her torso, knotted at the hip to reveal a slim waist. Intricate antique‑gold jewelry: a broad collar necklace set with rubies, multi‑strand waist chain, ornate jhumka earrings, stacked bangles on both wrists, and a filigree maang tikka with a dangling pearl.  
    **Pose & Movement:** One arm is raised, fingers splayed as if summoning power; the other rests at her side, clutching a curved, jewel‑encrusted dagger. Her stance is grounded—weight on one foot—with slight forward lean to convey motion.  
    **Environment & Atmosphere:** She stands on cracked marble ruins, partially submerged in shallow water. In the midground, roiling storm clouds swirl around an ancient palace tower; in the background, lightning forks across a violet‑grey sky. Wisps of golden dust and faint divine runes glow at her feet.  
    **Lighting & Mood:** A single top spotlight mimics moonlight, creating stark highlights on metal and fabric; deep shadows pool around her ankles. A warm backlight (sunset orange) outlines her silhouette and picks out swirling dust motes. The overall tone is epic, reverent, and charged with latent magic.  
    **Composition & Depth:** Foreground: broken columns framing the scene. Midground: the heroine centered, with palace spire to her right. Background: turbulent sky. Use a shallow depth of field—sharp focus on her face and upper body, gradual blur on ruins and clouds.  
    **Color Palette:** Crimson reds, burnished golds, storm‑grey blues, and violet highlights.
    
    Example prompt:
    "A hyper‑realistic, full‑body oil painting of a young Indian woman standing by a tranquil riverside at dawn. She wears a deep red saree with intricate gold brocade, draped elegantly to reveal her midriff. Her long, wavy black hair cascades over one shoulder, adorned with fresh jasmine flowers. She’s decked in antique gold jewelry: layered necklaces, chandelier earrings, bangles, and a maang tikka. Soft, diffused morning light glows on her skin, highlighting the warm undertones of her complexion. The background shows misty trees and calm water reflections, painted with delicate brush strokes in the style of 19th‑century academic realism. Cinematic depth of field, rich textures, and dramatic chiaroscuro."

    """
    
    # Create variation instructions based on sentence position
    variation_types = [
        "Different camera angle (close-up, wide shot, low angle)",
        "Alternative character expression or pose",
        "Changed background elements or lighting",
        "Alternative composition or perspective",
        "Different moment in the action sequence"
    ]
    
    prompts = []
    for i in range(num_variations):
        # Select a unique variation instruction
        variation = variation_types[i % len(variation_types)]
        
        variation_instruction = f"""
        Variation {i+1}: 
        - Create a unique composition with {variation.lower()}
        - Maintain visual consistency with the overall story
        - Ensure continuity with previous scenes in the narrative
        """
        
        full_prompt = context + variation_instruction
        prompt_response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=full_prompt
        )
        prompts.append(prompt_response.text.strip())
    
    return prompts

def generate_images(client, sentences, full_story, output_dir="generated_images", variations_per_sentence=3):
    os.makedirs(output_dir, exist_ok=True)
    image_paths = []
    
    for idx, (sentence, word_count) in enumerate(sentences, start=1):
        try:
            # Generate multiple prompts for variations with full context
            prompts = generate_image_prompts(
                client, 
                sentence, 
                full_story,
                sentence_idx=idx,
                num_variations=variations_per_sentence
            )
            
            for v_idx, prompt in enumerate(prompts, start=1):
                print(f"Generating image {idx}.{v_idx}/{len(sentences)}: {prompt[:80]}...")
                
                image_response = client.models.generate_content(
                    model="gemini-2.0-flash-preview-image-generation",
                    contents=prompt,
                    config=GenerateContentConfig(response_modalities=[Modality.TEXT, Modality.IMAGE]))
                
                for part in image_response.candidates[0].content.parts:
                    if part.inline_data:
                        img = Image.open(BytesIO(part.inline_data.data))
                        img_path = os.path.join(output_dir, f"{idx}_{v_idx}_{word_count}.png")
                        img.save(img_path)
                        image_paths.append(img_path)
                        print(f"Saved: {img_path}")
                
                time.sleep(1)  # Rate limit protection
        except Exception as e:
            print(f"Error generating image {idx}: {str(e)}")
    
    print(f"Generated {len(image_paths)}/{len(sentences)*variations_per_sentence} images")
    return image_paths

# Video compilation functions
def kill_ffmpeg_processes():
    for proc in psutil.process_iter(['name']):
        try:
            if proc.info['name'] and 'ffmpeg' in proc.info['name'].lower():
                proc.terminate()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue


def wrap_text_to_fit(text, font, max_width):
    """Wrap text to fit within max_width"""
    words = text.split()
    lines = []
    current_line = ""

    for word in words:
        test_line = f"{current_line} {word}".strip()
        # Use textbbox for more accurate width calculation
        bbox = font.getbbox(test_line)
        w = bbox[2] - bbox[0]
        if w <= max_width:
            current_line = test_line
        else:
            lines.append(current_line)
            current_line = word

    if current_line:
        lines.append(current_line)

    return "\n".join(lines)


def create_video(audio_path, image_folder, output_path="Mahabharat_Video_Enhanced.mp4", variations_per_sentence=3):
    # --- Video Configuration ---
    frame_size = (1080, 1920)
    fps = 24
    transition_duration = 0.8  # Slightly faster transition

    # --- Subtitle Configuration ---
    font_path = r"D:\Video\SL\fonts\BebasNeue-Regular.ttf"
    base_font_size = 90
    fill_color = (255, 255, 255)
    stroke_color = (0, 0, 0)
    stroke_width = 5
    vertical_position = frame_size[1] // 2 + 150

    # --- NEW: Ken Burns Effect Parameters ---
    zoom_rate = 1.05  # Zooms in by 5% over the image duration
    pan_direction = 1 # 1 for right, -1 for left

    # --- NEW: Subtitle Animation Parameters ---
    popup_duration = 0.2  # Duration of the pop-up animation in seconds
    popup_scale_factor = 1.2 # How much the text scales up during pop-up

    # --- Load Audio & Image Files ---
    audio_clip = AudioFileClip(audio_path)
    total_duration = audio_clip.duration
    
    image_files = sorted(
        [
            (int(f.split('_')[0]), int(f.split('_')[1]), int(f.split('_')[2].split('.')[0]), os.path.join(image_folder, f))
            for f in os.listdir(image_folder) if f.endswith('.png') and len(f.split('_')) >= 3
        ],
        key=lambda x: (x[0], x[1])
    )

    if not image_files:
        raise FileNotFoundError("No validly named images found in the folder.")
    
    sentence_groups = {}
    for sentence_idx, var_idx, word_count, img_path in image_files:
        if sentence_idx not in sentence_groups:
            sentence_groups[sentence_idx] = {'word_count': word_count, 'images': []}
        sentence_groups[sentence_idx]['images'].append(img_path)
    
    total_words = sum(g['word_count'] for g in sentence_groups.values())
    sentences = parse_story(STORY)

    # --- Video & Font Initialization ---
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, frame_size)
    base_font = ImageFont.truetype(font_path, base_font_size) if os.path.exists(font_path) else ImageFont.load_default()

    # --- NEW: Create Vignette Overlay ---
    vignette = np.zeros((frame_size[1], frame_size[0], 3), dtype="uint8")
    radius = np.sqrt(((frame_size[1]/2)**2) + ((frame_size[0]/2)**2))
    for i in range(frame_size[1]):
        for j in range(frame_size[0]):
            dist = np.sqrt((i-frame_size[1]/2)**2 + (j-frame_size[0]/2)**2)
            vignette[i, j] = int(255 * (dist / radius) ** 1.5)
    vignette = cv2.bitwise_not(vignette)
    vignette = cv2.GaussianBlur(vignette, (151, 151), 0)

    # --- Main Video Generation Loop ---
    current_time = 0.0
    frame_duration = 1.0 / fps
    prev_image_cv = None
    group_start_time = 0.0
    last_word_index = -1

    for sentence_idx in sorted(sentence_groups.keys()):
        group = sentence_groups[sentence_idx]
        group_duration = (group['word_count'] / total_words) * total_duration
        words = (sentences[sentence_idx - 1][0]).split() if sentence_idx <= len(sentences) else []
        word_duration = group_duration / len(words) if words else 0

        image_duration_per_variation = group_duration / len(group['images'])

        for i, img_path in enumerate(group['images']):
            raw_image = Image.open(img_path)
            
            # --- Ken Burns Effect Setup ---
            pan = (i % 2 - 0.5) * 2 * pan_direction  # Alternate pan direction
            
            image_start_time = current_time
            image_end_time = image_start_time + image_duration_per_variation
            
            while current_time < image_end_time:
                time_in_image = current_time - image_start_time
                progress = time_in_image / image_duration_per_variation

                # --- APPLY KEN BURNS EFFECT (ZOOM AND PAN) ---
                current_zoom = 1 + (zoom_rate - 1) * progress
                new_width = int(raw_image.width / current_zoom)
                new_height = int(raw_image.height / current_zoom)

                pan_x = int((raw_image.width - new_width) / 2 * (1 + pan * progress))
                pan_y = int((raw_image.height - new_height) / 2)
                
                cropped_image = raw_image.crop((pan_x, pan_y, pan_x + new_width, pan_y + new_height))
                resized_image = cropped_image.resize(frame_size, Image.LANCZOS)
                current_image_cv = cv2.cvtColor(np.array(resized_image), cv2.COLOR_RGB2BGR)

                frame = current_image_cv.copy()

                # --- Transition Logic ---
                if prev_image_cv is not None:
                    time_in_transition = current_time - image_start_time
                    if time_in_transition < transition_duration:
                        blend_factor = time_in_transition / transition_duration
                        frame = cv2.addWeighted(prev_image_cv, 1 - blend_factor, current_image_cv, blend_factor, 0)

                # --- Apply Vignette ---
                frame = cv2.addWeighted(frame, 0.8, vignette, 0.2, 0)

                # --- Subtitle Logic ---
                time_in_group = current_time - group_start_time
                word_index = int(time_in_group / word_duration) if word_duration > 0 else -1
                
                if 0 <= word_index < len(words):
                    current_word = words[word_index]
                    time_since_word_start = time_in_group - (word_index * word_duration)
                    
                    # --- NEW: POP-UP ANIMATION ---
                    font_scale = 1.0
                    if time_since_word_start < popup_duration:
                        # Animate scale from popup_scale_factor down to 1.0
                        anim_progress = time_since_word_start / popup_duration
                        font_scale = popup_scale_factor - (popup_scale_factor - 1.0) * anim_progress
                    
                    # Use a temporary font for scaling
                    animated_font_size = int(base_font_size * font_scale)
                    animated_font = ImageFont.truetype(font_path, animated_font_size) if os.path.exists(font_path) else ImageFont.load_default(size=animated_font_size)

                    pil_img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                    draw = ImageDraw.Draw(pil_img)
                    
                    bbox = draw.textbbox((0, 0), current_word, font=animated_font, stroke_width=stroke_width)
                    text_width, text_height = bbox[2] - bbox[0], bbox[3] - bbox[1]
                    x, y = (frame_size[0] - text_width) / 2, vertical_position - (text_height / 2)
                    
                    draw.text((x, y), current_word, font=animated_font, fill=fill_color, stroke_width=stroke_width, stroke_fill=stroke_color, align="center")
                    frame = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)

                out.write(frame)
                current_time += frame_duration
            
            # Use the final frame of the zoomed image for the next transition
            prev_image_cv = current_image_cv
        
        group_start_time += group_duration
    
    out.release()
    
    # --- Final Audio/Video Merging ---
    video_clip = VideoFileClip(output_path)
    if audio_clip.duration > video_clip.duration:
        audio_clip = audio_clip.subclipped(0, video_clip.duration)
    
    final_clip = video_clip.with_audio(audio_clip)
    final_output_path = "final_" + output_path
    final_clip.write_videofile(final_output_path, codec="libx264", audio_codec="aac", threads=4)
    
    # --- Cleanup ---
    audio_clip.close()
    video_clip.close()
    final_clip.close()
    kill_ffmpeg_processes()
    
    print(f"Enhanced video created: {final_output_path}")
    return final_output_path

# Main workflow
def main():
    client = initialize_client()
    
    # Create directories
    os.makedirs("Audio", exist_ok=True)
    os.makedirs("generated_images", exist_ok=True)
    
    # # Generate audio
    # audio_path = generate_audio(client, STORY)
    audio_path = r"D:\Story\Audio\Mahabharat.wav"  # Use existing audio file for testing
    
    # # Generate images (3 variations per sentence) WITH FULL STORY CONTEXT
    # sentences = parse_story(STORY)
    # generate_images(client, sentences, full_story=STORY, variations_per_sentence=3)
    
    # Create video with enhancements
    create_video(audio_path, "generated_images", variations_per_sentence=3)
    print("Process completed successfully!")

if __name__ == "__main__":
    main()
