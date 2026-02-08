import asyncio
import re
import pysrt
import edge_tts
from pydub import AudioSegment
import os

INPUT_SRT = "captions.srt"
OUTPUT_AUDIO = "final_dub.mp3"

# Kenyan voices (Ms Edge TTS)
VOICE_MALE = "en-KE-ChilembaNeural"
VOICE_FEMALE = "en-KE-AsiyaNeural"

# --- The GENDER Map --- #
# M = Male
# F = Female

SPEAKER_MAP = {
    # Males
    "Ruto Yano": "M",
    "Brayan Mwangi": "M",
    "Owen Wanjama": "M",
    "Reagan Machuki": "M",
    "grand.s.o.n": "M",
    "Ismail": "M",
    "You": "M",  # This is you
    
    # Females
    "Grace Muriithi": "F",
    "Nicole Gesare": "F",
    "Renish Amondi": "F",
    "Daisy Kendi": "F",
    "Wamuyu Wachira": "F",
    "Harriet Mumbua": "F",
    "Natalie Monda": "F",
    "Laura Wanjala": "F",
    "Kendi Daisy": "F",  # Variation of Daisy
    "Grace": "F",        # Variation of Grace
}

async def generate_voice(text, voice, filename):
    communicate = edge_tts.Communicate(text,voice)
    await communicate.save(filename)
    
def get_voice_and_clean_text(raw_text):
    # Regex to find "Name: Text"
    # Lookf for 1st colon ":" and treats ev b4 as name
    
    match = re.match(r"^([^:]+):\s*(.*)", raw_text)
    
    if match:
        name_raw = match.group(1).strip()
        content = match.group(2).strip()
        
        # Check map. Default: Female
        # get avoids crashing on typos
        gender = SPEAKER_MAP.get(name_raw, "F")
        voice = VOICE_MALE if gender == "M" else VOICE_FEMALE
        
        return voice, content, name_raw
    
    # no name found
    return VOICE_FEMALE, raw_text, "Narrator"

async def main():
    print(f"Loading {INPUT_SRT}...")
    subs = pysrt.open(INPUT_SRT)
    
    # empty audio track
    final_audio = AudioSegment.silent(duration=0)
    
    # Track where audio head is
    current_audio_pos = 0
    
    print(f"Processing {len(subs)} subtitles. This requires internet")
    
    for i, sub in enumerate(subs):
        # when subtitle starts?        
        start_ms = (sub.start.hours * 3600 + sub.start.minutes * 60 + sub.start.seconds) * 1000 + sub.start.milliseconds
        
        # parse
        # 2. Parse the text
        voice, text_content, speaker_name = get_voice_and_clean_text(sub.text)
        
        # Skip empty lines
        if not text_content:
            continue

        # 3. Generate the audio clip
        temp_file = f"temp_{i}.mp3"
        try:
            await generate_voice(text_content, voice, temp_file)
            clip = AudioSegment.from_mp3(temp_file)
            
            # 4. Synchronization Logic
            # If the video hasn't reached this subtitle yet, add Silence
            if start_ms > current_audio_pos:
                silence_gap = start_ms - current_audio_pos
                final_audio += AudioSegment.silent(duration=silence_gap)
                current_audio_pos += silence_gap
            
            # If the previous audio ran too long and we are late, we just append immediately 
            # (We don't cut audio, or it sounds glitchy)
            
            # Append the speech
            final_audio += clip
            current_audio_pos += len(clip)
            
            # Progress bar
            print(f"[{i+1}/{len(subs)}] {speaker_name}: {text_content[:30]}...")
            
            # Cleanup
            os.remove(temp_file)
            
        except Exception as e:
            print(f"❌ Error on line {i}: {e}")

    print("Exporting final mp3... ⏳")
    final_audio.export(OUTPUT_AUDIO, format="mp3")
    print(f"✅ Done! File saved as: {OUTPUT_AUDIO}")

if __name__ == "__main__":
    asyncio.run(main())