"""Encode the silent Unity boarding capture with Blender 4.5 in background mode."""
from pathlib import Path
import sys

import bpy


root = Path(__file__).resolve().parents[1]
detail = "--hand-detail" in sys.argv
folder = root / ".tools" / ("HandFrames" if detail else "BoardingFrames")
count = int((folder / "count.txt").read_text(encoding="utf-8-sig"))
names = [f"frame-{i:04d}.jpg" for i in range(count)]
if count < 1 or not all((folder / name).is_file() for name in names):
    raise RuntimeError("Run SanrokuVehicle.RecordBoardingCheck to capture a complete sequence")

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.render.resolution_percentage = 100
scene.render.fps = 60 if detail else 24
scene.frame_start = 1
scene.frame_end = count
scene.view_settings.view_transform = "Standard"
editor = scene.sequence_editor_create()
strip = editor.strips.new_image("Gameplay", str(folder / names[0]), 1, 1)
for name in names[1:]:
    strip.elements.append(name)
strip.frame_final_duration = count
scene.render.image_settings.file_format = "FFMPEG"
encoder = scene.render.ffmpeg
encoder.format = "MPEG4"
encoder.codec = "H264"
encoder.constant_rate_factor = "HIGH"
encoder.ffmpeg_preset = "GOOD"
encoder.audio_codec = "NONE"
scene.render.filepath = str(root / "Foothill" / ("Hands.mp4" if detail else "Boarding.mp4"))
bpy.ops.render.render(animation=True)
print(f"Encoded {count} frames at {scene.render.fps} fps into {scene.render.filepath}")
