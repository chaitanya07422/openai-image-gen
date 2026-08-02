# OpenAI Image Generator

A small, reliable Python CLI for generating images with the [OpenAI Images API](https://platform.openai.com/docs/guides/images).

## Features

- Generate images from a prompt or a text file
- Small chat web UI (Streamlit)
- Supports square and landscape sizes
- Optional transparent PNG background
- Quality and model flags
- Generate multiple images in one run
- Clear errors for missing/invalid API keys
- Safe defaults for sharing (`.env` and outputs are gitignored)

## Requirements

- Python 3.9+
- An OpenAI API key with image generation access

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Open `.env` and set your key:

```env
OPENAI_API_KEY=sk-...
```

Get a key from: https://platform.openai.com/api-keys

## Quick start (CLI)

```bash
python generate_image.py "a red bicycle on a sunny street"
```

The image is saved to `outputs/image-<timestamp>.png`.

## Chat UI

Launch a small local chat interface in your browser:

```bash
streamlit run app.py
```

Then open the URL shown in the terminal (usually http://localhost:8501).

Type a prompt in the chat box, optionally set size / quality / transparent background in the sidebar, and generate. Images appear in the chat and are saved under `outputs/`.

## CLI usage examples

```bash
# Custom output path
python generate_image.py "minimal app icon" -o outputs/icon.png

# Long prompt from a file
python generate_image.py -f examples/sample-prompt.txt -o outputs/bike.png

# Square (logos, profile pictures)
python generate_image.py "flat vector logo" --size 1024x1024

# Landscape (banners, thumbnails)
python generate_image.py "youtube banner" --size 1536x1024

# Transparent watermark / logo
python generate_image.py "white CW with blue outline" --size 1024x1024 --transparent

# Higher quality
python generate_image.py "premium SaaS illustration" --quality high

# Generate 3 variants
python generate_image.py "product hero shot" -n 3
```

Show all flags:

```bash
python generate_image.py --help
```

## CLI options

| Flag | Description | Default |
|------|-------------|---------|
| `prompt` | Image prompt text | — |
| `-f`, `--file` | Read prompt from a text file | — |
| `-o`, `--output` | Output PNG path | `outputs/image-<timestamp>.png` |
| `--model` | Image model | `gpt-image-1` |
| `--size` | `1024x1024`, `1536x1024`, `1024x1536`, `auto` | `1024x1024` |
| `--quality` | `low`, `medium`, `high`, `auto` | `auto` |
| `--transparent` | Transparent background (PNG) | off |
| `-n`, `--count` | Number of images to generate (1–10) | `1` |

## Project layout

```text
openai-image-gen/
├── generate_image.py      # CLI entrypoint
├── app.py                 # chat web UI
├── requirements.txt
├── .env.example           # copy to .env and add your key
├── examples/
│   └── sample-prompt.txt
└── outputs/               # generated images (gitignored)
```

## Notes

- **Never commit `.env`** — it is already in `.gitignore`.
- Generated images under `outputs/` are gitignored.
- `--transparent` works with `gpt-image-*` models.
- Image generation is billed by OpenAI. Check current pricing before bulk runs.
- If you see an auth error, verify `OPENAI_API_KEY` in `.env` or your shell environment.

## License

MIT
