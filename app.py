import calendar
import pandas as pd
import streamlit as st
from ics import Calendar, Event
from panchang_core import TITHIS, NAKSHATRAS, get_location_details, find_restricted_dates

@st.cache_data(show_spinner=False)
def cached_location(place: str):
    return get_location_details(place)

def build_ics_file(rows: list, city_label: str) -> str:
    cal = Calendar()
    for row in rows:
        ev = Event()
        ev.name = f"Avoid Sesame Tarpana ({row['Restriction Reason']})"
        ev.begin = row["Date"]
        ev.make_all_day()
        ev.description = (
            f"Location: {city_label}\n"
            f"Tithi: {row['Tithi (at Sunrise)']}\n"
            f"Nakshatra: {row['Nakshatra (at Sunrise)']}\n"
            f"Reason: {row['Restriction Reason']}\n"
            f"Note: Use plain water with akshatas instead of sesame seeds.\n"
            f"Verify: {row['Drik Panchang URL']}"
        )
        cal.events.add(ev)
    return cal.serialize()

st.set_page_config(page_title="Tarpana Restriction Calendar", page_icon="🪔", layout="wide")
st.title("🪔 Tarpana Restriction Date Finder (Drik Ganita)")
st.caption("Finds dates where sesame-seed Tarpana should be avoided (use plain water + akshatas instead).")

with st.sidebar:
    st.header("1. Location & Lookahead")
    city_input = st.text_input("Location (City, State, Country)", value="Irvine, CA, USA")
    period_label = st.selectbox("Forward Lookup Period", ["1 Month", "3 Months", "6 Months", "1 Year"], index=1)
    days_map = {"1 Month": 30, "3 Months": 90, "6 Months": 180, "1 Year": 365}

    st.header("2. Annual Birthday (Month & Day)")
    use_gregorian = st.checkbox("Include Annual Birthday", value=True)
    months = list(calendar.month_name)[1:]  # January .. December
    col_m, col_d = st.columns(2)
    with col_m:
        selected_month_name = st.selectbox("Birth Month", months, index=0, disabled=not use_gregorian)
    selected_month_num = months.index(selected_month_name) + 1
    max_days = 29 if selected_month_num == 2 else calendar.monthrange(2024, selected_month_num)[1]
    with col_d:
        selected_day = st.selectbox("Birth Day", list(range(1, max_days + 1)), index=0, disabled=not use_gregorian)

    st.header("3. Lunar Birthday (Optional)")
    janma_nak = st.selectbox("Janma Nakshatra", ["None"] + NAKSHATRAS, index=0)
    janma_tithi = st.selectbox("Janma Tithi", ["None"] + TITHIS, index=0)

loc_data = cached_location(city_input)
if not loc_data:
    st.error("Location not found. Try 'City, State, Country' (e.g., 'Irvine, CA, USA').")
    st.stop()

st.info(f"**Location:** {loc_data['address']} | **Timezone:** `{loc_data['tz']}`")

today_local, rows = find_restricted_dates(
    loc_data=loc_data,
    lookahead_days=days_map[period_label],
    bday_month=selected_month_num if use_gregorian else None,
    bday_day=selected_day if use_gregorian else None,
    janma_nakshatra=janma_nak,
    janma_tithi=janma_tithi
)

st.subheader(f"Restricted Dates ({period_label} starting {today_local})")

if rows:
    df = pd.DataFrame(rows)
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Drik Panchang URL": st.column_config.LinkColumn("Verify on Drik Panchang", display_text="Open Date ↗")
        }
    )

    col1, col2 = st.columns(2)
    with col1:
        st.download_button(
            "⬇️ Download CSV",
            df.to_csv(index=False).encode("utf-8"),
            file_name=f"tarpana_restricted_{city_input.split(',')[0].strip()}.csv",
            mime="text/csv"
        )
    with col2:
        ics_data = build_ics_file(rows, city_input)
        st.download_button(
            "📅 Download Calendar (.ics) for Google / Apple Cal",
            ics_data.encode("utf-8"),
            file_name=f"tarpana_restricted_{city_input.split(',')[0].strip()}.ics",
            mime="text/calendar"
        )
else:
    st.success("No restricted dates found in this window!")
