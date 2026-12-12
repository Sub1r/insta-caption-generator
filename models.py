from typing import Optional
from pydantic import BaseModel, Field


class CaptionRequest(BaseModel):
    description: str
    tone: str
    post_format: str = "Feed Post"
    length_instruction: str
    emoji_level: str
    hashtag_count: int
    include_cta: bool = True
    keywords: str = ""
    image_bytes: Optional[bytes] = None
    image_mime_type: Optional[str] = None


class CaptionItem(BaseModel):
    vibe_tag: str = Field(description="A short 1–3 word label describing the caption angle.")
    hook: str = Field(description="The opening line designed to stop users from scrolling.")
    body: str = Field(description="The full caption body including the hook, with natural line breaks.")
    cta: str = Field(default="", description="An engaging call-to-action question or prompt, or empty if disabled.")
    hashtags: list[str] = Field(default_factory=list, description="Relevant hashtags without duplicates.")

    def cleaned_hashtags(self) -> list[str]:
        """Return hashtags normalized with a leading '#' and no blank entries."""
        return [
            tag.strip() if tag.strip().startswith("#") else f"#{tag.strip().lstrip('#')}"
            for tag in self.hashtags
            if tag.strip()
        ]

    def prose_text(self) -> str:
        """Return body and CTA combined without hashtags."""
        parts = [self.body.strip()]
        if self.cta.strip():
            parts.append(self.cta.strip())
        return "\n\n".join(part for part in parts if part)

    def formatted_text(self) -> str:
        parts = [self.prose_text()]
        tags = self.cleaned_hashtags()
        if tags:
            parts.append(" ".join(tags))
        return "\n\n".join(part for part in parts if part)


class CaptionBatchResponse(BaseModel):
    captions: list[CaptionItem] = Field(description="Exactly 3 distinct Instagram caption variations.")
