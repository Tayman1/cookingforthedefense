# Cooking for the Defense website

Static recipe site, hosted free on GitHub Pages. No framework, no dependencies: Python 3 only.

## Add an episode (one step)

1. Put `content/episodes/<slug>.json` (copy the Episode 1 file and change it) and a 1200x675 JPG named in its `image` field in `content/episodes/`.
2. Run `python3 tools/build.py`, then commit and push.

The home page lists every episode, newest first. Measurements use tsp, tbsp and cups only. Mark estimated amounts with `*`.

## Layout

- `content/site.json`: show name, tagline, social links, `base_url` (the live address; change it when the custom domain goes live).
- `content/episodes/*.json`: one file per episode (recipe, steps, watch links).
- `tools/build.py`: writes `index.html`, `episodes/<slug>/index.html`, `404.html` and `sitemap.xml`.
- `assets/`: stylesheet and icon.

## Custom domain (when it's owned)

1. Add a file named `CNAME` at the repo root containing `cookingforthedefense.com`.
2. Set `base_url` in `content/site.json` to `https://cookingforthedefense.com`, rebuild, push.
3. At the domain registrar, add DNS records:
   - `A` records for `@`: 185.199.108.153, 185.199.109.153, 185.199.110.153, 185.199.111.153
   - `CNAME` for `www`: `tayman1.github.io`
4. In the repo's Settings > Pages, enter the domain and tick Enforce HTTPS once the certificate is ready.
