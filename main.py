import asyncio
import os
import datetime
import shutil
import json
import re
from content_gen.generators import StoryGenerator
from audio_gen.tts_engine import TTSEngine
from audio_gen.audio_mixer import AudioMixer
from config import PipelineConfig, parse_args, print_config


def create_tts_engine(config: PipelineConfig, audio_dir: str):
    """Create the appropriate TTS engine based on configuration."""
    if config.tts_engine == "siliconflow":
        from audio_gen.siliconflow_tts import SiliconFlowTTSEngine
        return SiliconFlowTTSEngine(
            output_dir=audio_dir,
            voice=config.siliconflow_voice
        )
    else:
        return TTSEngine(output_dir=audio_dir, voice=config.edge_voice)


def load_run_state(run_dir: str) -> dict:
    """Load the state from a previous run."""
    state_file = os.path.join(run_dir, "run_state.json")
    if os.path.exists(state_file):
        with open(state_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}


def save_run_state(run_dir: str, state: dict):
    """Save the current run state."""
    state_file = os.path.join(run_dir, "run_state.json")
    with open(state_file, 'w', encoding='utf-8') as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def extract_concept_preview(concept: str) -> str:
    """Extract title and one-sentence pitch from full concept for preview."""
    lines = concept.strip().split('\n')
    preview_parts = []
    
    current_section = None
    for line in lines:
        line_stripped = line.strip()
        
        # Detect section headers
        if '【标题】' in line_stripped:
            current_section = 'title'
            preview_parts.append(line_stripped)
        elif '【一句话梗概】' in line_stripped:
            current_section = 'pitch'
            preview_parts.append(line_stripped)
        elif '【主要人物】' in line_stripped or '【故事背景】' in line_stripped:
            # Stop when we reach detailed sections
            break
        elif current_section and line_stripped and not line_stripped.startswith('---'):
            preview_parts.append(line_stripped)
    
    return '\n'.join(preview_parts) if preview_parts else concept[:500] + "..."


async def run_pipeline(config: PipelineConfig):
    print("Starting Web Novel & Audiobook Generator Pipeline...")
    print_config(config)
    
    if not os.getenv("LLM_API_KEY"):
        print("WARNING: LLM_API_KEY not found in environment. Content generation will likely fail.")
    
    # Determine run directory and whether we're resuming
    if config.resume_run:
        # Resume from existing run
        run_dir = os.path.abspath(config.resume_run)
        if not os.path.exists(run_dir):
            print(f"Error: Resume directory does not exist: {run_dir}")
            return
        
        run_state = load_run_state(run_dir)
        timestamp = run_state.get("timestamp", os.path.basename(run_dir).replace("run_", ""))
        print(f">> Resuming run from: {run_dir}")
        print(f"   Last completed chapter: {run_state.get('last_completed_chapter', 0)}")
    else:
        # Create a fresh run
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        run_dir = os.path.abspath(f"{config.output_base_dir}/run_{timestamp}")
        run_state = {
            "timestamp": timestamp,
            "last_completed_chapter": 0,
            "concept_generated": False,
            "outline_generated": False,
            "total_chapters": config.num_chapters,
            "generate_audio": config.generate_audio,
            "chapters_with_audio": []
        }
        os.makedirs(run_dir, exist_ok=True)
        print(f">> Created run directory: {run_dir}")
    
    audio_dir = os.path.join(run_dir, "audio")
    if config.generate_audio:
        os.makedirs(audio_dir, exist_ok=True)
    
    # Initialize generator
    gen = StoryGenerator()
    
    # Handle state file for fresh runs
    if not config.resume_run:
        if os.path.exists(gen.state_file):
            backup_path = gen.state_file + f".bak.{timestamp}"
            shutil.move(gen.state_file, backup_path)
            print(f">> Backed up previous state to {backup_path}")
    
    # Track progress
    full_text = ""
    audio_paths = []
    
    # Step 1: Generate Concept (with parallel generation and approval)
    if not run_state.get("concept_generated", False):
        print(">> Step 1: Generating Concepts (Batch of 3 for diversity)...")
        
        while True:
            # Generate 3 concepts in parallel to improve diversity and speed of selection
            print(f"   Generating 3 candidate concepts concurrently...")
            tasks = [
                gen.generate_concept(user_prompt=config.user_prompt, save=False, temperature=0.95)
                for _ in range(3)
            ]
            concepts = await asyncio.gather(*tasks)
            
            valid_concepts = [c for c in concepts if c]
            if not valid_concepts:
                print("Failed to generate any valid concepts. Retrying...")
                continue
            
            # Show concept options
            print("\n" + "=" * 50)
            print("📖 生成了 3 个创意方案，请选择：")
            print("=" * 50)
            
            for idx, concept in enumerate(valid_concepts):
                preview = extract_concept_preview(concept)
                print(f"\n📢 [方案 {idx + 1}]")
                print("-" * 30)
                print(preview)
                print("-" * 30)
            
            print("\n请选择一个方案：")
            print("  [1] 选择方案 1")
            print("  [2] 选择方案 2")
            print("  [3] 选择方案 3")
            print("  [n] 不满意，重新生成一组")
            print("  [q] 退出程序")
            # print("  [f1/f2/f3] 查看某方案完整设定") # Optional: logic for full view

            choice = input("\n请输入选择 (1/2/3/n/q): ").strip().lower()
            
            if choice == 'q':
                print("用户取消，程序退出。")
                return
            
            elif choice == 'n':
                print("\n>> 重新生成一组创意...")
                continue
                
            elif choice in ['1', '2', '3']:
                idx = int(choice) - 1
                if idx < len(valid_concepts):
                    concept = valid_concepts[idx]  # Fix: assign to 'concept' variable for later use
                    print(f"✓ 已选择方案 {idx + 1}！")
                    
                    # Manual save since we verified it
                    gen_state = gen._load_state()
                    gen_state["concept_text"] = concept
                    gen._save_state(gen_state)
                    
                    run_state["concept_generated"] = True
                    run_state["concept"] = concept
                    save_run_state(run_dir, run_state)
                    break
                else:
                    print("无效的选择。")
            else:
                print("无效输入，请输入 1-3, n 或 q")
    else:
        print(">> Step 1: Concept already generated (resuming)")
        concept = run_state.get("concept", "")
        # Restore concept to generator state
        gen_state = gen._load_state()
        gen_state["concept_text"] = concept
        gen._save_state(gen_state)
    
    # Step 2: Generate Outline
    if not run_state.get("outline_generated", False):
        print(">> Step 2: Generating Outline")
        outline = await gen.generate_outline(num_chapters=config.num_chapters)
        if not outline:
            print("Failed to generate outline.")
            return
        print("Outline Generated.")
        run_state["outline_generated"] = True
        run_state["outline"] = outline
        save_run_state(run_dir, run_state)
        
        # Save Outline Preview
        outline_path = os.path.join(run_dir, "outline.txt")
        with open(outline_path, "w", encoding="utf-8") as f:
            f.write(f"CONCEPT:\n{concept}\n\nOUTLINE:\n{outline}")
        print(f">> Saved outline preview to {outline_path}")
    else:
        print(">> Step 2: Outline already generated (resuming)")
        outline = run_state.get("outline", "")
        # Restore outline to generator state
        gen_state = gen._load_state()
        gen_state["outline_text"] = outline
        gen._save_state(gen_state)
    
    # Initialize TTS engine if needed
    tts = None
    if config.generate_audio:
        tts = create_tts_engine(config, audio_dir)
    
    # Step 3: Generate Chapters
    total_chapters = config.num_chapters
    start_chapter = run_state.get("last_completed_chapter", 0) + 1
    
    print(f">> Step 3: Generating Chapters (Target: {total_chapters} chapters, starting from {start_chapter})")
    print("   Mode: Safe Parallel (audio synthesis runs in background)")
    
    # Build full text from previous chapters if resuming
    if config.resume_run:
        for i in range(1, start_chapter):
            chapter_text = run_state.get(f"chapter_{i}_text", "")
            if chapter_text:
                full_text += f"\n\nCHAPTER {i}\n\n{chapter_text}\n"
        
        # Restore audio paths
        if config.generate_audio:
            for i in run_state.get("chapters_with_audio", []):
                audio_file = os.path.join(audio_dir, f"chapter_{i}.mp3")
                if os.path.exists(audio_file):
                    audio_paths.append(audio_file)
    
    # Prepend header
    full_text_header = f"RUN ID: {timestamp}\n\nCONCEPT:\n{concept}\n\nOUTLINE:\n{outline}\n\n"
    
    # Track pending audio tasks for parallel processing
    pending_audio_tasks = []  # List of (chapter_num, task, final_text)
    
    async def process_audio_task(chapter_num: int, text: str, tts_engine, filename: str):
        """Background audio generation task."""
        try:
            path = await tts_engine.generate_audio(text, filename)
            return (chapter_num, path, None)
        except Exception as e:
            return (chapter_num, None, str(e))
    
    last_chapter_text = ""
    # If resuming, load the text of the chapter just before the start_chapter
    if config.resume_run and start_chapter > 1:
        last_chapter_text = run_state.get(f"chapter_{start_chapter - 1}_text", "")

    for i in range(start_chapter, total_chapters + 1):
        print(f"  > Generating Chapter {i}...")
        
        # Draft - Pass previous chapter text for better continuity
        raw_text = await gen.generate_chapter(i, previous_content=last_chapter_text)
        if not raw_text:
            print(f"Failed to generate chapter {i}")
            save_run_state(run_dir, run_state)
            break
        
        # Polish
        print(f"  > Polishing Chapter {i}...")
        final_text = await gen.polish_chapter(raw_text)
        if not final_text:
            final_text = raw_text  # Fallback
        
        full_text += f"\n\nCHAPTER {i}\n\n{final_text}\n"
        
        # Save chapter text to run state
        run_state[f"chapter_{i}_text"] = final_text
        run_state["last_completed_chapter"] = i
        last_chapter_text = final_text
        
        # Save intermediate progress
        text_path = os.path.join(run_dir, "novel_full.txt")
        with open(text_path, "w", encoding="utf-8") as f:
            f.write(full_text_header + full_text)
        
        # Audio generation - start in background (non-blocking)
        if config.generate_audio and tts:
            print(f"  > Starting Audio for Chapter {i} (background)...")
            filename = f"chapter_{i}.mp3"
            task = asyncio.create_task(process_audio_task(i, final_text, tts, filename))
            pending_audio_tasks.append((i, task))
        
        # Save run state after each chapter text is complete
        save_run_state(run_dir, run_state)
        print(f"  > Chapter {i} text complete!")
    
    # Wait for all pending audio tasks to complete
    if pending_audio_tasks:
        print(f"\n>> Waiting for {len(pending_audio_tasks)} audio tasks to complete...")
        for chapter_num, task in pending_audio_tasks:
            result_chapter, result_path, result_error = await task
            if result_path:
                audio_paths.append(result_path)
                run_state["chapters_with_audio"].append(result_chapter)
                print(f"  ✓ Audio for Chapter {result_chapter} complete")
            else:
                print(f"  ✗ Audio for Chapter {result_chapter} failed: {result_error}")
        
        # Sort audio paths by chapter number to ensure correct order
        audio_paths.sort(key=lambda p: int(os.path.basename(p).replace("chapter_", "").replace(".mp3", "")))
        save_run_state(run_dir, run_state)
    
    # Save Full Text (final)
    text_path = os.path.join(run_dir, "novel_full.txt")
    with open(text_path, "w", encoding="utf-8") as f:
        f.write(full_text_header + full_text)
    print(f">> Saved full novel text to {text_path}")
    
    # Merge Audio
    if config.generate_audio:
        print(">> Step 4: Merging Audiobook")
        if audio_paths:
            mixer = AudioMixer()
            full_audio_path = os.path.join(run_dir, "full_audiobook.mp3")
            mixer.merge_audio_files(audio_paths, full_audio_path)
            print(f">> Saved full audiobook to {full_audio_path}")
        else:
            print("No audio files to merge.")
    else:
        print(">> Step 4: Skipped audio merging (text-only mode)")
    
    # Mark as complete
    run_state["completed"] = True
    save_run_state(run_dir, run_state)
    
    print(f"\n{'='*50}")
    print(f"🎉 Pipeline Complete! Output is in '{run_dir}'.")
    print(f"{'='*50}")


if __name__ == "__main__":
    config = parse_args()
    asyncio.run(run_pipeline(config))
