from __future__ import annotations

import plotly.graph_objects as go


def build_price_comparison_chart(
    *,
    current_price: float | None,
    fair_value: float | None,
    margin_of_safety_price: float | None,
) -> go.Figure:
    labels: list[str] = []
    values: list[float] = []
    colors: list[str] = []

    for label, value, color in [
        ('Current Price', current_price, '#8B97A8'),
        ('Fair Value', fair_value, '#00D4AA'),
        ('MOS Price', margin_of_safety_price, '#F5A623'),
    ]:
        if value is not None:
            labels.append(label)
            values.append(value)
            colors.append(color)

    figure = go.Figure(
        data=[go.Bar(x=values, y=labels, orientation='h', marker_color=colors, text=values, textposition='outside')]
    )
    figure.update_layout(
        template='plotly_dark',
        title='Price vs Intrinsic Value',
        xaxis_title='Price',
        yaxis_title='',
        height=320,
        margin=dict(l=20, r=20, t=50, b=20),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color='#E8ECF1'),
        title_font=dict(size=18),
        xaxis=dict(gridcolor='rgba(30,42,58,0.5)'),
        yaxis=dict(gridcolor='rgba(0,0,0,0)'),
    )
    return figure


def build_growth_pillars_chart(pillars: dict) -> go.Figure:
    figure = go.Figure()
    periods = ['1Y', '3Y', '5Y', '10Y']
    period_keys = [1, 3, 5, 10]
    colors = {
        'eps': '#00D4AA',
        'revenue': '#4F83FF',
        'equity': '#D4A843',
        'fcf': '#F5A623',
    }

    for field in ['eps', 'revenue', 'equity', 'fcf']:
        values = []
        for period in period_keys:
            value = pillars.get(field, {}).get(period, {}).get('value')
            values.append(round(value * 100, 2) if value is not None else None)
        figure.add_trace(
            go.Bar(name=field.upper(), x=periods, y=values, marker_color=colors[field])
        )

    figure.update_layout(
        barmode='group',
        template='plotly_dark',
        title='Rule #1 Growth Dashboard',
        yaxis_title='Growth %',
        height=360,
        margin=dict(l=20, r=20, t=50, b=20),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color='#E8ECF1'),
        title_font=dict(size=18),
        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1),
        xaxis=dict(gridcolor='rgba(0,0,0,0)'),
        yaxis=dict(gridcolor='rgba(30,42,58,0.5)'),
    )
    return figure
