# import os
# import re
# import time
# import wave
# import glob
# import subprocess
# import psutil
# import cv2
# from google import genai
# from google.genai import types
# from google.genai.types import GenerateContentConfig, Modality
# from PIL import Image
# from io import BytesIO
# from moviepy import ImageClip, AudioFileClip, VideoFileClip
# from moviepy import TextClip, CompositeVideoClip, VideoClip, ColorClip
# import numpy as np
# from moviepy import ImageClip, AudioFileClip, concatenate_videoclips
# from moviepy import TextClip, CompositeVideoClip
# from PIL import Image, ImageDraw, ImageFont
# import textwrap
# # from moviepy.video.tools import transfx




# # Initialize Gemini client
# def initialize_client():
#     API_KEY = "AIzaSyAf9409HgxovmioSdvchRU7WD5tenNYYW0"  # Add your API key here
#     return genai.Client(api_key=API_KEY)

# # Story template
# STORY = """
# Say a low whisper: “Under the silver glow of the city’s neon haze, she lingered at the bar—every breath a promise of midnight secrets.”
# Say rising passion: “Her fingertips danced along the crystal rim of her glass, tracing invisible lines of longing in the cool air.”
# Say allure: “With a slow, knowing smile, she met his gaze—an unspoken dare shimmering between them like candlelight.”
# Say firm invitation: “She beckoned him closer, voice velvet and honeyed: ‘Come feel the warmth where night surrenders to desire.’”
# Say heartbeat rhythm: “Their pulses synced to the beat of distant music—each thump a step deeper into temptation’s embrace.”
# Say soft confession: “‘I’ve been waiting for someone fearless enough to chase the stars with me,’ she breathed against his ear.”
# Say slow surrender: “Their shadows melted into one as lips met—gentle at first, then fierce as embers igniting wildfire.”
# Say reverent hush: “In that charged silence, time paused—two souls entwined on the edge of dawn’s promise.”
# Say rising dawn: “When the sky blushed with first light, they parted—forever changed by a night written in whispers and flame.”
# """

# # Audio generation functions
# def save_wave_file(filename, pcm, channels=1, rate=24000, sample_width=2):
#     with wave.open(filename, "wb") as wf:
#         wf.setnchannels(channels)
#         wf.setsampwidth(sample_width)
#         wf.setframerate(rate)
#         wf.writeframes(pcm)

# def generate_audio(client, story_text, output_dir="Audio"):
#     os.makedirs(output_dir, exist_ok=True)
#     wav_path = os.path.join(output_dir, "Mahabharat.wav")
    
#     response = client.models.generate_content(
#         model="gemini-2.5-flash-preview-tts",
#         contents=story_text,
#         config=types.GenerateContentConfig(
#             response_modalities=["AUDIO"],
#             speech_config=types.SpeechConfig(
#                 voice_config=types.VoiceConfig(
#                     prebuilt_voice_config=types.PrebuiltVoiceConfig(
#                         voice_name='Algenib'
#                     )
#                 )
#             )
#         )
#     )
    
#     audio_data = response.candidates[0].content.parts[0].inline_data.data
#     save_wave_file(wav_path, audio_data)
#     print(f"Audio generated: {wav_path}")
#     return wav_path

# # Image generation functions
# def parse_story(story_text):
#     sentences = []
#     for line in story_text.strip().split('\n'):
#         if not line.strip():
#             continue
#         clean_line = re.sub(r'^Say [^:]+: ?[“"]?', '', line).strip('”"')
#         word_count = len(clean_line.split())
#         sentences.append((clean_line, word_count))
#     return sentences

# def generate_image_prompts(client, sentence, full_story, sentence_idx, num_variations=3):
#     # Create context with the full story
#     context = f"""
#     You are generating an image for a mythological cinematic scene based on the following sentence:

#         "{sentence}"

#     This is part of a larger story about the Mahabharata epic:

#     --- FULL STORY CONTEXT ---
#     {full_story}
#     --- END CONTEXT ---

#     The current scene is sentence #{sentence_idx} in the narrative. 
#     Your image should be consistent with both the specific sentence and the overall story.
    
#     Now output **only** the final image prompt—do not repeat the sentence or add any explanations.
    
#     ---
    
#     **Image Prompt:**
    
#     “A hyper‑realistic, 4K, square (1:1) cinematic painting of a mythic scene.  
#     **Central Figure:** A young Indian heroine in three‑quarter view, lit by dramatic chiaroscuro. Her skin glows warm‑amber under cinematic key lighting; soft fill reveals subtle contours of her cheekbones and collarbone. Her long, wavy black hair—streaked with silver—flows free, caught mid‑motion. Her expression is fierce awe: wide, kohl‑lined eyes and slightly parted lips.  
#     **Costume & Jewelry:** She wears a deep maroon silk choli embroidered with gold thread in floral motifs; a matching brocade sari sash drapes across her torso, knotted at the hip to reveal a slim waist. Intricate antique‑gold jewelry: a broad collar necklace set with rubies, multi‑strand waist chain, ornate jhumka earrings, stacked bangles on both wrists, and a filigree maang tikka with a dangling pearl.  
#     **Pose & Movement:** One arm is raised, fingers splayed as if summoning power; the other rests at her side, clutching a curved, jewel‑encrusted dagger. Her stance is grounded—weight on one foot—with slight forward lean to convey motion.  
#     **Environment & Atmosphere:** She stands on cracked marble ruins, partially submerged in shallow water. In the midground, roiling storm clouds swirl around an ancient palace tower; in the background, lightning forks across a violet‑grey sky. Wisps of golden dust and faint divine runes glow at her feet.  
#     **Lighting & Mood:** A single top spotlight mimics moonlight, creating stark highlights on metal and fabric; deep shadows pool around her ankles. A warm backlight (sunset orange) outlines her silhouette and picks out swirling dust motes. The overall tone is epic, reverent, and charged with latent magic.  
#     **Composition & Depth:** Foreground: broken columns framing the scene. Midground: the heroine centered, with palace spire to her right. Background: turbulent sky. Use a shallow depth of field—sharp focus on her face and upper body, gradual blur on ruins and clouds.  
#     **Color Palette:** Crimson reds, burnished golds, storm‑grey blues, and violet highlights.
    
#     Example prompt:
#     "A hyper‑realistic, full‑body oil painting of a young Indian woman standing by a tranquil riverside at dawn. She wears a deep red saree with intricate gold brocade, draped elegantly to reveal her midriff. Her long, wavy black hair cascades over one shoulder, adorned with fresh jasmine flowers. She’s decked in antique gold jewelry: layered necklaces, chandelier earrings, bangles, and a maang tikka. Soft, diffused morning light glows on her skin, highlighting the warm undertones of her complexion. The background shows misty trees and calm water reflections, painted with delicate brush strokes in the style of 19th‑century academic realism. Cinematic depth of field, rich textures, and dramatic chiaroscuro."

#     """
    
#     # Create variation instructions based on sentence position
#     variation_types = [
#         "Different camera angle (close-up, wide shot, low angle)",
#         "Alternative character expression or pose",
#         "Changed background elements or lighting",
#         "Alternative composition or perspective",
#         "Different moment in the action sequence"
#     ]
    
#     prompts = []
#     for i in range(num_variations):
#         # Select a unique variation instruction
#         variation = variation_types[i % len(variation_types)]
        
#         variation_instruction = f"""
#         Variation {i+1}: 
#         - Create a unique composition with {variation.lower()}
#         - Maintain visual consistency with the overall story
#         - Ensure continuity with previous scenes in the narrative
#         """
        
#         full_prompt = context + variation_instruction
#         prompt_response = client.models.generate_content(
#             model="gemini-2.5-flash",
#             contents=full_prompt
#         )
#         prompts.append(prompt_response.text.strip())
    
#     return prompts

# def generate_images(client, sentences, full_story, output_dir="generated_images", variations_per_sentence=3):
#     os.makedirs(output_dir, exist_ok=True)
#     image_paths = []
    
#     for idx, (sentence, word_count) in enumerate(sentences, start=1):
#         try:
#             # Generate multiple prompts for variations with full context
#             prompts = generate_image_prompts(
#                 client, 
#                 sentence, 
#                 full_story,
#                 sentence_idx=idx,
#                 num_variations=variations_per_sentence
#             )
            
#             for v_idx, prompt in enumerate(prompts, start=1):
#                 print(f"Generating image {idx}.{v_idx}/{len(sentences)}: {prompt[:80]}...")
                
#                 image_response = client.models.generate_content(
#                     model="gemini-2.0-flash-preview-image-generation",
#                     contents=prompt,
#                     config=GenerateContentConfig(response_modalities=[Modality.TEXT, Modality.IMAGE]))
                
#                 for part in image_response.candidates[0].content.parts:
#                     if part.inline_data:
#                         img = Image.open(BytesIO(part.inline_data.data))
#                         img_path = os.path.join(output_dir, f"{idx}_{v_idx}_{word_count}.png")
#                         img.save(img_path)
#                         image_paths.append(img_path)
#                         print(f"Saved: {img_path}")
                
#                 time.sleep(1)  # Rate limit protection
#         except Exception as e:
#             print(f"Error generating image {idx}: {str(e)}")
    
#     print(f"Generated {len(image_paths)}/{len(sentences)*variations_per_sentence} images")
#     return image_paths

# # Video compilation functions
# def kill_ffmpeg_processes():
#     for proc in psutil.process_iter(['name']):
#         try:
#             if proc.info['name'] and 'ffmpeg' in proc.info['name'].lower():
#                 proc.terminate()
#         except (psutil.NoSuchProcess, psutil.AccessDenied):
#             continue


# def wrap_text_to_fit(text, font, max_width):
#     """Wrap text to fit within max_width"""
#     words = text.split()
#     lines = []
#     current_line = ""

#     for word in words:
#         test_line = f"{current_line} {word}".strip()
#         w, _ = font.getsize(test_line)
#         if w <= max_width:
#             current_line = test_line
#         else:
#             lines.append(current_line)
#             current_line = word

#     if current_line:
#         lines.append(current_line)

#     return lines

# # def create_video(audio_path, image_folder, output_path="Mahabharat_Video.mp4", variations_per_sentence=3):
# #     # Video configuration
# #     frame_size = (1080, 1920)  # Instagram Reel format
# #     fps = 24
# #     transition_duration = 0.5  # seconds for crossfade
    
# #     # Subtitle configuration
# #     font_path = r"D:\Video\SL\fonts\BebasNeue-Regular.ttf"
# #     font_size = 72
# #     fill_color = (235, 206, 135)  # Gold color
# #     stroke_color = (30, 30, 30)   # Dark gray
# #     stroke_width = 3
# #     vertical_position = frame_size[1] * 2 // 3  # Position below center

# #     # Load audio to get duration
# #     audio_clip = AudioFileClip(audio_path)
# #     total_duration = audio_clip.duration
# #     audio_clip.close()
    
# #     # Get sorted image paths
# #     image_files = []
# #     for img_path in glob.glob(os.path.join(image_folder, '*.png')):
# #         try:
# #             base = os.path.basename(img_path).split('.')[0]
# #             parts = base.split('_')
# #             if len(parts) >= 3:
# #                 sentence_idx = int(parts[0])
# #                 variation_idx = int(parts[1])
# #                 word_count = int(parts[2])
# #                 image_files.append((sentence_idx, variation_idx, word_count, img_path))
# #         except (ValueError, IndexError):
# #             continue
    
# #     if not image_files:
# #         raise FileNotFoundError("No valid images found")
    
# #     # Sort by sentence then variation
# #     image_files.sort(key=lambda x: (x[0], x[1]))
    
# #     # Group images by sentence
# #     sentence_groups = {}
# #     for sentence_idx, variation_idx, word_count, img_path in image_files:
# #         if sentence_idx not in sentence_groups:
# #             sentence_groups[sentence_idx] = {
# #                 'word_count': word_count,
# #                 'images': []
# #             }
# #         sentence_groups[sentence_idx]['images'].append(img_path)
    
# #     # Get total words (each sentence counted once)
# #     total_words = sum(group['word_count'] for group in sentence_groups.values())
    
# #     # Parse the story for subtitles
# #     sentences = parse_story(STORY)
    
# #     # Create video writer
# #     fourcc = cv2.VideoWriter_fourcc(*'mp4v')
# #     out = cv2.VideoWriter(output_path, fourcc, fps, frame_size)
    
# #     # Load font
# #     if not os.path.exists(font_path):
# #         raise FileNotFoundError(f"Font not found at: {font_path}")
# #     font = ImageFont.truetype(font_path, font_size)
    
# #     # Time tracking
# #     current_time = 0.0
# #     frame_time = 1.0 / fps
    
# #     # Previous image for transitions
# #     prev_image = None
# #     transition_start = 0
    
# #     # Process each sentence group
# #     for sentence_idx in sorted(sentence_groups.keys()):
# #         group = sentence_groups[sentence_idx]
# #         group_duration = (group['word_count'] / total_words) * total_duration
# #         image_duration = group_duration / len(group['images'])
# #         sentence_text = sentences[sentence_idx-1][0]
# #         words = sentence_text.split()
# #         word_duration = group_duration / len(words)
        
# #         # Process each image in the group
# #         for img_path in group['images']:
# #             # Load current image
# #             current_image = cv2.imread(img_path)
# #             current_image = cv2.resize(current_image, frame_size)
            
# #             # Set transition time
# #             transition_start = current_time
# #             transition_end = current_time + transition_duration
            
# #             # Display duration for this image
# #             image_end_time = current_time + image_duration
            
# #             # Process each frame in this image duration
# #             while current_time < image_end_time:
# #                 # Calculate transition blend if applicable
# #                 blend_factor = 0.0
# #                 if prev_image is not None and current_time < transition_end:
# #                     blend_factor = min(1.0, (current_time - transition_start) / transition_duration)
                
# #                 # Create blended frame
# #                 if blend_factor > 0:
# #                     frame = cv2.addWeighted(
# #                         prev_image, 1 - blend_factor,
# #                         current_image, blend_factor,
# #                         0
# #                     )
# #                 else:
# #                     frame = current_image.copy()
                
# #                 # Add subtitle
# #                 time_in_group = current_time - (image_end_time - image_duration)
# #                 words_to_show = min(len(words), int(time_in_group / word_duration) + 1)
# #                 current_text = " ".join(words[:words_to_show])
                
# #                 # Convert to PIL for text rendering
# #                 pil_img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
# #                 draw = ImageDraw.Draw(pil_img)
                
# #                 # Wrap text
# #                 max_width = int(frame_size[0] * 0.9)
# #                 bbox = draw.textbbox((0, 0), current_text, font=font)
# #                 text_width = bbox[2] - bbox[0]
                
# #                 if text_width > max_width:
# #                     # Simple wrapping: reduce font size until it fits
# #                     temp_font = font
# #                     while text_width > max_width and font_size > 20:
# #                         font_size -= 2
# #                         temp_font = ImageFont.truetype(font_path, font_size)
# #                         bbox = draw.textbbox((0, 0), current_text, font=temp_font)
# #                         text_width = bbox[2] - bbox[0]
# #                     font = temp_font
                
# #                 # Get text size with current font
# #                 bbox = draw.textbbox((0, 0), current_text, font=font, stroke_width=stroke_width)
# #                 text_width = bbox[2] - bbox[0]
# #                 text_height = bbox[3] - bbox[1]
                
# #                 # Calculate position (centered horizontally, fixed vertical)
# #                 x = (frame_size[0] - text_width) // 2
# #                 y = vertical_position - (text_height // 2)
                
# #                 # Draw text with outline
# #                 draw.text(
# #                     (x, y),
# #                     current_text,
# #                     font=font,
# #                     fill=fill_color,
# #                     stroke_fill=stroke_color,
# #                     stroke_width=stroke_width
# #                 )
                
# #                 # Convert back to OpenCV
# #                 frame = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
                
# #                 # Write frame
# #                 out.write(frame)
                
# #                 # Advance time
# #                 current_time += frame_time
            
# #             # Set previous image for next transition
# #             prev_image = current_image
    
# #     # Release video writer
# #     out.release()
    
# #     # Add audio to video
# #     video_clip = VideoFileClip(output_path)
# #     audio_clip = AudioFileClip(audio_path)
    
# #     # Ensure audio matches video duration
# #     if audio_clip.duration > video_clip.duration:
# #         audio_clip = audio_clip.subclipped(0, video_clip.duration)
    
# #     final_clip = video_clip.with_audio(audio_clip)
# #     final_clip.write_videofile(
# #         "final_" + output_path,
# #         codec="libx264",
# #         audio_codec="aac",
# #         threads=4
# #     )
    
# #     # Cleanup
# #     video_clip.close()
# #     audio_clip.close()
# #     final_clip.close()
# #     kill_ffmpeg_processes()
# #     print(f"Video created: final_{output_path}")

# def create_video(audio_path, image_folder, output_path="Mahabharat_Video_Corrected.mp4", variations_per_sentence=3):
#     # --- Video Configuration ---
#     frame_size = (1080, 1920)  # Instagram Reel format
#     fps = 24
#     transition_duration = 1.0  # seconds for crossfade

#     # --- Subtitle Configuration ---
#     font_path = r"D:\Video\SL\fonts\BebasNeue-Regular.ttf" # Ensure this path is correct
#     font_size = 72
#     fill_color = (235, 206, 135)  # Gold color
#     stroke_color = (30, 30, 30)   # Dark gray
#     stroke_width = 3
#     vertical_position = frame_size[1] * 3 // 4  # Positioned in the lower third

#     # --- Load Audio ---
#     audio_clip = AudioFileClip(audio_path)
#     total_duration = audio_clip.duration
    
#     # --- Image Processing ---
#     image_files = []
#     for img_path in glob.glob(os.path.join(image_folder, '*.png')):
#         try:
#             base = os.path.basename(img_path).split('.')[0]
#             parts = base.split('_')
#             if len(parts) >= 3:
#                 sentence_idx, variation_idx, word_count = map(int, parts[:3])
#                 image_files.append((sentence_idx, variation_idx, word_count, img_path))
#         except (ValueError, IndexError):
#             continue
    
#     if not image_files:
#         raise FileNotFoundError("No validly named images found in the folder.")
    
#     image_files.sort(key=lambda x: (x[0], x[1])) # Sort by sentence, then variation
    
#     # --- Group Images by Sentence ---
#     sentence_groups = {}
#     for sentence_idx, variation_idx, word_count, img_path in image_files:
#         if sentence_idx not in sentence_groups:
#             sentence_groups[sentence_idx] = {'word_count': word_count, 'images': []}
#         sentence_groups[sentence_idx]['images'].append(img_path)
    
#     total_words = sum(group['word_count'] for group in sentence_groups.values())
    
#     # --- Subtitle Parsing (Assuming these are defined) ---
#     # sentences = parse_story(STORY) 
#     # Dummy sentences for demonstration if parse_story is not available
#     sentences = [("This is the first sentence.", 5), ("And this is the second.", 5)]

#     # --- Video Writer Initialization ---
#     fourcc = cv2.VideoWriter_fourcc(*'mp4v')
#     out = cv2.VideoWriter(output_path, fourcc, fps, frame_size)
    
#     if not os.path.exists(font_path):
#         font = ImageFont.load_default()
#         print(f"Warning: Font not found at {font_path}. Using default font.")
#     else:
#         font = ImageFont.truetype(font_path, font_size)

#     # --- Pre-load Images into Cache ---
#     image_cache = {img_path: cv2.resize(cv2.imread(img_path), frame_size) for _, _, _, img_path in image_files}

#     # --- Main Video Generation Loop ---
#     current_time = 0.0
#     frame_duration = 1.0 / fps
#     prev_image = None
#     all_images_paths = [img[3] for img in image_files]

#     for sentence_idx in sorted(sentence_groups.keys()):
#         group = sentence_groups[sentence_idx]
#         group_duration = (group['word_count'] / total_words) * total_duration
#         image_duration = group_duration / len(group['images'])
        
#         # Ensure sentence_idx is valid for your sentences list
#         sentence_text = sentences[sentence_idx - 1][0] if sentence_idx <= len(sentences) else ""

#         for img_path in group['images']:
#             current_image = image_cache.get(img_path)
#             if current_image is None:
#                 continue

#             image_start_time = current_time
#             image_end_time = image_start_time + image_duration
            
#             # --- Frame by Frame Processing ---
#             while current_time < image_end_time:
#                 frame = current_image.copy() # Start with the current image

#                 # *** CORRECTED TRANSITION LOGIC ***
#                 # Apply transition if there's a previous image
#                 if prev_image is not None:
#                     # Use a fixed transition duration, but don't exceed image display time
#                     effective_transition_duration = min(transition_duration, image_duration)
#                     transition_start_time = image_start_time
                    
#                     if current_time < (transition_start_time + effective_transition_duration):
#                         time_in_transition = current_time - transition_start_time
#                         blend_factor = time_in_transition / effective_transition_duration
#                         # Apply easing for smoother effect
#                         blend_factor = blend_factor * blend_factor * (3 - 2 * blend_factor)
#                         blend_factor = min(1.0, max(0.0, blend_factor)) # Clamp value
                        
#                         frame = cv2.addWeighted(prev_image, 1 - blend_factor, current_image, blend_factor, 0)

#                 # --- Subtitle Rendering ---
#                 pil_img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
#                 draw = ImageDraw.Draw(pil_img)
                
#                 # *** IMPROVED TEXT WRAPPING ***
#                 # Wrap text to fit the screen width without changing font size
#                 max_width_chars = 40 # Adjust as needed
#                 wrapped_text = textwrap.fill(sentence_text, width=max_width_chars)
                
#                 # Calculate position for wrapped text
#                 bbox = draw.textbbox((0, 0), wrapped_text, font=font, stroke_width=stroke_width)
#                 text_width = bbox[2] - bbox[0]
#                 text_height = bbox[3] - bbox[1]
#                 x = (frame_size[0] - text_width) / 2
#                 y = vertical_position - (text_height / 2)
                
#                 # Draw text with outline
#                 draw.text(
#                     (x, y), wrapped_text, font=font, fill=fill_color,
#                     stroke_width=stroke_width, stroke_fill=stroke_color, align="center"
#                 )
                
#                 frame = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
#                 out.write(frame)
#                 current_time += frame_duration
            
#             prev_image = current_image # Set current image as the next previous image
    
#     out.release()
    
#     # --- Final Audio/Video Merging ---
#     video_clip = VideoFileClip(output_path)
    
#     # Ensure audio duration does not exceed the generated video's duration
#     if audio_clip.duration > video_clip.duration:
#         audio_clip = audio_clip.subclipped(0, video_clip.duration)
    
#     final_clip = video_clip.with_audio(audio_clip)
#     final_output_path = "final_" + output_path
    
#     final_clip.write_videofile(
#         final_output_path,
#         codec="libx264",
#         audio_codec="aac",
#         threads=4
#     )
    
#     # --- Cleanup ---
#     audio_clip.close()
#     video_clip.close()
#     final_clip.close()
#     kill_ffmpeg_processes() # Custom function call
    
#     print(f"Corrected video created: {final_output_path}")
#     return final_output_path

# # Main workflow
# def main():
#     client = initialize_client()
    
#     # Create directories
#     os.makedirs("Audio", exist_ok=True)
#     os.makedirs("generated_images", exist_ok=True)
    
#     # # Generate audio
#     # audio_path = generate_audio(client, STORY)
#     audio_path = "D:\Story\Audio\Mahabharat.wav"  # Use existing audio file for testing
    
#     # # Generate images (3 variations per sentence) WITH FULL STORY CONTEXT
#     # sentences = parse_story(STORY)
#     # generate_images(client, sentences, full_story=STORY, variations_per_sentence=3)
    
#     # Create video
#     create_video(audio_path, "generated_images", variations_per_sentence=3)
#     print("Process completed successfully!")

# if __name__ == "__main__":
#     main()


import os
import re
import time
import wave
import glob
import subprocess
import psutil
import cv2
from google import genai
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
    API_KEY = "AIzaSyAf9409HgxovmioSdvchRU7WD5tenNYYW0"  # Add your API key here
    return genai.Client(api_key=API_KEY)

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


def create_video(audio_path, image_folder, output_path="Mahabharat_Video_Corrected.mp4", variations_per_sentence=3):
    # --- Video Configuration ---
    frame_size = (1080, 1920)  # Instagram Reel format
    fps = 24
    transition_duration = 1.0  # seconds for crossfade

    # --- Subtitle Configuration (MODIFIED) ---
    font_path = r"D:\Video\SL\fonts\BebasNeue-Regular.ttf" # Ensure this path is correct
    font_size = 90  # Larger size for single-word visibility
    fill_color = (255, 255, 255)  # White color for subtitles
    stroke_color = (0, 0, 0)   # Black stroke for high contrast
    stroke_width = 5 # Thicker stroke for a "bolder" look
    # Position set to be slightly below the vertical center of the screen
    vertical_position = frame_size[1] // 2 + 150

    # --- Load Audio ---
    audio_clip = AudioFileClip(audio_path)
    total_duration = audio_clip.duration
    
    # --- Image Processing ---
    image_files = []
    for img_path in glob.glob(os.path.join(image_folder, '*.png')):
        try:
            base = os.path.basename(img_path).split('.')[0]
            parts = base.split('_')
            if len(parts) >= 3:
                sentence_idx, variation_idx, word_count = map(int, parts[:3])
                image_files.append((sentence_idx, variation_idx, word_count, img_path))
        except (ValueError, IndexError):
            continue
    
    if not image_files:
        raise FileNotFoundError("No validly named images found in the folder.")
    
    image_files.sort(key=lambda x: (x[0], x[1])) # Sort by sentence, then variation
    
    # --- Group Images by Sentence ---
    sentence_groups = {}
    for sentence_idx, variation_idx, word_count, img_path in image_files:
        if sentence_idx not in sentence_groups:
            sentence_groups[sentence_idx] = {'word_count': word_count, 'images': []}
        sentence_groups[sentence_idx]['images'].append(img_path)
    
    total_words = sum(group['word_count'] for group in sentence_groups.values())
    
    # --- Subtitle Parsing ---
    sentences = parse_story(STORY) 

    # --- Video Writer Initialization ---
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, frame_size)
    
    if not os.path.exists(font_path):
        font = ImageFont.load_default()
        print(f"Warning: Font not found at {font_path}. Using default font.")
    else:
        font = ImageFont.truetype(font_path, font_size)

    # --- Pre-load Images into Cache ---
    image_cache = {img_path: cv2.resize(cv2.imread(img_path), frame_size) for _, _, _, img_path in image_files}

    # --- Main Video Generation Loop ---
    current_time = 0.0
    frame_duration = 1.0 / fps
    prev_image = None
    group_start_time = 0.0 # Tracks the start time of the current sentence group

    for sentence_idx in sorted(sentence_groups.keys()):
        group = sentence_groups[sentence_idx]
        group_duration = (group['word_count'] / total_words) * total_duration
        
        sentence_text = ""
        if sentence_idx <= len(sentences):
            sentence_text = sentences[sentence_idx - 1][0]

        words = sentence_text.split()
        word_duration = group_duration / len(words) if words else 0

        for img_path in group['images']:
            current_image = image_cache.get(img_path)
            if current_image is None:
                continue

            # Calculate duration for this specific image variation
            image_duration_per_variation = group_duration / len(group['images'])
            image_start_time = current_time
            image_end_time = image_start_time + image_duration_per_variation
            
            # --- Frame by Frame Processing ---
            while current_time < image_end_time:
                frame = current_image.copy()

                # --- Transition Logic ---
                if prev_image is not None:
                    effective_transition_duration = min(transition_duration, image_duration_per_variation)
                    
                    if current_time < (image_start_time + effective_transition_duration):
                        time_in_transition = current_time - image_start_time
                        blend_factor = time_in_transition / effective_transition_duration
                        blend_factor = blend_factor * blend_factor * (3 - 2 * blend_factor) # Easing
                        blend_factor = min(1.0, max(0.0, blend_factor))
                        
                        frame = cv2.addWeighted(prev_image, 1 - blend_factor, current_image, blend_factor, 0)

                # --- One-Word-at-a-Time Subtitle Logic (MODIFIED) ---
                time_in_group = current_time - group_start_time
                current_word = ""
                if word_duration > 0:
                    word_index = int(time_in_group / word_duration)
                    if 0 <= word_index < len(words):
                        current_word = words[word_index]
                
                if current_word:
                    pil_img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                    draw = ImageDraw.Draw(pil_img)
                    
                    # Calculate position for the single word to center it
                    bbox = draw.textbbox((0, 0), current_word, font=font, stroke_width=stroke_width)
                    text_width = bbox[2] - bbox[0]
                    text_height = bbox[3] - bbox[1]
                    x = (frame_size[0] - text_width) / 2
                    y = vertical_position - (text_height / 2)
                    
                    # Draw the word with an outline
                    draw.text(
                        (x, y), current_word, font=font, fill=fill_color,
                        stroke_width=stroke_width, stroke_fill=stroke_color, align="center"
                    )
                    
                    frame = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
                
                out.write(frame)
                current_time += frame_duration
            
            prev_image = current_image
        
        group_start_time += group_duration # Advance group start time for the next sentence
    
    out.release()
    
    # --- Final Audio/Video Merging ---
    video_clip = VideoFileClip(output_path)
    
    if audio_clip.duration > video_clip.duration:
        audio_clip = audio_clip.subclipped(0, video_clip.duration)
    
    final_clip = video_clip.with_audio(audio_clip)
    final_output_path = "final_" + output_path
    
    final_clip.write_videofile(
        final_output_path,
        codec="libx264",
        audio_codec="aac",
        threads=4
    )
    
    # --- Cleanup ---
    audio_clip.close()
    video_clip.close()
    final_clip.close()
    kill_ffmpeg_processes()
    
    print(f"Corrected video created: {final_output_path}")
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
    
    # Create video
    create_video(audio_path, "generated_images", variations_per_sentence=3)
    print("Process completed successfully!")

if __name__ == "__main__":
    main()
