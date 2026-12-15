"""Download the licensed music/SFX library into studio/assets and write LICENSES.md.

Music: Kevin MacLeod (incompetech.com), CC BY 4.0 - every caption that uses a track must carry
the attribution line written to LICENSES.md. SFX: CC0 packs (no attribution needed, listed anyway).
Re-runnable: existing files are skipped. The asset folders are git-ignored; this script is the source.
"""
from __future__ import annotations

import io
import sys
import urllib.parse
import zipfile
from pathlib import Path

import requests

STUDIO = Path(__file__).resolve().parent.parent
MUSIC = STUDIO / "assets" / "music"
SFX = STUDIO / "assets" / "sfx"
UA = {"User-Agent": "Mozilla/5.0 (studio asset fetcher)"}

# (file stem, mood note) - all from https://incompetech.com, Kevin MacLeod, CC BY 4.0
MUSIC_TRACKS = [
    ("Teller of the Tales", "warm folk, storytelling, light"),
    ("Private Reflection", "quiet piano, thoughtful"),
    ("Thinking Music", "curious, light tension"),
    ("Lightless Dawn", "dark ambient, mystery"),
    ("Echoes of Time", "ancient, slow, awe"),
    ("Ancient Rite", "tribal drums, ritual"),
    ("Crypto", "spy / tension, cold war"),
    ("Mystic Force", "mysterious, rising"),
    ("Lost Frontier", "epic, discovery"),
    ("Ossuary 6 - Air", "sparse, eerie"),
]
MUSIC_BASE = "https://incompetech.com/music/royalty-free/mp3-royaltyfree/"

# CC0 SFX packs: (name, zip url, licence note). Filled by probe; empty entries are skipped.
SFX_PACKS: list[tuple[str, str, str]] = [
    ("kenney_rpg", "https://opengameart.org/sites/default/files/RPGsounds_Kenney.zip",
     "Kenney RPG audio (metal, cloth, doors, books, coins, creaks) - CC0"),
    ("cc0_sfx_100", "https://opengameart.org/sites/default/files/100-CC0-SFX_0.zip",
     "100 CC0 SFX by rubberduck - CC0"),
    ("cc0_sfx_100_v2", "https://opengameart.org/sites/default/files/sfx_100_v2.zip",
     "100 CC0 SFX vol. 2 by rubberduck - CC0"),
]


def fetch(url: str) -> bytes:
    r = requests.get(url, headers=UA, timeout=120)
    r.raise_for_status()
    return r.content


def main() -> int:
    MUSIC.mkdir(parents=True, exist_ok=True)
    SFX.mkdir(parents=True, exist_ok=True)
    lines = ["# Asset licences", "",
             "## Music (Kevin MacLeod, incompetech.com, CC BY 4.0)", "",
             "Attribution line to include in every caption that uses one of these tracks:", "",
             '> Music: "<Track>" Kevin MacLeod (incompetech.com). Licensed under Creative Commons: By Attribution 4.0. '
             "https://creativecommons.org/licenses/by/4.0/", ""]
    for stem, mood in MUSIC_TRACKS:
        dest = MUSIC / f"{stem}.mp3"
        if not dest.exists():
            url = MUSIC_BASE + urllib.parse.quote(stem) + ".mp3"
            try:
                dest.write_bytes(fetch(url))
                print(f"music: {stem} ({dest.stat().st_size // 1024} KB)")
            except Exception as e:  # noqa: BLE001
                print(f"music FAILED: {stem}: {e}")
                continue
        lines.append(f"- `{dest.name}` - {mood}")
    lines += ["", "## SFX (CC0)", ""]
    for name, url, note in SFX_PACKS:
        folder = SFX / name
        if not folder.exists():
            try:
                data = fetch(url)
                folder.mkdir(parents=True)
                with zipfile.ZipFile(io.BytesIO(data)) as z:
                    members = [m for m in z.namelist() if m.lower().endswith((".ogg", ".wav", ".mp3"))]
                    for m in members:
                        (folder / Path(m).name).write_bytes(z.read(m))
                print(f"sfx: {name} ({len(members)} files)")
            except Exception as e:  # noqa: BLE001
                print(f"sfx FAILED: {name}: {e}")
                continue
        lines.append(f"- `sfx/{name}/` - {note} ({url})")
    (STUDIO / "assets" / "LICENSES.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", STUDIO / "assets" / "LICENSES.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
