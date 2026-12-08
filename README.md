# VoiceCalc — $0 Hands-Free AI Voice, Dubbing & Video Cost Calculator

Static, zero-dependency cost calculator comparing **ElevenLabs, HeyGen, Synthesia, OpusClip, PlayHT, Submagic, and OpenAI TTS API**.

## 1. Deploy Free on Cloudflare Pages (5 Minutes)
1. Push this repo to a public GitHub repository (`voice-calc`):
   ```powershell
   git remote add origin https://github.com/<your-username>/voice-calc.git
   git push -u origin main
   ```
2. In [Cloudflare Dashboard](https://dash.cloudflare.com/) → **Workers & Pages** → **Create** → **Pages** → **Connect to Git**:
   - **Build command**: `python3 build.py`
   - **Build output directory**: `dist`
   - **Optional env var**: `SITE_URL=https://voice-cost.pages.dev`
   - **Optional env var**: `GOOGLE_SITE_VERIFICATION=<your-gsc-token>`
3. Enable **Cloudflare Web Analytics** (free, cookieless) and submit `https://voice-cost.pages.dev/sitemap.xml` in Google Search Console.

## 2. Wire Recurring Affiliate Links (1 File)
Update `data/affiliates.json` (set `"isAffiliate": true`) after joining:
- **ElevenLabs** (22% recurring 12 mo): `https://elevenlabs.io/affiliates`
- **HeyGen** (35% recurring): `https://www.heygen.com/affiliate`
- **Synthesia** (25% recurring): `https://www.synthesia.io/affiliates`
- **OpusClip** (25% recurring): `https://www.opus.pro/affiliate`
- **Submagic** (30% recurring): `https://www.submagic.co/affiliate`
