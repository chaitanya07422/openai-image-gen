#!/usr/bin/env python3
"""
Small chat UI for OpenAI image generation.

Run:
  streamlit run app.py
"""

from __future__ import annotations

import os

import streamlit as st
from openai import APIError, AuthenticationError, OpenAI, RateLimitError

from generate_image import (
    DEFAULT_OUT_DIR,
    SUPPORTED_QUALITY,
    SUPPORTED_SIZES,
    default_output_path,
    generate_images,
    load_dotenv,
    save_image_bytes,
)

load_dotenv()

st.set_page_config(page_title="OpenAI Image Generator", page_icon="🖼️", layout="wide")


def api_key_ready() -> bool:
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    return bool(key) and not key.startswith("sk-your-")


def init_state() -> None:
    if "messages" not in st.session_state:
        st.session_state.messages = []


def render_sidebar() -> tuple[str, str, bool]:
    with st.sidebar:
        st.header("Options")
        size = st.selectbox("Size", list(SUPPORTED_SIZES), index=0)
        quality = st.selectbox("Quality", list(SUPPORTED_QUALITY), index=3)
        transparent = st.checkbox("Transparent background", value=False)
        st.divider()
        if api_key_ready():
            st.success("API key detected")
        else:
            st.error("Missing OPENAI_API_KEY in `.env`")
        st.caption("Images are saved to the `outputs/` folder.")
        if st.button("Clear chat"):
            st.session_state.messages = []
            st.rerun()
    return size, quality, transparent


def generate(prompt: str, size: str, quality: str, transparent: bool) -> tuple[str, str | None]:
    if not api_key_ready():
        return (
            "Missing OPENAI_API_KEY. Copy `.env.example` to `.env`, add your key, then restart.",
            None,
        )

    model = os.environ.get("OPENAI_IMAGE_MODEL", "gpt-image-1")
    try:
        images = generate_images(
            OpenAI(),
            prompt=prompt,
            model=model,
            size=size,
            quality=quality,
            transparent=transparent,
            count=1,
        )
    except AuthenticationError:
        return "Invalid OPENAI_API_KEY.", None
    except RateLimitError:
        return "Rate limited. Wait a moment and try again.", None
    except APIError as exc:
        return f"API error: {exc}", None
    except Exception as exc:  # noqa: BLE001
        return f"Failed: {exc}", None

    DEFAULT_OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = default_output_path()
    save_image_bytes(images[0], out)
    return f"Saved to `{out.as_posix()}`", str(out.resolve())


def main() -> None:
    init_state()
    st.title("OpenAI Image Generator")
    st.caption("Chat-style image generation. Type a prompt and press Enter.")

    size, quality, transparent = render_sidebar()

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("image"):
                st.image(msg["image"], use_container_width=True)

    prompt = st.chat_input("Describe the image you want…")
    if not prompt:
        return

    prompt = prompt.strip()
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Generating image…"):
            text, image_path = generate(prompt, size, quality, transparent)
        st.markdown(text)
        if image_path:
            st.image(image_path, use_container_width=True)
        st.session_state.messages.append(
            {"role": "assistant", "content": text, "image": image_path}
        )


if __name__ == "__main__":
    main()
