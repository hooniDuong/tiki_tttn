# Design Tokens & Visual Standards

## 1. Color System

| Token | Hex | Usage |
| :--- | :--- | :--- |
| `--bg-canvas` | `#F4F6F9` | Main page canvas & app background |
| `--bg-surface` | `#FFFFFF` | Cards, filter panel, chart containers, table surface |
| `--bg-table-head` | `#F4F5FA` | Leaderboard table header background |
| `--border-subtle` | `#EAECF0` | Card borders, row dividers |
| `--border-hover` | `#D0D5DD` | Interactive card / input hover border |
| `--brand-primary` | `#0B74E5` | Primary actions, active nav indicator, primary bar series |
| `--brand-accent` | `#F05A28` | Secondary highlight bar series, `OFFICIAL` badge, active pill |
| `--text-primary` | `#101828` | Page titles, KPI values, bold product titles |
| `--text-secondary` | `#344054` | Section headers, table cells, active labels |
| `--text-muted` | `#667085` | Subtitles, axis labels, secondary metadata |
| `--text-caption` | `#98A2B3` | Footnotes, timestamps |
| `--up-fg` / `--up-bg` | `#027A48` / `#ECFDF3` | Positive growth (`▲ +18,4%`) |
| `--down-fg` / `--down-bg` | `#B42318` / `#FEF3F2` | Negative change (`▼ -6,2%`) |
| `--warn-fg` / `--warn-bg` | `#B54708` / `#FFFAEB` | Methodological / anomaly notice |

### Categorical Chart Palette (10-Color High-Contrast BI Sequence)
```python
BI_PALETTE = [
    "#0B74E5",  # Tiki Intelligence Blue
    "#F05A28",  # Metric Coral Orange
    "#7F56D9",  # Royal Violet
    "#12B76A",  # Emerald Green
    "#F79009",  # Amber Gold
    "#06AED4",  # Cyan Teal
    "#EE46BC",  # Magenta Rose
    "#4E5BA6",  # Indigo Slate
    "#E04F16",  # Deep Terracotta
    "#0E9384",  # Ocean Teal
]
```

## 2. Typography & Numerals

- **Font Stack**: `'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Arial, sans-serif` (never block rendering on external font CDNs).
- **Tabular Numerals**: Apply `font-variant-numeric: tabular-nums;` to all KPI numbers, prices, deltas, and table numeric columns.
- **Vietnamese Compact Units** (`format_vn_compact`):
  - `>= 1_000_000_000`: `X,XX tỷ` (e.g., `33,7 tỷ`)
  - `>= 1_000_000`: `X,X triệu` (e.g., `573,5 triệu`)
  - `>= 10_000`: `X,X nghìn` (e.g., `49,2 nghìn`)
  - `< 10_000`: `1.250` (dot thousand separator for VND/counts in Vietnamese style)

## 3. Inline SVG Line Icon Set (Monochrome / Soft Tint)

Use crisp `18×18` stroke SVGs (`stroke-width="1.8"`, `fill="none"`) inside `34×34px` rounded icon boxes:
- **Revenue / Currency**: Banknote / Trend-up SVG on `#ECFDF3` (`#027A48`)
- **Sales Volume / Cube**: Package 3D cube SVG on `#EFF8FF` (`#0B74E5`)
- **Products / Grid**: Layers / Tag SVG on `#EEF4FF` (`#3538CD`)
- **Merchants / Storefront**: Storefront SVG on `#FFF6ED` (`#C4320A`)
- **Quality / Shield**: Check-shield SVG on `#F4F3FF` (`#5925DC`)
