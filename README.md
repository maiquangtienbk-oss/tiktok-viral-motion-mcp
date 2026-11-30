# 🎬 TikTok & Reels Viral Motion Studio — Universal MCP Server & Apify Actor (v3.0)

> **98% Lower Token Cost than React/Remotion Skills (~600 tokens per video vs. 50,000+ tokens)**
> Generate 30fps `720x1280` (9:16) viral motion graphics `.mp4` videos with procedural sound effects (SFX), synchronized TTS voiceover, and contact sheet previews in seconds.

---

## ✨ 8 Flagship Viral Formats Included

1. **`saedit4_liquid_hybrid`** — Talking-Head + Apple-style Liquid Glass Cards & Kinetic Typography
2. **`dan_koe_minimal_draw`** — Dan Koe Minimalist White-on-Black Vector Blueprint Drawing
3. **`history_parchment_sketch`** — Historical Map Battle & Stickman Ink-Pen Doodle Sketch
4. **`quiz_trivia_viral`** — Interactive 5-Second Quiz Countdown with Ticking SFX & Auto-Reveal
5. **`bar_chart_race_rank`** — Dynamic Bar Chart Race Animated Ranking Over Time
6. **`samotion_orbit_amber`** — 3D Orbiting App Ecosystem & Automated Workflow Showcase
7. **`editorial_minimal_story`** — High-Contrast Vermilion & Cream Magazine Editorial Storytelling
8. **`flash_sale_affiliate`** — High-Converting TikTok Shop / E-Commerce Flash Sale Promo

---

## 🔌 1. Use as an MCP Server (Claude Desktop / Cursor / Antigravity)

Add to your `claude_desktop_config.json` or `.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "tiktok-viral-motion": {
      "command": "python",
      "args": ["marketplace_dist/mcp_viral_motion_server.py"]
    }
  }
}
```

### Exposed MCP Tools:
- `render_viral_tiktok_video`: Renders a complete 9:16 `.mp4` video from a `topic`, `preset`, or custom `video_plan.json`.
- `list_flagship_video_presets`: Returns all 8 available viral formats and color themes.

---

## 💰 2. How to Publish & Monetize (Owner Quick-Start)

### A. Publish to Apify Store (80% Revenue Share — Pay-Per-Event)
1. Install Apify CLI: `npm install -g apify-cli`
2. Log in to your Apify account: `apify login`
3. Push Actor from workspace root:
   ```bash
   apify push
   ```
4. In Apify Console -> **Publication** -> Enable **Monetization (Pay Per Event)** and set **$0.20 per `video_rendered_mp4` event** (or **$19/month** rental).

### B. Sell as a Digital Download on Gumroad / Lemon Squeezy ($39 – $79)
Zip the engine + `.agent/skills/tiktok-viral-motion` folder + the 8 sample preview `.mp4` files in `static/motion_exports/` and upload directly to Gumroad or Lemon Squeezy as **"Universal AI Short-Form Motion Video Engine for Claude Code, Cursor & n8n"**.
