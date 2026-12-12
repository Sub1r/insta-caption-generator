# ✨ Caption Studio — AI Instagram Caption Generator

🚀 **[Try the Live App](https://insta-caption-generator-slc3kqrwruwrh3mvlntmpt.streamlit.app/)**

![Caption Studio Preview 1](assets/preview-1.png)

An AI-powered Instagram caption generator built with **Python**, **Streamlit**, and **LiteLLM**. Upload a photo or describe your post to generate tailored captions, hashtags, live Instagram feed previews, and engagement scores using your preferred LLM provider.

---

## Features

- **Multi-Provider AI Support** — Works with **Google Gemini**, **OpenAI**, **Anthropic Claude**, **Groq**, **OpenRouter**, and local **Ollama** models (no API key required for Ollama).
- **Multimodal Vision Input** — Upload a photo (`PNG`, `JPG`, `WEBP`) so vision-capable models can reference visual details, colors, and mood directly in the caption.
- **Customizable Vibes & Formats** — Choose from 6 tones (`Casual`, `Inspiring`, `Witty / Humorous`, `Aesthetic`, `Behind the Scenes`, `Question / Interactive`) and 4 post formats (`Feed Post`, `Reels`, `Carousel`, `Story`).
- **3 Variations + Inline Editing** — Generates 3 distinct caption options with one-click copy, inline editing, and bookmarking.
- **Live Instagram Preview & Analytics** — Preview how your post looks in a feed card alongside a live **Caption Score** (readability, engagement, word count) and a **Hashtag Generator**.
- **Local Bookmarking** — Save favorite captions locally in `saved_captions.json`.

---

## Project Structure

```text
insta-caption-generator/
├── .streamlit/
│   └── config.toml        # Custom sage-and-cream Streamlit theme
├── app.py                 # Main 3-column Streamlit UI
├── caption_service.py     # LiteLLM multi-provider generation & refinement
├── config.py              # Provider presets, tones, formats, and env config
├── models.py              # Pydantic schemas for requests & structured outputs
├── storage.py             # Local JSON storage for saved captions
├── styles.css             # Custom SaaS styling & Instagram preview card CSS
├── utils.py               # Readability, engagement, and word count helpers
├── requirements.txt       # Python dependencies
└── .env.example           # Environment variables template
```

---

## Getting Started

### 1. Clone the repository
```bash
git clone https://github.com/Sub1r/insta-caption-generator.git
cd insta-caption-generator
```

### 2. Create a virtual environment & install dependencies
```bash
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure your API key (Optional)
You can enter your API key directly in the app's **API Settings** menu, or pre-load it via a `.env` file:

```bash
cp .env.example .env
```

Add the key for whichever provider you want to use (e.g., `GEMINI_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GROQ_API_KEY`, or `OPENROUTER_API_KEY`). If you use **Ollama**, no API key is needed—just make sure Ollama is running locally (`http://localhost:11434`).

### 4. Run the app
```bash
streamlit run app.py
```

The app will open in your browser at `http://localhost:8501`.

---

## Tech Stack

- **UI:** [Streamlit](https://streamlit.io/) + custom CSS
- **LLM Routing:** [LiteLLM](https://docs.litellm.ai/)
- **Data Validation:** [Pydantic](https://docs.pydantic.dev/)
- **Image Handling:** [Pillow](https://python-pillow.org/)