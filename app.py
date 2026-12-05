import os
from datetime import date, timedelta

import streamlit as st
from dotenv import load_dotenv
from groq import Groq

# ---------- Setup ----------
load_dotenv()  # reads GROQ_API_KEY from the .env file

# Model name lives in one place. If Groq retires it, pick a current
# one from https://console.groq.com/docs/models and change it here.
MODEL = "openai/gpt-oss-20b"

st.set_page_config(page_title="Trip Planner Agent", page_icon="🧳")
st.title("🧳 Trip Planner Agent")
st.caption("Free AI trip planner: itinerary + cost estimate")

# On Streamlit Cloud the key comes from st.secrets; locally from .env
api_key = os.getenv("GROQ_API_KEY") or st.secrets.get("GROQ_API_KEY", None)
if not api_key:
    st.error("No GROQ_API_KEY found. Add it to your .env file and restart.")
    st.stop()

client = Groq(api_key=api_key)

# ---------- Input form ----------
with st.form("trip_form"):
    destination = st.text_input("Destination", placeholder="e.g. Goa, India")

    col1, col2 = st.columns(2)
    start_date = col1.date_input("Start date", value=date.today() + timedelta(days=30))
    days = col2.number_input("Number of days", min_value=1, max_value=14, value=3)

    col3, col4 = st.columns(2)
    budget = col3.number_input("Total budget", min_value=0, value=30000, step=1000)
    currency = col4.selectbox("Currency", ["INR", "USD", "EUR", "GBP"])

    travelers = st.number_input("Number of travelers", min_value=1, max_value=10, value=2)

    interests = st.multiselect(
        "Interests",
        ["Food", "Nature", "History", "Adventure", "Beaches",
         "Shopping", "Nightlife", "Culture", "Relaxation"],
        default=["Food", "Nature"],
    )

    submitted = st.form_submit_button("Plan my trip")

# ---------- Build the prompt ----------
def build_prompt():
    end_date = start_date + timedelta(days=int(days) - 1)
    return f"""Plan a trip with these details:
- Destination: {destination}
- Dates: {start_date} to {end_date} ({days} days)
- Travelers: {travelers}
- Total budget for the whole group: {budget} {currency}
- Interests: {", ".join(interests) if interests else "general sightseeing"}

Return the answer in markdown with exactly these sections:

## Overview
Two sentences about the trip.

## Day-by-Day Itinerary
For each day: a heading, then lines with a time, the place or activity,
and a short note. Keep days realistic (not too packed).

## Estimated Cost Breakdown
A markdown table with columns: Category | Estimate ({currency}) | Notes
Rows: Stay, Food, Local transport, Activities, Getting there (flights/train),
Total. Costs are for the whole group.

## Budget Check
State whether the total is within the budget of {budget} {currency}.

## Tips
Three short money-saving tips.

Rules: All costs are rough estimates from your general knowledge, not live
prices. Say so briefly. Do not invent exact hotel names with exact prices."""

SYSTEM_PROMPT = (
    "You are a practical, budget-conscious travel planner. "
    "Be concrete, honest about uncertainty, and never present estimates as live prices."
)

# ---------- Call the LLM ----------
if submitted:
    if not destination.strip():
        st.warning("Please enter a destination.")
    else:
        with st.spinner("Planning your trip..."):
            try:
                response = client.chat.completions.create(
                    model=MODEL,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": build_prompt()},
                    ],
                    temperature=0.6,
                )
                st.session_state["plan"] = response.choices[0].message.content
            except Exception as e:
                st.error(f"Something went wrong: {e}")

# Show the last plan (stays on screen when the page reruns)
if "plan" in st.session_state:
    st.markdown(st.session_state["plan"])
