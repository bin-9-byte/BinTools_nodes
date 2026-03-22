# BinTools 节点库

BinTools 是一个为 ComfyUI 开发的自定义节点库（Custom Nodes），旨在提供高效、稳健的多媒体处理能力。目前包含了一套完整的视频处理与转场相关节点。

## 📁 目录结构

本项目采用了按功能模块分层设计的目录结构，以便于未来不断扩展更多的媒体处理能力（例如图像、音频、3D等）：

```text
comfyui_video_node-main/
├── __init__.py                # ComfyUI 的插件主入口
├── README.md
├── DEVELOPMENT_GUIDE.md       # 开发者指南（说明如何扩展和新增分类节点）
├── bin_ffmpeg/                # 内置 FFmpeg 环境
│
└── bintools_nodes/            # BinTools 核心代码库
    ├── __init__.py            # 总路由
    ├── core/                  # 核心工具类（FFmpeg 调用、文件处理、清理等）
    ├── video/                 # 视频处理相关节点（当前已实现 11 个节点）
    ├── image/                 # 图像处理节点（预留占位）
    └── audio/                 # 音频处理节点（预留占位）
```

## 🛠️ 安装说明

将本仓库克隆或复制到 ComfyUI 的 `custom_nodes` 目录下：

- `ComfyUI/custom_nodes/<本仓库目录>`

重启 ComfyUI 后，右键菜单中将出现 `BinTools` 分类。

## 📦 环境与依赖

- **FFmpeg**：仓库内置并优先使用 Windows 版 FFmpeg（默认路径：`bin_ffmpeg/bin/ffmpeg.exe`）。若未随仓库附带，请将 `ffmpeg.exe` 放到该位置，或加入系统 `PATH`。
- **Python 依赖**：
  在 ComfyUI 的 Python 环境中安装以下依赖：
  ```bash
  pip install av numpy pillow opencv-python torch
  ```

---

## 🎥 视频节点说明 (BinTools/Video)

- 🎥 BinTools: Video Probe (Frames/FPS/Duration)（`VideoProbe`）
  - 输入：`video: VIDEO`
  - 输出：`frame_count: INT`、`fps: FLOAT`、`duration_sec: FLOAT`
  - 说明：探测视频总帧数、帧率与时长（依赖 PyAV）

- 🎥 BinTools: Video First Frame（`VideoFirstFrame`）
  - 输入：`video: VIDEO`
  - 输出：`image: IMAGE`
  - 说明：抽取视频首帧输出为 IMAGE（依赖 OpenCV、PyTorch）

- 🎥 BinTools: Split Video (CFR)（`VideoUrlSplitCfr`）
  - 输入：`video: VIDEO`、`cut_sec: FLOAT`、`force_fps: INT`
  - 输出：`video1: VIDEO`、`video2: VIDEO`
  - 说明：切两段；第一段 copy，第二段转为指定 CFR（依赖 ffmpeg）

- 🎥 BinTools: Video Last Frame（`VideoUrlLastFrame`）
  - 输入：`video: VIDEO`、`end_offset_sec: FLOAT`
  - 输出：`image: IMAGE`
  - 说明：从结尾向前取 `end_offset_sec` 秒处的画面并输出 IMAGE（依赖 ffmpeg、Pillow、numpy、PyTorch）

- 🎥 BinTools: Merge Video (30fps CFR)（`VideoMerge30FpsNoAudio`）
  - 输入：`video1: VIDEO`、`video2: VIDEO`
  - 输出：`video: VIDEO`
  - 说明：两段视频统一为 30fps CFR、去音频后无缝拼接（依赖 ffmpeg）

- 🎥 BinTools: Merge Video (30fps + Audio)（`VideoMerge30FpsAudio`）
  - 输入：`video1: VIDEO`、`video2: VIDEO`
  - 输出：`video: VIDEO`
  - 说明：两段视频统一为 30fps CFR + AAC 后无缝拼接并保留音频（依赖 ffmpeg）

- 🎥 BinTools: Add Audio to Video (AAC)（`VideoAddAudio`）
  - 输入：`video: VIDEO`、`audio: *`
  - 输出：`video: VIDEO`
  - 说明：将音频混入视频，视频流 copy，音频编码为 AAC（依赖 ffmpeg；audio 支持可保存对象 / 本地路径 / `{waveform,sample_rate}`）

- 🎥 BinTools: Trim Video Start Frames（`VideoTrimStartFrames`）
  - 输入：`video: VIDEO`、`trim_frames: INT`
  - 输出：`video: VIDEO`
  - 说明：裁剪视频开头 `trim_frames` 帧（依赖 PyAV、ffmpeg；当前输出为无音频视频流；内部按 `-ss` 进行秒级精确裁剪）

- 🎥 BinTools: Trim Video End Frames（`VideoTrimEndFrames`）
  - 输入：`video: VIDEO`、`trim_frames: INT`
  - 输出：`video: VIDEO`
  - 说明：裁剪视频结尾 `trim_frames` 帧（依赖 PyAV、ffmpeg；当前输出为无音频视频流；内部按 `-t` 保留前段时长）

- 🎥 BinTools: Video Fade Hex (2 Inputs)（`VideoFadeHex2In`）
  - 输入：`video_a: VIDEO`、`video_b: VIDEO`、`fade_frames: INT`、`hold_frames: INT`、`fade_curve: (linear|ease_in|ease_out)`、`color_hex: STRING`
  - 输出：`video: VIDEO`
  - 说明：A → 颜色帧 → B 的淡入淡出转场；B 不暂停同步推进。内部逐帧计算（PyAV/torch），分辨率统一到 A，并使用 ffmpeg 编码为 CFR 视频（不含音频）。

- 🎥 BinTools: Force Video FPS (CFR)（`VideoForceFpsCfr`）
  - 输入：`video: VIDEO`、`force_fps: INT`
  - 输出：`video: VIDEO`
  - 说明：将输入视频转为指定帧率的 CFR（libx264 + yuv420p），音频编码为 AAC。
  
 

### 参数与注意事项

- VideoUrlSplitCfr
  - `cut_sec`：从该秒处切分，前段 copy，后段转为 `force_fps` 的 CFR
  - `force_fps`：后段强制帧率（整数），常用 30/60
  - 需要 ffmpeg；若未找到会在报错中列出可用路径
- VideoTrimStartFrames / VideoTrimEndFrames
  - `trim_frames` 必须小于视频总帧数
  - 内部先以 PyAV 读取帧数与 fps，再用 ffmpeg 做时间裁剪（更稳健）
- VideoFadeHex2In
  - `fade_curve`：`linear` 线性、`ease_in` 先慢后快、`ease_out` 先快后慢
  - 分辨率按 A 统一；输出不含音频（可用 AddAudio 或 MergeAudio 追加）
- VideoAddAudio
  - `audio` 可为可保存对象、文件路径或 `{waveform, sample_rate}` 字典
  - 视频流 `copy`，音频编码 `aac`，采样率 48k，双声道