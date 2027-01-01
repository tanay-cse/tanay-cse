# AI Engineer on Guard — Design System & Documentation

Original visual identity and asset documentation for the `tanay-cse` GitHub profile README.

## 1. Creative Direction

**Concept:** *AI Engineer on Guard* — a calm, handcrafted 16-bit research station and intelligent-systems monitoring console.

- Retro pixel-art craft with crisp nearest-neighbor scaling.
- Restrained motion (subtle blinking LEDs, neural pulse propagation, cursor blink, breathing idle).
- High readability across both GitHub light and dark themes (selectable Markdown text for intro, philosophy, projects, missions, arsenal, and contact).
- Zero fabricated metrics, badge walls, embedded JavaScript, custom CSS, or unreliable third-party stats services.

## 2. Color Palette

| Role | Hex | Usage |
| :--- | :--- | :--- |
| Deep Background | `#0B1120` | Outer frame, recessed panels, terminal interiors |
| Secondary Background | `#111827` | Workstation wall, right identity panel, icon cards |
| Slate / Border | `#1E293B` / `#334155` | Structural bevels, monitor frames, dividers |
| Emerald Green | `#00E5A0` | Primary accent, shield emblem, active status LEDs, signal pulses |
| Muted Teal | `#14B8A6` | Secondary data signals, links, supporting highlights |
| Amber | `#FFB454` | Warm monitor accents, evaluation curves, secondary highlights |
| Primary Text | `#E6EDF3` | Titles and high-contrast terminal readouts |
| Secondary Text | `#8B949E` | Supporting labels, captions, night-sky contrast |

## 3. Asset Inventory

All assets live inside `assets/` and are generated deterministically by `scripts/generate_assets.py`:

| File | Output Size | Native Grid | Animation | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| `hero-animation.gif` | `1200 × 420` | `300 × 105` (4×) | 40 frames @ 180 ms (7.20 s loop) | Main workstation hero banner |
| `hero-static.png` | `1200 × 420` | `300 × 105` (4×) | Static PNG | Static fallback / reduced-motion alternative |
| `pixel-engineer.gif` | `144 × 144` | `48 × 48` (3×) | 24 frames @ 180 ms (4.32 s loop) | Compact avatar beside terminal intro |
| `project-nlp.png` | `192 × 192` | `48 × 48` (4×) | Static PNG | Icon for Punjabi Conversational AI |
| `project-backend.png` | `192 × 192` | `48 × 48` (4×) | Static PNG | Icon for ArenaHub |
| `project-genai.png` | `192 × 192` | `48 × 48` (4×) | Static PNG | Icon for AI Resume Analyser |
| `project-fintech.png` | `192 × 192` | `48 × 48` (4×) | Static PNG | Icon for SmartWallet |
| `footer-animation.gif` | `900 × 90` | `300 × 30` (3×) | 32 frames @ 180 ms (5.76 s loop) | Guard status footer bar |
| `github-contribution-snake-dark.svg` | `840 × 112` | Vector | Static fallback (replaced by Action) | Dark-mode activity slot |
| `github-contribution-snake-light.svg` | `840 × 112` | Vector | Static fallback (replaced by Action) | Light-mode activity slot |

All GIFs use a fixed master palette and delta-frame optimization (`disposal=1`, `optimize=True`) with `dither=NONE` for crisp pixel edges and compact file sizes.

## 4. Regenerating Assets Locally

Requirements: Python 3.10+ with `Pillow` and `numpy`.

```bash
py scripts/generate_assets.py
```

Running the script overwrites the generated assets in `assets/` deterministically.

## 5. GitHub Actions Contribution Workflow

Workflow: `.github/workflows/contribution-animation.yml`

- **Triggers:** Daily schedule (`02:00 UTC`) and manual `workflow_dispatch`.
- **Permissions:** Minimal (`contents: write`).
- **Action:** `Platane/snk/svg-only@v3` targeting `tanay-cse`.
- **Outputs:**
  - `assets/github-contribution-snake-light.svg`
  - `assets/github-contribution-snake-dark.svg`
- **Fallback behavior:** Static placeholder SVGs are committed so the README never shows broken images before the first workflow run or if a run fails.
- **No-op safety:** The commit step runs only when the generated SVGs actually change.
