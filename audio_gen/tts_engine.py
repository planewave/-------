import edge_tts
import asyncio
import os

class TTSEngine:
    def __init__(self, output_dir: str = "output/audio", voice: str = "zh-CN-XiaoxiaoNeural"):
        self.voice = voice
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)

    async def generate_audio(self, text: str, output_filename: str) -> str:
        """
        Generates audio for the given text.
        Returns the path to the generated file.
        """
        import re
        # Clean text for TTS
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

        communicate = edge_tts.Communicate(text, self.voice)
        output_path = os.path.join(self.output_dir, output_filename)
        await communicate.save(output_path)
        return output_path

    async def get_voices(self):
        voices = await edge_tts.list_voices()
        return [v for v in voices if "zh-CN" in v["ShortName"]]

if __name__ == "__main__":
    async def test():
        engine = TTSEngine()
        # Simple test
        await engine.generate_audio("这是一个测试音频。爽文模式开启！", "test.mp3")
        print("Generated test.mp3")

    asyncio.run(test())
