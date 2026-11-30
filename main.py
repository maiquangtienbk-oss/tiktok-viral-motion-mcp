"""
Apify Actor entrypoint: render a 9:16 motion-text video (MP4) from scenes.

Input  : see .actor/input_schema.json
Output : video.mp4 and preview.jpg in the default key-value store, plus one
         dataset item with their URLs and the render details.
Billing: one `video-rendered` event per successful video (pay-per-event).
"""
from __future__ import annotations

import asyncio
import os
import tempfile

from apify import Actor

from renderer import THEMES, render_video, scenes_from_topic, validate_scenes


async def public_url(key: str) -> str | None:
    try:
        store = await Actor.open_key_value_store()
        return await store.get_public_url(key)
    except Exception:  # older SDKs / local runs
        return None


async def main() -> None:
    async with Actor:
        inp = await Actor.get_input() or {}
        theme = inp.get("theme") or "midnight_cyan"
        if theme not in THEMES:
            await Actor.fail(status_message=f"Unknown theme {theme!r}. Use one of: {', '.join(THEMES)}")
            return

        scenes = inp.get("scenes")
        if scenes:
            try:
                scenes = validate_scenes(scenes)
            except ValueError as e:
                await Actor.fail(status_message=f"Invalid scenes: {e}")
                return
        else:
            topic = (inp.get("topic") or "").strip()
            if not topic:
                await Actor.fail(status_message="Provide either `scenes` or a `topic`.")
                return
            scenes = scenes_from_topic(topic, inp.get("ctaText") or "Follow for more")

        seconds = float(inp.get("secondsPerScene") or 3.0)
        Actor.log.info(f"Rendering {len(scenes)} scene(s), theme={theme}, {seconds}s per scene")

        with tempfile.TemporaryDirectory() as tmp:
            video_path = os.path.join(tmp, "video.mp4")
            preview_path = os.path.join(tmp, "preview.jpg")
            info = await asyncio.to_thread(render_video, scenes, theme, video_path, seconds, 30, preview_path)
            with open(video_path, "rb") as f:
                await Actor.set_value("video.mp4", f.read(), content_type="video/mp4")
            with open(preview_path, "rb") as f:
                await Actor.set_value("preview.jpg", f.read(), content_type="image/jpeg")

        result = {
            **info,
            "videoUrl": await public_url("video.mp4"),
            "previewUrl": await public_url("preview.jpg"),
            "sceneList": scenes,
        }
        await Actor.push_data(result)

        try:
            await Actor.charge(event_name="video-rendered")
        except Exception as e:  # pay-per-event not enabled, or an SDK without charge()
            Actor.log.debug(f"charge skipped: {e}")

        Actor.log.info(f"Done: {info['duration_seconds']}s video, {result['videoUrl'] or 'stored as video.mp4'}")


if __name__ == "__main__":
    asyncio.run(main())
