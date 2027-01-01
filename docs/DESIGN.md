# AI Engineer on Guard — Design System & Documentation

Original visual identity and asset documentation for the `tanay-cse` GitHub profile README.

## 1. Creative Direction

**Concept:** *AI Engineer on Guard* — a unified, handcrafted 16-bit mission-control console and intelligent-systems monitoring station.

Inspired by modern GitHub README animation patterns (animated SVG typing headers, flowing circuit diagrams, tree visualizations, and GitHub-Action contribution snakes), the profile merges all sections into **one continuous console interface** with no harsh category dividers.

- **Animated SVGs (`<img>`):** Pure CSS `@keyframes` with zero `<script>`, razor-sharp at any DPI, and tiny file sizes.
- **Animated GIFs:** Crisp nearest-neighbor 16-bit pixel art using a fixed master palette and delta-frame optimization.
- **Selectable text:** Core identity, clickable repository links, and transmission channels remain native GitHub Flavored Markdown.
- **Grounded integrity:** Zero fabricated metrics, badge walls, embedded JS, custom CSS, or unreliable third-party stats endpoints.

## 2. Color Palette

| Role | Hex | Usage |
| :--- | :--- | :--- |
| Deep Background | `#0B1120` | Outer frame, recessed panels, terminal interiors |
| Secondary Background | `#111827` | Workstation wall, module panels, console frames |
| Slate / Border | `#1E293B` / `#334155` | Structural bevels, headers, crate frame |
| Emerald Green | `#00E5A0` | Primary accent, shield emblem, active rails, Slot A |
| Muted Teal | `#14B8A6` | Secondary signals, links, Slot B |
| Amber | `#FFB454` | Mission radar, hazard bay (R&D exploring), highlights |
| Primary Text | `#E6EDF3` | Titles and high-contrast readouts |
| Secondary Text | `#8B949E` | Supporting descriptions and subtle metadata |

## 3. Asset Inventory

All assets live in `assets/` and are generated deterministically by `scripts/generate_assets.py`:

| File | Output Size | Type | Purpose |
| :--- | :--- | :--- | :--- |
| `hero-animation.gif` | `1200 × 420` | GIF (40f @ 180 ms) | Main workstation hero banner |
| `hero-static.png` | `1200 × 420` | PNG | Static fallback / reduced-motion alternative |
| `terminal-typing.svg` | `1000 × 74` | Animated SVG | Cycling terminal status bar with blinking cursor |
| `pixel-engineer.gif` | `144 × 144` | GIF (delta-opt) | Compact avatar beside selectable terminal intro |
| `philosophy-diagram.svg` | `1000 × 218` | Animated SVG | `Understand → Experiment → Validate → Engineer` circuit pipeline |
| `projects-tree.svg` | `1000 × 576` | Animated SVG | Featured Projects animated tree diagram (4 public repos) |
| `missions-tree.svg` | `1000 × 382` | Animated SVG | Current Missions animated tree diagram (unlinked queue) |
| `arsenal-crate.svg` | `1000 × 416` | Animated SVG | Unified tactical weapon crate (Slot A/B/C + R&D Bay) |
| `footer-animation.gif` | `900 × 90` | GIF (32f @ 180 ms) | Guard status footer bar |
| `github-contribution-snake-dark.svg` | `840 × 112` | SVG (fallback/Action) | Dark-mode public contribution snake |
| `github-contribution-snake-light.svg` | `840 × 112` | SVG (fallback/Action) | Light-mode public contribution snake |
| `project-{nlp,backend,genai,fintech}.png` | `192 × 192` | PNG | Standalone pixel-art project icons |

## 4. Regenerating Assets Locally

Requirements: Python 3.10+ with `Pillow` and `numpy`.

```bash
py scripts/generate_assets.py
```

## 5. GitHub Actions Contribution Workflow

Workflow: `.github/workflows/contribution-animation.yml`

- **Triggers:** Daily schedule (`02:00 UTC`) and manual `workflow_dispatch`.
- **Permissions:** Minimal (`contents: write`).
- **Action:** `Platane/snk/svg-only@v3` targeting `tanay-cse`.
- **Fallback behavior:** Static placeholder SVGs are committed so no broken images appear before the first workflow run.
