from audio_gen.audio_mixer import AudioMixer
import os

def merge():
    mixer = AudioMixer()
    files = [f"output/audio/chapter_{i}.mp3" for i in range(1, 6)]
    output = "output/audio/full_audiobook.mp3"
    
    print(f"Merging {len(files)} chapters...")
    mixer.merge_audio_files(files, output)

if __name__ == "__main__":
    merge()
