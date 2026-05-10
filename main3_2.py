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

try:
    import webrtcvad
except ImportError:
    print("Error: webrtcvad library not found. Please install it using: pip install webrtcvad")
    exit()


# --- STORY & CLIENT INITIALIZATION ---
def initialize_client():
    return genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))


STORY = """
Say with divine purpose: "Narsimha, who is neither man nor beast, chose the precise moment of twilight, which is neither day nor night."
Say with climactic action: "He dragged the screaming king to the palace threshold, a place that is neither inside nor out."
Say with inescapable logic: "He threw the tyrant across his mighty lap, which is neither the earth below nor the sky above."
Say with final, epic resolve: "And with his bare, sharp claws, which are not a weapon, he finally tore open the cage of the boon and vanquished evil."
Say with peaceful finality: "The terrifying roar of fury softened into a look of infinite love for his unwavering devotee, Prahlada."
Say with a sense of restored order: "The universe was at peace. The balance was restored. The tyrant was gone."
Say with an inspiring, epic promise: "And so the worlds learned that to protect a faith as pure as a child's, a loving god will not just answer a prayer—he will rip a new door through reality itself."
"""

# --- AUDIO GENERATION & RESAMPLING (REVISED) ---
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
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name='Algenib')
                )
            )
        )
    )
    audio_data = response.candidates[0].content.parts[0].inline_data.data
    save_wave_file(wav_path, audio_data)
    print(f"Single audio file generated: {wav_path}")
    return wav_path

def resample_audio_for_vad(input_path, output_path, target_rate=16000):
    """
    Resamples a WAV file to a VAD-compatible format (16kHz, 16-bit, mono).
    """
    print(f"Resampling {input_path} to {target_rate}Hz for VAD analysis...")
    with wave.open(input_path, 'rb') as wf_in:
        n_channels, sampwidth, framerate, n_frames, _, _ = wf_in.getparams()
        audio_data = wf_in.readframes(n_frames)

    # Convert audio data to numpy array
    dtype = np.int16 if sampwidth == 2 else np.int8
    audio_array = np.frombuffer(audio_data, dtype=dtype)

    # If stereo, convert to mono by averaging channels
    if n_channels == 2:
        audio_array = audio_array.reshape(-1, 2).mean(axis=1).astype(dtype)

    # Resample using linear interpolation
    original_time = np.linspace(0, n_frames / framerate, n_frames)
    new_n_frames = int(n_frames * target_rate / framerate)
    new_time = np.linspace(0, n_frames / framerate, new_n_frames)
    resampled_audio = np.interp(new_time, original_time, audio_array).astype(dtype)

    # Write the resampled audio to a new file
    with wave.open(output_path, 'wb') as wf_out:
        wf_out.setnchannels(1)  # Mono
        wf_out.setsampwidth(sampwidth)
        wf_out.setframerate(target_rate)
        wf_out.writeframes(resampled_audio.tobytes())
    
    print(f"Resampled audio saved to {output_path}")
    return output_path

# --- PARSING AND VAD ANALYSIS (Unchanged Logic, Now Receives Correct Audio) ---
def parse_story(story_text):
    sentences = []
    for line in story_text.strip().split('\n'):
        if not line.strip(): continue
        clean_line = re.sub(r'^Say [^:]+: ?[“"]?', '', line).strip('”"')
        sentences.append({"text": clean_line, "word_count": len(clean_line.split())})
    return sentences

class Frame(object):
    def __init__(self, bytes, timestamp, duration):
        self.bytes, self.timestamp, self.duration = bytes, timestamp, duration

def frame_generator(frame_duration_ms, audio, sample_rate):
    n = int(sample_rate * (frame_duration_ms / 1000.0) * 2) # 2 bytes per 16-bit sample
    offset, timestamp = 0, 0.0
    duration = (float(n) / sample_rate) / 2.0
    while offset + n < len(audio):
        yield Frame(audio[offset:offset + n], timestamp, duration)
        timestamp += duration
        offset += n

def get_speech_segments(audio_path, vad_aggressiveness=3):
    with contextlib.closing(wave.open(audio_path, 'rb')) as wf:
        sample_rate, n_frames = wf.getframerate(), wf.getnframes()
        pcm_data = wf.readframes(n_frames)

    vad = webrtcvad.Vad(vad_aggressiveness)
    frames = list(frame_generator(30, pcm_data, sample_rate))
    
    ring_buffer = collections.deque(maxlen=10)
    triggered = False
    voiced_frames = []
    
    for frame in frames:
        is_speech = vad.is_speech(frame.bytes, sample_rate)
        ring_buffer.append((frame, is_speech))
        if not triggered:
            num_voiced = len([f for f, speech in ring_buffer if speech])
            if num_voiced > 0.9 * ring_buffer.maxlen:
                triggered = True
                voiced_frames.extend(f for f, s in ring_buffer if s)
                ring_buffer.clear()
        else:
            voiced_frames.append(frame)
            num_unvoiced = len([f for f, speech in ring_buffer if not speech])
            if num_unvoiced > 0.9 * ring_buffer.maxlen:
                triggered = False
                yield (voiced_frames[0].timestamp, voiced_frames[-1].timestamp + voiced_frames[-1].duration)
                ring_buffer.clear()
                voiced_frames = []
    if voiced_frames:
        yield (voiced_frames[0].timestamp, voiced_frames[-1].timestamp + voiced_frames[-1].duration)

def analyze_audio_with_vad(audio_path, story_text):
    print("\n--- Analyzing audio with Voice Activity Detection (VAD) ---")
    sentences = parse_story(story_text)
    speech_segments = list(get_speech_segments(audio_path))

    if len(speech_segments) != len(sentences):
        print(f"!! SYNC WARNING !!: Detected {len(speech_segments)} segments, but story has {len(sentences)} sentences.")
        total_duration = AudioFileClip(audio_path).duration
        total_words = sum(s['word_count'] for s in sentences)
        for s in sentences:
            s['duration'] = (s['word_count'] / total_words) * total_duration if total_words > 0 else 0
        return sentences

    print("Successfully synced audio segments with story sentences.")
    for i, s in enumerate(sentences):
        start, end = speech_segments[i]
        s['duration'] = end - start
        print(f"  -> Sentence {i+1} duration: {s['duration']:.2f}s | Text: '{s['text'][:30]}...'")
    return sentences

# --- IMAGE AND VIDEO GENERATION (Unchanged) ---
# (All functions from generate_image_prompts to create_video are unchanged and omitted for brevity)
# (Please ensure they are present in your final script)
def generate_image_prompts(client, sentence, full_story, sentence_idx, num_variations=3):    
    # Create a detailed and dynamic prompt template optimized for cinematic output.
    # This new prompt structure is designed to be more adaptable to any story genre
    # and to encourage the AI to think like a filmmaker.
    
    context = f"""
    You are an AI art director creating a keyframe for a cinematic film. Your task is to generate a visually stunning and emotionally resonant image based on the following sentence:

    "{sentence}"

    This scene is part of a larger narrative. Use the full story context to ensure stylistic and narrative consistency:

    --- FULL STORY CONTEXT ---
    {full_story}
    --- END CONTEXT ---

    The current scene is sentence #{sentence_idx}. Your generated image prompt should be a masterpiece of digital art, worthy of a blockbuster film. Focus on creating a dynamic composition, evocative lighting, and a palpable mood.

    Now, based on all of the above, output **only** the final image prompt. Do not include any other text, explanations, or quotes.

    ---
    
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
    
    **Example Prompt Structure:**
    "An 8K, 9:16 cinematic still of a lone warrior, her face a mask of fierce determination. Extreme close-up on her eyes, reflecting a burning city. She wears battle-worn, futuristic armor, glowing with faint blue energy. Dynamic low-angle shot, making her appear heroic. Lighting is stark and dramatic, with a single key light casting long shadows. The color grade is steely blue and fiery orange. In the background, out-of-focus embers drift through the smoky air, creating a sense of chaotic motion. Style of a modern sci-fi epic."
    """
    
    # Generate variations to provide creative options
    variation_types = [
        "a different camera angle (e.g., high-angle, Dutch angle, point-of-view shot)",
        "an alternate character pose or a more intense emotional expression",
        "a dramatic shift in lighting (e.g., from day to night, or from natural to magical light)",
        "a focus on a different element of the scene (e.g., a close-up on a key object)",
        "a more abstract or surrealist interpretation of the scene"
    ]
    
    prompts = []
    for i in range(num_variations):
        # Ensure a unique and relevant variation for each prompt
        variation = variation_types[i % len(variation_types)]
        
        variation_instruction = f"""
        Variation {i+1}: 
        - Create a unique and compelling composition using {variation}.
        - Maintain the core narrative and emotional tone of the sentence.
        - Ensure the visual style is consistent with a high-end cinematic production.
        """
        
        full_prompt = context + variation_instruction
        
        # This is a placeholder for your actual API call
        # Replace with your specific client and model invocation
        prompt_response = client.models.generate_content(
            model="gemini-2.5-flash", # or any other model you are using
            contents=full_prompt
        )
        
        # It's good practice to clean up the response text
        cleaned_prompt = prompt_response.text.strip().replace("Image Prompt:", "").strip()
        prompts.append(cleaned_prompt)
    
    return prompts



def generate_images(client, sentences_data, full_story, output_dir="generated_images", variations_per_sentence=3):
    os.makedirs(output_dir, exist_ok=True)
    image_paths = []
    for idx, sentence_info in enumerate(sentences_data, start=1):
        sentence, word_count = sentence_info['text'], sentence_info['word_count']
        try:
            prompts = generate_image_prompts(client, sentence, full_story, sentence_idx=idx, num_variations=variations_per_sentence)
            for v_idx, prompt in enumerate(prompts, start=1):
                print(f"Generating image {idx}.{v_idx}/{len(sentences_data)}: {prompt[:100]}...")
                image_response_content = client.models.generate_content(model="gemini-2.0-flash-preview-image-generation", contents=prompt, config=GenerateContentConfig(response_modalities=[Modality.TEXT, Modality.IMAGE]))
                for part in image_response_content.candidates[0].content.parts:
                    if part.inline_data:
                        img = Image.open(BytesIO(part.inline_data.data))
                        img_path = os.path.join(output_dir, f"{idx}_{v_idx}_{word_count}.png")
                        img.save(img_path)
                        image_paths.append(img_path)
                        print(f"Saved: {img_path}")
                time.sleep(1)
        except Exception as e:
            print(f"Error generating image {idx}: {str(e)}")
    print(f"Generated {len(image_paths)}/{len(sentences_data)*variations_per_sentence} images")
    return image_paths

def kill_ffmpeg_processes():
    for proc in psutil.process_iter(['name']):
        try:
            if proc.info['name'] and 'ffmpeg' in proc.info['name'].lower():
                proc.terminate()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

def create_video(audio_path, sentence_data, image_folder, output_path="Mahabharat_Video_Synced.mp4"):
    print("\n--- Creating Synchronized Video ---")
    frame_size, fps, transition_duration = (1080, 1920), 24, 0.8
    font_path = r"D:\Video\SL\fonts\BebasNeue-Regular.ttf"
    base_font_size, fill_color, stroke_color, stroke_width = 90, (255, 255, 255), (0, 0, 0), 5
    vertical_position = frame_size[1] // 2 + 150
    zoom_rate, pan_direction = 1.05, 1
    popup_duration, popup_scale_factor = 0.2, 1.2
    audio_clip = AudioFileClip(audio_path)
    image_files = sorted([os.path.join(image_folder, f) for f in os.listdir(image_folder) if f.endswith('.png')], key=lambda f: (int(os.path.basename(f).split('_')[0]), int(os.path.basename(f).split('_')[1])))
    sentence_groups = {}
    for img_path in image_files:
        basename = os.path.basename(img_path)
        try:
            sentence_idx = int(basename.split('_')[0])
            if sentence_idx not in sentence_groups: sentence_groups[sentence_idx] = []
            sentence_groups[sentence_idx].append(img_path)
        except (ValueError, IndexError): continue
    if not sentence_groups: raise FileNotFoundError("No validly named images found.")
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, frame_size)
    try: base_font = ImageFont.truetype(font_path, base_font_size)
    except IOError: base_font = ImageFont.load_default()
    vignette = np.zeros((frame_size[1], frame_size[0], 3), dtype="uint8")
    radius = np.sqrt(((frame_size[1]/2)**2) + ((frame_size[0]/2)**2))
    for i in range(frame_size[1]):
        for j in range(frame_size[0]):
            dist = np.sqrt((i-frame_size[1]/2)**2 + (j-frame_size[0]/2)**2)
            vignette[i, j] = int(255 * (dist / radius) ** 1.5)
    vignette = cv2.bitwise_not(vignette)
    vignette = cv2.GaussianBlur(vignette, (151, 151), 0)
    current_time, frame_duration, prev_image_cv = 0.0, 1.0 / fps, None
    for sentence_idx_minus_1, data in enumerate(sentence_data):
        sentence_idx, group_duration, words = sentence_idx_minus_1 + 1, data['duration'], data['text'].split()
        word_duration = group_duration / len(words) if words else 0
        images_for_sentence = sentence_groups.get(sentence_idx, [])
        if not images_for_sentence:
            current_time += group_duration
            continue
        image_duration_per_variation, group_start_time = group_duration / len(images_for_sentence), current_time
        for i, img_path in enumerate(images_for_sentence):
            raw_image = Image.open(img_path)
            pan = (i % 2 - 0.5) * 2 * pan_direction
            image_start_time, image_end_time = current_time, current_time + image_duration_per_variation
            while current_time < image_end_time:
                time_in_image = current_time - image_start_time
                progress = time_in_image / image_duration_per_variation if image_duration_per_variation > 0 else 0
                current_zoom = 1 + (zoom_rate - 1) * progress
                new_width, new_height = int(raw_image.width / current_zoom), int(raw_image.height / current_zoom)
                pan_x, pan_y = int((raw_image.width - new_width) / 2 * (1 + pan * progress)), int((raw_image.height - new_height) / 2)
                cropped_image = raw_image.crop((pan_x, pan_y, pan_x + new_width, pan_y + new_height))
                resized_image = cropped_image.resize(frame_size, Image.LANCZOS)
                current_image_cv = cv2.cvtColor(np.array(resized_image), cv2.COLOR_RGB2BGR)
                frame = cv2.addWeighted(current_image_cv.copy(), 0.8, vignette, 0.2, 0)
                time_in_group = current_time - group_start_time
                word_index = int(time_in_group / word_duration) if word_duration > 0 else -1
                if 0 <= word_index < len(words):
                    current_word = words[word_index]
                    time_since_word_start = time_in_group - (word_index * word_duration)
                    font_scale = 1.0
                    if time_since_word_start < popup_duration:
                        anim_progress = time_since_word_start / popup_duration
                        font_scale = popup_scale_factor - (popup_scale_factor - 1.0) * anim_progress
                    try: animated_font = ImageFont.truetype(font_path, int(base_font_size * font_scale))
                    except IOError: animated_font = ImageFont.load_default(size=int(base_font_size * font_scale))
                    pil_img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                    draw = ImageDraw.Draw(pil_img)
                    bbox = draw.textbbox((0, 0), current_word, font=animated_font, stroke_width=stroke_width)
                    text_width, text_height = bbox[2] - bbox[0], bbox[3] - bbox[1]
                    x, y = (frame_size[0] - text_width) / 2, vertical_position - (text_height / 2)
                    draw.text((x, y), current_word, font=animated_font, fill=fill_color, stroke_width=stroke_width, stroke_fill=stroke_color, align="center")
                    frame = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
                out.write(frame)
                current_time += frame_duration
            prev_image_cv = current_image_cv
    out.release()
    video_clip = VideoFileClip(output_path)
    if audio_clip.duration > video_clip.duration: audio_clip = audio_clip.subclipped(0, video_clip.duration)
    final_clip = video_clip.with_audio(audio_clip)
    final_output_path = "final_" + output_path
    final_clip.write_videofile(final_output_path, codec="libx264", audio_codec="aac", threads=4)
    audio_clip.close(); video_clip.close(); final_clip.close()
    kill_ffmpeg_processes()
    print(f"\nSynced video created successfully: {final_output_path}")
    return final_output_path


# --- MAIN WORKFLOW (REVISED) ---
def main():
    client = initialize_client()
    
    os.makedirs("Audio", exist_ok=True)
    os.makedirs("generated_images", exist_ok=True)
    
    original_audio_path = r"Audio/Mahabharat.wav"
    resampled_audio_path = r"Audio/Mahabharat_16k_mono.wav"

    # 1. Generate or find the original 24kHz audio
    if not os.path.exists(original_audio_path):
        print("--- Generating Single Audio File ---")
        original_audio_path = generate_audio(client, STORY)
    else:
        print(f"--- Using existing audio file: {original_audio_path} ---")

    # 2. Resample the audio to 16kHz mono for VAD analysis
    resample_audio_for_vad(original_audio_path, resampled_audio_path)
    
    # 3. Analyze the RESAMPLED audio file to get sentence timings
    sentence_data = analyze_audio_with_vad(resampled_audio_path, STORY)
    if not sentence_data:
        print("FATAL: Could not analyze audio. Exiting.")
        return

    # 4. Generate images if needed
    if not os.listdir("generated_images"):
        print("\n--- Generating Images ---")
        generate_images(client, sentence_data, full_story=STORY, variations_per_sentence=3)
    else:
        print("\n--- Using existing images ---")

    # 5. Create the final video with accurate timings, using the ORIGINAL high-quality audio
    create_video(original_audio_path, sentence_data, "generated_images")
    
    print("\nProcess completed successfully!")

if __name__ == "__main__":
    main()

