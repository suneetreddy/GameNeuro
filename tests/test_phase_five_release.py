"""Local launcher and optional audio smoke tests."""
import os
from pathlib import Path
import shutil
import subprocess

import pygame
import pytest

from game.audio import SoundEffects


def test_audio_loop_and_mute():
    pygame.init()
    try:
        audio = SoundEffects()
        audio.start_music(.2)
        audio.muted = True
        audio.set_music_volume(.2)
        audio.play("victory")
    finally:
        pygame.quit()


@pytest.mark.skipif(os.name != "nt", reason="Windows batch launcher")
def test_launcher_explains_missing_environment(tmp_path):
    folder = tmp_path / "project with spaces"
    folder.mkdir()
    shutil.copy(Path("Launch_GameNeuro.bat"), folder)
    result = subprocess.run(["cmd.exe", "/c", "Launch_GameNeuro.bat"], cwd=folder,
                            input="\n", capture_output=True, text=True, timeout=10)
    assert result.returncode == 1
    assert "local Python environment was not found" in result.stdout
