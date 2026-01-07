import os
import json
import re
import asyncio
from typing import List, Dict, Any
from dotenv import load_dotenv
from openai import AsyncOpenAI

load_dotenv()

class StoryGenerator:
    def __init__(self, state_file: str = "content_gen/state.json"):
        # Load configuration from environment variables
        self.api_key = os.getenv("LLM_API_KEY")
        self.base_url = os.getenv("LLM_BASE_URL")
        self.model_name = os.getenv("LLM_MODEL", "gpt-3.5-turbo")

        if self.api_key:
            self.client = AsyncOpenAI(
                api_key=self.api_key,
                base_url=self.base_url
            )
            self.client_ready = True
        else:
            self.client_ready = False
            print("Warning: LLM_API_KEY not set in .env. Generation will fail.")
            
        self.state_file = state_file
        self.prompts_dir = "content_gen/prompts"

    def _load_state(self) -> Dict[str, Any]:
        if os.path.exists(self.state_file):
            with open(self.state_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}

    def _save_state(self, state: Dict[str, Any]):
        with open(self.state_file, 'w', encoding='utf-8') as f:
            json.dump(state, f, ensure_ascii=False, indent=2)

    def _read_prompt(self, filename: str) -> str:
        path = os.path.join(self.prompts_dir, filename)
        with open(path, 'r', encoding='utf-8') as f:
            return f.read()

    async def _call_llm(self, prompt: str, max_retries: int = 3, temperature: float = 0.7, presence_penalty: float = 0.0, frequency_penalty: float = 0.0) -> str:
        if not self.client_ready:
            print("Error: Cannot call LLM without API Key.")
            return ""
        
        last_error = None
        for attempt in range(max_retries):
            try:
                response = await self.client.chat.completions.create(
                    model=self.model_name,
                    messages=[
                        {"role": "user", "content": prompt}
                    ],
                    temperature=temperature,
                    presence_penalty=presence_penalty,
                    frequency_penalty=frequency_penalty
                )
                content = response.choices[0].message.content
                return self._clean_response(content)
            except Exception as e:
                last_error = e
                wait_time = 2 ** (attempt + 1)  # 2, 4, 8 seconds
                if attempt < max_retries - 1:
                    print(f"LLM调用失败 (尝试 {attempt + 1}/{max_retries}): {e}")
                    print(f"  {wait_time}秒后重试...")
                    await asyncio.sleep(wait_time)
                else:
                    print(f"LLM调用最终失败 (已尝试 {max_retries} 次): {last_error}")
        return ""

    def _clean_response(self, text: str) -> str:
        if not text:
            return ""
        # Remove <think>...</think> blocks
        cleaned = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL)
        # Remove ```markdown or ``` blocks
        cleaned = re.sub(r'```.*?(\n|$)', '', cleaned) # Remove start text
        cleaned = re.sub(r'```', '', cleaned) # Remove end fences
        return cleaned.strip()

    async def generate_concept(self, user_prompt: str = None, save: bool = True, temperature: float = 0.95) -> str:
        print(f"Generating Concept (Temp: {temperature})...")
        prompt_template = self._read_prompt("01_concept.txt")
        
        # Inject user prompt if provided
        if user_prompt:
            full_prompt = f"""用户要求: {user_prompt}

请严格按照以下用户要求生成小说概念。确保生成的内容与用户指定的类型、题材、身份等要求完全匹配。

{prompt_template}"""
        else:
            full_prompt = prompt_template
        
        # Use higher temperature for concepts to ensuring diversity
        # Use presence_penalty to encourage new tokens
        result = await self._call_llm(full_prompt, temperature=temperature, presence_penalty=0.3, frequency_penalty=0.3)
        
        if save and result:
            state = self._load_state()
            state["concept_text"] = result
            self._save_state(state)
            
        return result

    async def generate_outline(self, num_chapters: int = 5):
        print("Generating Outline...")
        state = self._load_state()
        concept = state.get("concept_text", "")
        if not concept:
            raise ValueError("No concept found. Generate concept first.")

        prompt_template = self._read_prompt("02_outline.txt")
        # Replace {num_chapters} placeholder with actual number
        prompt_template = prompt_template.replace("{num_chapters}", str(num_chapters))
        full_prompt = f"Concept:\n{concept}\n\n{prompt_template}"
        result = await self._call_llm(full_prompt, temperature=0.7)
        
        state["outline_text"] = result
        self._save_state(state)
        return result

    async def generate_chapter(self, chapter_num: int, previous_content: str = None):
        print(f"Generating Chapter {chapter_num}...")
        state = self._load_state()
        outline = state.get("outline_text", "")
        if not outline:
            raise ValueError("No outline found. Generate outline first.")

        prompt_template = self._read_prompt("03_draft.txt")
        
        # Build context
        context = f"Full Outline:\n{outline}\n\n"
        if previous_content:
            # Only take the last 1000 characters to keep prompt size reasonable
            last_segment = previous_content[-1000:] if len(previous_content) > 1000 else previous_content
            context += f"Previous Chapter Content (Last part):\n...{last_segment}\n\n"
        
        context += f"Task: Using the outline and previous context, write Chapter {chapter_num}.\n\n"
        
        full_prompt = f"{context}{prompt_template.format(chapter_num=chapter_num, chapter_title='(See Outline)', chapter_summary='(Refer to outline for this chapter)')}"
        
        # Chapter drafting needs creativity but also coherence
        draft = await self._call_llm(full_prompt, temperature=0.8)
        return draft

    async def polish_chapter(self, text: str):
        print("Polishing Chapter...")
        prompt_template = self._read_prompt("04_polish.txt")
        
        # Check draft length (using character count as a proxy for word count in Chinese)
        char_count = len(text)
        if char_count > 2500:
            shorten_instruction = f"\n\n🚨 注意：当前草稿约 {char_count} 字，已超过目标上限。请在润色时必须进行“脱水”压缩，删减冗长描写，确保最终字数严格控制在 2000-2500 字之间。\n\n"
            prompt_template = shorten_instruction + prompt_template
            
        full_prompt = f"{prompt_template}\n\nText to Polish:\n{text}"
        result = await self._call_llm(full_prompt)
        return result

# Simple test if run directly
if __name__ == "__main__":
    gen = StoryGenerator()
    # verify init
    print("Generator init.")
