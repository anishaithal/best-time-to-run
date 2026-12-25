import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

sys.path.append(str(Path(__file__).resolve().parent.parent / "src"))

from analysis.charts import STRATEGY_LABELS, comparison_chart
from analysis.strategies import compare_strategies
from config import CITIES
from db import queries
from db.load import data_version, load_all, needs_reload

BLUE = "#257de0"
FLAG_COLORS = {"valid": BLUE, "missing": "#c9c9c9", "outlier": "#f47230"}
DAILY_LIMIT = 60
MIN_FORECAST_DAYS = 14


@st.cache_resource(max_entries=1, show_spinner="Loading data")
def prepare_database(version):
    if needs_reload():
        load_all()


@st.cache_data(max_entries=6)
def get_results(city, version):
    return compare_strategies(queries.running_hours(city), queries.day_ahead_forecasts(city))


def hour_label(hour):
    hour = int(hour)
    return f"{hour % 12 or 12} {'am' if hour < 12 else 'pm'}"


def hourly_line(df, column):
    df = df.dropna(subset=[column])
    low = df.loc[df[column].idxmin()]
    fig = go.Figure()
    fig.add_scatter(
        x=df["local_hour"],
        y=df[column],
        mode="lines",
        line=dict(color=BLUE, width=2),
        customdata=[hour_label(h) for h in df["local_hour"]],
        hovertemplate="%{customdata}: %{y:.0f} µg/m³<extra></extra>",
    )
    marks = {6: "6 am"}
    marks[int(low["local_hour"])] = "cleanest"
    for hour, text in marks.items():
        row = df[df["local_hour"] == hour]
        if row.empty:
            continue
        value = row[column].iloc[0]
        fig.add_scatter(
            x=[hour],
            y=[value],
            mode="markers+text",
            marker=dict(color=BLUE, size=10, line=dict(color="white", width=2)),
            text=[f"{text}: {value:.0f}"],
            textposition="bottom center" if text == "cleanest" else "top left",
            hoverinfo="skip",
        )
    ticks = list(range(5, 22, 2))
    fig.update_xaxes(tickvals=ticks, ticktext=[hour_label(h) for h in ticks], range=[4.3, 21.5], showgrid=False)
    fig.update_yaxes(title="PM2.5 (µg/m³)", range=[0, df[column].max() * 1.2])
    fig.update_layout(height=320, margin=dict(l=0, r=0, t=10, b=0), showlegend=False)
    return fig


def show_outlook(city):
    df = queries.next_day_outlook(city)
    if df.empty:
        st.info("No forecast saved yet.")
        return
    day = pd.Timestamp(df["local_date"].iloc[0])
    low = df.loc[df["forecast_pm25"].idxmin()]
    at_six = df.loc[df["local_hour"] == 6, "forecast_pm25"].iloc[0]

    st.subheader(f"Forecast for {day:%A, %d %B}")
    left, middle, right = st.columns(3)
    left.metric("Cleanest hour", hour_label(low["local_hour"]))
    middle.metric("PM2.5 at that hour", f"{low['forecast_pm25']:.0f} µg/m³")
    right.metric("PM2.5 at 6 am", f"{at_six:.0f} µg/m³")
    if low["forecast_pm25"] > DAILY_LIMIT:
        st.warning(
            f"No good hour: even the cleanest one is above {DAILY_LIMIT} µg/m³, "
            "India's 24-hour limit for PM2.5."
        )
    st.plotly_chart(hourly_line(df, "forecast_pm25"), width="stretch", key="outlook", alt=f"Forecast PM2.5 by hour, lowest at {hour_label(low['local_hour'])}")


def show_comparison(city, version):
    st.subheader("Which strategy breathes the least pollution?")
    results = get_results(city, version)
    if results.empty:
        st.info("Not enough readings yet.")
        return

    main = results[results["strategy"] != "forecast"]
    averages = main.groupby("strategy")["pm25"].mean()
    change = 100 * (averages["city_rule"] / averages["habit"] - 1)
    direction = "less" if change < 0 else "more"
    st.write(
        f"In {city}, running at the usual cleanest hour means breathing air with "
        f"**{abs(change):.0f}% {direction} PM2.5** than running at 6 am."
    )
    st.plotly_chart(comparison_chart(main), width="stretch", key="comparison", alt=describe(averages))
    st.caption(
        f"Sensor readings from {main['local_date'].nunique()} days. The usual cleanest hour comes from the "
        "30 days before each run. Best possible is only known afterwards."
    )

    forecast_days = results.loc[results["strategy"] == "forecast", "local_date"]
    if len(forecast_days) < MIN_FORECAST_DAYS:
        st.info(f"Testing the forecast: {len(forecast_days)} of {MIN_FORECAST_DAYS} days collected so far.")
        return
    st.markdown("**Is checking the forecast worth it?**")
    same_days = results[results["local_date"].isin(forecast_days)]
    st.plotly_chart(
        comparison_chart(same_days),
        width="stretch",
        key="forecast_test",
        alt=describe(same_days.groupby("strategy")["pm25"].mean()),
    )
    st.caption(f"All strategies on the same {len(forecast_days)} days.")


def describe(averages):
    parts = [f"{STRATEGY_LABELS[s]} {v:.0f}" for s, v in averages.items()]
    return "Average PM2.5 by strategy: " + ", ".join(parts)


def show_typical_day(city):
    st.subheader("A typical day")
    season = st.selectbox("Season", list(queries.SEASONS))
    df = queries.typical_day(city, season)
    st.plotly_chart(hourly_line(df, "pm25"), width="stretch", key="typical", alt=f"Typical PM2.5 by hour in {city}, {season}")
    st.caption(f"Median sensor reading for each hour, from up to {df['days'].max()} days.")


def show_forecast_status(city):
    st.subheader("Forecast tracking")
    status = queries.forecast_status(city)
    left, middle, right = st.columns(3)
    left.metric("Hours checked", status.get("matched", 0))
    middle.metric("Waiting for readings", status.get("pending", 0))
    right.metric("No reading available", status.get("missing", 0))


def show_quality(city):
    st.subheader("Data quality")
    df = queries.monthly_quality(city)
    fig = go.Figure()
    for flag, color in FLAG_COLORS.items():
        part = df[df["quality_flag"] == flag]
        fig.add_bar(
            x=part["month"],
            y=part["hours"],
            name=flag,
            marker=dict(color=color, line=dict(color="white", width=1)),
            hovertemplate="%{x|%b %Y}: %{y} hours<extra>" + flag + "</extra>",
        )
    fig.update_layout(
        barmode="stack",
        height=300,
        margin=dict(l=0, r=0, t=10, b=0),
        legend=dict(orientation="h", y=1.15, traceorder="normal"),
    )
    fig.update_xaxes(dtick="M1", tickformat="%b", showgrid=False)
    fig.update_yaxes(title="Station hours")
    st.plotly_chart(fig, width="stretch", key="quality", alt="Valid, missing and outlier station hours per month")
    st.dataframe(
        queries.station_quality(city),
        hide_index=True,
        width="stretch",
        column_config={"valid_pct": st.column_config.NumberColumn("valid %", format="%.1f")},
    )


st.set_page_config(page_title="Best time to run", page_icon="🏃")
version = data_version()
prepare_database(version)

st.title("Best time to run")
st.write("When is the air cleanest for a one-hour run, and is checking the forecast worth it?")
city = st.segmented_control("City", list(CITIES), default="Bengaluru", required=True)

show_outlook(city)
show_comparison(city, version)
show_typical_day(city)
show_forecast_status(city)
show_quality(city)

st.caption(
    f"Latest reading: {queries.last_reading():%d %b %Y, %H:%M} IST. "
    "Sensor data from OpenAQ, forecasts from Open-Meteo (CAMS). "
    "This compares pollution levels and isn't health advice."
)
