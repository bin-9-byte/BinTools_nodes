# -*- coding: utf-8 -*-

import os
import uuid


from ..core.ffmpeg_util import get_video_path, cleanup_paths

class VideoFirstFrame:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "video": ("VIDEO",),
            }
        }

    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("image",)
    FUNCTION = "extract"
    CATEGORY = "BinTools/Video"

    def extract(self, video):
        if video is None:
            raise ValueError("video 为空")

        try:
            import folder_paths

            base_dir = folder_paths.get_output_directory()
        except Exception:
            base_dir = os.getcwd()

        os.makedirs(base_dir, exist_ok=True)
        video_tmp = os.path.join(base_dir, f"first_frame_{uuid.uuid4().hex}.mp4")
        
        paths_to_clean = []
        
        try:
            video_path = get_video_path(video, video_tmp)
            if video_path == video_tmp:
                paths_to_clean.append(video_tmp)

            if not video_path or not os.path.exists(video_path):
                raise RuntimeError("无法获取视频真实路径或保存视频失败")

            try:
                import cv2
            except Exception as e:
                raise RuntimeError("缺少依赖：cv2（OpenCV）") from e

            try:
                import torch
            except Exception as e:
                raise RuntimeError("缺少依赖：torch") from e

            cap = cv2.VideoCapture(video_path)
            try:
                if not cap.isOpened():
                    raise RuntimeError("OpenCV 无法打开视频")

                ret, frame = cap.read()
                if not ret or frame is None:
                    raise RuntimeError("读取视频首帧失败")
            finally:
                cap.release()

            frame = frame[:, :, ::-1].copy()
            frame = torch.from_numpy(frame).float() / 255.0
            frame = frame.unsqueeze(0)
            frame = frame.cpu()

            return (frame,)
        finally:
            cleanup_paths(*paths_to_clean)
