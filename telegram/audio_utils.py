import shutil
import subprocess
from pathlib import Path

from config import TARGET_SAMPLE_RATE, TARGET_CHANNELS

def require_ffmpeg() -> str:
    """Return ffmpeg executable path, or raise a clear error."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise FileNotFoundError(
            "ffmpeg not found in PATH. Install ffmpeg and restart VS Code/terminal."
        )
    return ffmpeg

def convert_to_wav(src_path: str, dst_path: str) -> None:
    """Convert any audio file supported by ffmpeg into 16kHz mono WAV."""
    ffmpeg = require_ffmpeg()
    cmd = [
        ffmpeg, "-y",
        "-i", str(src_path),
        "-ar", TARGET_SAMPLE_RATE,
        "-ac", TARGET_CHANNELS,
        str(dst_path),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
