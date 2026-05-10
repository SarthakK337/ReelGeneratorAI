import subprocess
import os
import json
from dotenv import load_dotenv

load_dotenv()

# ===============================================================
# ADJUSTABLE PARAMETERS
# ===============================================================
# --- Speed Control ---
# Change this value to alter the video speed
# Examples: 1.0 (original), 1.25 (25% faster), 2.0 (2x speed)
VIDEO_SPEED = 1.2

# --- Video Cutting ---
# Set to None to disable cutting, or specify start/end times in seconds.
START_TIME = None  # Example: 30 (start at 30 seconds)
END_TIME = None    # Example: 120 (end at 2 minutes)

# --- Background Music ---
# Set the path to your music file, or None to disable.
MUSIC_PATH = os.getenv("MUSIC_PATH", "Music/Krishna_full.mp3")
# Adjust the volume of the background music (0.0 to 1.0+).
# 1.0 is original volume, 0.5 is 50%, 0.1 is 10%.
MUSIC_VOLUME = 0.17
# ===============================================================

def parse_time(time_value):
    """
    Convert time input to FFmpeg format (HH:MM:SS).
    """
    if time_value is None:
        return None
    
    if isinstance(time_value, (int, float)):
        hours = int(time_value // 3600)
        minutes = int((time_value % 3600) // 60)
        seconds = time_value % 60
        return f"{hours:02d}:{minutes:02d}:{seconds:06.3f}"
    
    elif isinstance(time_value, str):
        return time_value
    
    else:
        raise ValueError("Time must be a number (seconds) or string (HH:MM:SS)")

def get_video_duration(video_path):
    """
    Get the duration of a video file in seconds using ffprobe.
    """
    try:
        command = [
            'ffprobe', '-v', 'quiet', '-print_format', 'json', 
            '-show_format', video_path
        ]
        result = subprocess.run(command, capture_output=True, text=True, check=True)
        data = json.loads(result.stdout)
        duration = float(data['format']['duration'])
        return duration
    except (subprocess.CalledProcessError, json.JSONDecodeError, KeyError, FileNotFoundError):
        print("Warning: Could not determine video duration. Make sure ffprobe is installed.")
        return None

def process_video(input_video_path, output_video_path, start_time=None, end_time=None, speed_factor=1.0, music_path=None, music_volume=0.5):
    """
    Process a video by first changing speed, then cutting, then adding background music.
    """
    print("=== SEQUENTIAL VIDEO PROCESSING ===")
    print("Order: 1. Speed -> 2. Cut -> 3. Music")
    print(f"Input: {input_video_path}")
    print(f"Output: {output_video_path}")
    
    command = ['ffmpeg', '-y']
    
    # --- Define Inputs ---
    command.extend(['-i', input_video_path])
    if music_path:
        if not os.path.exists(music_path):
            print(f"Error: Music file not found at '{music_path}'")
            return None
        # Add loop option just before the music input
        command.extend(['-stream_loop', '-1', '-i', music_path])

    filter_complex_parts = []
    
    # --- Stage 1: Speed Adjustment ---
    filter_complex_parts.append(f"[0:v]setpts=PTS/{speed_factor}[v_speeded]")
    filter_complex_parts.append(f"[0:a]atempo={speed_factor}[a_speeded]")
    
    last_v_tag = "[v_speeded]"
    last_a_tag = "[a_speeded]"

    # --- Stage 2: Cutting (Trimming) ---
    # Cut times must be adjusted according to the new speed.
    if start_time is not None or end_time is not None:
        v_trim_filter = f"{last_v_tag}trim="
        a_trim_filter = f"{last_a_tag}atrim="
        
        trim_params = []
        # Adjust times for the sped-up timeline
        cut_start = start_time / speed_factor if start_time is not None else 0
        
        if end_time is not None:
            cut_end = end_time / speed_factor
            duration = cut_end - cut_start
            trim_params.append(f"start={cut_start}")
            if duration > 0:
                trim_params.append(f"duration={duration}")
        else: # Only start time is given, trim from there to the end
            trim_params.append(f"start={cut_start}")

        trim_str = ":".join(trim_params)
        v_trim_filter += f"{trim_str},setpts=PTS-STARTPTS[v_cut]"
        a_trim_filter += f"{trim_str},asetpts=PTS-STARTPTS[a_cut]"
        
        filter_complex_parts.append(v_trim_filter)
        filter_complex_parts.append(a_trim_filter)
        
        last_v_tag = "[v_cut]"
        last_a_tag = "[a_cut]"

    # --- Stage 3: Add Background Music ---
    final_v_tag = last_v_tag
    if music_path:
        # Mix the (sped-up and cut) original audio with the background music
        filter_complex_parts.append(f"{last_a_tag}volume=1[main_audio]")
        filter_complex_parts.append(f"[1:a]volume={music_volume}[bg_music]")
        # 'duration=first' ensures the mix ends when the main video's audio ends
        filter_complex_parts.append(f"[main_audio][bg_music]amix=inputs=2:duration=first[final_audio]")
        final_a_tag = "[final_audio]"
    else:
        # If no music, the final audio is just the last processed stage
        final_a_tag = last_a_tag

    # --- Build and Execute Final Command ---
    command.extend(['-filter_complex', ";".join(filter_complex_parts)])
    command.extend(['-map', final_v_tag, '-map', final_a_tag])
    
    # Use -shortest to ensure output duration matches the shortest stream (the video clip)
    if music_path:
        command.append('-shortest')
        
    command.append(output_video_path)

    try:
        print(f"\nExecuting FFmpeg command:\n{' '.join(command)}\n")
        subprocess.run(command, check=True, capture_output=True, text=True)
        print(f"\n=== PROCESSING COMPLETE ===")
        print(f"Final video saved to: {output_video_path}")
        return output_video_path
    except FileNotFoundError:
        print("Error: ffmpeg not found. Please ensure it is installed and in your system's PATH.")
        return None
    except subprocess.CalledProcessError as e:
        print("An error occurred during FFmpeg processing:")
        print(f"Command: {' '.join(e.cmd)}")
        print(f"Return Code: {e.returncode}")
        print(f"Output (stdout): {e.stdout}")
        print(f"Error (stderr): {e.stderr}")
        return None

# --- Example of How to Use This Module ---
if __name__ == '__main__':
    input_path = os.getenv("INPUT_VIDEO_PATH", "output_video.mp4")

    if not os.path.exists(input_path):
        print(f"Error: Input file '{input_path}' not found. Cannot run example.")
    else:
        duration = get_video_duration(input_path)
        if duration:
            print(f"Input video duration: {duration:.2f} seconds ({duration/60:.2f} minutes)")

        # Generate output filename based on parameters
        speed_suffix = f"{VIDEO_SPEED}x" if VIDEO_SPEED != 1.0 else "normal"
        music_suffix = "_with_music" if MUSIC_PATH and os.path.exists(MUSIC_PATH) else ""
        
        if START_TIME is not None or END_TIME is not None:
            start_str = f"from_{START_TIME}s" if START_TIME is not None else "from_start"
            end_str = f"to_{END_TIME}s" if END_TIME is not None else "to_end"
            cut_suffix = f"_cut_{start_str}_{end_str}"
        else:
            cut_suffix = ""

        output_path = f"processed_sequential_{speed_suffix}{music_suffix}{cut_suffix}.mp4"

        # Process the video with all specified operations
        process_video(
            input_path, 
            output_path, 
            start_time=START_TIME, 
            end_time=END_TIME, 
            speed_factor=VIDEO_SPEED,
            music_path=MUSIC_PATH,
            music_volume=MUSIC_VOLUME
        )
