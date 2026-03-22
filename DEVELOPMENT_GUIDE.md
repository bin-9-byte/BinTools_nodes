# BinTools 节点库开发与扩展指南

为了方便后续扩展和维护，BinTools 节点库采用了按功能模块（如视频、图像、音频等）分层的目录结构。本文档介绍了当前的文件结构，并提供了新增节点或新分类的标准流程。

## 📁 目录结构说明

目前的节点库核心代码统一存放在 `bintools_nodes` 目录下，并按照领域进行了划分子目录：

```text
comfyui_video_node-main/
├── __init__.py                # ComfyUI 的插件主入口，负责捕获所有子模块并注册给 ComfyUI
├── README.md
├── bin_ffmpeg/                # FFmpeg 依赖环境（底层工具）
│
└── bintools_nodes/            # BinTools 节点库主目录
    ├── __init__.py            # 总路由：合并所有子分类的节点映射
    │
    ├── core/                  # 核心公共工具类（供各分类调用）
    │   ├── __init__.py
    │   ├── ffmpeg_util.py     # FFmpeg 路径解析与临时文件清理工具
    │   └── video_file.py      # 视频文件包装类
    │
    ├── video/                 # 视频处理节点分类 (CATEGORY = "BinTools/Video")
    │   ├── __init__.py        # 收集注册所有视频节点
    │   ├── video_add_audio.py
    │   ├── video_fade_hex_2in.py
    │   └── ... (其他视频节点)
    │
    ├── image/                 # 图像处理节点分类 (CATEGORY = "BinTools/Image")
    │   └── __init__.py        # 收集注册图像节点（目前为空占位）
    │
    └── audio/                 # 音频处理节点分类 (CATEGORY = "BinTools/Audio")
        └── __init__.py        # 收集注册音频节点（目前为空占位）
```

---

## 🛠️ 如何在现有分类下新增节点？

以在 **Image** 分类下新增一个名为 `ImageInvert` (图像反相) 节点为例：

### Step 1: 创建节点文件
在 `bintools_nodes/image/` 目录下新建 `image_invert.py` 文件，并编写节点逻辑。

> **注意：** 必须在类中定义 `CATEGORY` 属性，以确保它在 ComfyUI 的右键菜单中出现在正确的路径下。

```python
# bintools_nodes/image/image_invert.py
import torch

class ImageInvert:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
            }
        }

    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("image",)
    FUNCTION = "invert"
    # 定义节点在 ComfyUI 右键菜单中的位置
    CATEGORY = "BinTools/Image"

    def invert(self, image):
        # 图像反相逻辑: 1.0 - image
        inverted_image = 1.0 - image
        return (inverted_image,)
```

### Step 2: 在子模块 `__init__.py` 中注册
打开 `bintools_nodes/image/__init__.py`，引入刚才创建的类，并将其添加到映射字典中。

```python
# bintools_nodes/image/__init__.py
from .image_invert import ImageInvert

# 暴露给 ComfyUI 的类映射
IMAGE_CLASS_MAPPINGS = {
    "ImageInvert": ImageInvert
}

# 节点在 ComfyUI 界面上显示的友好名称 (建议统一加上前缀)
IMAGE_DISPLAY_NAME_MAPPINGS = {
    "ImageInvert": "🖼️ BinTools: Image Invert"
}
```

因为 `bintools_nodes/__init__.py` 中已经提前配置好了自动合并 `IMAGE_CLASS_MAPPINGS`，所以完成这一步后，重启 ComfyUI 即可看到新节点。

---

## 📂 如何新增一个全新的主分类？

如果未来你想开发 **3D** 相关的节点，需要创建一个新的大类。

### Step 1: 创建分类目录和占位文件
在 `bintools_nodes/` 下新建 `threed` 文件夹，并创建一个 `__init__.py`。
```text
bintools_nodes/
└── threed/
    └── __init__.py
```

### Step 2: 编写新节点的代码
在 `threed` 文件夹下创建你的节点代码（例如 `mesh_loader.py`），并设置 `CATEGORY = "BinTools/3D"`。

### Step 3: 在该分类的 `__init__.py` 中收集节点
```python
# bintools_nodes/threed/__init__.py
from .mesh_loader import MeshLoader

THREED_CLASS_MAPPINGS = {
    "MeshLoader": MeshLoader
}

THREED_DISPLAY_NAME_MAPPINGS = {
    "MeshLoader": "🧊 BinTools: Mesh Loader"
}
```

### Step 4: 更新总路由 `__init__.py`
打开 `bintools_nodes/__init__.py`，将新的分类映射合并进去：

```python
# bintools_nodes/__init__.py
from .video import VIDEO_CLASS_MAPPINGS, VIDEO_DISPLAY_NAME_MAPPINGS
from .image import IMAGE_CLASS_MAPPINGS, IMAGE_DISPLAY_NAME_MAPPINGS
from .audio import AUDIO_CLASS_MAPPINGS, AUDIO_DISPLAY_NAME_MAPPINGS
# 1. 引入新分类的映射
from .threed import THREED_CLASS_MAPPINGS, THREED_DISPLAY_NAME_MAPPINGS

NODE_CLASS_MAPPINGS = {
    **VIDEO_CLASS_MAPPINGS,
    **IMAGE_CLASS_MAPPINGS,
    **AUDIO_CLASS_MAPPINGS,
    **THREED_CLASS_MAPPINGS,  # 2. 合并类映射
}

NODE_DISPLAY_NAME_MAPPINGS = {
    **VIDEO_DISPLAY_NAME_MAPPINGS,
    **IMAGE_DISPLAY_NAME_MAPPINGS,
    **AUDIO_DISPLAY_NAME_MAPPINGS,
    **THREED_DISPLAY_NAME_MAPPINGS, # 3. 合并显示名称映射
}
```

完成以上步骤，重启 ComfyUI，即可在右键菜单中看到 `BinTools -> 3D -> Mesh Loader` 节点了。