#!/usr/bin/env python3
"""Pivote une vidéo de -90°, +90°, 180° ou 270° avec ffmpeg."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

SUPPORTED_ANGLES = (-90, 90, 180, 270)
ANGLE_ALIASES = {
    270: -90,
    -270: 90,
}
ROTATION_FILTERS = {
    -90: "transpose=cclock",
    90: "transpose=clock",
    180: "hflip,vflip",
}
ANGLE_SUFFIXES = {
    -90: "_rotated_-90",
    90: "_rotated_+90",
    180: "_rotated_180",
}
ENCODERS = {
    "h264": ("libx264", ["-crf", "18", "-preset", "medium"]),
    "hevc": ("libx265", ["-crf", "20", "-preset", "medium"]),
    "vp8": ("libvpx", ["-crf", "10", "-b:v", "1M"]),
    "vp9": ("libvpx-vp9", ["-crf", "30", "-b:v", "0"]),
    "av1": ("libsvtav1", ["-crf", "30"]),
    "mpeg4": ("mpeg4", ["-q:v", "3"]),
}
FASTSTART_SUFFIXES = {".mp4", ".m4v", ".mov"}
DEFAULT_ENCODER = ("libx264", ["-crf", "18", "-preset", "medium"])


def normalize_angle(angle: int) -> int:
    """Ramène 270° / -270° aux angles internes -90° / +90°."""
    return ANGLE_ALIASES.get(angle, angle)


def check_ffmpeg() -> bool:
    """Vérifie que ffmpeg et ffprobe sont disponibles."""
    return shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None


def get_rotation_filter(angle: int) -> str | None:
    """Retourne le filtre ffmpeg correspondant à l'angle demandé."""
    return ROTATION_FILTERS.get(normalize_angle(angle))


def generate_output_filename(input_file: Path, angle: int) -> Path:
    """Génère le nom du fichier de sortie avec le suffixe de rotation."""
    normalized = normalize_angle(angle)
    return input_file.with_name(f"{input_file.stem}{ANGLE_SUFFIXES[normalized]}{input_file.suffix}")


def probe_video_codec(input_file: Path) -> str | None:
    """Lit le codec vidéo principal du fichier source."""
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=codec_name",
            "-of",
            "csv=p=0",
            str(input_file),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    codec = result.stdout.strip()
    return codec or None


def encoder_for_codec(codec: str | None) -> tuple[str, list[str]]:
    """Choisit un encodeur proche du codec source, avec une qualité élevée."""
    if codec is None:
        return DEFAULT_ENCODER
    return ENCODERS.get(codec, DEFAULT_ENCODER)


def confirm_overwrite(output_file: Path, force: bool) -> bool:
    """Demande confirmation avant d'écraser un fichier existant."""
    if force or not output_file.exists():
        return True
    if not sys.stdin.isatty():
        print(f"Erreur: Le fichier '{output_file}' existe déjà.")
        print("Relancez avec --force pour le remplacer.")
        return False
    response = input(f"Le fichier '{output_file}' existe déjà. Voulez-vous le remplacer? (y/N): ")
    if response.lower() != "y":
        print("Opération annulée.")
        return False
    return True


def build_ffmpeg_command(
    input_file: Path,
    output_file: Path,
    rotation_filter: str,
    codec: str | None,
    copy_audio: bool,
) -> list[str]:
    """Construit la commande ffmpeg de rotation."""
    encoder, encoder_args = encoder_for_codec(codec)
    command = [
        "ffmpeg",
        "-hide_banner",
        "-i",
        str(input_file),
        "-vf",
        rotation_filter,
        "-c:v",
        encoder,
        *encoder_args,
        "-pix_fmt",
        "yuv420p",
    ]
    if copy_audio:
        command.extend(["-c:a", "copy"])
    else:
        command.extend(["-c:a", "aac", "-b:a", "192k"])
    if output_file.suffix.lower() in FASTSTART_SUFFIXES:
        command.extend(["-movflags", "+faststart"])
    command.extend(["-y", str(output_file)])
    return command


def run_ffmpeg(command: list[str]) -> subprocess.CompletedProcess[str]:
    """Exécute ffmpeg et capture la sortie d'erreur."""
    return subprocess.run(command, capture_output=True, text=True, check=False)


def rotate_video(
    input_file: Path,
    angle: int,
    output_file: Path | None = None,
    force: bool = False,
) -> bool:
    """Effectue la rotation de la vidéo avec ffmpeg."""
    if not input_file.exists():
        print(f"Erreur: Le fichier '{input_file}' n'existe pas.")
        return False

    if not check_ffmpeg():
        print("Erreur: ffmpeg ou ffprobe n'est pas installé, ou n'est pas dans le PATH.")
        print("Installez ffmpeg avec: sudo apt install ffmpeg")
        return False

    rotation_filter = get_rotation_filter(angle)
    if rotation_filter is None:
        print(f"Erreur: Angle de rotation '{angle}' non supporté.")
        print("Angles supportés: -90, 90, 180, 270")
        return False

    if output_file is None:
        output_file = generate_output_filename(input_file, angle)

    if not confirm_overwrite(output_file, force):
        return False

    codec = probe_video_codec(input_file)
    print(f"Rotation de la vidéo '{input_file}' de {angle}°...")
    print(f"Fichier de sortie: '{output_file}'")

    command = build_ffmpeg_command(input_file, output_file, rotation_filter, codec, copy_audio=True)
    print(f"Commande ffmpeg: {' '.join(command)}")
    result = run_ffmpeg(command)

    if result.returncode != 0:
        print("Copie audio impossible, nouvel essai avec réencodage AAC...")
        command = build_ffmpeg_command(input_file, output_file, rotation_filter, codec, copy_audio=False)
        print(f"Commande ffmpeg: {' '.join(command)}")
        result = run_ffmpeg(command)

    if result.returncode == 0:
        print("Rotation terminée avec succès.")
        print(f"Fichier créé: {output_file}")
        return True

    print("Erreur lors de la rotation:")
    print(result.stderr)
    return False


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Lit les arguments de la ligne de commande."""
    parser = argparse.ArgumentParser(
        description="Pivote une vidéo de -90°, +90°, 180° ou 270°",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemples d'utilisation:
  python rotate_video.py video.mp4 90
  python rotate_video.py video.mp4 -90 --output video_rotated.mp4
  python rotate_video.py video.mp4 180 --force
        """,
    )
    parser.add_argument("input_file", help="Fichier vidéo d'entrée")
    parser.add_argument(
        "angle",
        type=int,
        choices=SUPPORTED_ANGLES,
        help="Angle de rotation (-90, 90, 180 ou 270 degrés)",
    )
    parser.add_argument(
        "-o",
        "--output",
        help="Fichier de sortie (optionnel, généré automatiquement si non spécifié)",
    )
    parser.add_argument(
        "-f",
        "--force",
        action="store_true",
        help="Remplace le fichier de sortie s'il existe déjà",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Point d'entrée du script."""
    args = parse_args(argv)
    input_file = Path(args.input_file)
    output_file = Path(args.output) if args.output else None

    if not input_file.exists():
        print(f"Erreur: Le fichier '{input_file}' n'existe pas.")
        return 1

    success = rotate_video(input_file, args.angle, output_file, force=args.force)
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
