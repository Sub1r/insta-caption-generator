from dataclasses import dataclass
import re

from models import CaptionItem

_WORD_RE = re.compile(r"[A-Za-z0-9']+")
_SENTENCE_SPLIT_RE = re.compile(r"[.!?\n]+")
_EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")


@dataclass(frozen=True)
class CaptionAnalytics:
    readability_score: int
    engagement_label: str
    word_count: int


def analyze_caption(caption: CaptionItem) -> CaptionAnalytics:
    """Compute readability percentage, engagement rating, and word count for a caption."""
    prose = caption.prose_text()
    words = _WORD_RE.findall(prose)
    word_count = len(words)

    if word_count == 0:
        return CaptionAnalytics(readability_score=0, engagement_label="Medium", word_count=0)

    sentences = [s.strip() for s in _SENTENCE_SPLIT_RE.split(prose) if s.strip()]
    avg_sentence_len = word_count / max(len(sentences), 1)
    avg_word_len = sum(len(w) for w in words) / word_count

    # Tuned for concise social copy: shorter sentences and simpler words score higher
    raw_score = 108.0 - (avg_sentence_len * 1.15) - (avg_word_len * 2.4)
    readability_score = max(55, min(99, round(raw_score)))

    hook_words = len(_WORD_RE.findall(caption.hook))
    has_strong_hook = 2 <= hook_words <= 15
    has_cta = bool(caption.cta.strip()) or "?" in prose
    has_emoji = bool(_EMOJI_RE.search(prose))
    tag_count = len(caption.cleaned_hashtags())
    balanced_tags = 1 <= tag_count <= 15

    signals = sum([has_strong_hook, has_cta, has_emoji or balanced_tags])
    engagement_label = "High" if signals >= 2 else "Medium"

    return CaptionAnalytics(
        readability_score=readability_score,
        engagement_label=engagement_label,
        word_count=word_count,
    )


def collect_unique_hashtags(captions: list[CaptionItem]) -> list[str]:
    """Deduplicate hashtags across generated captions while preserving display order."""
    seen: set[str] = set()
    unique: list[str] = []
    for cap in captions:
        for tag in cap.cleaned_hashtags():
            key = tag.lower()
            if key not in seen:
                seen.add(key)
                unique.append(tag)
    return unique
