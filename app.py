import base64
import html
from pathlib import Path
import re

import streamlit as st

from caption_service import CaptionService
from config import (
    DEFAULT_OLLAMA_API_BASE,
    EMOJI_LEVELS,
    HASHTAG_COUNTS,
    LENGTHS,
    POST_FORMATS,
    PROVIDERS,
    REFINE_OPTIONS,
    TONES,
    get_provider_api_key,
)
from models import CaptionItem, CaptionRequest
from storage import delete_saved_caption, load_saved_captions, save_caption
from utils import analyze_caption, collect_unique_hashtags

STYLES_PATH = Path(__file__).resolve().parent / "styles.css"
OPTION_ICONS = ["✨", "⚡", "📖"]

_HEART_SVG = (
    '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#1F2933" '
    'stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78'
    'l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/></svg>'
)
_COMMENT_SVG = (
    '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#1F2933" '
    'stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 '
    '8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 '
    '8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z"/></svg>'
)
_SHARE_SVG = (
    '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#1F2933" '
    'stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'
    '<line x1="22" y1="2" x2="11" y2="13"/>'
    '<polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>'
)
_BOOKMARK_SVG = (
    '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#1F2933" '
    'stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/></svg>'
)
_CAMERA_SVG = (
    '<svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="#94A3B8" '
    'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/>'
    '<circle cx="12" cy="13" r="4"/></svg>'
)

st.set_page_config(
    page_title="Caption Studio — Instagram Caption Generator",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="collapsed",
)

if STYLES_PATH.exists():
    st.html(STYLES_PATH)

# Session state initialization
if "captions" not in st.session_state:
    st.session_state.captions = []
if "selected_idx" not in st.session_state:
    st.session_state.selected_idx = 0
if "editing_idx" not in st.session_state:
    st.session_state.editing_idx = None
if "is_fresh" not in st.session_state:
    st.session_state.is_fresh = False


def _create_service(
    provider_name: str,
    model_name: str,
    key_value: str | None,
    base_url: str | None,
) -> CaptionService | None:
    """Validate provider configuration and return a CaptionService instance."""
    cfg = PROVIDERS[provider_name]
    if not model_name.strip():
        st.error("Please choose a model or enter a custom model ID in API Settings.")
        return None
    if cfg["requires_api_key"] and not (key_value and key_value.strip()):
        st.error(
            f"Please enter a {provider_name} API key in **⚙️ API Settings** or `.env` (`{cfg['env_var']}`)."
        )
        return None
    return CaptionService(
        provider=provider_name,
        model=model_name,
        api_key=key_value,
        api_base=base_url,
    )


def _render_copy_button(text_to_copy: str, label: str = "📋 Copy") -> None:
    """Render a client-side clipboard copy button using an HTML-escaped data attribute."""
    safe_text = html.escape(text_to_copy, quote=True)
    safe_label = html.escape(label)
    st.html(
        f"""
        <button type="button" class="copy-btn" data-copy="{safe_text}"
          onclick="
            const btn = this;
            const value = btn.dataset.copy || '';
            const done = () => {{
              const prev = btn.textContent;
              btn.textContent = '✓ Copied';
              btn.classList.add('copied');
              setTimeout(() => {{
                btn.textContent = prev;
                btn.classList.remove('copied');
              }}, 1400);
            }};
            if (navigator.clipboard && navigator.clipboard.writeText) {{
              navigator.clipboard.writeText(value).then(done);
            }} else {{
              const ta = document.createElement('textarea');
              ta.value = value;
              document.body.appendChild(ta);
              ta.select();
              document.execCommand('copy');
              document.body.removeChild(ta);
              done();
            }}
          ">{safe_label}</button>
        """,
        unsafe_allow_javascript=True,
    )


def _render_hashtag_chips(tags: list[str]) -> None:
    """Render hashtags as soft horizontal pill chips."""
    if not tags:
        return
    chips = "".join(f'<span class="hashtag-chip">{html.escape(tag)}</span>' for tag in tags)
    st.html(f'<div class="hashtag-row">{chips}</div>')


# --- Top Navigation Bar ---
saved_items = load_saved_captions()

with st.container(border=True, key="top_nav"):
    nav_left, nav_hist, nav_settings = st.columns([5.6, 1.5, 1.4], gap="small")

    with nav_left:
        st.html(
            '<div class="top-nav-brand">'
            '<span class="brand-title">✨ Caption Studio</span>'
            '<span class="brand-sep">|</span>'
            '<span class="brand-sub">Workspace / Instagram Caption Generator</span>'
            "</div>"
        )

    with nav_hist:
        with st.popover(f"🔖 History ({len(saved_items)})", use_container_width=True):
            st.markdown("**Saved Captions**")
            if not saved_items:
                st.caption("No saved captions yet. Click Save on any generated option.")
            else:
                for idx, item in enumerate(saved_items):
                    with st.container(border=True):
                        st.caption(f"{item['vibe_tag']} · {item['saved_at']}")
                        st.markdown(item["text"].replace("\n", "  \n"))
                        h_c1, h_c2 = st.columns(2)
                        with h_c1:
                            _render_copy_button(item["text"], label="📋 Copy")
                        with h_c2:
                            if st.button("Delete", key=f"del_saved_{idx}", use_container_width=True):
                                delete_saved_caption(idx)
                                st.rerun()

    with nav_settings:
        with st.popover("⚙️ API Settings", use_container_width=True):
            st.markdown("**Model & Account Settings**")
            provider = st.selectbox("Provider", list(PROVIDERS.keys()), key="provider_select")
            provider_cfg = PROVIDERS[provider]

            model_options = [*provider_cfg["models"], "Custom..."]
            model_choice = st.selectbox("Model", model_options, key=f"model_choice_{provider}")
            if model_choice == "Custom...":
                selected_model = st.text_input(
                    "Custom Model ID",
                    placeholder=f"e.g., {provider_cfg['prefix']}your-model",
                    key=f"custom_model_{provider}",
                    help=f"Prefix '{provider_cfg['prefix']}' is added automatically if omitted.",
                )
            else:
                selected_model = model_choice

            if provider_cfg["requires_api_key"]:
                env_var = provider_cfg["env_var"]
                api_key = st.text_input(
                    f"{provider} API Key",
                    value=get_provider_api_key(provider),
                    type="password",
                    key=f"api_key_{provider}",
                    help=f"Auto-loaded from .env if {env_var} is configured.",
                )
                api_base = None
            else:
                api_key = None
                api_base = st.text_input(
                    "Ollama Base URL",
                    value=DEFAULT_OLLAMA_API_BASE,
                    key="ollama_api_base",
                    help="No API key required for local Ollama.",
                )

            handle = st.text_input("Instagram Handle", value="@captionstudio", key="ig_handle")


# --- Main 3-Column Workspace ---
col_input, col_captions, col_preview = st.columns([1.05, 1.25, 1.05], gap="medium")

# ==========================================
# LEFT COLUMN — Input Card
# ==========================================
with col_input:
    with st.container(border=True, key="left_card"):
        st.html(
            '<div class="card-header-row">'
            '<span class="card-title">Create Post</span>'
            '<span class="mint-badge">3 Steps</span>'
            "</div>"
        )

        st.html('<div class="step-label">Step 1: Upload Photo or Describe</div>')
        uploaded_file = st.file_uploader(
            "Upload Photo",
            type=["png", "jpg", "jpeg", "webp"],
            label_visibility="collapsed",
        )

        image_data_uri = ""
        if uploaded_file:
            img_bytes = uploaded_file.getvalue()
            img_b64 = base64.b64encode(img_bytes).decode("utf-8")
            mime = uploaded_file.type or "image/png"
            image_data_uri = f"data:{mime};base64,{img_b64}"
            st.html(
                f'<div class="upload-thumb-wrap">'
                f'<img class="upload-thumb-img" src="{image_data_uri}" alt="Uploaded preview" />'
                f'<div class="upload-thumb-name">{html.escape(uploaded_file.name)}</div>'
                f"</div>"
            )

        description = st.text_area(
            "Describe your post",
            placeholder="e.g., Golden hour matcha walk through quiet streets, linen shirt, weekend reset...",
            height=105,
            label_visibility="collapsed",
        )

        st.html('<div class="step-label">Step 2: Vibe & Style</div>')
        tone_selection = st.pills(
            "Vibe & Style",
            TONES,
            default=TONES[0],
            selection_mode="single",
            label_visibility="collapsed",
        )
        tone = tone_selection or TONES[0]

        st.html('<div class="step-label">Step 3: Post Format</div>')
        format_selection = st.segmented_control(
            "Post Format",
            POST_FORMATS,
            default=POST_FORMATS[0],
            selection_mode="single",
            label_visibility="collapsed",
            width="stretch",
        )
        post_format = format_selection or POST_FORMATS[0]

        with st.expander("🎛️ Fine-tune options", expanded=False):
            c_len, c_emo = st.columns(2)
            with c_len:
                length_label = st.selectbox("Length", list(LENGTHS.keys()), index=1)
            with c_emo:
                emoji_level = st.selectbox("Emojis", EMOJI_LEVELS, index=2)
            hashtag_count = st.select_slider("Hashtags", options=HASHTAG_COUNTS, value=5)
            keywords = st.text_input("Keywords / Brand Voice", placeholder="e.g., slow living, espresso")
            include_cta = st.toggle("Include Call-To-Action (CTA)", value=True)

        generate_clicked = st.button("✨ Generate", type="primary", use_container_width=True)

        if generate_clicked:
            if not description.strip() and not uploaded_file:
                st.warning("Please upload a photo or describe your post first.")
            else:
                service = _create_service(provider, selected_model, api_key, api_base)
                if service is not None:
                    with st.spinner(f"Crafting captions with {service.model}..."):
                        try:
                            req = CaptionRequest(
                                description=description.strip()
                                or "Write a caption based on the uploaded photo.",
                                tone=tone,
                                post_format=post_format,
                                length_instruction=LENGTHS[length_label],
                                emoji_level=emoji_level,
                                hashtag_count=hashtag_count,
                                include_cta=include_cta,
                                keywords=keywords,
                                image_bytes=uploaded_file.getvalue() if uploaded_file else None,
                                image_mime_type=uploaded_file.type if uploaded_file else None,
                            )
                            st.session_state.captions = service.generate_captions(req)
                            st.session_state.selected_idx = 0
                            st.session_state.editing_idx = None
                            st.session_state.is_fresh = True
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Failed to generate captions: {exc}")

# ==========================================
# MIDDLE COLUMN — Generated Captions Card
# ==========================================
with col_captions:
    with st.container(border=True, key="middle_card"):
        captions: list[CaptionItem] = st.session_state.captions
        badge_text = "Fresh" if (captions and st.session_state.is_fresh) else "Ready"
        st.html(
            f'<div class="card-header-row">'
            f'<span class="card-title">Generated Captions ({len(captions)})</span>'
            f'<span class="mint-badge">{badge_text}</span>'
            f"</div>"
        )

        if not captions:
            st.info(
                "Upload a photo or describe your post on the left, choose a vibe and format, "
                "then click **✨ Generate** to get 3 tailored options."
            )
        else:
            for i, cap in enumerate(captions):
                is_selected = i == st.session_state.selected_idx
                card_key = f"card_selected_{i}" if is_selected else f"card_option_{i}"
                icon = OPTION_ICONS[i % len(OPTION_ICONS)]

                with st.container(border=True, key=card_key):
                    st.html(
                        f'<div class="caption-option-title">'
                        f"{icon} Option {i + 1}: {html.escape(cap.vibe_tag)}"
                        f"</div>"
                    )

                    if st.session_state.editing_idx == i:
                        edited_body = st.text_area(
                            "Caption Body",
                            value=cap.body,
                            key=f"edit_body_{i}",
                            height=115,
                        )
                        edited_cta = st.text_input(
                            "Call to Action (optional)",
                            value=cap.cta,
                            key=f"edit_cta_{i}",
                        )
                        edited_tags = st.text_input(
                            "Hashtags (space or comma separated)",
                            value=" ".join(cap.cleaned_hashtags()),
                            key=f"edit_tags_{i}",
                        )
                        e1, e2 = st.columns(2)
                        with e1:
                            if st.button("Apply", key=f"apply_edit_{i}", type="primary", use_container_width=True):
                                parsed_tags = [
                                    t.strip()
                                    for t in re.split(r"[\s,]+", edited_tags.strip())
                                    if t.strip()
                                ]
                                first_line = edited_body.strip().splitlines()[0] if edited_body.strip() else cap.hook
                                st.session_state.captions[i] = CaptionItem(
                                    vibe_tag=cap.vibe_tag,
                                    hook=first_line,
                                    body=edited_body.strip(),
                                    cta=edited_cta.strip(),
                                    hashtags=parsed_tags,
                                )
                                st.session_state.editing_idx = None
                                st.session_state.selected_idx = i
                                st.session_state.is_fresh = False
                                st.rerun()
                        with e2:
                            if st.button("Cancel", key=f"cancel_edit_{i}", use_container_width=True):
                                st.session_state.editing_idx = None
                                st.rerun()
                    else:
                        st.html(f'<div class="caption-body-text">{html.escape(cap.prose_text())}</div>')
                        _render_hashtag_chips(cap.cleaned_hashtags())

                        _, col_p, col_c, col_e, col_s, col_r = st.columns(
                            [0.2, 1.05, 0.95, 0.85, 0.9, 1.05],
                            gap="small",
                        )
                        with col_p:
                            prev_label = "✓ Active" if is_selected else "Preview"
                            if st.button(prev_label, key=f"prev_{i}", use_container_width=True):
                                st.session_state.selected_idx = i
                                st.rerun()
                        with col_c:
                            _render_copy_button(cap.formatted_text(), label="📋 Copy")
                        with col_e:
                            if st.button("Edit", key=f"edit_{i}", use_container_width=True):
                                st.session_state.editing_idx = i
                                st.rerun()
                        with col_s:
                            if st.button("Save", key=f"save_{i}", use_container_width=True):
                                if save_caption(cap):
                                    st.toast("Caption saved to History!")
                                    st.rerun()
                                else:
                                    st.toast("Already in History.")
                        with col_r:
                            with st.popover("Refine", use_container_width=True):
                                for r_label, r_instr in REFINE_OPTIONS.items():
                                    if st.button(
                                        r_label,
                                        key=f"ref_{i}_{r_label}",
                                        use_container_width=True,
                                    ):
                                        service = _create_service(provider, selected_model, api_key, api_base)
                                        if service is not None:
                                            with st.spinner(f"Refining ({r_label})..."):
                                                try:
                                                    st.session_state.captions[i] = service.refine_caption(
                                                        cap, r_instr
                                                    )
                                                    st.session_state.selected_idx = i
                                                    st.session_state.is_fresh = True
                                                    st.rerun()
                                                except Exception as exc:
                                                    st.error(f"Refinement failed: {exc}")

# ==========================================
# RIGHT COLUMN — Live Instagram Preview & Analytics
# ==========================================
with col_preview:
    active_cap: CaptionItem | None = (
        st.session_state.captions[st.session_state.selected_idx]
        if st.session_state.captions
        else None
    )
    clean_handle = (handle or "@captionstudio").strip().lstrip("@") or "captionstudio"
    avatar_initial = html.escape(clean_handle[0].upper())
    safe_handle = html.escape(clean_handle)

    # 1. Live Instagram Preview Card
    with st.container(border=True, key="preview_card"):
        st.html(
            '<div class="card-header-row">'
            '<span class="card-title">Live Instagram Preview</span>'
            f'<span class="mint-badge">{html.escape(post_format)}</span>'
            "</div>"
        )

        if image_data_uri:
            media_html = f'<img src="{image_data_uri}" alt="Post preview" />'
        else:
            media_html = (
                f'<div class="ig-placeholder">{_CAMERA_SVG}'
                "<span>Upload a photo on the left to preview</span></div>"
            )

        if active_cap:
            caption_html = (
                f'<strong>{safe_handle}</strong> {html.escape(active_cap.formatted_text())}'
            )
        else:
            caption_html = (
                f'<strong>{safe_handle}</strong> '
                '<span class="ig-caption-muted">Your selected caption will appear here...</span>'
            )

        st.html(
            f"""
            <div class="ig-card">
              <div class="ig-header">
                <div class="ig-avatar">{avatar_initial}</div>
                <div class="ig-handle">{safe_handle}</div>
              </div>
              <div class="ig-media">{media_html}</div>
              <div class="ig-actions">
                <div class="ig-actions-left">{_HEART_SVG}{_COMMENT_SVG}{_SHARE_SVG}</div>
                <div>{_BOOKMARK_SVG}</div>
              </div>
              <div class="ig-caption">{caption_html}</div>
            </div>
            """
        )

    # 2. Caption Score Card
    with st.container(border=True, key="score_card"):
        st.html(
            '<div class="card-header-row">'
            '<span class="card-title">☺ Caption Score</span>'
            "</div>"
        )
        if active_cap:
            analytics = analyze_caption(active_cap)
            readability_val = f"{analytics.readability_score}%"
            engagement_val = analytics.engagement_label
            word_count_val = str(analytics.word_count)
        else:
            readability_val = "—"
            engagement_val = "—"
            word_count_val = "—"

        st.html(
            f"""
            <div class="score-grid">
              <div class="score-item">
                <div class="score-value">{readability_val}</div>
                <div class="score-label">Readability</div>
              </div>
              <div class="score-item">
                <div class="score-value">{engagement_val}</div>
                <div class="score-label">Engagement score</div>
              </div>
              <div class="score-item">
                <div class="score-value-neutral">{word_count_val}</div>
                <div class="score-label">Word count</div>
              </div>
            </div>
            """
        )

    # 3. Hashtag Generator Card
    with st.container(border=True, key="hashtag_card"):
        st.html(
            '<div class="card-header-row">'
            '<span class="card-title"># Hashtag generator</span>'
            "</div>"
        )
        all_tags = collect_unique_hashtags(st.session_state.captions)
        if all_tags:
            _render_hashtag_chips(all_tags)
            _render_copy_button(" ".join(all_tags), label="📋 Copy all hashtags")
        else:
            st.caption("Generated hashtags will appear here for one-click copying.")
