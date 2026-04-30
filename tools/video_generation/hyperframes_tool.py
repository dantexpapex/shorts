import json
import os
import subprocess
from pathlib import Path
from typing import Any

from tools.common.base_model import BaseModelTool
from tools.common.messenger import Messenger
from tools.video_editing.ffmpeg import FFmpegTool


class HyperframesTool(BaseModelTool):
    """
    Tool to generate video clips using Hyperframes (HTML/CSS) instead of static images.
    """
    project_dir: Path
    ffmpeg: FFmpegTool

    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)

    def create_scene_video(
        self,
        text: str,
        audio_path: Path,
        video_path: Path,
        width: int,
        height: int,
    ) -> None:
        """
        Creates a video clip for a scene using Hyperframes, 
        then uses FFmpeg to mux the generated video with the audio.
        """
        duration = self.ffmpeg.get_audio_duration(audio_path)

        # Build an aesthetic HTML composition
        # We use a modern, dynamic look with smooth gradients and typography
        html_content = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={width}, height={height}" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;700;900&display=swap" rel="stylesheet">
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{
        margin: 0;
        width: {width}px;
        height: {height}px;
        overflow: hidden;
        background: linear-gradient(135deg, #0f2027, #203a43, #2c5364);
        font-family: 'Inter', sans-serif;
        color: white;
        display: flex;
        align-items: center;
        justify-content: center;
        text-align: center;
        padding: 80px;
      }}
      .background-element {{
        position: absolute;
        width: 150%;
        height: 150%;
        background: radial-gradient(circle, rgba(255,255,255,0.05) 0%, transparent 60%);
        top: -25%;
        left: -25%;
      }}
      .content-box {{
        position: relative;
        z-index: 10;
        background: rgba(0, 0, 0, 0.4);
        border: 2px solid rgba(255, 255, 255, 0.1);
        border-radius: 40px;
        padding: 60px;
        backdrop-filter: blur(20px);
        box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.5);
      }}
      h1 {{
        font-size: {int(width * 0.06)}px;
        font-weight: 900;
        line-height: 1.2;
        background: linear-gradient(to right, #00f2fe, #4facfe);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
      }}
    </style>
  </head>
  <body>
    <div
      id="root"
      data-composition-id="main"
      data-start="0"
      data-duration="{duration}"
      data-width="{width}"
      data-height="{height}"
    >
      <div class="background-element" id="bg-anim"></div>
      <div class="content-box" id="box-anim">
        <h1 id="text-anim">{text}</h1>
      </div>
    </div>

    <script>
      window.__timelines = window.__timelines || {{}};
      const tl = gsap.timeline({{ paused: true }});
      
      // Animation sequence
      tl.from("#bg-anim", {{ rotation: -10, scale: 0.8, opacity: 0, duration: 2, ease: "power2.out" }}, 0);
      tl.from("#box-anim", {{ y: 100, opacity: 0, duration: 1, ease: "back.out(1.7)" }}, 0.2);
      tl.from("#text-anim", {{ scale: 0.9, opacity: 0, duration: 1, ease: "power2.out" }}, 0.5);
      
      // Continuous slow movement
      tl.to("#bg-anim", {{ rotation: 10, scale: 1.1, duration: {duration - 2}, ease: "none" }}, 2);
      
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
"""
        index_html = self.project_dir / "index.html"
        index_html.write_text(html_content, encoding="utf-8")

        # Render visual only
        tmp_video = self.project_dir / "tmp_visual.mp4"
        cmd = f"npx hyperframes render -i index.html -o \"{tmp_video.absolute()}\""
        
        Messenger.info(f"Rendering Hyperframes scene: {text[:30]}...")
        p = subprocess.run(cmd, shell=True, cwd=str(self.project_dir))
        if p.returncode != 0:
            raise RuntimeError(f"Hyperframes render failed for {video_path}")

        # Mix audio and video using FFmpeg
        Messenger.info("Muxing audio to generated scene...")
        mux_cmd = (
            f"ffmpeg -y -i \"{tmp_video.absolute()}\" "
            f"-i \"{audio_path.absolute()}\" "
            f"-c:v copy -c:a aac \"{video_path.absolute()}\" -v error"
        )
        self.ffmpeg._run(mux_cmd)
        
        # Cleanup temp video
        try:
            os.remove(tmp_video)
        except OSError:
            pass
