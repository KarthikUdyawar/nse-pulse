"""Streamlit dashboard for NSE Pulse."""

from __future__ import annotations

import os

import httpx
import pandas as pd
import plotly.express as px
import streamlit as st

API_BASE = os.getenv("API_BASE_URL", "http://localhost:8000")

st.set_page_config(
    page_title="NSE Pulse",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .block-container { padding-top: 1.5rem; }
    .metric-card { background: #1e1e2e; padding: 1rem; border-radius: 0.5rem; }
    </style>
    """,
    unsafe_allow_html=True,
)


def api_get(path: str, params: dict | None = None):
    try:
        with httpx.Client(timeout=15.0) as client:
            r = client.get(f"{API_BASE}{path}", params=params or {})
            r.raise_for_status()
            return r.json()
    except Exception as e:
        st.error(f"API error: {e}")
        return None


def api_post(path: str):
    try:
        with httpx.Client(timeout=60.0) as client:
            r = client.post(f"{API_BASE}{path}")
            r.raise_for_status()
            return r.json()
    except Exception as e:
        st.error(f"API error: {e}")
        return None


# Sidebar
st.sidebar.title("📈 NSE Pulse")
st.sidebar.caption("Local Market News Intelligence")
page = st.sidebar.radio(
    "Navigate",
    [
        "Market Overview",
        "News Explorer",
        "Company Intelligence",
        "Sector Intelligence",
        "Corporate Actions",
        "System Monitoring",
    ],
)

# ---------- Market Overview ----------
if page == "Market Overview":
    st.header("Market Overview")
    data = api_get("/insights/overview")
    if data:
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Today", data["total_today"])
        c2.metric("This Week", data["total_week"])
        c3.metric("Positive", data["positive"])
        c4.metric("Negative", data["negative"])
        c5.metric("Neutral", data["neutral"])

        col_a, col_b = st.columns([1, 1])
        with col_a:
            st.subheader("Most Mentioned Companies")
            if data["most_mentioned"]:
                df = pd.DataFrame(data["most_mentioned"])
                st.dataframe(df, use_container_width=True, hide_index=True)
            else:
                st.info("No company mentions yet.")

        with col_b:
            st.subheader("Sentiment Distribution")
            sent = {
                "Positive": data["positive"],
                "Negative": data["negative"],
                "Neutral": data["neutral"],
                "Uncertain": data.get("uncertain", 0),
            }
            fig = px.pie(names=list(sent.keys()), values=list(sent.values()), hole=0.4)
            st.plotly_chart(fig, use_container_width=True)

        st.subheader("Latest Announcements")
        for a in data.get("latest_articles", [])[:15]:
            sentiment = a.get("sentiment") or "—"
            category = a.get("category") or "—"
            st.markdown(
                f"**[{a['title']}]({a['link']})**  \n"
                f"`{category}` · `{sentiment}` · {a.get('published_at') or 'N/A'}"
            )
            if a.get("summary"):
                st.caption(a["summary"])
            st.divider()

        if data.get("latest_briefing"):
            st.subheader("Latest AI Market Briefing")
            st.write(data["latest_briefing"])

# ---------- News Explorer ----------
elif page == "News Explorer":
    st.header("News Explorer")
    col1, col2, col3, col4 = st.columns(4)
    q = col1.text_input("Search title")
    symbol = col2.text_input("NSE Symbol")
    category = col3.selectbox(
        "Category",
        [""]
        + [
            "Financial Results",
            "Corporate Actions",
            "Dividends",
            "Board Meetings",
            "Mergers and Acquisitions",
            "Fundraising",
            "Management Changes",
            "Insider Trading",
            "Shareholding Pattern",
            "Regulatory",
            "Legal",
            "Business Updates",
            "General Announcements",
        ],
    )
    sentiment = col4.selectbox("Sentiment", ["", "positive", "negative", "neutral", "uncertain"])

    params = {"limit": 50}
    if q:
        params["q"] = q
    if symbol:
        params["symbol"] = symbol
    if category:
        params["category"] = category
    if sentiment:
        params["sentiment"] = sentiment

    articles = api_get("/news", params) or []
    st.caption(f"{len(articles)} results")
    for a in articles:
        st.markdown(
            f"**[{a['title']}]({a['link']})**  \n"
            f"`{a.get('category') or '—'}` · `{a.get('sentiment') or '—'}` · "
            f"{a.get('published_at') or 'N/A'}"
        )
        if a.get("summary"):
            st.caption(a["summary"])
        st.divider()

# ---------- Company Intelligence ----------
elif page == "Company Intelligence":
    st.header("Company Intelligence")
    companies = api_get("/companies") or []
    symbols = [c["symbol"] for c in companies]
    selected = st.selectbox("Select Company", [""] + symbols)
    if selected:
        data = api_get(f"/companies/{selected}")
        if data:
            c = data["company"]
            st.subheader(f"{c['name']} ({c['symbol']})")
            st.write(f"Sector: **{c.get('sector') or 'N/A'}**")
            m1, m2, m3 = st.columns(3)
            m1.metric("Announcements", data["announcement_count"])
            m2.write("Sentiment")
            m2.json(data["sentiment_distribution"])
            m3.write("Categories")
            m3.json(data["category_distribution"])

            st.subheader("Announcement History")
            for a in data.get("articles", []):
                st.markdown(
                    f"**[{a['title']}]({a['link']})**  \n"
                    f"`{a.get('category') or '—'}` · `{a.get('sentiment') or '—'}`"
                )
                if a.get("summary"):
                    st.caption(a["summary"])
                st.divider()

# ---------- Sector Intelligence ----------
elif page == "Sector Intelligence":
    st.header("Sector Intelligence")
    sectors = api_get("/insights/sectors") or []
    if sectors:
        df = pd.DataFrame(
            [
                {
                    "Sector": s["sector"],
                    "Announcements": s["announcement_count"],
                    **{f"sent_{k}": v for k, v in s.get("sentiment_dist", {}).items()},
                }
                for s in sectors
            ]
        )
        st.dataframe(df, use_container_width=True, hide_index=True)
        fig = px.bar(df, x="Sector", y="Announcements", title="Announcements by Sector")
        st.plotly_chart(fig, use_container_width=True)

        for s in sectors:
            with st.expander(f"{s['sector']} ({s['announcement_count']})"):
                st.write("Top companies:")
                st.table(pd.DataFrame(s.get("top_companies", [])))
                st.write("Sentiment:", s.get("sentiment_dist"))
    else:
        st.info("No sector data yet. Collect and process announcements first.")

# ---------- Corporate Actions ----------
elif page == "Corporate Actions":
    st.header("Corporate Actions")
    cats = ["Dividends", "Corporate Actions", "Board Meetings", "Financial Results"]
    for cat in cats:
        st.subheader(cat)
        articles = api_get("/news", {"category": cat, "limit": 15}) or []
        if not articles:
            st.caption("No announcements in this category yet.")
        for a in articles:
            st.markdown(f"**[{a['title']}]({a['link']})** · `{a.get('sentiment') or '—'}`")
            if a.get("summary"):
                st.caption(a["summary"])
        st.divider()

# ---------- System Monitoring ----------
elif page == "System Monitoring":
    st.header("System Monitoring")
    status = api_get("/system/status")
    if status:
        c1, c2, c3 = st.columns(3)
        c1.metric("Pending AI", status["pending_ai"])
        c2.metric("Failed AI", status["failed_ai"])
        c3.metric("Ollama", "🟢 Available" if status["ollama_available"] else "🔴 Unavailable")

        st.subheader("RSS Feeds")
        feeds_df = pd.DataFrame(status["feeds"])
        st.dataframe(feeds_df, use_container_width=True, hide_index=True)

        if status.get("last_fetch_summary"):
            st.subheader("Last Fetch")
            st.json(status["last_fetch_summary"])

        if st.button("Process Pending Insights"):
            result = api_post("/insights/process-pending")
            if result:
                st.success(f"Processed {result.get('processed', 0)} articles")
                st.rerun()

        if st.button("Refresh Status"):
            st.rerun()
