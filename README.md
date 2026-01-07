# 网络爽文生成器

AI驱动的网络小说和有声书自动生成器。

## 🚀 快速开始

```bash
# 激活虚拟环境
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 运行（默认生成8章小说+语音）
python main.py
```

## ⚙️ 配置选项

### 基本用法

```bash
# 查看帮助
python main.py --help

# 生成5章小说
python main.py --chapters 5

# 仅生成文本，不合成语音
python main.py --text-only

# 继续上次中断的任务
python main.py --resume output/run_20260105_222127
```

### 语音合成引擎

程序支持两种语音合成引擎：

#### 1. Edge TTS（默认，免费）

```bash
# 使用默认语音
python main.py

# 指定语音
python main.py --edge-voice zh-CN-YunxiNeural
```

常用中文语音：
- `zh-CN-XiaoxiaoNeural` - 女声（默认）
- `zh-CN-YunxiNeural` - 男声
- `zh-CN-XiaoyiNeural` - 女声
- `zh-CN-YunjianNeural` - 男声

#### 2. SiliconFlow（需要 API Key）

```bash
# 使用 SiliconFlow TTS
python main.py --tts siliconflow

# 指定语音
python main.py --tts siliconflow --siliconflow-voice fishaudio/fish-speech-1.5:bella
```

**设置 API Key**：在 `.env` 文件中添加：
```
SILICONFLOW_API_KEY=your_api_key_here
```

获取 API Key：https://cloud.siliconflow.com/account/ak

可用语音：
- `fishaudio/fish-speech-1.5:alex`（默认）
- `fishaudio/fish-speech-1.5:anna`
- `fishaudio/fish-speech-1.5:bella`
- `fishaudio/fish-speech-1.5:benjamin`
- `fishaudio/fish-speech-1.5:charles`
- `fishaudio/fish-speech-1.5:claire`
- `fishaudio/fish-speech-1.5:david`
- `fishaudio/fish-speech-1.5:diana`

## 📁 输出目录结构

每次运行会在 `output/` 目录下创建一个带时间戳的子目录：

```
output/run_20260105_222127/
├── outline.txt          # 小说概念和大纲
├── novel_full.txt       # 完整小说文本
├── run_state.json       # 运行状态（用于恢复任务）
├── audio/               # 各章节音频文件
│   ├── chapter_1.mp3
│   ├── chapter_2.mp3
│   └── ...
└── full_audiobook.mp3   # 合并后的完整有声书
```

## 🔧 环境变量

在 `.env` 文件中配置：

```env
# LLM 配置（必需）
LLM_API_KEY=your_llm_api_key
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4

# SiliconFlow TTS（可选）
SILICONFLOW_API_KEY=your_siliconflow_api_key
```

## 📝 示例命令

```bash
# 快速测试：生成2章，仅文本
python main.py --chapters 2 --text-only

# 完整生成：6章，使用 SiliconFlow 语音
python main.py --chapters 6 --tts siliconflow

# 断点续传：继续上次中断的任务
python main.py --resume output/run_20260106_015038
```

## ❓ 常见问题

**Q: 任务中断了怎么办？**  
A: 使用 `--resume` 参数指定之前的运行目录即可继续。

**Q: 如何只重新生成语音？**  
A: 目前需要手动删除对应章节的音频文件，然后使用 `--resume` 继续任务。

**Q: SiliconFlow API 报错？**  
A: 请检查 `.env` 文件中的 `SILICONFLOW_API_KEY` 是否正确设置。
