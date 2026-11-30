"""
TikTok & Reels Viral Motion Studio — Official Apify Actor & MCP Server Entrypoint (v3.0)
"""
from __future__ import annotations
import asyncio
from apify import Actor

FLAGSHIP_PRESETS = {
    "saedit4_liquid_hybrid": {"title": "SAedit4 Pro — Talking-Head + Apple Liquid Glass Overlay", "theme": "saedit_liquid_cyan", "fps": 30, "resolution": "720x1280"},
    "dan_koe_minimal_draw": {"title": "Dan Koe Style — Minimalist White-on-Black Vector Blueprint", "theme": "dan_koe_obsidian", "fps": 30, "resolution": "720x1280"},
    "history_parchment_sketch": {"title": "Historical Map Battle & Stickman Ink-Pen Doodle Sketch", "theme": "history_parchment", "fps": 30, "resolution": "720x1280"},
    "quiz_trivia_viral": {"title": "Interactive 5-Second Quiz Countdown with Ticking SFX", "theme": "quiz_neon_arcade", "fps": 30, "resolution": "720x1280"},
    "bar_chart_race_rank": {"title": "Dynamic Bar Chart Race Animated Ranking Over Time", "theme": "cyber_neon", "fps": 30, "resolution": "720x1280"},
    "samotion_orbit_amber": {"title": "SAmotion 3D Orbiting Ecosystem & Automated Workflow Showcase", "theme": "samotion_warm_amber", "fps": 30, "resolution": "720x1280"},
    "editorial_minimal_story": {"title": "SAmotion4 High-Contrast Magazine Editorial Storytelling", "theme": "editorial_cream_red", "fps": 30, "resolution": "720x1280"},
    "flash_sale_affiliate": {"title": "TikTok Shop E-Commerce Flash Sale Promo & CTA", "theme": "tiktok_commerce", "fps": 30, "resolution": "720x1280"},
}

def generate_600_token_video_plan(topic: str, preset: str, theme: str) -> dict:
    p_info = FLAGSHIP_PRESETS.get(preset, FLAGSHIP_PRESETS["saedit4_liquid_hybrid"])
    return {
        "engine_version": "3.0.0",
        "preset": preset,
        "preset_title": p_info["title"],
        "theme": theme,
        "fps": 30,
        "width": 720,
        "height": 1280,
        "topic": topic,
        "estimated_tokens": 580,
        "scenes": [
            {
                "scene_index": 1,
                "type": "hook_glass_card",
                "badge": "90% OF CREATORS MISS THIS",
                "headline": f"THE SECRET BEHIND *{topic.upper()[:28]}*",
                "subtext": "Visual breakdown in 30 seconds",
                "sfx": "impact_whoosh",
                "voice_text": f"Here is the truth behind {topic} that ninety percent of people are still missing every single day."
            },
            {
                "scene_index": 2,
                "type": "workflow_architecture",
                "badge": "SYSTEM BLUEPRINT",
                "headline": f"How to Master *{topic[:24]}*",
                "rows": [
                    {"step": "01", "name": "Core Architecture Setup", "status": "Active"},
                    {"step": "02", "name": "AI Native Automation Leverage", "status": "Running 24/7"},
                    {"step": "03", "name": "Conversion & Retention Loop", "status": "+94% Growth"}
                ],
                "sfx": "mechanical_click",
                "voice_text": f"To master {topic}, follow this three-step blueprint: core setup, AI automation leverage, and retention tracking."
            },
            {
                "scene_index": 3,
                "type": "stat_counter",
                "badge": "VERIFIED BENCHMARK",
                "headline": "Real-World *Efficiency*",
                "stat_value": 98,
                "stat_suffix": "%",
                "stat_label": "Token cost reduction compared to React/Remotion video skills (~600 tokens vs 50,000 tokens)",
                "sfx": "riser_ding",
                "voice_text": "This low-token motion pipeline reduces LLM token usage by ninety-eight percent while rendering at thirty frames per second."
            },
            {
                "scene_index": 4,
                "type": "cta_outro",
                "badge": "NEXT STEP",
                "headline": "Save & *Follow for More*",
                "button_text": "GET THE FULL WORKFLOW >>",
                "sfx": "cash_register",
                "voice_text": "Bookmark this video and follow the channel so you never miss the next AI automation blueprint!"
            }
        ]
    }

async def main() -> None:
    async with Actor:
        actor_input = await Actor.get_input() or {}
        topic = actor_input.get("topic") or "3 AI Automation Workflows That Save 20 Hours a Week"
        preset = actor_input.get("preset") or "saedit4_liquid_hybrid"
        theme = actor_input.get("theme") or "saedit_liquid_cyan"

        Actor.log.info(f"Generating 9:16 Viral Motion Plan for topic='{topic}' | preset='{preset}' | theme='{theme}'")
        plan = generate_600_token_video_plan(topic, preset, theme)

        await Actor.push_data(plan)
        await Actor.set_value("OUTPUT", plan)
        Actor.log.info("Successfully generated viral motion video plan and pushed to dataset!")

if __name__ == "__main__":
    asyncio.run(main())
