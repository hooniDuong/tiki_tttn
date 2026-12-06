"""Chart Factory module.

Generates commercial BI Plotly visualizations modeled after Metric.vn SaaS:
crisp typography, Vietnamese compact unit labels, rounded bars, clean hover cards,
and high-contrast categorical palettes.
"""

from __future__ import annotations

from typing import Any, List, Optional

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.utils.formatters import format_vn_compact

# Commercial BI Palette
PRIMARY_COLOR = "#0B74E5"
CORAL_COLOR = "#F26522"
SECONDARY_COLOR = "#06AED4"
ACCENT_COLOR = "#7F56D9"
SUCCESS_COLOR = "#12B76A"
WARNING_COLOR = "#F79009"
DANGER_COLOR = "#F04438"
NEUTRAL_DARK = "#101828"
TEXT_MUTED = "#475467"
GRID_COLOR = "#F2F4F7"
BG_COLOR = "#FFFFFF"

PALETTE = [
    "#7F56D9",  # Royal Violet
    "#F26522",  # Metric Coral Orange
    "#0B74E5",  # Tiki Intelligence Blue
    "#12B76A",  # Emerald
    "#F79009",  # Amber
    "#06AED4",  # Cyan
    "#EE46BC",  # Rose
    "#4E5BA6",  # Indigo
    "#E04F16",  # Terracotta
    "#0E9384",  # Teal
]

FONT_STACK = "Inter, -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, Arial, sans-serif"


def apply_enterprise_layout(
    fig: go.Figure,
    title: str = "",
    height: int = 400,
    show_legend: bool = True,
    x_title: str = "",
    y_title: str = "",
) -> go.Figure:
    """Applies standardized commercial BI styling to any Plotly figure."""
    has_title = bool(title and title.strip())
    fig.update_layout(
        title={
            "text": f"<b>{title}</b>" if has_title else "",
            "y": 0.97,
            "x": 0.0,
            "xanchor": "left",
            "yanchor": "top",
            "font": {"size": 13.5, "color": TEXT_MUTED, "family": FONT_STACK},
        },
        height=height,
        margin={"l": 16, "r": 24, "t": 36 if has_title else 12, "b": 32},
        paper_bgcolor=BG_COLOR,
        plot_bgcolor=BG_COLOR,
        font={"family": FONT_STACK, "color": TEXT_MUTED, "size": 12},
        showlegend=show_legend,
        legend={
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "right",
            "x": 1,
            "font": {"size": 11.5, "color": TEXT_MUTED},
        },
        hoverlabel={
            "bgcolor": "#101828",
            "bordercolor": "#101828",
            "font": {"size": 12, "family": FONT_STACK, "color": "#FFFFFF"},
        },
    )
    fig.update_xaxes(
        title_text=x_title,
        title_font={"size": 11.5, "color": "#667085"},
        tickfont={"size": 11.5, "color": "#475467"},
        showgrid=True,
        gridcolor=GRID_COLOR,
        zeroline=False,
        linecolor="#EAECF0",
    )
    fig.update_yaxes(
        title_text=y_title,
        title_font={"size": 11.5, "color": "#667085"},
        tickfont={"size": 11.5, "color": "#344054"},
        showgrid=True,
        gridcolor=GRID_COLOR,
        zeroline=False,
        linecolor="#EAECF0",
    )
    return fig


class ChartFactory:
    """Factory for standard interactive business intelligence charts."""

    @staticmethod
    def create_line_chart(
        df: pd.DataFrame,
        x_col: str,
        y_col: str,
        title: str = "",
        x_label: str = "",
        y_label: str = "",
        height: int = 360,
        is_currency: bool = False,
        color: str = PRIMARY_COLOR,
    ) -> go.Figure:
        """Creates a smooth area-accented line chart with direct point labels."""
        fig = go.Figure()
        labels = [format_vn_compact(v, is_currency=is_currency) for v in df[y_col]]
        r, g, b = (11, 116, 229) if color == PRIMARY_COLOR else (242, 101, 34)
        fig.add_trace(
            go.Scatter(
                x=df[x_col],
                y=df[y_col],
                customdata=labels,
                mode="lines+markers+text",
                text=labels,
                textposition="top center",
                textfont={"size": 11.5, "color": NEUTRAL_DARK, "weight": "bold"},
                line={"color": color, "width": 3, "shape": "spline", "smoothing": 0.6},
                fill="tozeroy",
                fillcolor=f"rgba({r},{g},{b},0.08)",
                marker={"size": 9, "color": color, "line": {"width": 2, "color": "#FFFFFF"}},
                name=y_label or y_col,
                cliponaxis=False,
                hovertemplate="<b>%{x}</b><br>Giá trị: %{customdata}<extra></extra>",
            )
        )
        fig = apply_enterprise_layout(
            fig, title=title, height=height, x_title=x_label, y_title=y_label, show_legend=False
        )
        fig.update_layout(margin={"l": 20, "r": 28, "t": 36 if title else 26, "b": 34})
        fig.update_xaxes(showgrid=False)
        return fig

    @staticmethod
    def create_horizontal_bar_chart(
        df: pd.DataFrame,
        x_col: str,
        y_col: str,
        title: str = "",
        x_label: str = "",
        y_label: str = "",
        height: int = 420,
        color_col: Optional[str] = None,
        bar_color: str = CORAL_COLOR,
        is_currency: bool = False,
    ) -> go.Figure:
        """Creates a Metric-style horizontal bar chart with rounded bars & compact VN labels."""
        sorted_df = df.sort_values(by=x_col, ascending=True).copy()
        text_vals = [format_vn_compact(v, is_currency=is_currency) for v in sorted_df[x_col]]

        fig = go.Figure(
            go.Bar(
                x=sorted_df[x_col],
                y=sorted_df[y_col],
                customdata=text_vals,
                orientation="h",
                marker={"color": bar_color, "cornerradius": 5},
                text=text_vals,
                textposition="auto",
                insidetextanchor="middle",
                textfont={"size": 11.5, "weight": "bold"},
                cliponaxis=False,
                hovertemplate="<b>%{y}</b><br>Quy mô: %{customdata} (%{x:,.0f})<extra></extra>",
            )
        )
        fig = apply_enterprise_layout(
            fig, title=title, height=height, x_title=x_label, y_title=y_label, show_legend=False
        )
        fig.update_yaxes(showgrid=False, automargin=True)
        fig.update_xaxes(showgrid=True, gridcolor=GRID_COLOR)
        return fig

    @staticmethod
    def create_vertical_bar_chart(
        df: pd.DataFrame,
        x_col: str,
        y_col: str,
        title: str = "",
        x_label: str = "",
        y_label: str = "",
        height: int = 360,
        bar_color: str = CORAL_COLOR,
        is_currency: bool = False,
    ) -> go.Figure:
        """Creates a Metric-style vertical column chart (ideal for Price Tiers & Brackets)."""
        text_vals = [format_vn_compact(v, is_currency=is_currency) for v in df[y_col]]
        fig = go.Figure(
            go.Bar(
                x=df[x_col],
                y=df[y_col],
                customdata=text_vals,
                marker={"color": bar_color, "cornerradius": 6},
                text=text_vals,
                textposition="auto",
                textfont={"size": 11.5, "weight": "bold"},
                cliponaxis=False,
                hovertemplate="<b>%{x}</b><br>Quy mô: %{customdata} (%{y:,.0f})<extra></extra>",
            )
        )
        fig = apply_enterprise_layout(
            fig, title=title, height=height, x_title=x_label, y_title=y_label, show_legend=False
        )
        fig.update_xaxes(showgrid=False)
        return fig

    @staticmethod
    def create_donut_chart(
        df: pd.DataFrame,
        names_col: str,
        values_col: str,
        title: str = "",
        height: int = 360,
        colors: Optional[List[str]] = None,
        is_currency: bool = False,
    ) -> go.Figure:
        """Creates a commercial BI Donut chart optimized for full-width cards with right-side legend."""
        plot_df = df[df[values_col] > 0].copy()
        if len(plot_df) > 9:
            top8 = plot_df.nlargest(8, values_col)
            rest_val = plot_df.drop(top8.index)[values_col].sum()
            if rest_val > 0:
                other_row = pd.DataFrame({names_col: ["Nhóm còn lại"], values_col: [rest_val]})
                plot_df = pd.concat([top8, other_row], ignore_index=True)

        compact_vals = [format_vn_compact(v, is_currency=is_currency) for v in plot_df[values_col]]
        fig = go.Figure(
            data=[
                go.Pie(
                    labels=plot_df[names_col],
                    values=plot_df[values_col],
                    customdata=compact_vals,
                    domain={"x": [0.0, 0.58]},
                    hole=0.56,
                    marker={"colors": colors or PALETTE, "line": {"color": "#FFFFFF", "width": 2}},
                    textinfo="percent",
                    textposition="inside",
                    insidetextorientation="horizontal",
                    textfont={"size": 12, "color": "#FFFFFF", "weight": "bold"},
                    pull=[0.02 if i == 0 else 0 for i in range(len(plot_df))],
                    sort=False,
                    hovertemplate="<b>%{label}</b><br>Quy mô: %{customdata} (%{percent})<extra></extra>",
                )
            ]
        )
        has_title = bool(title and title.strip())
        fig.update_layout(
            title={
                "text": f"<b>{title}</b>" if has_title else "",
                "y": 0.97,
                "x": 0.0,
                "font": {"size": 13, "color": TEXT_MUTED, "family": FONT_STACK},
            },
            height=height,
            margin={"l": 16, "r": 24, "t": 34 if has_title else 14, "b": 18},
            showlegend=True,
            legend={
                "orientation": "v",
                "x": 0.62,
                "y": 0.5,
                "xanchor": "left",
                "yanchor": "middle",
                "font": {"size": 12.5, "color": "#344054"},
                "itemwidth": 30,
            },
            paper_bgcolor=BG_COLOR,
            font={"family": FONT_STACK},
            hoverlabel={"bgcolor": "#101828", "font": {"size": 12, "color": "#FFFFFF"}},
        )
        return fig

    @staticmethod
    def create_treemap(
        df: pd.DataFrame,
        path_cols: List[str],
        values_col: str,
        title: str = "",
        height: int = 420,
    ) -> go.Figure:
        """Creates an interactive treemap."""
        fig = px.treemap(
            df,
            path=path_cols,
            values=values_col,
            color=values_col,
            color_continuous_scale="Blues",
            title=title,
        )
        fig.update_layout(
            height=height,
            margin={"l": 8, "r": 8, "t": 34 if title else 10, "b": 8},
            paper_bgcolor=BG_COLOR,
            font={"family": FONT_STACK},
        )
        return fig

    @staticmethod
    def create_box_plot(
        df: pd.DataFrame,
        x_col: str,
        y_col: str,
        title: str = "",
        x_label: str = "",
        y_label: str = "",
        height: int = 420,
    ) -> go.Figure:
        """Creates a clean box plot to show price or rating distributions."""
        fig = px.box(
            df,
            x=x_col,
            y=y_col,
            color=x_col,
            color_discrete_sequence=PALETTE,
        )
        fig = apply_enterprise_layout(
            fig, title=title, height=height, x_title=x_label, y_title=y_label, show_legend=False
        )
        fig.update_xaxes(showgrid=False)
        return fig

    @staticmethod
    def create_scatter_plot(
        df: pd.DataFrame,
        x_col: str,
        y_col: str,
        color_col: Optional[str] = None,
        hover_name: Optional[str] = None,
        title: str = "",
        x_label: str = "",
        y_label: str = "",
        height: int = 420,
    ) -> go.Figure:
        """Creates an interactive scatter plot."""
        plot_df = df.copy()
        if color_col and color_col in plot_df.columns:
            plot_df[color_col] = plot_df[color_col].astype(str)
        fig = px.scatter(
            plot_df,
            x=x_col,
            y=y_col,
            color=color_col,
            hover_name=hover_name,
            color_discrete_sequence=PALETTE,
            opacity=0.78,
        )
        fig.update_traces(marker={"size": 7, "line": {"width": 0.5, "color": "#FFFFFF"}})
        return apply_enterprise_layout(
            fig, title=title, height=height, x_title=x_label, y_title=y_label, show_legend=bool(color_col)
        )

    @staticmethod
    def create_heatmap(
        df: pd.DataFrame,
        x_labels: List[str],
        y_labels: List[str],
        z_values: Any,
        title: str = "",
        height: int = 520,
        is_currency: bool = False,
    ) -> go.Figure:
        """Creates a multi-period category growth heatmap."""
        arr = np.asarray(z_values, dtype=float)
        text_matrix = [
            [format_vn_compact(val, is_currency=is_currency) for val in row]
            for row in arr
        ]
        fig = go.Figure(
            data=go.Heatmap(
                z=arr,
                x=x_labels,
                y=y_labels,
                colorscale=[
                    [0.0, "#F8FAFC"],
                    [0.2, "#E0F2FE"],
                    [0.5, "#7DD3FC"],
                    [0.8, "#0284C7"],
                    [1.0, "#0C4A6E"],
                ],
                hoverongaps=False,
                text=text_matrix,
                texttemplate="%{text}",
                textfont={"size": 11},
                showscale=True,
            )
        )
        fig = apply_enterprise_layout(fig, title=title, height=height, show_legend=False)
        fig.update_yaxes(automargin=True, showgrid=False)
        fig.update_xaxes(showgrid=False)
        return fig

    @staticmethod
    def create_bcg_matrix_chart(
        df: pd.DataFrame,
        x_col: str = "estimated_revenue",
        y_col: str = "revenue_growth_pct",
        size_col: str = "shop_count",
        color_col: str = "bcg_quadrant",
        label_col: str = "category",
        height: int = 490,
    ) -> go.Figure:
        """Improvement #3: Creates a 4-Quadrant BCG Opportunity Matrix (Market Scale vs WoW Growth %)."""
        plot_df = df.copy()
        plot_df[y_col] = plot_df[y_col].fillna(0.0)
        med_x = float(plot_df[x_col].median()) if not plot_df.empty else 0.0
        med_y = float(plot_df[y_col].median()) if not plot_df.empty else 0.0

        color_map = {
            "Ngôi sao (Quy mô lớn & Tăng nhanh)": "#12B76A",
            "Bò sữa (Quy mô lớn & Ổn định)": "#0B74E5",
            "Ngách Tiềm năng (Quy mô nhỏ & Tăng nhanh)": "#F26522",
            "Cần Tái cơ cấu (Quy mô nhỏ & Chậm)": "#98A2B3",
        }
        fig = px.scatter(
            plot_df,
            x=x_col,
            y=y_col,
            size=size_col,
            color=color_col,
            text=label_col,
            hover_name=label_col,
            color_discrete_map=color_map,
            size_max=38,
        )
        fig.update_traces(
            textposition="top center",
            textfont={"size": 11, "color": "#101828"},
            marker={"opacity": 0.85, "line": {"width": 1.5, "color": "#FFFFFF"}},
        )
        fig.add_vline(x=med_x, line_dash="dash", line_color="#98A2B3", annotation_text="Trung vị Doanh số", annotation_position="top right")
        fig.add_hline(y=med_y, line_dash="dash", line_color="#98A2B3", annotation_text="Trung vị Tăng trưởng", annotation_position="bottom right")
        return apply_enterprise_layout(
            fig,
            height=height,
            x_title="Quy mô Doanh số ước tính (VNĐ)",
            y_title="Tốc độ tăng trưởng Doanh số so với kỳ trước (%)",
            show_legend=True,
        )
