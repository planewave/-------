"""
Novel Generator Configuration Module

This module provides a centralized configuration system for the novel generator,
supporting command-line arguments and environment variables.
"""

import argparse
import os
from dataclasses import dataclass, field
from typing import Optional

@dataclass
class PipelineConfig:
    """Configuration for the novel generation pipeline."""
    
    # Novel length settings
    num_chapters: int = 5  # Default: 5 chapters (4-6 recommended for complete stories)
    
    # Audio settings
    generate_audio: bool = True  # Whether to generate audio
    tts_engine: str = "edge"  # "edge" for edge-tts, "siliconflow" for SiliconFlow
    siliconflow_voice: str = "fishaudio/fish-speech-1.5:alex"  # SiliconFlow voice
    edge_voice: str = "zh-CN-XiaoxiaoNeural"  # Edge TTS voice
    
    # Resume settings
    resume_run: Optional[str] = None  # Path to run directory to resume
    
    # Approval settings
    skip_concept_approval: bool = False  # Skip concept approval prompt
    
    # User guidance settings
    user_prompt: Optional[str] = None  # User-specified prompt to guide novel type/theme
    
    # Output settings
    output_base_dir: str = "output"
    
    def __post_init__(self):
        # Validate num_chapters
        if self.num_chapters < 1:
            raise ValueError("num_chapters must be at least 1")
        if self.num_chapters > 50:
            raise ValueError("num_chapters cannot exceed 50")
        
        # Validate tts_engine
        if self.tts_engine not in ["edge", "siliconflow"]:
            raise ValueError("tts_engine must be 'edge' or 'siliconflow'")
        
        # Validate SiliconFlow API key if using SiliconFlow
        if self.tts_engine == "siliconflow" and self.generate_audio:
            if not os.getenv("SILICONFLOW_API_KEY"):
                raise ValueError("SILICONFLOW_API_KEY environment variable is required for SiliconFlow TTS")


def parse_args() -> PipelineConfig:
    """Parse command-line arguments and return a PipelineConfig."""
    parser = argparse.ArgumentParser(
        description="网络爽文生成器 - Web Novel & Audiobook Generator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  # 生成5章小说(默认,推荐4-6章)
  python main.py
  
  # 生成6章小说
  python main.py --chapters 6
  
  # 生成"大女主"类型的小说
  python main.py --prompt "大女主奋斗类,手撕渣男,和平离婚,无金手指,展示智慧勇气"
  
  # 生成"追妻火葬场"类型的小说
  python main.py --prompt "追妻火葬场,男主虐女主后悔莫及"
  
  # 生成"团宠"类型的小说
  python main.py --prompt "全家团宠,7个哥哥宠女主"
  
  # 仅生成文本,不合成语音
  python main.py --text-only
  
  # 使用SiliconFlow语音合成
  python main.py --tts siliconflow
  
  # 继续上次中断的任务
  python main.py --resume output/run_20260105_222127
  
  # 组合使用
  python main.py --chapters 6 --prompt "大女主,整顿夫家,职场女强人" --tts siliconflow
        """
    )
    
    # Novel length
    parser.add_argument(
        "-c", "--chapters",
        type=int,
        default=5,
        help="生成的章节数量 (默认: 5, 推荐: 4-6, 范围: 1-50)"
    )
    
    # User prompt for guiding novel type
    parser.add_argument(
        "-p", "--prompt",
        type=str,
        default=None,
        help="用户提示词,用于引导小说类型或主题 (例如: '大女主,手撕渣男,无金手指' 或 '追妻火葬场')"
    )
    
    # Audio generation
    parser.add_argument(
        "--text-only",
        action="store_true",
        help="仅生成小说文本，不合成语音"
    )
    
    # TTS engine selection
    parser.add_argument(
        "--tts",
        type=str,
        choices=["edge", "siliconflow"],
        default="edge",
        help="语音合成引擎 (默认: edge)"
    )
    
    # SiliconFlow voice
    parser.add_argument(
        "--siliconflow-voice",
        type=str,
        default="fishaudio/fish-speech-1.5:alex",
        help="SiliconFlow语音选项 (默认: fishaudio/fish-speech-1.5:alex)"
    )
    
    # Edge voice
    parser.add_argument(
        "--edge-voice",
        type=str,
        default="zh-CN-XiaoxiaoNeural",
        help="Edge TTS语音选项 (默认: zh-CN-XiaoxiaoNeural)"
    )
    
    # Resume
    parser.add_argument(
        "--resume",
        type=str,
        default=None,
        help="继续运行指定的中断任务目录 (例如: output/run_20260105_222127)"
    )
    
    # Approval
    parser.add_argument(
        "--auto-approve",
        action="store_true",
        help="跳过梗概审批，自动继续执行"
    )
    
    args = parser.parse_args()
    
    return PipelineConfig(
        num_chapters=args.chapters,
        user_prompt=args.prompt,
        generate_audio=not args.text_only,
        tts_engine=args.tts,
        siliconflow_voice=args.siliconflow_voice,
        edge_voice=args.edge_voice,
        resume_run=args.resume,
        skip_concept_approval=args.auto_approve
    )


def print_config(config: PipelineConfig):
    """Print the current configuration."""
    print("\n" + "=" * 50)
    print("📚 网络爽文生成器 配置")
    print("=" * 50)
    print(f"  章节数量: {config.num_chapters}")
    if config.user_prompt:
        print(f"  用户提示: {config.user_prompt}")
    print(f"  生成语音: {'是' if config.generate_audio else '否'}")
    if config.generate_audio:
        engine_name = "Edge TTS" if config.tts_engine == "edge" else "SiliconFlow"
        voice = config.edge_voice if config.tts_engine == "edge" else config.siliconflow_voice
        print(f"  语音引擎: {engine_name}")
        print(f"  语音声音: {voice}")
    if config.resume_run:
        print(f"  继续任务: {config.resume_run}")
    print(f"  梗概审批: {'跳过' if config.skip_concept_approval else '需要'}")
    print("=" * 50 + "\n")
