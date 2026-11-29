"""KPI Cards module.

Renders commercial BI KPI Cards inspired by Metric.vn Enterprise Analytics.
Uses crisp inline SVG line icons inside tinted containers — zero Unicode emojis.
"""

from __future__ import annotations

from html import escape
from typing import Optional

import streamlit as st

_SVG_ICONS = {
    "revenue": (
        "#ECFDF3",
        "#027A48",
        "#A6F4C5",
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#027A48" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="6" width="20" height="12" rx="2"/><circle cx="12" cy="12" r="2.5"/><path d="M6 12h.01M18 12h.01"/></svg>',
    ),
    "sales": (
        "#EFF8FF",
        "#0B74E5",
        "#B2DDFF",
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#0B74E5" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><polyline points="3.27 6.96 12 12.01 20.73 6.96"/><line x1="12" y1="22.08" x2="12" y2="12"/></svg>',
    ),
    "products": (
        "#EEF4FF",
        "#3538CD",
        "#C7D7FE",
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#3538CD" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>',
    ),
    "shops": (
        "#FFF6ED",
        "#C4320A",
        "#FEDF89",
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#C4320A" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/></svg>',
    ),
    "quality": (
        "#F4F3FF",
        "#5925DC",
        "#D9D6FE",
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#5925DC" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><polyline points="9 12 11 14 15 10"/></svg>',
    ),
    "trend": (
        "#FEF3F2",
        "#D92D20",
        "#FECDCA",
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#F05A28" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/><polyline points="17 6 23 6 23 12"/></svg>',
    ),
}

_TREND_CORNER_SVG = (
    '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#98A2B3" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/></svg>'
)


def render_kpi_card(
    title: str,
    value: str,
    delta: Optional[str] = None,
    delta_positive: Optional[bool] = True,
    subtext: Optional[str] = None,
    icon: Optional[str] = None,
    icon_type: str = "sales",
    growth_pct: Optional[float] = None,
    growth_suffix: str = "so với kỳ trước",
) -> None:
    """Renders a commercial BI KPI card with SVG badge, WoW delta, and tabular value."""
    bg_tint, _, border_tint, svg_markup = _SVG_ICONS.get(icon_type, _SVG_ICONS["sales"])

    # Determine delta line
    delta_line_html = ""
    if growth_pct is not None:
        is_pos = growth_pct >= 0
        color = "#027A48" if is_pos else "#B42318"
        arrow = "&#9650;" if is_pos else "&#9660;"
        pct_txt = f"{abs(growth_pct):.1f}%".replace(".", ",")
        sign = "+" if is_pos else "-"
        delta_line_html = (
            f'<div style="font-size:11.5px;font-weight:600;color:{color};margin-top:2px;">'
            f'{arrow} {sign}{pct_txt} <span style="font-weight:400;color:#667085;">{escape(growth_suffix)}</span>'
            f'</div>'
        )
    elif delta:
        if delta_positive is None:
            color = "#475467"
            arrow = ""
        elif delta_positive:
            color = "#027A48"
            arrow = "&#9650; "
        else:
            color = "#B42318"
            arrow = "&#9660; "
        delta_line_html = (
            f'<div style="font-size:11.5px;font-weight:600;color:{color};margin-top:2px;">'
            f'{arrow}{escape(delta)}'
            f'</div>'
        )
    elif subtext:
        delta_line_html = (
            f'<div style="font-size:11.5px;font-weight:400;color:#667085;margin-top:2px;">'
            f'{escape(subtext)}'
            f'</div>'
        )

    extra_sub_html = ""
    if subtext and (growth_pct is not None or delta):
        extra_sub_html = (
            f'<div style="font-size:11px;color:#98A2B3;margin-top:4px;">{escape(subtext)}</div>'
        )

    card_html = f"""
    <div style="
        background:#FFFFFF;
        border:1px solid {border_tint};
        border-radius:10px;
        padding:14px 16px;
        box-shadow:0 1px 2px rgba(16,24,40,0.04);
        margin-bottom:8px;
        min-height:112px;
        display:flex;
        flex-direction:column;
        justify-content:space-between;
    ">
        <div style="display:flex;align-items:flex-start;justify-content:space-between;gap:10px;">
            <div style="display:flex;align-items:flex-start;gap:10px;">
                <div style="
                    width:34px;height:34px;min-width:34px;
                    border-radius:8px;background:{bg_tint};
                    display:flex;align-items:center;justify-content:center;
                ">{svg_markup}</div>
                <div>
                    <div style="font-size:12.5px;font-weight:600;color:#344054;line-height:1.3;">{escape(title)}</div>
                    {delta_line_html}
                </div>
            </div>
            <div style="width:24px;height:24px;border-radius:6px;background:#F9FAFB;display:flex;align-items:center;justify-content:center;">
                {_TREND_CORNER_SVG}
            </div>
        </div>
        <div style="margin-top:10px;">
            <div style="font-size:23px;font-weight:800;color:#101828;line-height:1.15;font-variant-numeric:tabular-nums;">
                {escape(value)}
            </div>
            {extra_sub_html}
        </div>
    </div>
    """
    st.markdown(card_html, unsafe_allow_html=True)
