# -*- coding: utf-8 -*-


def hex_to_rgb01(hex_color: str, device):
    import torch

    hex_color = hex_color.lstrip("#")
    if len(hex_color) != 6:
        raise ValueError("color_hex must be like #RRGGBB")
    r = int(hex_color[0:2], 16) / 255.0
    g = int(hex_color[2:4], 16) / 255.0
    b = int(hex_color[4:6], 16) / 255.0
    return torch.tensor([r, g, b], dtype=torch.float32, device=device)


def safe_get(frames, idx):
    if idx < 0:
        return frames[0]
    if idx >= len(frames):
        return frames[-1]
    return frames[idx]


def curve_weight(t, curve):
    if curve == "linear":
        return t
    if curve == "ease_in":
        return t * t
    if curve == "ease_out":
        return 1.0 - (1.0 - t) * (1.0 - t)
    return t


from ..core.ffmpeg_util import resolve_ffmpeg, get_video_path, cleanup_paths
from ..core.video_file import VideoFile


def _probe_video_info(path):
    try:
        import av
    except Exception as e:
        raise RuntimeError("缺少依赖：av") from e
    
    container = av.open(path)
    try:
        stream = next((s for s in container.streams if s.type == "video"), None)
        if stream is None:
            raise RuntimeError("未找到视频流")
        fps = None
        if stream.average_rate:
            fps = float(stream.average_rate)
        elif stream.base_rate:
            fps = float(stream.base_rate)
            
        rotate_tag = "0"
        if stream.metadata:
            rotate_tag = stream.metadata.get("rotate", "0")
        try: rotate = int(str(rotate_tag).strip())
        except: rotate = 0
            
        w = getattr(stream, "width", None) or getattr(stream.codec_context, "width", None)
        h = getattr(stream, "height", None) or getattr(stream.codec_context, "height", None)
        
        if rotate in (90, 270):
            w, h = h, w
            
        frames = stream.frames or 0
        if frames <= 0:
            frames = sum(1 for _ in container.decode(video=0))
            
        return int(frames), float(fps or 30.0), int(w or 0), int(h or 0)
    finally:
        container.close()

def _decode_video_generator(path, device, target_w=None, target_h=None):
    try:
        import av
        import numpy as np
        import torch
        import cv2
    except Exception as e:
        raise RuntimeError("缺少依赖：av、numpy、torch") from e

    container = av.open(path)
    try:
        stream = next((s for s in container.streams if s.type == "video"), None)
        if stream is None:
            raise RuntimeError("未找到视频流")
            
        rotate_tag = "0"
        if stream.metadata:
            rotate_tag = stream.metadata.get("rotate", "0")
        try:
            rotate = int(str(rotate_tag).strip())
        except Exception:
            rotate = 0
            
        for frame in container.decode(video=0):
            img = frame.to_ndarray(format="rgb24")
            if rotate == 90:
                img = cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)
            elif rotate == 180:
                img = cv2.rotate(img, cv2.ROTATE_180)
            elif rotate == 270:
                img = cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)
                
            if target_w is not None and target_h is not None:
                img = cv2.resize(img, (target_w, target_h), interpolation=cv2.INTER_AREA)
                
            img_t = torch.from_numpy(img).to(device).float() / 255.0
            yield img_t
    finally:
        container.close()


class VideoFadeHex2In:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "video_a": ("VIDEO",),
                "video_b": ("VIDEO",),
                "fade_frames": ("INT", {"default": 20, "min": 1, "max": 300}),
                "hold_frames": ("INT", {"default": 10, "min": 0, "max": 300}),
                "fade_curve": (["linear", "ease_in", "ease_out"],),
                "color_hex": ("STRING", {"default": "#000000"}),
            }
        }

    RETURN_TYPES = ("VIDEO",)
    RETURN_NAMES = ("video",)
    FUNCTION = "run"
    CATEGORY = "BinTools/Video"

    def run(self, video_a, video_b, fade_frames, hold_frames, fade_curve, color_hex):
        import os
        import uuid
        import torch
        import numpy as np
        import cv2
        try:
            import folder_paths
            out_dir = folder_paths.get_output_directory()
        except Exception:
            out_dir = os.getcwd()

        os.makedirs(out_dir, exist_ok=True)
        uid = uuid.uuid4().hex
        a_path = os.path.join(out_dir, f"{uid}_a.mp4")
        b_path = os.path.join(out_dir, f"{uid}_b.mp4")
        out_video = os.path.join(out_dir, f"{uid}_fade_hex.mp4")
        tmp_frames_dir = os.path.join(out_dir, f"{uid}_frames")
        os.makedirs(tmp_frames_dir, exist_ok=True)
        paths_to_clean = [tmp_frames_dir]

        try:
            a_path_resolved = get_video_path(video_a, a_path)
            if a_path_resolved == a_path:
                paths_to_clean.append(a_path)
                
            b_path_resolved = get_video_path(video_b, b_path)
            if b_path_resolved == b_path:
                paths_to_clean.append(b_path)

            device = torch.device("cpu")
            len_a, fps_a, w_a, h_a = _probe_video_info(a_path_resolved)
            len_b, fps_b, w_b, h_b = _probe_video_info(b_path_resolved)
            fps = float(fps_a or fps_b or 30.0)

            h, w = h_a, w_a
            if h <= 0 or w <= 0:
                raise RuntimeError("无法获取视频 A 的分辨率")

            # ensure even dimensions for yuv420p
            if h % 2 != 0:
                h = h - 1
            if w % 2 != 0:
                w = w - 1

            color_rgb = hex_to_rgb01(color_hex, device)
            color_frame = color_rgb.view(1, 1, 3).expand(h, w, 3)

            frame_idx = 0
            def write_frame(img_t):
                nonlocal frame_idx
                arr = (img_t.cpu().numpy() * 255.0).astype(np.uint8)
                cv2.imwrite(os.path.join(tmp_frames_dir, f"frame_{frame_idx:05d}.png"), cv2.cvtColor(arr, cv2.COLOR_RGB2BGR))
                frame_idx += 1

            gen_a = _decode_video_generator(a_path_resolved, device, w, h)
            play_a = max(0, len_a - fade_frames)
            last_a_frame = color_frame

            for i in range(play_a):
                try:
                    f = next(gen_a)
                    last_a_frame = f
                except StopIteration:
                    f = last_a_frame
                write_frame(f)

            for i in range(fade_frames):
                t = i / max(1, fade_frames - 1)
                wgt = curve_weight(t, fade_curve)
                try:
                    f = next(gen_a)
                    last_a_frame = f
                except StopIteration:
                    f = last_a_frame
                out = f * (1.0 - wgt) + color_frame * wgt
                write_frame(out)

            for _ in range(hold_frames):
                write_frame(color_frame)

            gen_b = _decode_video_generator(b_path_resolved, device, w, h)
            last_b_frame = color_frame

            for i in range(fade_frames):
                t = i / max(1, fade_frames - 1)
                wgt = curve_weight(t, fade_curve)
                try:
                    f = next(gen_b)
                    last_b_frame = f
                except StopIteration:
                    f = last_b_frame
                out = color_frame * (1.0 - wgt) + f * wgt
                write_frame(out)

            for i in range(fade_frames, len_b):
                try:
                    f = next(gen_b)
                    last_b_frame = f
                except StopIteration:
                    f = last_b_frame
                write_frame(f)

            if frame_idx == 0:
                write_frame(color_frame)

            # encode video (no audio)
            import subprocess
            subprocess.run(
                [
                    resolve_ffmpeg(),
                    "-y",
                    "-framerate",
                    str(int(round(fps))),
                    "-i",
                    os.path.join(tmp_frames_dir, "frame_%05d.png"),
                    "-c:v",
                    "libx264",
                    "-pix_fmt",
                    "yuv420p",
                    "-r",
                    str(int(round(fps))),
                    "-vsync",
                    "cfr",
                    "-movflags",
                    "+faststart",
                    out_video,
                ],
                check=True,
            )

            return (VideoFile(out_video),)
        finally:
            cleanup_paths(*paths_to_clean)
