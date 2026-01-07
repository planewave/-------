"""
SiliconFlow TTS Engine

This module provides text-to-speech functionality using SiliconFlow's API.
Supports multiple models including fish-speech-1.5 and CosyVoice2-0.5B.
"""

import os
import re
import aiohttp
import asyncio
from typing import Optional

class SiliconFlowTTSEngine:
    """
    TTS Engine using SiliconFlow API.
    
    Available voices for fish-speech-1.5:
    - fishaudio/fish-speech-1.5:alex
    - fishaudio/fish-speech-1.5:anna
    - fishaudio/fish-speech-1.5:bella
    - fishaudio/fish-speech-1.5:benjamin
    - fishaudio/fish-speech-1.5:charles
    - fishaudio/fish-speech-1.5:claire
    - fishaudio/fish-speech-1.5:david
    - fishaudio/fish-speech-1.5:diana
    
    For CosyVoice2-0.5B, you need to provide a reference audio.
    """
    
    API_URL = "https://api.siliconflow.com/v1/audio/speech"
    
    # Model presets with their default voices
    MODEL_PRESETS = {
        "fish-speech": {
            "model": "fishaudio/fish-speech-1.5",
            "default_voice": "fishaudio/fish-speech-1.5:alex"
        },
        "cosyvoice": {
            "model": "FunAudioLLM/CosyVoice2-0.5B",
            "default_voice": None  # Requires reference audio
        }
    }
    
    def __init__(
        self, 
        output_dir: str = "output/audio", 
        voice: str = "fishaudio/fish-speech-1.5:alex",
        model: str = "fishaudio/fish-speech-1.5",
        response_format: str = "mp3",
        sample_rate: int = 44100,
        speed: float = 1.0
    ):
        """
        Initialize the SiliconFlow TTS engine.
        
        Args:
            output_dir: Directory to save audio files
            voice: Voice to use for TTS
            model: Model name (fishaudio/fish-speech-1.5 or FunAudioLLM/CosyVoice2-0.5B)
            response_format: Output format (mp3, opus, wav, pcm)
            sample_rate: Audio sample rate
            speed: Speech speed (0.25 to 4.0)
        """
        self.api_key = os.getenv("SILICONFLOW_API_KEY")
        if not self.api_key:
            raise ValueError("SILICONFLOW_API_KEY environment variable is required")
        
        self.output_dir = output_dir
        self.voice = voice
        self.model = model
        self.response_format = response_format
        self.sample_rate = sample_rate
        self.speed = speed
        
        os.makedirs(self.output_dir, exist_ok=True)
    
    def _clean_text(self, text: str) -> str:
        """Clean text for TTS by removing markdown and special characters."""
        # Remove markdown headers (#, ##, etc.)
        text = re.sub(r'#+\s*', '', text)
        # Remove bold/italic markers (*, **)
        text = re.sub(r'\*+', '', text)
        # Remove links [text](url) -> text
        text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)
        # Remove code blocks ```...```
        text = re.sub(r'```.*?```', '', text, flags=re.DOTALL)
        # Remove inline code `...`
        text = re.sub(r'`[^`]*`', '', text)
        # Remove > quotes
        text = re.sub(r'^\s*>\s?', '', text, flags=re.MULTILINE)
        return text.strip()
    
    def _split_text(self, text: str, max_length: int = 4000) -> list:
        """
        Split text into chunks that are within the API's character limit.
        SiliconFlow supports up to 128000 characters, but we use smaller chunks
        for better reliability and to avoid timeouts.
        """
        # Split by paragraphs first
        paragraphs = text.split('\n\n')
        chunks = []
        current_chunk = ""
        
        for para in paragraphs:
            if len(current_chunk) + len(para) + 2 <= max_length:
                if current_chunk:
                    current_chunk += "\n\n" + para
                else:
                    current_chunk = para
            else:
                if current_chunk:
                    chunks.append(current_chunk)
                # If a single paragraph is too long, split by sentences
                if len(para) > max_length:
                    sentences = re.split(r'([。！？.!?])', para)
                    temp = ""
                    for i in range(0, len(sentences) - 1, 2):
                        sentence = sentences[i] + (sentences[i+1] if i+1 < len(sentences) else "")
                        if len(temp) + len(sentence) <= max_length:
                            temp += sentence
                        else:
                            if temp:
                                chunks.append(temp)
                            temp = sentence
                    if temp:
                        chunks.append(temp)
                    current_chunk = ""
                else:
                    current_chunk = para
        
        if current_chunk:
            chunks.append(current_chunk)
        
        return chunks if chunks else [text]
    
    async def _call_api(self, text: str) -> bytes:
        """Call the SiliconFlow API to generate audio."""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "input": text,
            "voice": self.voice,
            "response_format": self.response_format,
            "sample_rate": self.sample_rate,
            "speed": self.speed
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(self.API_URL, headers=headers, json=payload) as response:
                if response.status != 200:
                    error_text = await response.text()
                    raise Exception(f"SiliconFlow API error ({response.status}): {error_text}")
                return await response.read()
    
    async def generate_audio(self, text: str, output_filename: str) -> str:
        """
        Generate audio for the given text.
        
        Args:
            text: Text to convert to speech
            output_filename: Name of the output file
            
        Returns:
            Path to the generated audio file
        """
        # Clean the text
        cleaned_text = self._clean_text(text)
        
        if not cleaned_text:
            raise ValueError("No text to convert after cleaning")
        
        output_path = os.path.join(self.output_dir, output_filename)
        
        # Split text into chunks if too long
        chunks = self._split_text(cleaned_text)
        
        if len(chunks) == 1:
            # Single chunk - direct API call
            audio_data = await self._call_api(chunks[0])
            with open(output_path, 'wb') as f:
                f.write(audio_data)
        else:
            # Multiple chunks - need to concatenate
            # For MP3 files, we can simply concatenate the binary data
            # For other formats, you might need proper audio library
            all_audio_data = b""
            for i, chunk in enumerate(chunks):
                print(f"    > Processing chunk {i+1}/{len(chunks)}...")
                audio_data = await self._call_api(chunk)
                all_audio_data += audio_data
                # Add a small delay between API calls
                await asyncio.sleep(0.5)
            
            with open(output_path, 'wb') as f:
                f.write(all_audio_data)
        
        return output_path
    
    @classmethod
    def list_voices(cls) -> dict:
        """List available voices for each model."""
        return {
            "fishaudio/fish-speech-1.5": [
                "fishaudio/fish-speech-1.5:alex",
                "fishaudio/fish-speech-1.5:anna",
                "fishaudio/fish-speech-1.5:bella",
                "fishaudio/fish-speech-1.5:benjamin",
                "fishaudio/fish-speech-1.5:charles",
                "fishaudio/fish-speech-1.5:claire",
                "fishaudio/fish-speech-1.5:david",
                "fishaudio/fish-speech-1.5:diana"
            ],
            "FunAudioLLM/CosyVoice2-0.5B": [
                "Requires reference audio upload"
            ]
        }


# Simple test
if __name__ == "__main__":
    async def test():
        try:
            engine = SiliconFlowTTSEngine()
            await engine.generate_audio(
                "这是一个测试音频。爽文模式开启！主角即将迎来人生的转折点。",
                "test_siliconflow.mp3"
            )
            print("Generated test_siliconflow.mp3")
        except Exception as e:
            print(f"Error: {e}")
    
    asyncio.run(test())
