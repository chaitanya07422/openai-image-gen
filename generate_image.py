#!/usr/bin/env python3
"""
OpenAI image generator CLI.

Examples:
  python generate_image.py "a red bicycle on a sunny street"
  python generate_image.py -f prompt.txt -o outputs/bike.png
  python generate_image.py "logo mark CW" --size 1024x1024 --transparent
  python generate_image.py "banner art" --size 1536x1024 --quality high
"""

from __future__ import annotations

import argparse
import base64
import os
import sys
import time
from pathlib import Path
from typing import Optional

from openai import OpenAI, APIError, AuthenticationError, RateLimitError

ROOT = Path(__file__).resolve().parent
DEFAULT_OUT_DIR = ROOT / "outputs"
SUPPORTED_SIZES = ("1024x1024", "1536x1024", "1024x1536", "auto")
SUPPORTED_QUALITY = ("low", "medium", "high", "auto")


def load_dotenv(path: Path = ROOT / ".env") -> None:
    """Load KEY=VALUE pairs from .env into os.environ (does not override)."""
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip("'").strip('"')
        if key:
            os.environ.setdefault(key, value)


def require_api_key() -> str:
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not key or key.startswith("sk-your-"):
        print(
            "Error: OPENAI_API_KEY is missing.\n"
            "  1. Copy .env.example to .env\n"
            "  2. Set OPENAI_API_KEY=sk-...\n"
            "  or: export OPENAI_API_KEY=sk-...",
            file=sys.stderr,
        )
        sys.exit(1)
    return key


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate images with the OpenAI Images API.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "prompt",
        nargs="?",
        help="Image prompt text. Omit if using --file.",
    )
    parser.add_argument(
        "-f",
        "--file",
        type=Path,
        help="Read prompt from a text file.",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Output PNG path (default: outputs/image-<timestamp>.png).",
    )
    parser.add_argument(
        "--model",
        default=os.environ.get("OPENAI_IMAGE_MODEL", "gpt-image-1"),
        help="Image model (default: gpt-image-1).",
    )
    parser.add_argument(
        "--size",
        default="1024x1024",
        choices=SUPPORTED_SIZES,
        help="Image size (default: 1024x1024).",
    )
    parser.add_argument(
        "--quality",
        default="auto",
        choices=SUPPORTED_QUALITY,
        help="Image quality (default: auto).",
    )
    parser.add_argument(
        "--transparent",
        action="store_true",
        help="Request a transparent background (PNG).",
    )
    parser.add_argument(
        "-n",
        "--count",
        type=int,
        default=1,
        help="Number of images to generate (default: 1).",
    )
    return parser


def resolve_prompt(args: argparse.Namespace) -> str:
    if args.file:
        if not args.file.exists():
            print(f"Error: prompt file not found: {args.file}", file=sys.stderr)
            sys.exit(1)
        prompt = args.file.read_text(encoding="utf-8").strip()
    else:
        prompt = (args.prompt or "").strip()

    if not prompt:
        print("Error: provide a prompt or --file path.", file=sys.stderr)
        sys.exit(1)
    return prompt


def default_output_path(index: int = 0, total: int = 1) -> Path:
    DEFAULT_OUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    suffix = f"-{index + 1}" if total > 1 else ""
    return DEFAULT_OUT_DIR / f"image-{stamp}{suffix}.png"


def save_image_bytes(data: bytes, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def generate_images(
    client: OpenAI,
    *,
    prompt: str,
    model: str,
    size: str,
    quality: str,
    transparent: bool,
    count: int,
) -> list[bytes]:
    kwargs: dict = {
        "model": model,
        "prompt": prompt,
        "n": count,
        "size": size,
    }

    # gpt-image-* supports quality / transparent background.
    # Older models (e.g. dall-e-3) may reject unknown fields.
    if model.startswith("gpt-image"):
        kwargs["quality"] = quality
        if transparent:
            kwargs["background"] = "transparent"
            kwargs["output_format"] = "png"

    result = client.images.generate(**kwargs)
    images: list[bytes] = []

    for item in result.data:
        if getattr(item, "b64_json", None):
            images.append(base64.b64decode(item.b64_json))
        elif getattr(item, "url", None):
            # Fallback for URL-only responses (e.g. some dall-e configs).
            import urllib.request

            with urllib.request.urlopen(item.url) as resp:
                images.append(resp.read())
        else:
            raise RuntimeError("API returned an image without b64_json or url.")

    return images


def main(argv: Optional[list[str]] = None) -> int:
    load_dotenv()
    parser = build_parser()
    args = parser.parse_args(argv)

    require_api_key()

    if args.count < 1 or args.count > 10:
        print("Error: --count must be between 1 and 10.", file=sys.stderr)
        return 1

    prompt = resolve_prompt(args)
    client = OpenAI()

    print(f"Model : {args.model}")
    print(f"Size  : {args.size}")
    print(f"Quality: {args.quality}")
    if args.transparent:
        print("Background: transparent")
    print(f"Prompt: {prompt[:120]}{'…' if len(prompt) > 120 else ''}")
    print("Generating…")

    try:
        images = generate_images(
            client,
            prompt=prompt,
            model=args.model,
            size=args.size,
            quality=args.quality,
            transparent=args.transparent,
            count=args.count,
        )
    except AuthenticationError:
        print("Error: invalid OPENAI_API_KEY.", file=sys.stderr)
        return 1
    except RateLimitError:
        print("Error: rate limited. Wait and retry.", file=sys.stderr)
        return 1
    except APIError as exc:
        print(f"Error: OpenAI API request failed: {exc}", file=sys.stderr)
        return 1

    saved_paths: list[Path] = []
    for i, data in enumerate(images):
        if args.output:
            if args.count == 1:
                out = args.output
            else:
                out = args.output.with_name(
                    f"{args.output.stem}-{i + 1}{args.output.suffix or '.png'}"
                )
        else:
            out = default_output_path(i, len(images))
        saved_paths.append(save_image_bytes(data, out))

    for path in saved_paths:
        print(f"Saved: {path.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
