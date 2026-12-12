import json
from datetime import datetime, timezone
from pathlib import Path

from config import SAVED_CAPTIONS_FILE
from models import CaptionItem


def load_saved_captions(filepath: Path = SAVED_CAPTIONS_FILE) -> list[dict]:
    if not filepath.exists():
        return []
    try:
        data = json.loads(filepath.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def save_caption(caption: CaptionItem, filepath: Path = SAVED_CAPTIONS_FILE) -> bool:
    saved = load_saved_captions(filepath)
    formatted = caption.formatted_text()

    if any(item.get("text") == formatted for item in saved):
        return False

    saved.insert(
        0,
        {
            "vibe_tag": caption.vibe_tag,
            "text": formatted,
            "saved_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        },
    )
    filepath.write_text(json.dumps(saved, indent=2, ensure_ascii=False), encoding="utf-8")
    return True


def delete_saved_caption(index: int, filepath: Path = SAVED_CAPTIONS_FILE) -> None:
    saved = load_saved_captions(filepath)
    if 0 <= index < len(saved):
        saved.pop(index)
        filepath.write_text(json.dumps(saved, indent=2, ensure_ascii=False), encoding="utf-8")
