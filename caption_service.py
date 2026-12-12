import base64
import json
import re
from typing import Any, TypeVar

import litellm
from pydantic import BaseModel, ValidationError

from config import PROVIDERS, resolve_model_name
from models import CaptionBatchResponse, CaptionItem, CaptionRequest

T = TypeVar("T", bound=BaseModel)

SYSTEM_INSTRUCTION = (
    "You are an expert Instagram copywriter and social media strategist. "
    "Write scroll-stopping, authentic captions tailored to the user's photo, context, and brand voice. "
    "Avoid generic clichés unless they fit the requested tone. Use clean spacing for readability."
)

_VISION_ERROR_HINTS = (
    "vision",
    "image_url",
    "multimodal",
    "does not support image",
    "doesn't support image",
    "not support images",
    "cannot process image",
    "unsupported content type",
    "invalid content type",
)

_JSON_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


class CaptionService:
    """Unified multi-provider caption service powered by LiteLLM."""

    def __init__(
        self,
        provider: str,
        model: str,
        api_key: str | None = None,
        api_base: str | None = None,
    ):
        provider_cfg = PROVIDERS.get(provider)
        if not provider_cfg:
            raise ValueError(f"Unsupported provider: {provider}")

        if provider_cfg["requires_api_key"] and not (api_key and api_key.strip()):
            env_var = provider_cfg.get("env_var") or "API key"
            raise ValueError(f"An API key is required for {provider} ({env_var}).")

        self.provider = provider
        self.model = resolve_model_name(provider, model)
        self.api_key = api_key.strip() if api_key and api_key.strip() else None
        self.api_base = api_base.strip() if api_base and api_base.strip() else None

    def generate_captions(self, req: CaptionRequest) -> list[CaptionItem]:
        """Generate 3 Instagram caption variations from text and optional image input."""
        prompt = self._build_generation_prompt(req, CaptionBatchResponse)
        has_image = bool(req.image_bytes and req.image_mime_type)

        if has_image:
            image_b64 = base64.b64encode(req.image_bytes).decode("utf-8")
            user_content: str | list[dict[str, Any]] = [
                {"type": "text", "text": prompt},
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:{req.image_mime_type};base64,{image_b64}",
                    },
                },
            ]
        else:
            user_content = prompt

        result = self._run_structured_completion(
            user_content=user_content,
            schema_model=CaptionBatchResponse,
            has_image=has_image,
        )
        return result.captions

    def refine_caption(self, caption: CaptionItem, instruction: str) -> CaptionItem:
        """Refine an existing caption according to a user-selected transformation."""
        schema_json = json.dumps(CaptionItem.model_json_schema(), indent=2)
        prompt = (
            f"Refine the following Instagram caption according to this instruction:\n"
            f"Instruction: {instruction}\n\n"
            f"Original Caption:\n{caption.formatted_text()}\n\n"
            f"Preserve the hashtag count ({len(caption.hashtags)}) unless the instruction says otherwise.\n\n"
            f"Return ONLY valid JSON matching this schema:\n{schema_json}"
        )
        return self._run_structured_completion(
            user_content=prompt,
            schema_model=CaptionItem,
            has_image=False,
        )

    def _run_structured_completion(
        self,
        user_content: str | list[dict[str, Any]],
        schema_model: type[T],
        has_image: bool,
    ) -> T:
        schema_json = json.dumps(schema_model.model_json_schema(), indent=2)
        system_prompt = (
            f"{SYSTEM_INSTRUCTION}\n\n"
            f"You MUST respond with ONLY a valid JSON object matching this JSON Schema "
            f"(no markdown code fences, no extra commentary):\n{schema_json}"
        )
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ]

        kwargs: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "drop_params": True,
            "response_format": {"type": "json_object"},
        }
        if self.api_key:
            kwargs["api_key"] = self.api_key
        if self.api_base:
            kwargs["api_base"] = self.api_base

        response = self._call_completion(kwargs, has_image=has_image)
        raw_text = self._extract_text(response)
        cleaned_json = self._extract_json_payload(raw_text)

        try:
            return schema_model.model_validate_json(cleaned_json)
        except ValidationError as exc:
            raise ValueError(
                f"The model ({self.model}) returned output that did not match the expected JSON format. "
                f"Try again or switch to a stronger model.\nDetails: {exc}"
            ) from exc

    def _call_completion(self, kwargs: dict[str, Any], has_image: bool) -> Any:
        try:
            return litellm.completion(**kwargs)
        except Exception as exc:
            # Retry without response_format if the provider/model rejects json_object mode
            err_lower = str(exc).lower()
            if "response_format" in kwargs and (
                "response_format" in err_lower or "json_object" in err_lower
            ):
                fallback_kwargs = dict(kwargs)
                fallback_kwargs.pop("response_format", None)
                try:
                    return litellm.completion(**fallback_kwargs)
                except Exception as retry_exc:
                    exc = retry_exc
                    err_lower = str(retry_exc).lower()

            if has_image and self._is_vision_error(exc, err_lower):
                raise ValueError(
                    f"The selected model '{self.model}' does not appear to support image inputs. "
                    f"Please switch to a vision-capable model (such as gemini/gemini-4-hydrogen, "
                    f"openai/gpt-4o-mini, anthropic/claude-3-5-sonnet-latest, or ollama/llama3.2-vision) "
                    f"or remove the uploaded image to generate from text only."
                ) from exc
            raise

    @staticmethod
    def _is_vision_error(exc: Exception, err_lower: str) -> bool:
        if isinstance(exc, litellm.UnsupportedParamsError):
            return True
        return any(hint in err_lower for hint in _VISION_ERROR_HINTS)

    @staticmethod
    def _extract_text(response: Any) -> str:
        choices = getattr(response, "choices", None) or []
        if not choices:
            raise RuntimeError("Model returned no choices.")
        content = getattr(choices[0].message, "content", None)
        if isinstance(content, list):
            parts = [
                part.get("text", "")
                for part in content
                if isinstance(part, dict) and part.get("type") == "text"
            ]
            content = "\n".join(parts)
        if not content or not str(content).strip():
            raise RuntimeError("Model returned an empty response.")
        return str(content).strip()

    @staticmethod
    def _extract_json_payload(raw_text: str) -> str:
        text = raw_text.strip()
        if text.startswith("```"):
            text = _JSON_FENCE_RE.sub("", text).strip()

        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            return text[start : end + 1]
        return text

    @staticmethod
    def _build_generation_prompt(req: CaptionRequest, schema_model: type[BaseModel]) -> str:
        cta_rule = (
            "Include an engaging Call-To-Action (question or prompt to drive comments/saves)."
            if req.include_cta
            else "Do NOT include a Call-To-Action (leave cta empty)."
        )
        keywords_rule = (
            f"Incorporate these keywords or brand voice notes: {req.keywords}"
            if req.keywords.strip()
            else "No mandatory keywords."
        )
        image_note = (
            "An image is attached—reference specific visual details, colors, mood, or subjects from the photo."
            if req.image_bytes
            else "No image is attached; rely on the text description."
        )
        schema_json = json.dumps(schema_model.model_json_schema(), indent=2)

        return (
            f"Create 3 distinct Instagram caption variations for the following post.\n\n"
            f"Post Format: {req.post_format}\n"
            f"Post Description: {req.description}\n"
            f"Image Context: {image_note}\n"
            f"Tone/Vibe: {req.tone}\n"
            f"Length: {req.length_instruction}\n"
            f"Emoji Style: {req.emoji_level}\n"
            f"Hashtag Count: Exactly {req.hashtag_count} hashtags\n"
            f"CTA: {cta_rule}\n"
            f"Brand/Keywords: {keywords_rule}\n\n"
            f"Return ONLY valid JSON matching this schema:\n{schema_json}"
        )
