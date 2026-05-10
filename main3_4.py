import os
import re
import time
import wave
import glob
import subprocess
import psutil
import cv2
import contextlib
import collections
from dotenv import load_dotenv
from google import genai

load_dotenv()
from google.genai import types
from google.genai.types import GenerateContentConfig, Modality
from PIL import Image, ImageDraw, ImageFont
from io import BytesIO
from moviepy import (ImageClip, AudioFileClip, VideoFileClip,
                           TextClip, CompositeVideoClip, VideoClip,
                           ColorClip)
import numpy as np
import textwrap
import random
import whisper  # OpenAI Whisper for word timestamps
import math


# ==============================================================================
# CONFIGURATION OPTIONS
# ==============================================================================
APPLY_IMAGE_ENHANCEMENTS = False
MAX_IMAGE_GEN_RETRIES = 3
WHISPER_MODEL_SIZE = "base"  # Options: tiny, base, small, medium, large
# ==============================================================================


# Individual Effect Controls
APPLY_CLAHE_ENHANCEMENT = False      # CLAHE contrast enhancement
APPLY_VIGNETTE_EFFECT = False        # Dark edges vignette
APPLY_ZOOM_PAN_EFFECTS = True       # Dynamic zoom and pan
APPLY_COLOR_SATURATION = False       # Color vibrancy boost
APPLY_BRIGHTNESS_CONTRAST = False    # Brightness/contrast adjustment
APPLY_SHARPENING_FILTER = True      # Edge sharpening
# ==============================================================================

# Initialize client
def initialize_client():
    return genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))

STORY = """
Say with divine aura: "There is no force like Shiva, the destroyer, whose dance can end worlds and weave new creation in a single step."
Say with enigmatic depth: "Once, when the gods quaked before the demon Andhaka—born of darkness and swollen with stolen power—even heaven itself shuddered."
Say with rising drama: "Andhaka lusted after Parvati, Shiva’s radiant consort, blind to the cosmic harmony his desire threatened to unravel."
Say with climactic action: "In a flash of wrath, Shiva erupted into the Tandava—the furious dance of dissolution—each step splitting mountains, each drumbeat cracking the sky."
Say with unstoppable power: "From that dance sprang countless avatars of Shiva, blades of living flame that clashed with Andhaka, every strike a verdict against arrogance."
Say with profound justice: "Yet amid the storm of destruction, Shiva offered the fallen demon a single breath to repent—proving that even annihilation kneels before compassion."
Say with eternal wisdom: "Thus it is that in the heart of chaos blazes the light of mercy: Shiva’s cosmic dance does not merely end what is corrupt—it clears a path for beginnings yet unimagined."
"""

# --- AUDIO GENERATION ---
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
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name='Rasalgethi')
                )
            )
        )
    )
    audio_data = response.candidates[0].content.parts[0].inline_data.data
    save_wave_file(wav_path, audio_data)
    print(f"Audio file generated: {wav_path}")
    return wav_path

# --- WHISPER WORD TIMING ANALYSIS ---
def get_word_timestamps_whisper(audio_path):
    """
    Use OpenAI Whisper to get precise word-level timestamps
    """
    print(f"\n--- Analyzing audio with Whisper ({WHISPER_MODEL_SIZE} model) ---")
    
    # Load Whisper model
    model = whisper.load_model(WHISPER_MODEL_SIZE)
    
    # Transcribe with word timestamps
    result = model.transcribe(audio_path, word_timestamps=True, verbose=True)
    
    # Extract word-level timing data
    word_timings = []
    sentence_timings = []
    
    for segment in result["segments"]:
        segment_words = []
        segment_text = segment["text"].strip()
        
        for word_info in segment.get("words", []):
            word_data = {
                "word": word_info["word"].strip(),
                "start": word_info["start"],
                "end": word_info["end"],
                "confidence": word_info.get("confidence", 1.0)
            }
            word_timings.append(word_data)
            segment_words.append(word_data)
        
        # Group words by sentences
        sentence_timings.append({
            "text": segment_text,
            "words": segment_words,
            "start": segment["start"],
            "end": segment["end"],
            "duration": segment["end"] - segment["start"]
        })
    
    print(f"Whisper found {len(word_timings)} words in {len(sentence_timings)} segments")
    
    # Print timing details
    for i, word in enumerate(word_timings[:10]):  # Show first 10 words
        print(f"  Word {i+1}: '{word['word']}' ({word['start']:.2f}s - {word['end']:.2f}s)")
    
    return word_timings, sentence_timings

# --- STORY PARSING ---
def parse_story(story_text):
    sentences = []
    for line in story_text.strip().split('\n'):
        if not line.strip(): 
            continue
        clean_line = re.sub(r'^Say [^:]+: ?[""]?', '', line).strip('""')
        sentences.append({
            "text": clean_line, 
            "word_count": len(clean_line.split())
        })
    return sentences

# --- IMAGE GENERATION ---
def generate_image_prompts(client, sentence, full_story, sentence_idx, num_variations=3):    
    context = f"""
    You are an AI art director creating a keyframe for a cinematic film. Your task is to generate a visually stunning and emotionally resonant image based on the following sentence:

    "{sentence}"

    This scene is part of a larger narrative. Use the full story context to ensure stylistic and narrative consistency:

    --- FULL STORY CONTEXT ---
    {full_story}
    --- END CONTEXT ---

    The current scene is sentence #{sentence_idx}. Your generated image prompt should be a masterpiece of digital art, worthy of a blockbuster film. Focus on creating a dynamic composition, evocative lighting, and a palpable mood.

    Now, based on all of the above, output **only** the final image prompt. Do not include any other text, explanations, or quotes.

    **Image Prompt:**
    
    "A breathtaking, ultra-detailed 8K cinematic still, in a 9:16 aspect ratio, perfect for a viral social media reel. The style is a blend of epic realism and subtle fantasy, reminiscent of a high-budget film.

    **Subject & Action:** Clearly define the main character(s) and what they are doing, based on the sentence. Describe their expressions, posture, and any micro-expressions that reveal their inner emotional state. Capture a moment of peak action or emotion.

    **Cinematography & Composition:**
    - **Camera Shot:** Specify the shot type (e.g., extreme close-up on the character's eyes, a sweeping wide shot of a fantastical landscape, a dynamic low-angle shot to convey power).
    - **Lens & Focus:** Use a cinematic lens (e.g., anamorphic for a wide, epic feel, or a prime lens for intimate, sharp focus). Employ a shallow depth of field to draw attention to the subject, with a beautifully blurred bokeh background.
    - **Lighting:** Describe the lighting like a cinematographer. Is it dramatic Rembrandt lighting with deep shadows? Soft, ethereal backlighting that creates a halo effect? The harsh glare of a neon-lit futuristic city? The lighting should sculpt the scene and set the mood.
    - **Color Grade:** Specify a distinct color palette that enhances the mood (e.g., cool, desaturated blues for a somber scene; warm, golden tones for a moment of triumph; or a vibrant, triadic color scheme for a scene of magical wonder).

    **Environment & World-building:**
    - **Setting:** Describe the immediate surroundings with rich, sensory details. What textures, materials, and architectural styles are present?
    - **Atmosphere:** What is in the air? Swirling mist, magical particles, blowing sand, pouring rain, or futuristic holographic data streams? These details add depth and dynamism.

    **Dynamic Elements for Video:**
    - **Motion:** Incorporate a sense of movement. Is hair or clothing caught in the wind? Is there a subtle motion blur on a fast-moving object? Are leaves or sparks swirling through the frame? This makes the still image feel like a captured moment from a video.
    
    Example Prompt Structure:
    "An 8K, 9:16 cinematic still of a lone warrior, her face a mask of fierce determination. Extreme close-up on her eyes, reflecting a burning city. She wears battle-worn, futuristic armor, glowing with faint blue energy. Dynamic low-angle shot, making her appear heroic. Lighting is stark and dramatic, with a single key light casting long shadows. The color grade is steely blue and fiery orange. In the background, out-of-focus embers drift through the smoky air, creating a sense of chaotic motion. Style of a modern sci-fi epic."
    """
    
    variation_types = [
        "a different camera angle (e.g., high-angle, Dutch angle, point-of-view shot)",
        "an alternate character pose or a more intense emotional expression",
        "a dramatic shift in lighting (e.g., from day to night, or from natural to magical light)",
        "a focus on a different element of the scene (e.g., a close-up on a key object)",
        "a more abstract or surrealist interpretation of the scene"
    ]
    
    prompts = []
    for i in range(num_variations):
        variation = variation_types[i % len(variation_types)]
        
        variation_instruction = f"""
        Variation {i+1}: 
        - Create a unique and compelling composition using {variation}.
        - Maintain the core narrative and emotional tone of the sentence.
        - Ensure the visual style is consistent with a high-end cinematic production.
        """
        
        full_prompt = context + variation_instruction
        
        prompt_response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=full_prompt
        )
        
        cleaned_prompt = prompt_response.text.strip().replace("Image Prompt:", "").strip()
        prompts.append(cleaned_prompt)
    
    return prompts

def generate_images(client, sentences_data, full_story, output_dir="generated_images", variations_per_sentence=3):
    os.makedirs(output_dir, exist_ok=True)
    image_paths = []
    
    for idx, sentence_info in enumerate(sentences_data, start=1):
        sentence, word_count = sentence_info['text'], sentence_info['word_count']
        prompts = generate_image_prompts(client, sentence, full_story, sentence_idx=idx, num_variations=variations_per_sentence)
        
        for v_idx, prompt in enumerate(prompts, start=1):
            for attempt in range(MAX_IMAGE_GEN_RETRIES):
                try:
                    print(f"Generating image {idx}.{v_idx} (Attempt {attempt+1}): {prompt[:100]}...")
                    image_response_content = client.models.generate_content(
                        model="gemini-2.0-flash-preview-image-generation",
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
                            break
                    break
                except Exception as e:
                    print(f"Error on attempt {attempt+1}: {str(e)}")
                    if attempt < MAX_IMAGE_GEN_RETRIES - 1: 
                        time.sleep(2)
                    else: 
                        print(f"!! FAILED to generate image {idx}.{v_idx}. Skipping.")
            time.sleep(1)
    
    print(f"Generated {len(image_paths)}/{len(sentences_data)*variations_per_sentence} images")
    return image_paths

# --- UTILITY FUNCTIONS ---
def kill_ffmpeg_processes():
    for proc in psutil.process_iter(['name']):
        try:
            if proc.info['name'] and 'ffmpeg' in proc.info['name'].lower():
                proc.terminate()
        except (psutil.NoSuchProcess, psutil.AccessDenied): 
            continue


def get_image_for_time(current_time, sentence_timings, image_folder):
    """
    Selects an image for the current time, ensuring each of a sentence's
    image variations are displayed for an equal duration within that
    sentence's timeframe, as determined by Whisper.
    
    For example, if a sentence is 12 seconds long and has 3 images,
    each image will be displayed for exactly 4 seconds.
    """
    # Get a sorted list of all available image files
    image_files = sorted(
        [os.path.join(image_folder, f) for f in os.listdir(image_folder) if f.endswith('.png')],
        key=lambda f: (int(os.path.basename(f).split('_')[0]), int(os.path.basename(f).split('_')[1]))
    )

    if not image_files:
        print("Warning: No images found in the specified folder.")
        return None

    # --- Step 1: Identify the correct sentence using Whisper timings ---
    current_sentence_info = None
    sentence_idx_for_images = 1 # Default to the first sentence
    for i, sentence_info in enumerate(sentence_timings):
        # This is where we use the Whisper data to find which sentence is active
        if sentence_info['start'] <= current_time < sentence_info['end']:
            current_sentence_info = sentence_info
            sentence_idx_for_images = i + 1
            break
    
    # Handle cases where the time is past the last spoken word
    if current_sentence_info is None and current_time > 0:
        if sentence_timings:
            current_sentence_info = sentence_timings[-1]
            sentence_idx_for_images = len(sentence_timings)
        else:
            # Fallback if sentence_timings is empty
            return image_files[0]

    # --- Step 2: Get the images and timing for the identified sentence ---
    sentence_images = [
        img for img in image_files 
        if os.path.basename(img).startswith(f"{sentence_idx_for_images}_")
    ]

    if not sentence_images:
        # If no specific images exist for this sentence, fallback to the first available image
        return image_files[0]

    sentence_duration = current_sentence_info['end'] - current_sentence_info['start']
    image_count = len(sentence_images)
    
    # Avoid division by zero if sentence has no duration or no images
    if sentence_duration <= 0 or image_count == 0:
        return sentence_images[0] if sentence_images else image_files[0]

    # --- Step 3: Calculate which image to display based on equal time slices ---
    # This is the core logic that implements your requirement
    duration_per_image = sentence_duration / image_count
    time_into_sentence = current_time - current_sentence_info['start']
    
    # Determine the index of the image to show
    # math.floor ensures we get a clean integer index
    image_index = math.floor(time_into_sentence / duration_per_image)
    
    # Clamp the index to prevent it from going out of bounds
    image_index = max(0, min(image_index, image_count - 1))

    return sentence_images[image_index]



# (Ensure your other functions like kill_ffmpeg_processes and your global constants are defined)

def create_video_with_whisper_timing(audio_path, word_timings, sentence_timings, image_folder, 
                                     output_path="Mahabharat_Video_Whisper_Synced.mp4"):
    """
    Create video using precise Whisper word timestamps with configurable effects and robust audio handling.
    """
    print("\n--- Creating Video with Whisper Word Timing ---")
    print(f"Effects enabled: CLAHE={APPLY_CLAHE_ENHANCEMENT}, Vignette={APPLY_VIGNETTE_EFFECT}, Zoom/Pan={APPLY_ZOOM_PAN_EFFECTS}")
    print(f"                 Saturation={APPLY_COLOR_SATURATION}, Brightness={APPLY_BRIGHTNESS_CONTRAST}, Sharpening={APPLY_SHARPENING_FILTER}")

    frame_size, fps = (1080, 1920), 24
    font_path = r"D:\Video\SL\fonts\YatraOne-Regular.ttf"
    base_font_size, fill_color, stroke_color, stroke_width = 90, (255, 255, 255), (0, 0, 0), 5
    vertical_position = frame_size[1] // 2 + 150
    zoom_rate, pan_direction = 1.05, 1
    popup_duration, popup_scale_factor = 0.3, 1.3

    # Create video writer
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, frame_size)

    # Load font
    try:
        base_font = ImageFont.truetype(font_path, base_font_size)
    except IOError:
        print(f"Warning: Font not found at {font_path}. Using default font.")
        base_font = ImageFont.load_default()

    # Create vignette effect (only if enabled)
    vignette = None
    if APPLY_VIGNETTE_EFFECT:
        print("Creating vignette effect...")
        vignette = np.zeros((frame_size[1], frame_size[0], 3), dtype="uint8")
        radius = np.sqrt(((frame_size[1]/2)**2) + ((frame_size[0]/2)**2))
        for i in range(frame_size[1]):
            for j in range(frame_size[0]):
                dist = np.sqrt((i-frame_size[1]/2)**2 + (j-frame_size[0]/2)**2)
                vignette[i, j] = int(255 * (dist / radius) ** 2.0)
        vignette = cv2.bitwise_not(vignette)
        vignette = cv2.GaussianBlur(vignette, (151, 151), 0)

    # Get total duration from audio file itself for the main loop
    # This is more reliable than summing up timings which might have gaps
    with contextlib.closing(AudioFileClip(audio_path)) as audio_clip_for_duration:
        total_duration = audio_clip_for_duration.duration

    current_time = 0.0
    frame_duration = 1.0 / fps
    frame_count = 0
    
    while current_time < total_duration:
        # Find current word
        current_word_info = None
        for word_info in word_timings:
            if word_info['start'] <= current_time < word_info['end']:
                current_word_info = word_info
                break

        # Get appropriate image
        image_path = get_image_for_time(current_time, sentence_timings, image_folder)

        if image_path and os.path.exists(image_path):
            # Load image
            raw_image = Image.open(image_path)
            
            # Apply zoom and pan effects (if enabled)
            if APPLY_ZOOM_PAN_EFFECTS:
                sentence_start, sentence_duration = 0, 1.0
                for sentence_info in sentence_timings:
                    if sentence_info['start'] <= current_time < sentence_info['end']:
                        sentence_start, sentence_duration = sentence_info['start'], sentence_info['duration']
                        break
                
                time_in_sentence = current_time - sentence_start
                progress = time_in_sentence / max(sentence_duration, 0.1) if sentence_duration > 0 else 0
                
                current_zoom = 1 + (zoom_rate - 1) * progress
                new_width, new_height = int(raw_image.width / current_zoom), int(raw_image.height / current_zoom)
                
                pan = (hash(image_path) % 2 - 0.5) * 2 * pan_direction
                pan_x = int((raw_image.width - new_width)/2 * (1 + pan * progress))
                pan_y = int((raw_image.height - new_height)/2)
                
                pan_x = max(0, min(pan_x, raw_image.width - new_width))
                pan_y = max(0, min(pan_y, raw_image.height - new_height))
                
                cropped_image = raw_image.crop((pan_x, pan_y, pan_x + new_width, pan_y + new_height))
                resized_image = cropped_image.resize(frame_size, Image.LANCZOS)
            else:
                resized_image = raw_image.resize(frame_size, Image.LANCZOS)

            current_image_cv = cv2.cvtColor(np.array(resized_image), cv2.COLOR_RGB2BGR)
        else:
            current_image_cv = np.zeros((frame_size[1], frame_size[0], 3), dtype=np.uint8)

        # Start with the processed image
        frame = current_image_cv.copy()

        # Apply optional effects
        if APPLY_CLAHE_ENHANCEMENT:
            lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
            l, a, b = cv2.split(lab)
            clahe = cv2.createCLAHE(clipLimit=4.0, tileGridSize=(6, 6))
            cl = clahe.apply(l)
            frame = cv2.cvtColor(cv2.merge((cl, a, b)), cv2.COLOR_LAB2BGR)
        if APPLY_BRIGHTNESS_CONTRAST:
            frame = cv2.convertScaleAbs(frame, alpha=1.1, beta=10)
        if APPLY_COLOR_SATURATION:
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            hsv[:, :, 1] = cv2.multiply(hsv[:, :, 1], 1.2)
            frame = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
        if APPLY_SHARPENING_FILTER:
            kernel = np.array([[-1,-1,-1], [-1,9,-1], [-1,-1,-1]])
            frame = cv2.filter2D(frame, -1, kernel)
        if APPLY_VIGNETTE_EFFECT and vignette is not None:
            frame = cv2.addWeighted(frame, 0.65, vignette, 0.35, 0)

        # Add current word text with animation
        if current_word_info:
            current_word = current_word_info['word']
            time_in_word = current_time - current_word_info['start']
            
            font_scale = 1.0
            if time_in_word < popup_duration:
                scale_progress = time_in_word / popup_duration
                font_scale = popup_scale_factor - (popup_scale_factor - 1.0) * scale_progress
            
            try:
                animated_font = ImageFont.truetype(font_path, int(base_font_size * font_scale))
            except IOError:
                animated_font = ImageFont.load_default()
            
            pil_img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            draw = ImageDraw.Draw(pil_img)
            bbox = draw.textbbox((0, 0), current_word, font=animated_font, stroke_width=stroke_width)
            x = (frame_size[0] - (bbox[2] - bbox[0])) / 2
            y = vertical_position - ((bbox[3] - bbox[1]) / 2)
            
            draw.text((x, y), current_word, font=animated_font, fill=fill_color,
                      stroke_width=stroke_width, stroke_fill=stroke_color, align="center")
            
            frame = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)

        # Write frame to video
        out.write(frame)
        current_time += frame_duration
        frame_count += 1
        
        if frame_count % (fps * 5) == 0:
            print(f"  Processing: {current_time:.1f}s / {total_duration:.1f}s")

    # --- Start of Final Combination Block ---
    out.release()
    print(f"Video frames completed: {frame_count} frames created.")
    
    print("Combining video with audio using a more robust method...")
    time.sleep(1) # Small delay to ensure the video file is fully released by the OS

    video_clip, audio_clip_to_add, final_clip = None, None, None # Initialize for finally block
    try:
        video_clip = VideoFileClip(output_path)
        audio_clip_to_add = AudioFileClip(audio_path)

        # Ensure audio does not exceed video length
        if audio_clip_to_add.duration > video_clip.duration:
            print(f"Audio duration ({audio_clip_to_add.duration:.2f}s) is longer than video duration ({video_clip.duration:.2f}s). Trimming audio.")
            audio_clip_to_add = audio_clip_to_add.subclipped(0, video_clip.duration)
        
        final_clip = video_clip.with_audio(audio_clip_to_add)
        final_output_path = "final_whisper_" + os.path.basename(output_path)

        print("Writing final video file with explicit audio parameters...")
        final_clip.write_videofile(final_output_path, 
                                   codec="libx264", 
                                   audio_codec="aac",
                                   temp_audiofile='temp-audio.m4a', 
                                   remove_temp=True,
                                   audio_bitrate="192k",
                                   fps=fps) # Use the same fps value

        print(f"\n✅ Whisper-synced video created successfully: {final_output_path}")
        return final_output_path

    except Exception as e:
        print(f"\n❌ An error occurred during the final video creation: {e}")
        return None

    finally:
        # Gracefully close all clips to release file handles
        if video_clip:
            video_clip.close()
        if audio_clip_to_add:
            audio_clip_to_add.close()
        if final_clip:
            final_clip.close()
        kill_ffmpeg_processes()
    # --- End of Final Combination Block ---



def map_story_to_word_timings(all_word_timings, story_text):
    """
    Maps a flat list of Whisper word timings to sentences from the STORY variable.

    This function creates accurate sentence timings by using the start time of the
    first word and the end time of the last word for each sentence as defined in the story.

    Args:
        all_word_timings (list): A flat list of word timing dicts from Whisper.
        story_text (str): The original STORY string.

    Returns:
        list: A list of accurately timed sentence dicts.
    """
    print("\n--- Mapping word timings to sentences from STORY variable ---")
    
    # Get the sentences as defined in the STORY text
    story_sentences = parse_story(story_text)
    
    # Create a new, accurate list for our sentence timings
    accurate_sentence_timings = []
    
    current_word_index = 0
    for i, sentence_data in enumerate(story_sentences):
        num_words_in_sentence = sentence_data['word_count']
        
        # Check if we have enough words left in the Whisper output
        if current_word_index + num_words_in_sentence > len(all_word_timings):
            print(f"⚠️ Warning: Mismatch in word count for sentence {i+1}. The STORY text may not match the audio.")
            print(f"   Sentence: '{sentence_data['text']}'")
            print(f"   Expected {num_words_in_sentence} words, but only {len(all_word_timings) - current_word_index} remain.")
            break
            
        # Get the words from Whisper that belong to this sentence
        sentence_words = all_word_timings[current_word_index : current_word_index + num_words_in_sentence]
        
        # Define the sentence timing: first word's start to last word's end
        start_time = sentence_words[0]['start']
        end_time = sentence_words[-1]['end']
        
        accurate_sentence_timings.append({
            'text': sentence_data['text'],
            'start': start_time,
            'end': end_time,
            'duration': end_time - start_time,
            'words': sentence_words # Storing the words can be useful for debugging
        })
        
        # Move the index for the next sentence
        current_word_index += num_words_in_sentence

    print(f"✅ Successfully created {len(accurate_sentence_timings)} accurate sentence timings.")
    return accurate_sentence_timings


def main():
    print("=== WHISPER-ENHANCED VIDEO GENERATION ===")
    
    client = initialize_client()
    
    # Setup directories
    os.makedirs("Audio", exist_ok=True)
    os.makedirs("generated_images", exist_ok=True)
    
    # --- Step 1: Generate or load audio ---
    original_audio_path = r"Audio/Mahabharat.wav"
    if not os.path.exists(original_audio_path):
        print("--- Generating Audio ---")
        original_audio_path = generate_audio(client, STORY)
    else:
        print(f"--- Using existing audio: {original_audio_path} ---")

    # --- Step 2: Get all word timestamps from Whisper ---
    try:
        # We only need the flat list of all words from Whisper's output
        all_word_timings, _ = get_word_timestamps_whisper(original_audio_path)
        if not all_word_timings:
            print("\n❌ Whisper did not return any word timings. Cannot proceed.")
            return
            
    except Exception as e:
        print(f"\n❌ Whisper analysis failed: {str(e)}")
        return

    # --- Step 3: Create accurate sentence timings using our new function ---
    sentence_timings = map_story_to_word_timings(all_word_timings, STORY)
    
    # --- Step 4: Generate images if needed ---
    if not os.listdir("generated_images"):
        print("\n--- Generating Images ---")
        story_sentences = parse_story(STORY)
        generate_images(client, story_sentences, full_story=STORY, variations_per_sentence=3)
    else:
        print(f"\n--- Using existing images ({len(os.listdir('generated_images'))} files) ---")
    
    # --- Step 5: Create the final video with accurate timings ---
    create_video_with_whisper_timing(
        original_audio_path,
        all_word_timings,  # For animating the words/subtitles
        sentence_timings,  # For syncing the images perfectly
        "generated_images"
    )
    
    print("\n🎉 Process completed successfully!")


if __name__ == "__main__":
    main()

