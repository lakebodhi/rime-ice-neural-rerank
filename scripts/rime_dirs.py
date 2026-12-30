#!/usr/bin/env python3
"""Detect common Rime user directories."""

from __future__ import annotations

import os
from pathlib import Path


def candidate_dirs() -> list[Path]:
    home = Path.home()
    env_dir = os.environ.get("RIME_USER_DIR")
    dirs = []
    if env_dir:
        dirs.append(Path(env_dir).expanduser())
    dirs.extend(
        [
            home / ".config/ibus/rime",
            home / ".local/share/fcitx5/rime",
            home / ".config/fcitx/rime",
            home / ".config/fcitx5/rime",
            home / ".local/share/rime",
            home / "Library/Rime",
            home / "AppData/Roaming/Rime",
        ]
    )
    seen = set()
    unique = []
    for path in dirs:
        resolved = path.resolve() if path.exists() else path
        key = str(resolved)
        if key not in seen:
            seen.add(key)
            unique.append(path)
    return unique


def detect_rime_dirs() -> list[Path]:
    found = []
    for path in candidate_dirs():
        if (path / "rime_ice.schema.yaml").exists() or (path / "rime_ice.custom.yaml").exists():
            found.append(path)
        elif path.exists() and (path / "default.yaml").exists():
            found.append(path)
    return found
