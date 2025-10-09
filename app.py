import altair as alt
import pandas as pd
import streamlit as st

st.title("David's Job Application Dashboard")

df = pd.read_csv("2025 Job Search - Application Tracker.csv", index_col=0)

leads_df = df[["Company", "Position"]]


event_dfs = []
for status in [
    "Applied/Outreach",
    "Not Proceeding",
    "Recruiter Contact",
    "Phone Screen",
]:
    status_df = df[[status]].rename(columns={status: "date"})
    status_df["event"] = status
    event_dfs.append(status_df)

events_df = pd.concat(event_dfs).dropna()
events_df["date"] = pd.to_datetime(events_df["date"])
events_df = events_df.sort_values(by="date")

st.header("Application Activity")

# Heatmap
by_day_df = events_df.set_index("date")
by_day_df = by_day_df.resample("D").size().to_frame("event_count")

daily_events_chart = (
    alt.Chart(by_day_df.reset_index(), title="Daily Events")
    .mark_rect()
    .encode(
        alt.X("week(date):T", timeUnit="yearweek")
        .title("Week")
        .axis(
            # grid=True,
            ticks=True,
            tickCount="month",
            tickBand="extent",
            format="%b",
            labelAngle=0,
        ),
        alt.Y("day(date):O").title("Day of Week"),
        alt.Color("max(event_count)").scale(scheme="greens").title(None),
        tooltip=[
            alt.Tooltip("monthdate(date)", title="Date"),
            alt.Tooltip("max(event_count)", title="Event Count"),
        ],
    )
    .configure_view(step=20, strokeWidth=0)
    .configure_axis(domain=False)
)


st.altair_chart(daily_events_chart)

# Activity by week

by_week_df = events_df.set_index("date")
by_week_df = by_week_df.resample("W").size().to_frame("event_count")

by_week_chart = (
    alt.Chart(events_df, title="Events by Week")
    .mark_line(point=True)
    .encode(
        alt.X("week(date):T")
        .title("Date (Week)")
        .axis(
            # grid=True,
            ticks=True,
            tickCount="month",
            tickBand="extent",
            format="%b",
            labelAngle=0,
        ),
        alt.Y("count():Q").title("Count of Events"),
        tooltip=[
            alt.Tooltip("week(date)", title="Date (Week)"),
            alt.Tooltip("count()", title="Event Count"),
        ],
    )
)


st.altair_chart(by_week_chart)

# st.line_chart(by_week_df, width="stretch", y_label="Events")

# Data Tables

st.header("Leads")
st.dataframe(leads_df, width="stretch")

st.header("Events")
st.dataframe(events_df, width="stretch")
