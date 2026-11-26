import streamlit as st
import pandas as pd
import plotly.express as px

# ---------------------------------------------------------------
# 1. PAGE SETUP 
# ---------------------------------------------------------------
st.set_page_config(page_title="Udemy Course Explorer", layout="wide")

# One fixed color per subject, so a subject keeps its color
# even when filters remove the others.
SUBJECT_COLORS = {
    "Web Development": "#0072B2",
    "Business Finance": "#E69F00",
    "Musical Instruments": "#009E73",
    "Graphic Design": "#CC79A7",
}
LEVEL_ORDER = ["Beginner Level", "Intermediate Level", "Expert Level", "All Levels"]


# ---------------------------------------------------------------
# 2. LOAD + CLEAN DATA  (cached: runs once, not on every click)
# ---------------------------------------------------------------
@st.cache_data
def load_data():
    df = pd.read_csv("udemy_courses.csv")
    df["published_timestamp"] = pd.to_datetime(df["published_timestamp"])
    df["year"] = df["published_timestamp"].dt.year
    df["type"] = df["is_paid"].map({True: "Paid", False: "Free"})
    return df


df = load_data()


# ---------------------------------------------------------------
# 3. SIDEBAR FILTERS
# ---------------------------------------------------------------
st.sidebar.header("Filters")

subjects = st.sidebar.multiselect(
    "Subject",
    options=sorted(df["subject"].unique()),
    default=sorted(df["subject"].unique()),
)

levels = st.sidebar.multiselect(
    "Level",
    options=LEVEL_ORDER,
    default=LEVEL_ORDER,
)

course_type = st.sidebar.radio("Course type", ["All", "Paid", "Free"])

min_price, max_price = st.sidebar.slider(
    "Price range ($)",
    min_value=int(df["price"].min()),
    max_value=int(df["price"].max()),
    value=(int(df["price"].min()), int(df["price"].max())),
)

# Apply every filter to build ONE filtered table.
# Everything below this point uses `filtered`, never `df`.
filtered = df[
    df["subject"].isin(subjects)
    & df["level"].isin(levels)
    & df["price"].between(min_price, max_price)
]
if course_type != "All":
    filtered = filtered[filtered["type"] == course_type]


# ---------------------------------------------------------------
# 4. HEADER
# ---------------------------------------------------------------
st.title("Udemy Course Explorer")

# Stop early if the filters leave nothing to show.
if filtered.empty:
    st.warning("No courses match these filters. Try widening them.")
    st.stop()


# ---------------------------------------------------------------
# 5. KPI CARDS
# ---------------------------------------------------------------
col1, col2, col3, col4 = st.columns(4)
col1.metric("Courses", f"{len(filtered):,}")
col2.metric("Total subscribers", f"{filtered['num_subscribers'].sum():,}")
col3.metric("Avg price (paid)", f"${filtered.loc[filtered['is_paid'], 'price'].mean():.0f}"
            if filtered["is_paid"].any() else "—")
col4.metric("Avg subscribers / course", f"{filtered['num_subscribers'].mean():,.0f}")

st.divider()


# ---------------------------------------------------------------
# 6. CHARTS  (two per row)
# ---------------------------------------------------------------
left, right = st.columns(2)

# Chart 1: total subscribers by subject (bar)
subs_by_subject = (
    filtered.groupby("subject")["num_subscribers"].sum()
    .reset_index()
    .sort_values("num_subscribers")
)
fig1 = px.bar(
    subs_by_subject, x="num_subscribers", y="subject", orientation="h",
    color="subject", color_discrete_map=SUBJECT_COLORS,
    title="Which subject attracts the most subscribers?",
    labels={"num_subscribers": "Subscribers", "subject": ""},
)
fig1.update_layout(showlegend=False)
left.plotly_chart(fig1, width="stretch")

# Chart 2: courses published per year (line)
per_year = filtered.groupby(["year", "subject"]).size().reset_index(name="courses")
fig2 = px.line(
    per_year, x="year", y="courses", color="subject", markers=True,
    color_discrete_map=SUBJECT_COLORS,
    title="How many courses were published each year?",
    labels={"year": "Year", "courses": "Courses", "subject": "Subject"},
)
right.plotly_chart(fig2, width="stretch")

left, right = st.columns(2)

# ---------------------------------------------------------------
# 7. TOP COURSES TABLE
# ---------------------------------------------------------------
st.subheader("Top 10 courses by subscribers")
top10 = filtered.nlargest(10, "num_subscribers")[
    ["course_title", "subject", "level", "price", "num_subscribers", "num_reviews"]
]
st.dataframe(top10, hide_index=True, width="stretch")
