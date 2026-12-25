import pandas as pd
import plotly.graph_objects as go

STRATEGY_LABELS = {
    "habit": "Always 6 am",
    "city_rule": "Usual cleanest hour",
    "forecast": "Forecast's pick",
    "best_possible": "Best possible",
}


def comparison_chart(results: pd.DataFrame) -> go.Figure:
    averages = results.groupby("strategy")["pm25"].mean()
    order = [s for s in STRATEGY_LABELS if s in averages.index]
    values = [averages[s] for s in order]

    fig = go.Figure(
        go.Bar(
            x=values,
            y=[STRATEGY_LABELS[s] for s in order],
            orientation="h",
            width=0.5,
            marker=dict(color="#257de0", cornerradius=4),
            text=[f"{v:.0f}" for v in values],
            textposition="outside",
            hovertemplate="%{y}: %{x:.1f} µg/m³<extra></extra>",
        )
    )
    fig.update_xaxes(title="Average PM2.5 (µg/m³)", range=[0, max(values) * 1.12])
    fig.update_yaxes(autorange="reversed")
    fig.update_layout(height=80 + 50 * len(order), margin=dict(l=0, r=0, t=10, b=0))
    return fig
