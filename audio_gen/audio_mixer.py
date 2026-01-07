import os
import subprocess

class AudioMixer:
    def __init__(self):
        pass

    def merge_audio_files(self, file_paths: list[str], output_path: str):
        """
        Merges multiple audio files into one using ffmpeg (concat protocol).
        """
        # Create a temporary file list for ffmpeg
        list_file = "files_to_merge.txt"
        with open(list_file, "w") as f:
            for path in file_paths:
                if os.path.exists(path):
                    # FFmpeg requires absolute paths or safe relative paths
                    abs_path = os.path.abspath(path)
                    f.write(f"file '{abs_path}'\n")
                else:
                    print(f"Warning: File not found {path}")
        
        # Make sure directory exists
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        # Run ffmpeg command
        # ffmpeg -f concat -safe 0 -i files_to_merge.txt -c copy output.mp3
        cmd = [
            "ffmpeg", "-y", # overwrite
            "-f", "concat",
            "-safe", "0",
            "-i", list_file,
            "-c", "copy",
            output_path
        ]
        
        try:
            subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            print(f"Exported combined audio to {output_path}")
        except subprocess.CalledProcessError as e:
            print(f"FFmpeg failed: {e}")
        finally:
            if os.path.exists(list_file):
                os.remove(list_file)

if __name__ == "__main__":
    mixer = AudioMixer()
    print("AudioMixer init (ffmpeg version).")
