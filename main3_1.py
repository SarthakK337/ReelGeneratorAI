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
import random
# from moviepy.video.tools import transfx




# Initialize Gemini client
def initialize_client():
    return genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))

# --- NEW, MORE ENGAGING STORY ---
STORY = """
Say with a gritty whisper: "The crimson sun bled across a dune sea of shattered glass, where I walked alone."
Say with rising curiosity: "A whisper on the solar winds called my name, pulling me toward a skeletal spire of obsidian."
Say with a sense of discovery: "There, half-buried in the black sand, was a gauntlet of pitted iron, pulsing with a faint, golden light."
Say with hesitant reverence: "As my fingers brushed its cold surface, the air crackled and the light within flared to life."
Say with a surge of power: "I wore it. Power, ancient and searing, flooded my veins—the desert sandstorm in my soul."
Say with dawning realization: "The sky wept tears of fire as glyphs on the gauntlet burned, branding my vision with forgotten maps."
Say with determined command: "This was not just armor. It was a key."
Say with epic resolve: "And in that wasteland of echoes, my true journey had just begun."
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

# --- COMPLETELY REVAMPED PROMPT GENERATION FUNCTION ---
def generate_image_prompts(client, sentence, full_story, sentence_idx, num_variations=3):
    """
    Generates highly dynamic and varied image prompts optimized for engagement.
    """
    # Define modular components for the prompt
    core_theme = "A lone wanderer, male, with weathered features and rugged attire, in a vast, post-apocalyptic desert of black glass sand under a crimson sun."
    
    shot_types = [
        "Epic wide shot", "Dynamic low-angle shot", "Intense medium close-up",
        "Cinematic full-body shot", "Over-the-shoulder perspective"
    ]
    styles = [
        "Digital concept art, hyper-detailed, trending on ArtStation",
        "Cinematic film still, moody lighting, anamorphic lens flare",
        "Photorealistic matte painting, epic scale, breathtaking view",
        "Unreal Engine 5 render, octane render, intricate detail"
    ]
    dynamic_elements = [
        "swirling atmospheric dust and embers", "crackling energy and glowing runes",
        "dramatic god rays breaking through storm clouds", "motion blur suggesting fast movement",
        "a shallow depth of field focusing on the character"
    ]

    prompts = []
    for i in range(num_variations):
        # Select random components to ensure variety
        shot = random.choice(shot_types)
        style = random.choice(styles)
        element = random.choice(dynamic_elements)

        # Construct a more powerful, context-aware prompt
        prompt = f"""
        **Scene:** Based on the sentence: "{sentence}".
        **Core Visual:** {core_theme}.
        **Shot & Composition:** {shot}, focusing on the main character's interaction with the environment or object.
        **Atmosphere & Elements:** Incorporate {element}. The mood is mysterious, epic, and full of latent power.
        **Art Style:** {style}. Emphasize dramatic, cinematic lighting with high contrast between deep shadows and brilliant highlights (crimson, gold).
        **Output:** A single, breathtaking 4K image. No text or watermarks.
        """
        
        # This is a placeholder for the actual API call to generate the prompt text.
        # In a real scenario, you might use another LLM call to refine this structured prompt
        # into a final, polished paragraph. For this script, we'll use it directly.
        final_prompt_text = " ".join(prompt.replace("\n", "").split())
        prompts.append(final_prompt_text)

    print(f"Generated {len(prompts)} prompts for sentence {sentence_idx}.")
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
                print(f"Generating image {idx}.{v_idx}/{len(sentences)}: {prompt[:100]}...")
                
                # Using a placeholder for image generation as the API call is external
                # In a real scenario, this would call the image generation model
                image_response_content = client.models.generate_content(
                    model="gemini-2.0-flash-preview-image-generation", # Example model
                    contents=prompt,
                    config=GenerateContentConfig(response_modalities=[Modality.TEXT, Modality.IMAGE])
                )
                
                for part in image_response_content.candidates[0].content.parts:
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
    
    # # Create video with enhancements
    create_video(audio_path, "generated_images", variations_per_sentence=3)
    print("Process completed successfully!")

if __name__ == "__main__":
    main()
