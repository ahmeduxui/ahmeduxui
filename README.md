<div align="center">
  <img src="cards/hero.svg" alt="Ahmed Zourob — product designer" width="100%" />
</div>

<br />

<div align="center">
  <a href="https://ahmeduxui.figma.site"><img src="cards/link-portfolio.svg" alt="See the portfolio" width="32.5%" /></a>
  <a href="https://github.com/ahmeduxui"><img src="cards/link-github.svg" alt="Explore open source" width="32.5%" /></a>
  <a href="https://calendly.com/ahmeduxui/uxui-designer"><img src="cards/link-contact.svg" alt="Start a project" width="32.5%" /></a>
</div>

<br />

<img src="cards/contributions.svg" alt="Contribution summary with monthly activity, streak, active days and busiest day" width="100%" />

<br />

<img src="cards/repo-designxi.svg" alt="Featured repository: DesignXI" width="100%" />

<br />

<img src="cards/repo-figma-drafts-organizer.svg" alt="Featured repository: figma-drafts-organizer" width="100%" />

<br />

<img src="cards/graph.svg" alt="Ahmed Zourob's contribution graph" width="100%" />

<br />

<div align="center">
  <sub>Designed with intention · built in public · <a href="https://ahmeduxui.figma.site">ahmeduxui.figma.site</a></sub>
</div>

## Updating the cards

The repository stores profile content in `data/profile.json` and the contribution calendar in `data/contributions.json`. The scheduled GitHub Action refreshes the contribution JSON daily, runs the single renderer, and commits changed cards.

```bash
python -m pip install fonttools brotli
python scripts/render_profile.py
STATIC=1 python scripts/render_profile.py
```

`STATIC=1` freezes the final frame for screenshots. The generated SVGs keep their CSS inline, use SVG/SMIL motion only, embed subsetted Manrope WOFF data URIs when `pyftsubset` is available, and disable motion under `prefers-reduced-motion`.
