# Profile asset generator

Rebuilds `README.md` and everything in `assets/` from `profile.json`.

**Easiest:** with `.github/workflows/build-profile.yml` in the repo, just edit `tools/profile.json` on github.com and commit. GitHub Actions rebuilds and commits `README.md` and `assets/` within about a minute.

**On your own computer:**

```bash
pip install fonttools brotli
python3 tools/build_assets.py
```

**New finding?** Add it to `findings` in `profile.json` (`severity` is `HIGH` or `MEDIUM`, `url` is `null` for a private report), re-run, and commit `README.md` and `assets/`. Counts, the radar, the bar chart and the stats strip all update on their own.

Each SVG embeds only the glyphs it uses, so edit `profile.json` and re-run rather than editing the SVGs by hand.

Credits: JetBrains Mono and Space Grotesk (SIL OFL 1.1, licences in `fonts/`), Lucide icons (ISC, `icons/`), Simple Icons brand marks (CC0, `brand_paths.json`).
