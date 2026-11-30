# Short Video Maker: Text-to-MP4 for TikTok, Reels & Shorts

Turn a few lines of text into a **ready-to-post 9:16 MP4** with animated text cards: a hook, a numbered list, a counting statistic and a call to action. No design tools, no API keys, no prompt engineering.

![Sample output](https://raw.githubusercontent.com/maiquangtienbk-oss/tiktok-viral-motion-mcp/main/docs/sample.gif)

## What you get

- **MP4, 720×1280, 30 fps, H.264**: uploads straight to TikTok, Instagram Reels and YouTube Shorts
- **4 scene types**: `hook`, `list`, `stat` (the number counts up), `cta` (pulsing button)
- **5 colour themes**: midnight cyan, warm amber, editorial cream, commerce red, mono black
- **Highlight words** by wrapping them in `*asterisks*`
- **Vietnamese and other Latin-script languages** render correctly (Be Vietnam Pro font, all diacritics)
- A **preview contact sheet** (JPG) of every scene, so you can check the video without downloading it

![Scenes](https://raw.githubusercontent.com/maiquangtienbk-oss/tiktok-viral-motion-mcp/main/docs/preview.jpg)

![Vietnamese example](https://raw.githubusercontent.com/maiquangtienbk-oss/tiktok-viral-motion-mcp/main/docs/preview-vi.jpg)

## Who it is for

- Online sellers and affiliates who post product tips every day
- Agencies producing many short text videos for clients
- Automations (n8n, Make, Zapier, AI agents) that need to turn generated text into a video

## Input

```json
{
  "theme": "commerce_red",
  "secondsPerScene": 3,
  "scenes": [
    { "type": "hook", "badge": "For online sellers", "headline": "Are you *losing money* on every order?", "subtext": "3 platform fees most sellers miss" },
    { "type": "list", "headline": "Check these *today*", "items": ["Fixed and payment fees", "Voucher programs", "Returns after 7 days"] },
    { "type": "stat", "headline": "Orders with a loss", "value": 37, "suffix": "%", "label": "in last month's export" },
    { "type": "cta", "headline": "Get a *free audit*", "subtext": "Send your order export", "button": "Message us" }
  ]
}
```

| Scene | Fields |
|---|---|
| `hook` | `headline` (required), `badge`, `subtext` |
| `list` | `headline` (required), `items` (up to 5) |
| `stat` | `headline` (required), `value` (number), `prefix`, `suffix`, `label` |
| `cta` | `headline` (required), `subtext`, `button` |

Up to 12 scenes per video, 2 to 10 seconds each.

**No scenes?** Give a `topic` instead and the Actor builds a plain 3-scene outline (hook, 3 steps, call to action). It does not invent facts or numbers, so for real content write your own scenes, or let your AI assistant write them in the format above.

## Output

The video and the preview are saved in the run's key-value store as `video.mp4` and `preview.jpg`. The dataset gets one item:

```json
{
  "videoUrl": "https://api.apify.com/v2/key-value-stores/<id>/records/video.mp4",
  "previewUrl": "https://api.apify.com/v2/key-value-stores/<id>/records/preview.jpg",
  "duration_seconds": 12.0,
  "width": 720, "height": 1280, "fps": 30,
  "scenes": 4,
  "theme": "commerce_red"
}
```

## Use it from AI agents and automations

- **Claude, Cursor and other MCP clients**: every Apify Actor is available as a tool through the [Apify MCP server](https://mcp.apify.com). Ask your assistant to write the scenes and call this Actor.
- **n8n / Make / Zapier**: use the Apify integration, call the Actor with your scenes, then post `videoUrl` wherever you need it.
- **API**: `POST https://api.apify.com/v2/acts/tienmq~tiktok-viral-motion-mcp/run-sync-get-dataset-items` with the input above.

## Limits

- Text and shapes only: no stock footage, voice-over or music. Add audio in your editor or in the TikTok app.
- Latin-script languages only (English, Vietnamese, Spanish, Indonesian…). CJK, Thai and Arabic are not supported yet.

## Pricing

Pay per video: you are charged once for each video rendered successfully. A failed run (invalid input) is not charged.

## Run it locally

```bash
pip install pillow numpy imageio-ffmpeg
python -c "import renderer; renderer.render_video(renderer.scenes_from_topic('My topic'), 'midnight_cyan', 'out.mp4')"
```

Font: [Be Vietnam Pro](https://github.com/bettergui/BeVietnamPro), SIL Open Font License (see `fonts/OFL.txt`).
