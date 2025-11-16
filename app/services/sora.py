from typing import Tuple
from pathlib import Path

from openai import OpenAI
from PIL import Image  # <-- НОВОЕ

from app.core.config import settings

_client = None


def get_client() -> OpenAI:
    global _client
    if _client is None:
        if settings.OPENAI_API_KEY or settings.OPENAI_BASE_URL:
            _client = OpenAI(
                api_key=settings.OPENAI_API_KEY,
                base_url=settings.OPENAI_BASE_URL,
            )
        else:
            _client = OpenAI()
    return _client


def _parse_size(size: str) -> Tuple[int, int]:
    # "1280x720" -> (1280, 720)
    w_str, h_str = size.lower().split("x")
    return int(w_str), int(h_str)


def _ensure_image_matches_size(image_path: str, size: str) -> str:
    """
    Sora требует, чтобы input_reference был точно такого же размера,
    как запрошенный size. Здесь мы при необходимости ресайзим.
    """
    target_w, target_h = _parse_size(size)

    path = Path(image_path)
    with Image.open(path) as img:
        if img.width == target_w and img.height == target_h:
            # уже ок – ничего не делаем
            return image_path

        # приводим к RGB и ресайзим
        img = img.convert("RGB")
        img = img.resize((target_w, target_h), Image.LANCZOS)

        # можно перезаписать тот же путь в PNG
        img.save(path, format="PNG")

    return str(path)


def create_text_to_video(prompt: str, model: str, size: str, seconds: int):
    client = get_client()
    return client.videos.create(
        model=model,
        prompt=prompt,
        size=size,
        seconds=str(seconds),
    )


def create_image_to_video(
    prompt: str,
    model: str,
    size: str,
    seconds: int,
    image_path: str,
):
    client = get_client()

    # гарантируем совпадение размера изображения и size
    fixed_path = _ensure_image_matches_size(image_path, size)

    with open(fixed_path, "rb") as f:
        return client.videos.create(
            model=model,
            prompt=prompt,
            size=size,
            seconds=str(seconds),
            input_reference=f,
        )


def retrieve_video(video_id: str):
    client = get_client()
    return client.videos.retrieve(video_id)


def download_video_content(video_id: str):
    client = get_client()
    return client.videos.download_content(video_id=video_id, variant="video")
