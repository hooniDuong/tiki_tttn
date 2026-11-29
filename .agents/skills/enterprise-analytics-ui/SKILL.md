---
name: enterprise-analytics-ui
description: >-
  Enterprise e-commerce and business intelligence UI/UX design system for Streamlit
  and web analytics dashboards (modeled after commercial BI platforms such as Metric.vn).
  Use this skill whenever designing, refactoring, or auditing data analytics dashboards,
  KPI cards, filter bars, Plotly charts, or rich e-commerce ranking tables to ensure
  zero emoji clutter, crisp card hierarchy, tabular numerals, and high analytical density.
---

# Enterprise Analytics UI Skill

Use this skill to build commercial-grade E-Commerce & Market Intelligence dashboards in Python/Streamlit that look like production SaaS platforms rather than basic prototypes.

## Core Design Rules (Non-Negotiable)

1. **Zero Emoji Clutter**:
   - NEVER place Unicode emojis (`📊`, `🛒`, `🏆`, `🔥`, `📈`, `🍩`, `🤖`, `🛡️`, `⭐`) in sidebar navigation, page headers, section titles, tab labels, buttons, KPI titles, or table headers.
   - Communicate hierarchy through **typography, 4px vertical accent bars, semantic pill badges, and clean monochrome/duotone inline SVG line icons** (strictly inside `32×32px` KPI icon boxes or empty states).
2. **Card-First Visual Containment**:
   - Canvas background MUST be cool light slate (`#F4F6F9`), while every analytical unit (Filter Panel, KPI Strip, Chart Block, Data Table) sits inside an elevated white card (`#FFFFFF`, `1px solid #EAECF0`, `border-radius: 12px`, subtle shadow `0 1px 3px rgba(16,24,40,0.04)`).
   - In Streamlit, ALWAYS wrap charts and widgets with `with st.container(border=True):` styled via CSS (`div[data-testid="stVerticalBlockBorderWrapper"]`) rather than unclosed HTML `<div>` tags.
3. **Structured Top Filter Panel**:
   - Place primary analytical controls in a structured **Top Filter Card** (2–4 column grid: Observation Period, Category, Metric Mode `Doanh số ước tính` vs `Lượt bán`, Search Keyword, and Quality Toggles like `Chỉ gian hàng chính hãng` / `Lọc sản phẩm bất thường`), mirrored cleanly with global session state so filters persist across all modules.
4. **Executive KPI Cards with Period-over-Period Context**:
   - Every KPI card displays:
     1. Soft-tinted `32×32px` SVG icon container + concise metric title (`12.5px`, `#475467`, weight `600`).
     2. Period-over-period delta badge (`▲ +24,5% so với kỳ trước` in `#027A48` or `▼ -8,2% so với kỳ trước` in `#B42318`) or contextual subtitle.
     3. Prominent tabular value (`24px`, `#101828`, weight `800`, Vietnamese compact units: `nghìn`, `triệu`, `tỷ`).
5. **Chart Card Anatomy**:
   - Every chart card begins with `render_card_header(title, subtitle, right_badge)` featuring a `4px × 16px` vertical accent bar on the left.
   - Donut / market-share charts MUST include a concentration summary footer below the chart (e.g., *"Tỷ trọng Top 10 thương hiệu: **60,4%**, còn lại: **39,6%**"*).
   - Bar charts use rounded corners (`cornerradius=5`), direct value labels in compact Vietnamese units, muted dashed/solid gridlines (`#F2F4F7`), and clean hover tooltips.
6. **Rich E-Commerce Ranking Tables**:
   - Product, Shop, and Brand leaderboards use a lavender-slate table header (`#F4F5FA`, `#344054` semibold text), `tabular-nums` alignment for currency/volume columns, official store badges (`OFFICIAL`), inline delta indicators (`▲ +37%`), pagination controls, and one-click CSV export (`Tải về danh sách`).

## Reference Specifications

Read these reference documents when implementing or updating UI components:
- Design tokens, color palette, Vietnamese unit formatting, and SVG icons: [design-tokens.md](./references/design-tokens.md)
- Streamlit component patterns (Filter Panel, KPI Cards, Bordered Chart Cards, Rich HTML Tables): [component-patterns.md](./references/component-patterns.md)

## Verification Checklist

Before completing any UI work under this skill:
1. Grep `app.py`, `pages/*.py`, and `src/visualization/*.py` to confirm **zero decorative Unicode emojis** remain in visible UI labels.
2. Verify all database reads use `read_only=True` or cached resources (`@st.cache_resource` / `@st.cache_data`) so page switches complete in `< 200ms`.
3. Run automated rendering smoke tests across all pages (`streamlit.testing.v1.AppTest` or headless HTTP check) to guarantee zero runtime exceptions.
