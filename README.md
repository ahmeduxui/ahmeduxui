<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="cards/hero-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="cards/hero-light.svg" />
    <img src="cards/hero-light.svg" alt="Ahmed Zourob — product designer" width="100%" />
  </picture>
</div>

<br />

<div align="center">
  <a href="https://ahmeduxui.figma.site"><picture><source media="(prefers-color-scheme: dark)" srcset="cards/link-portfolio-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="cards/link-portfolio-light.svg" /><img src="cards/link-portfolio-light.svg" alt="See the portfolio" width="32.5%" /></picture></a>
  <a href="https://github.com/ahmeduxui"><picture><source media="(prefers-color-scheme: dark)" srcset="cards/link-github-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="cards/link-github-light.svg" /><img src="cards/link-github-light.svg" alt="Explore open source" width="32.5%" /></picture></a>
  <a href="https://calendly.com/ahmeduxui/uxui-designer"><picture><source media="(prefers-color-scheme: dark)" srcset="cards/link-contact-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="cards/link-contact-light.svg" /><img src="cards/link-contact-light.svg" alt="Start a project" width="32.5%" /></picture></a>
</div>

<br />

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="cards/contributions-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="cards/contributions-light.svg" />
  <img src="cards/contributions-light.svg" alt="Contribution summary with monthly activity, streak, active days and busiest day" width="100%" />
</picture>

<br />

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="cards/repo-designxi-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="cards/repo-designxi-light.svg" />
  <img src="cards/repo-designxi-light.svg" alt="Featured repository: DesignXI" width="100%" />
</picture>

<br />

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="cards/repo-figma-drafts-organizer-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="cards/repo-figma-drafts-organizer-light.svg" />
  <img src="cards/repo-figma-drafts-organizer-light.svg" alt="Featured repository: figma-drafts-organizer" width="100%" />
</picture>

<br />

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="cards/graph-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="cards/graph-light.svg" />
  <img src="cards/graph-light.svg" alt="Ahmed Zourob's contribution graph" width="100%" />
</picture>

<br />

<div align="center">
  <sub>Designed with intention · built in public · <a href="https://ahmeduxui.figma.site">ahmeduxui.figma.site</a></sub>
</div>

## Updating the cards

The repository stores profile content in `data/profile.json` and the contribution calendar in `data/contributions.json`. The scheduled GitHub Action refreshes the contribution JSON daily, runs the single renderer, and commits changed cards. Each card is rendered in both light and dark variants; the `<picture>` elements above let GitHub choose the matching variant automatically.

```bash
python -m pip install fonttools brotli
python scripts/render_profile.py
STATIC=1 python scripts/render_profile.py
```

`STATIC=1` freezes the final frame for screenshots. The generated SVGs keep their CSS inline, use SVG/SMIL motion only, embed subsetted Manrope WOFF data URIs when `pyftsubset` is available, and disable motion under `prefers-reduced-motion`.
