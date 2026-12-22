#!/usr/bin/env python3
"""Tests du script de rotation vidéo."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import rotate_video


FFMPEG_AVAILABLE = shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None


def make_sample_video(path: Path) -> None:
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "testsrc=size=320x240:rate=10:duration=1",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=1",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-shortest",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )


def video_size(path: Path) -> tuple[int, int]:
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height",
            "-of",
            "csv=p=0",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    width, height = result.stdout.strip().split(",")
    return int(width), int(height)


class RotateVideoHelpersTest(unittest.TestCase):
    def test_normalize_angle(self) -> None:
        self.assertEqual(rotate_video.normalize_angle(270), -90)
        self.assertEqual(rotate_video.normalize_angle(-270), 90)
        self.assertEqual(rotate_video.normalize_angle(90), 90)

    def test_rotation_filters(self) -> None:
        self.assertEqual(rotate_video.get_rotation_filter(90), "transpose=clock")
        self.assertEqual(rotate_video.get_rotation_filter(-90), "transpose=cclock")
        self.assertEqual(rotate_video.get_rotation_filter(270), "transpose=cclock")
        self.assertEqual(rotate_video.get_rotation_filter(180), "hflip,vflip")
        self.assertIsNone(rotate_video.get_rotation_filter(45))

    def test_output_filename(self) -> None:
        source = Path("/tmp/clip.mp4")
        self.assertEqual(
            rotate_video.generate_output_filename(source, 90),
            Path("/tmp/clip_rotated_+90.mp4"),
        )
        self.assertEqual(
            rotate_video.generate_output_filename(source, 270),
            Path("/tmp/clip_rotated_-90.mp4"),
        )


@unittest.skipUnless(FFMPEG_AVAILABLE, "ffmpeg et ffprobe sont requis")
class RotateVideoIntegrationTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.workdir = Path(self.temp_dir.name)
        self.source = self.workdir / "sample.mp4"
        make_sample_video(self.source)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_rotate_90_swaps_dimensions(self) -> None:
        output = self.workdir / "out90.mp4"
        success = rotate_video.rotate_video(self.source, 90, output, force=True)
        self.assertTrue(success)
        self.assertEqual(video_size(output), (240, 320))

    def test_rotate_180_keeps_dimensions(self) -> None:
        output = self.workdir / "out180.mp4"
        success = rotate_video.rotate_video(self.source, 180, output, force=True)
        self.assertTrue(success)
        self.assertEqual(video_size(output), (320, 240))

    def test_existing_output_without_force_fails_in_non_interactive_mode(self) -> None:
        output = self.workdir / "exists.mp4"
        output.write_bytes(b"already-there")
        completed = subprocess.run(
            [
                sys.executable,
                str(ROOT / "rotate_video.py"),
                str(self.source),
                "90",
                "--output",
                str(output),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("--force", completed.stderr + completed.stdout)
        self.assertEqual(output.read_bytes(), b"already-there")


if __name__ == "__main__":
    unittest.main()
