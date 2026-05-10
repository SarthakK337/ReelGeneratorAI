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
from moviepy import (AudioFileClip, VideoFileClip,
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
# ==============================================================================... # Individual Effect Controls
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


# List of stories (each with a name and text)
STORIES = [
#     {
#         "name": "Episode — Sukanya & Chyavana The Reborn Husband",
#         "text": """
# Say with startling hook: "She poked two glowing 'fireflies'—and realized too late they were a sage’s eyes."
# Say with tense setup: "Princess Sukanya’s prank blinded ancient Chyavana, and her father offered her hand to atone for the harm."
# Say with sensual twist: "When the divine healers arrived, they offered a cure—and a choice: step into the sacred lake and emerge as youth reborn."
# Say with identity game: "Three identical men rose from the water; Sukanya had to choose her husband by feel, not face."
# Say with heart-first reveal: "She touched the one whose breath she knew in the dark—choosing love over appearances."
# Say with moral spark: "Beauty can be gifted; recognition must be earned—eyes can lie, memory cannot."
# """
#     },
#     {
#         "name": "Episode — Rishyashringa The Boy Who Brought Rain",
#         "text": """
# Say with curious hook: "A monk raised without ever seeing a woman… until a kingdom hired seduction to end a drought."
# Say with cinematic setup: "Rishyashringa, pure as the first monsoon, lived in a forest of vows while a parched land begged the skies for mercy."
# Say with forbidden plan: "Courtesans disguised as ascetics lured him to the city with songs sweeter than prayer."
# Say with storm-turn: "The moment his feet crossed the boundary, clouds broke like drums—rain followed innocence out of the woods."
# Say with tender after: "He married Princess Shanta, learning that purity doesn’t fear love—it teaches it how to bless the world."
# Say with viral question: "Is temptation always a fall, or sometimes a bridge to destiny?"
# """
#     },
#     {
#         "name": "Episode — Gajendra The Elephant Who Called the Sky",
#         "text": """
# Say with primal hook: "A king in an elephant’s body fought a crocodile for a thousand years—and won by letting go."
# Say with struggle beat: "Tusks gored, legs dragged, herd crying from the bank, he raised a lotus with his trunk and offered it upward."
# Say with thunder entry: "The discus flashed; the chain snapped; the river stilled—help arrives fastest when pride sinks first."
# Say with soul twist: "The crocodile rose free of his curse, the elephant remembered he was more than muscle, and the waters learned a hymn."
# Say with heart note: "Strength lifts boulders; surrender lifts worlds."
# """
#     },
#     {
#         "name": "Episode — Kacha & Devayani Love, Death, and a Stomach Exit",
#         "text": """
# Say with jaw-drop hook: "He learned the secret to revive the dead—by being killed, eaten, and reborn out of his guru’s body."
# Say with high stakes: "Kacha served the master of immortality while enemies butchered him again and again; each time the mantra pulled him back."
# Say with grisly twist: "The last time, they hid him inside the guru himself; to revive the student, the teacher had to die—and then be revived from within."
# Say with shattered romance: "The guru’s daughter loved him, but he refused marriage, honoring the bond that made her his sister by knowledge."
# Say with double curse: "Love turned to fury, and words turned to chains—he could revive the dead, but never marry her; she would marry a king, but never know peace."
# Say with takeaway: "Power without boundaries becomes poison; devotion without detachment becomes prison."
# """
#     },
#     {
#         "name": "Episode — King Shibi The Heart on the Scale",
#         "text": """
# Say with razor hook: "A dove begged for life; a hawk demanded justice; a king put his own flesh on the scale."
# Say with courtroom setup: "‘Give me the bird or match its weight in meat,’ the predator said; the balance mocked every slice the king surrendered."
# Say with brink moment: "When the plate still dipped, he placed his heart—ready to pay the price for mercy with his breath."
# Say with unveiling: "Predator and prey shed their feathers—gods in disguise, testing if compassion can outweigh law."
# Say with burn-in lesson: "Fairness counts grams; compassion breaks scales."
# """
#     },
    {
        "name": "Episode — Pururavas & Urvashi The Night Lightning Broke a Promise",
        "text": """
Say with sultry hook: "A mortal won a celestial lover—with three rules and one thunderclap waiting to end it."
Say with dream phase: "Urvashi set the terms: never show yourself naked before me, keep our lambs safe, and never boast you possess me."
Say with trap sprung: "Goblins stole the lambs at midnight; he chased them unclothed, lightning tore the dark, and promises shattered in white fire."
Say with aftermath ache: "She vanished to the sky, leaving him with echoes and a garden that remembered her footsteps."
Say with soft wisdom: "Love born of conditions dies at the first storm; love born of freedom survives the seasons."
"""
    },
    {
        "name": "Episode — Muchukunda The King Who Slept Like a Volcano",
        "text": """
Say with grim hook: "He earned a nap so powerful it turned intruders to ash."
Say with ancient deal: "After saving heaven’s army, Muchukunda asked for one boon—sleep without interruption until fate woke him."
Say with spark and blaze: "Centuries later, a marauder stumbled into his cave and kicked the ‘statue’ awake—the gaze alone was fire enough."
Say with awakening truth: "He stepped outside to find his era gone, ambitions cooled, and the world new as a dawn after lava."
Say with quiet moral: "Some rests don’t restore strength; they reset the soul."
"""
    }
]



# --- AUDIO GENERATION ---
def save_wave_file(filename, pcm, channels=1, rate=24000, sample_width=2):
    with wave.open(filename, "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(sample_width)
        wf.setframerate(rate)
        wf.writeframes(pcm)



def generate_audio(client, story_name, story_text, output_dir):
    """
    Generates an audio file with a name based on the story_name.
    """
    os.makedirs(output_dir, exist_ok=True)
    # CORRECTED: The wav_path is now unique to the story name.
    wav_path = os.path.join(output_dir, f"{story_name}.wav")
    
    response = client.models.generate_content(
        model="gemini-2.5-flash-preview-tts",
        contents=story_text,
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name='Autonoe')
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
    
    model = whisper.load_model(WHISPER_MODEL_SIZE)
    result = model.transcribe(audio_path, word_timestamps=True, verbose=True)
    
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
        
        sentence_timings.append({
            "text": segment_text,
            "words": segment_words,
            "start": segment["start"],
            "end": segment["end"],
            "duration": segment["end"] - segment["start"]
        })
    
    print(f"Whisper found {len(word_timings)} words in {len(sentence_timings)} segments")
    for i, word in enumerate(word_timings[:10]):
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



def generate_image_prompts(client, sentence, full_story, sentence_idx, num_variations=3):
    # Japanese Anime Style Krishna Episodes — Prompt Context
    context = f"""
    You are an anime art director creating a keyframe for a Japanese anime adaptation of mahabharat stories episodes. Your task is to generate a visually stunning and emotionally resonant anime image based on the following sentence:
    "{sentence}"
    This scene is part of a larger narrative. Use the full story context to ensure stylistic and narrative consistency:
    --- FULL STORY CONTEXT ---
    {full_story}
    --- END CONTEXT ---
    The current scene is sentence #{sentence_idx}. Your generated image prompt must be a masterpiece of high-end anime art, worthy of a blockbuster series opening. Focus on dynamic composition, expressive character acting, sakuga-quality motion, and evocative lighting with reverent cultural accuracy.


    Now, based on all of the above, output only the final image prompt text. Do not include any other text, explanations, headings, or quotes.


    A breathtaking, ultra-detailed 8K anime cinematic still, in a 9:16 aspect ratio. The style is Japanese anime blending epic shonen dynamism with lyrical fantasy—clean cel shading, variable line weight, high-contrast lighting, painterly skies, and ufotable-grade glow effects. Maintain cultural respect and authenticity for charectore iconography.


    Subject & amp; Action:
    - Define the main character(s) with expressive anime facial features: large emotive eyes with star/spark catchlights, subtle blush/tear sheen when relevant, sharp linework, stylized hair highlights, and nuanced micro-expressions (serenity, playful mischief, fierce protection, divine compassion).
    - Include respectful elements: for all charectores.
    - Capture a peak emotional/action beat with sakuga posing: dynamic arcs, twist/contrapposto, flowing cloth, silhouette clarity, elegant exaggeration.


    Cinematography & amp; Composition:
    - Camera Shot: Choose a cinematic anime shot (extreme close-up on luminous eyes, dynamic low-angle hero shot, sweeping wide establishing shot with parallax layers, high-angle tension, Dutch angle, or POV through reeds/trees).
    - Lens &amp; Focus: Emulate an anime virtual lens—35mm prime for intimacy or 24mm anamorphic feel for epic scale; shallow depth of field with creamy anime bokeh (hexagonal/heart-shaped highlights); soft chromatic bloom around highlights; controlled focus falloff to keep image readability.
    - Lighting: Stylized anime lighting—rim-lit sakuga glow, ethereal backlight halos, god rays through dust/mist, moonlit bioluminescence for divine moments, lightning strobe for battles, painterly bounce from sari/dhoti colors; specular hair and jewelry glints.
    - Color Grade: Bold, harmonious palettes with subtle gradient ramps and gentle film grain:
      
      • Heroic action: electric cyan, royal indigo, molten sunset oranges
      • Pastoral Vrindavan: lush emeralds, warm saffron, soft sky gradients
      • Mythic night: deep ultramarine, silver moonlight, magenta rim glows


    Environment & amp; World-building:
    - Setting: Rich, hand-painted anime backgrounds with layered parallax—Vrindavan forests, Yamuna riverbanks, Gokul's clay-and-lime architecture, palace courtyards, storm-lashed skies, or cosmic vistas—with authentic Indic motifs, textiles, carvings, and materials.
    - Atmosphere: Dynamic particles and divine effects—floating motes, shimmering dust, drifting flower petals, rain streaks, flute-note glyph trails, glowing mantra sigils, lotus light motes, storm sparks, mist and water spray; tasteful energy auras.


    Stylistic Directives:
    - Japanese Anime Specifics: crisp cel shading with soft gradient ramps; clean lineart with variable line weight; specular hair highlights; stylized clouds/water; expressive eyes; limited but purposeful texture; painterly skies; controlled bloom and lens dirt for glow.
    - Sakuga Emphasis: accentuated poses, cloth dynamics, hair flow, energy effects, ground crack/deformation and water displacement in climaxes; meticulous effects animation.
    - Divine Effects: subtle mandala halos, peacock feather glints, flute aura, lotus light motifs, Vaishnava tilak detail; elegant and reverent, avoiding caricature.


    Cultural Sensitivity:
    - Portray charector and associated figures with respect; preserve traditional attire and symbolism while embracing anime aesthetics; avoid kitsch or inappropriate exaggeration.


    MUST-HAVE DETAILS:
    - 9:16 aspect ratio
    - image readability: strong silhouette, clear focal hierarchy, bold value separation, legible facial features at small sizes.


    Example Prompt Structure:
    An 8K, 9:16 anime cinematic still of Krishna mid-leap above the Yamuna, eyes serene yet resolute, a soft smile of divine compassion. Dynamic low-angle hero shot; flowing yellow dhoti and peacock feather flicker in the wind; flute at his waist. Sakuga energy swirls around his feet as spiraling water forms lotus-shaped arcs. Lighting is ethereal backlight with radiant rim glows and god rays through mist. Color grade blends luminous celeste blue skin tones with gold accents and deep indigo river shadows. Background: hand-painted Vrindavan riverbank with layered parallax trees and temple silhouettes; drifting petals and shimmering divine dust. Shallow DOF with creamy anime bokeh; 35mm prime feel. Speed lines and subtle motion blur accent the leap; lotus light motes trail behind. Style of high-end shonen fantasy with lyrical Ghibli-like environments and respectful Krishna iconography.
    """


    # Variation directives tailored for anime thumbnails
    variation_types = [
        "a different anime camera angle (e.g., high-angle, Dutch angle, POV through Yamuna reeds, extreme close-up on eyes)",
        "an alternate character pose or heightened expression (protective glare, playful flute-smile, tranquil cosmic focus)",
        "a dramatic lighting shift (golden-hour pastoral to moonlit divine glow; storm-lit lightning key; festival lantern warmth)",
        "a focus on a different element (close-up on Krishna's hand on the flute, peacock feather glint, lotus halo, anklet bells)",
        "a more abstract or surrealist interpretation (ink-wash silhouettes, cosmic mandala space, stylized water ribbons/sumi-e waves)"
    ]


    prompts = []
    for i in range(num_variations):
        variation = variation_types[i % len(variation_types)]
        variation_instruction = f"""
        Variation {i+1}:
        - Create a unique and compelling anime composition using {variation}.
        - Maintain the core narrative and emotional tone of the sentence.
        - Ensure the visual style is consistent with high-end Japanese anime production and thumbnail clarity.
        - Output only the final image prompt text, no labels or extra commentary.
        """
        full_prompt = context + variation_instruction
        prompt_response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=full_prompt
        )
        # Add None check here
        if prompt_response.text is None:
            print(f"Warning: API returned None for prompt {i+1}. Using fallback.")
            cleaned_prompt = f"A high-quality anime scene depicting: {sentence}"
        else:
            cleaned_prompt = (
                prompt_response.text
                .strip()
                .replace("Image Prompt:", "")
                .replace("**Image Prompt:**", "")
                .replace('"', '')
                .strip()
            )
        prompts.append(cleaned_prompt)


    return prompts



def check_missing_images(sentences_data, images_dir, variations_per_sentence=3):
    """
    Check which images are missing and return a list of missing image specifications.
    Returns: List of tuples (sentence_idx, variation_idx, sentence_info)
    """
    missing_images = []
    
    for idx, sentence_info in enumerate(sentences_data, start=1):
        word_count = sentence_info['word_count']
        
        for v_idx in range(1, variations_per_sentence + 1):
            expected_filename = f"{idx}_{v_idx}_{word_count}.png"
            expected_path = os.path.join(images_dir, expected_filename)
            
            if not os.path.exists(expected_path):
                missing_images.append((idx, v_idx, sentence_info))
                
    return missing_images


def generate_missing_images(client, missing_images, full_story, output_dir):
    """
    Generate only the missing images specified in the missing_images list.
    """
    if not missing_images:
        print("All images already exist. Skipping image generation.")
        return []
    
    print(f"Found {len(missing_images)} missing images. Generating them now...")
    
    os.makedirs(output_dir, exist_ok=True)
    generated_paths = []
    
    # Group missing images by sentence for efficient prompt generation
    sentence_groups = {}
    for sentence_idx, variation_idx, sentence_info in missing_images:
        if sentence_idx not in sentence_groups:
            sentence_groups[sentence_idx] = {'sentence_info': sentence_info, 'variations': []}
        sentence_groups[sentence_idx]['variations'].append(variation_idx)
    
    for sentence_idx, group_data in sentence_groups.items():
        sentence_info = group_data['sentence_info']
        needed_variations = group_data['variations']
        sentence = sentence_info['text']
        word_count = sentence_info['word_count']
        
        print(f"Generating missing variations for sentence {sentence_idx}: {needed_variations}")
        
        # Generate prompts for this sentence (we'll only use the ones we need)
        max_variations_needed = max(needed_variations)
        prompts = generate_image_prompts(client, sentence, full_story, 
                                       sentence_idx=sentence_idx, 
                                       num_variations=max_variations_needed)
        
        # Generate only the missing variations
        for v_idx in needed_variations:
            prompt_idx = v_idx - 1  # Convert to 0-based index
            if prompt_idx < len(prompts):
                prompt = prompts[prompt_idx]
                
                for attempt in range(MAX_IMAGE_GEN_RETRIES):
                    try:
                        print(f"Generating missing image {sentence_idx}.{v_idx} (Attempt {attempt+1}): {prompt[:100]}...")
                        image_response_content = client.models.generate_content(
                            model="gemini-2.0-flash-preview-image-generation",
                            contents=prompt,
                            config=GenerateContentConfig(response_modalities=[Modality.TEXT, Modality.IMAGE])
                        )
                        
                        for part in image_response_content.candidates[0].content.parts:
                            if part.inline_data:
                                img = Image.open(BytesIO(part.inline_data.data))
                                img_path = os.path.join(output_dir, f"{sentence_idx}_{v_idx}_{word_count}.png")
                                img.save(img_path)
                                generated_paths.append(img_path)
                                print(f"Saved missing image: {img_path}")
                                break
                        break
                    except Exception as e:
                        print(f"Error on attempt {attempt+1}: {str(e)}")
                        if attempt < MAX_IMAGE_GEN_RETRIES - 1: 
                            time.sleep(63)
                        else: 
                            print(f"!! FAILED to generate missing image {sentence_idx}.{v_idx}. Skipping.")
                time.sleep(73)
    
    print(f"Generated {len(generated_paths)} missing images")
    return generated_paths


def generate_images(client, sentences_data, full_story, output_dir, variations_per_sentence=3):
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
                        time.sleep(63)
                    else: 
                        print(f"!! FAILED to generate image {idx}.{v_idx}. Skipping.")
            time.sleep(73)
    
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
    image_files = sorted(
        [os.path.join(image_folder, f) for f in os.listdir(image_folder) if f.endswith('.png')],
        key=lambda f: (int(os.path.basename(f).split('_')[0]), int(os.path.basename(f).split('_')[1]))
    )


    if not image_files:
        print("Warning: No images found in the specified folder.")
        return None


    current_sentence_info = None
    sentence_idx_for_images = 1
    for i, sentence_info in enumerate(sentence_timings):
        if sentence_info['start'] <= current_time < sentence_info['end']:
            current_sentence_info = sentence_info
            sentence_idx_for_images = i + 1
            break
    
    if current_sentence_info is None and current_time > 0:
        if sentence_timings:
            current_sentence_info = sentence_timings[-1]
            sentence_idx_for_images = len(sentence_timings)
        else:
            return image_files[0]


    sentence_images = [
        img for img in image_files 
        if os.path.basename(img).startswith(f"{sentence_idx_for_images}_")
    ]


    if not sentence_images:
        return image_files[0] if image_files else None


    sentence_duration = current_sentence_info['end'] - current_sentence_info['start']
    image_count = len(sentence_images)
    
    if sentence_duration <= 0 or image_count == 0:
        return sentence_images[0] if sentence_images else (image_files[0] if image_files else None)


    duration_per_image = sentence_duration / image_count
    time_into_sentence = current_time - current_sentence_info['start']
    image_index = math.floor(time_into_sentence / duration_per_image)
    image_index = max(0, min(image_index, image_count - 1))


    return sentence_images[image_index]


def create_video_with_whisper_timing(audio_path, word_timings, sentence_timings, image_folder, output_path):
    print("\n--- Creating Video with Whisper Word Timing ---")
    print(f"Effects enabled: CLAHE={APPLY_CLAHE_ENHANCEMENT}, Vignette={APPLY_VIGNETTE_EFFECT}, Zoom/Pan={APPLY_ZOOM_PAN_EFFECTS}")
    print(f"                 Saturation={APPLY_COLOR_SATURATION}, Brightness={APPLY_BRIGHTNESS_CONTRAST}, Sharpening={APPLY_SHARPENING_FILTER}")


    frame_size, fps = (1080, 1920), 24
    font_path = r"D:\Video\SL\fonts\YatraOne-Regular.ttf"
    base_font_size, fill_color, stroke_color, stroke_width = 90, (255, 255, 255), (0, 0, 0), 5
    vertical_position = frame_size[1] // 2 + 150
    zoom_rate, pan_direction = 1.05, 1
    popup_duration, popup_scale_factor = 0.3, 1.3


    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, frame_size)


    try:
        base_font = ImageFont.truetype(font_path, base_font_size)
    except IOError:
        print(f"Warning: Font not found at {font_path}. Using default font.")
        base_font = ImageFont.load_default()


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


    with contextlib.closing(AudioFileClip(audio_path)) as audio_clip_for_duration:
        total_duration = audio_clip_for_duration.duration


    current_time = 0.0
    frame_duration = 1.0 / fps
    frame_count = 0
    
    while current_time < total_duration:
        current_word_info = None
        for word_info in word_timings:
            if word_info['start'] <= current_time < word_info['end']:
                current_word_info = word_info
                break


        image_path = get_image_for_time(current_time, sentence_timings, image_folder)


        if image_path and os.path.exists(image_path):
            raw_image = Image.open(image_path)
            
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


        frame = current_image_cv.copy()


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


        out.write(frame)
        current_time += frame_duration
        frame_count += 1
        
        if frame_count % (fps * 5) == 0:
            print(f"  Processing: {current_time:.1f}s / {total_duration:.1f}s")


    out.release()
    print(f"Video frames completed: {frame_count} frames created.")
    
    print("Combining video with audio using a more robust method...")
    time.sleep(1)


    video_clip, audio_clip_to_add, final_clip = None, None, None
    try:
        video_clip = VideoFileClip(output_path)
        audio_clip_to_add = AudioFileClip(audio_path)


        if audio_clip_to_add.duration > video_clip.duration:
            print(f"Audio duration ({audio_clip_to_add.duration:.2f}s) is longer than video duration ({video_clip.duration:.2f}s). Trimming audio.")
            audio_clip_to_add = audio_clip_to_add.subclipped(0, video_clip.duration)
        
        final_clip = video_clip.with_audio(audio_clip_to_add)
        final_output_path = os.path.join(os.path.dirname(output_path), "final_" + os.path.basename(output_path))


        print("Writing final video file with explicit audio parameters...")
        final_clip.write_videofile(final_output_path, 
                                   codec="libx264", 
                                   audio_codec="aac",
                                   temp_audiofile='temp-audio.m4a', 
                                   remove_temp=True,
                                   audio_bitrate="192k",
                                   fps=fps)


        print(f"\n✅ Whisper-synced video created successfully: {final_output_path}")
        return final_output_path


    except Exception as e:
        print(f"\n❌ An error occurred during the final video creation: {e}")
        return None


    finally:
        if video_clip: video_clip.close()
        if audio_clip_to_add: audio_clip_to_add.close()
        if final_clip: final_clip.close()
        kill_ffmpeg_processes()


def map_story_to_word_timings(all_word_timings, story_text):
    print("\n--- Mapping word timings to sentences from STORY variable ---")
    
    story_sentences = parse_story(story_text)
    accurate_sentence_timings = []
    current_word_index = 0
    
    for i, sentence_data in enumerate(story_sentences):
        num_words_in_sentence = sentence_data['word_count']
        
        if current_word_index + num_words_in_sentence > len(all_word_timings):
            print(f"⚠️ Warning: Mismatch in word count for sentence {i+1}. The STORY text may not match the audio.")
            print(f"   Sentence: '{sentence_data['text']}'")
            print(f"   Expected {num_words_in_sentence} words, but only {len(all_word_timings) - current_word_index} remain.")
            break
            
        sentence_words = all_word_timings[current_word_index : current_word_index + num_words_in_sentence]
        
        if not sentence_words: continue


        start_time = sentence_words[0]['start']
        end_time = sentence_words[-1]['end']
        
        accurate_sentence_timings.append({
            'text': sentence_data['text'],
            'start': start_time,
            'end': end_time,
            'duration': end_time - start_time,
            'words': sentence_words
        })
        current_word_index += num_words_in_sentence


    print(f"✅ Successfully created {len(accurate_sentence_timings)} accurate sentence timings.")
    return accurate_sentence_timings



def process_story(client, story_info, base_dir, final_video_output_dir):
    """
    Processes a single story: generates assets if they don't exist, then creates a video.
    """
    story_name = story_info['name']
    story_text = story_info['text']
    print(f"\n\n{'='*20} PROCESSING STORY: {story_name.upper()} {'='*20}")


    # --- Setup story-specific directories for intermediate files ---
    story_dir = os.path.join(base_dir, story_name)
    audio_dir = os.path.join(story_dir, "Audio")
    images_dir = os.path.join(story_dir, "generated_images")
    os.makedirs(audio_dir, exist_ok=True)
    os.makedirs(images_dir, exist_ok=True)


    # --- Step 1: Generate or load audio ---
    original_audio_path = os.path.join(audio_dir, f"{story_name}.wav")
    
    if not os.path.exists(original_audio_path) or os.path.getsize(original_audio_path) == 0:
        print("--- Audio not found. Generating new audio... ---")
        original_audio_path = generate_audio(client, story_name, story_text, audio_dir)
    else:
        print(f"--- Using existing audio: {original_audio_path} ---")


    # --- Step 2: Generate or load images (MODIFIED) ---
    story_sentences = parse_story(story_text)
    variations_per_sentence = 3  # You can make this configurable
    
    # Check which images are missing
    missing_images = check_missing_images(story_sentences, images_dir, variations_per_sentence)
    
    if missing_images:
        print(f"\n--- Found {len(missing_images)} missing images. Generating them... ---")
        generate_missing_images(client, missing_images, story_text, images_dir)
    else:
        print(f"\n--- All images already exist ({len(os.listdir(images_dir))} files) ---")


    # --- Step 3: Get all word timestamps from Whisper ---
    try:
        all_word_timings, _ = get_word_timestamps_whisper(original_audio_path)
        if not all_word_timings:
            print(f"\n❌ Whisper did not return any word timings for {story_name}. Cannot proceed.")
            return
    except Exception as e:
        print(f"\n❌ Whisper analysis failed for {story_name}: {str(e)}")
        return


    # --- Step 4: Create accurate sentence timings ---
    sentence_timings = map_story_to_word_timings(all_word_timings, story_text)
    
    # --- Step 5: Create the final video in the common output directory ---
    # MODIFIED: Ensure the common final video directory exists
    os.makedirs(final_video_output_dir, exist_ok=True)
    # MODIFIED: Use the common directory for the final video output path
    video_output_path = os.path.join(final_video_output_dir, f"{story_name}_Video_Whisper_Synced.mp4")
    
    create_video_with_whisper_timing(
        original_audio_path,
        all_word_timings,
        sentence_timings,
        images_dir,
        video_output_path
    )
    
    # MODIFIED: Updated success message to reflect the final output folder
    print(f"\n🎉 Story '{story_name}' processed successfully! Final video in: {final_video_output_dir}")



def main():
    print("=== WHISPER-ENHANCED VIDEO GENERATION (MULTI-STORY) ===")
    
    client = initialize_client()
    base_dir = os.getcwd()
    
    # MODIFIED: Define a single output directory for all final videos
    final_video_output_dir = os.path.join(base_dir, "Final_Videos")


    if not STORIES:
        print("No stories found in the 'STORIES' list. Please add stories to process.")
        return
        
    for story_info in STORIES:
        # MODIFIED: Pass the common output directory to the processing function
        process_story(client, story_info, base_dir, final_video_output_dir)
    
    print("\n\n🎉 All stories processed successfully!")



if __name__ == "__main__":
    main()
