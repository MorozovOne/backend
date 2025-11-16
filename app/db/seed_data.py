from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models.vfx import VFXPreset
from app.models.style import StylePreset

VFX_PRESETS = [
    {
        "key": "raven_transition",
        "name": "Raven Transition",
        "prompt_text": "Add a VFX transition where a swarm of dark ravens flies across the screen, fully covering the frame and revealing the next scene. Smooth, fast, high-contrast silhouettes.",
    },
    {
        "key": "disintegration",
        "name": "Disintegration",
        "prompt_text": "Add a VFX disintegration effect: the subject breaks apart into dust-like particles and gradually dissolves into the air with natural wind dispersion.",
    },
    {
        "key": "ahegao",
        "name": "Ahegao",
        "prompt_text": "Add exaggerated anime facial expressions in ahegao style: wide glossy eyes, flushed cheeks, extended tongue, comedic over-the-top emotion.",
    },
    {
        "key": "earth_zoom_out",
        "name": "Earth Zoom Out",
        "prompt_text": "Add a rapid Earth zoom-out effect: camera pulls back from the subject to the city, then the continent, and finally into outer space with seamless scaling.",
    },
    {
        "key": "bloody_eyes",
        "name": "Bloody Eyes",
        "prompt_text": "Add a VFX bloody-eyes effect: intense red bleeding from the eyes, sharp contrast, dramatic lighting, and a supernatural, unsettling atmosphere.",
    },
]

STYLE_PRESETS = [
    {
        "key": "80s_anime",
        "name": "80s Anime",
        "prompt_text": "Apply an 80s anime visual style: grainy texture, limited color palette, thick outlines, retro lighting, and VHS-era shading.",
    },
    {
        "key": "realistic_anime",
        "name": "Realistic Anime",
        "prompt_text": "Apply a realistic anime style: detailed faces, refined shading, smooth motion, natural lighting, and subtle stylized features.",
    },
    {
        "key": "bleach_anime",
        "name": "Bleach Anime",
        "prompt_text": "Apply a Bleach anime style: sharp linework, strong contrast, dramatic shadows, expressive eyes, and high-energy shonen aesthetics.",
    },
    {
        "key": "naruto_anime",
        "name": "Naruto Anime",
        "prompt_text": "Apply a Naruto anime style: clean cel-shading, warm color tones, dynamic action framing, and characteristic shonen facial features.",
    },
    {
        "key": "dramatic_tv_teasers",
        "name": "Dramatic TV Teasers",
        "prompt_text": "Apply a dramatic TV teaser style: cinematic lighting, slow tension-building pacing, strong depth-of-field, and high-contrast mood.",
    },
    {
        "key": "japanese_ad",
        "name": "Japanese Ad",
        "prompt_text": "Apply a Japanese commercial style: bright lighting, clean composition, fast pacing, energetic delivery, and polished aesthetic.",
    },
    {
        "key": "anime_opening",
        "name": "Anime Opening",
        "prompt_text": "Apply an anime opening style: dynamic camera moves, high-energy cuts, vibrant colors, emotional highlights, and rhythmic visual flow.",
    },
    {
        "key": "street_interview",
        "name": "Street Interview",
        "prompt_text": "Apply a street-interview style: handheld camera feel, natural lighting, ambient city background, candid framing, and real-life tone.",
    },
    {
        "key": "streamer_style",
        "name": "Streamer Style",
        "prompt_text": "Apply a streamer style: face-cam framing, soft lighting, subtle screen glow, smooth reactions, and UI-like overlays.",
    },
    {
        "key": "nostalgia",
        "name": "Nostalgia",
        "prompt_text": "Apply a nostalgic style: warm tones, soft haze, slight film grain, gentle lighting, and emotional retro mood.",
    },
    {
        "key": "crazy_zoom_call",
        "name": "Crazy Zoom Call",
        "prompt_text": "Apply a chaotic zoom-call style: rapid cuts, glitchy transitions, exaggerated reactions, distorted frames, and comedic timing.",
    },
]


async def seed_static_data(session: AsyncSession) -> None:
    # VFX
    result = await session.execute(select(VFXPreset))
    existing_vfx_keys = {v.key for v in result.scalars().all()}
    for data in VFX_PRESETS:
        if data["key"] not in existing_vfx_keys:
            session.add(VFXPreset(**data))

    # Styles (system)
    result = await session.execute(select(StylePreset).where(StylePreset.is_system == True))  # noqa: E712
    existing_style_keys = {s.key for s in result.scalars().all() if s.key}
    for data in STYLE_PRESETS:
        key = data.get("key")
        if key and key not in existing_style_keys:
            session.add(StylePreset(is_system=True, user_id=None, **data))
