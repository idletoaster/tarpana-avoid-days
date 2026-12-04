import calendar
import gc
import urllib.parse
import pandas as pd
import streamlit as st
from ics import Calendar, Event
from tornado.routing import PathMatches, Rule
from tornado.web import Application, RequestHandler
from panchang_core import TITHIS, NAKSHATRAS, get_location_details, find_restricted_dates

@st.cache_data(show_spinner=False)
def cached_location(place: str):
    return get_location_details(place)

def build_ics_string(rows: list, city_label: str) -> str:
    cal = Calendar()
    for row in rows:
        ev = Event()
        ev.name = f"🪔 Avoid Sesame Tarpana ({row['Restriction Reason']})"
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

# --- Custom Tornado Endpoint for Live Calendar Subscriptions ---
class IcsFeedHandler(RequestHandler):
    def get(self):
        city = self.get_argument("city", "Irvine, CA, USA")
        days = min(int(self.get_argument("days", "365")), 730)
        use_bday = self.get_argument("use_bday", "1") == "1"
        bday_month = int(self.get_argument("month", "1")) if use_bday else None
        bday_day = int(self.get_argument("day", "1")) if use_bday else None
        janma_nak = self.get_argument("nak", "None")
        janma_tithi = self.get_argument("tithi", "None")

        loc_data = cached_location(city)
        if not loc_data:
            self.set_status(400)
            self.write("Invalid city parameter")
            return

        _, rows = find_restricted_dates(
            loc_data=loc_data,
            lookahead_days=days,
            bday_month=bday_month,
            bday_day=bday_day,
            janma_nakshatra=janma_nak,
            janma_tithi=janma_tithi
        )
        ics_content = build_ics_string(rows, city)
        self.set_header("Content-Type", "text/calendar; charset=utf-8")
        self.set_header("Content-Disposition", 'inline; filename="tarpana_restricted.ics"')
        self.write(ics_content)

@st.cache_resource
def register_calendar_endpoint():
    for obj in gc.get_referrers(Application):
        if isinstance(obj, Application):
            obj.wildcard_router.rules.insert(0, Rule(PathMatches("/calendar.ics"), IcsFeedHandler))
            break
    return True

register_calendar_endpoint()

# --- Streamlit User Interface ---
st.set_page_config(page_title="Tarpana Restriction Calendar", page_icon="🪔", layout="wide")
st.title("🪔 Tarpana Restriction Date Finder (Drik Ganita)")
st.caption("Finds dates where sesame-seed Tarpana should be avoided (use plain water + akshatas instead).")

with st.sidebar:
    st.header("1. Location & Lookahead")
    city_input = st.text_input("Location (City, State, Country)", value="Irvine, CA, USA")
    period_label = st.selectbox("Forward Lookup Period", ["1 Month", "3 Months", "6 Months", "1 Year"], index=3)
    days_map = {"1 Month": 30, "3 Months": 90, "6 Months": 180, "1 Year": 365}

    st.header("2. Annual Birthday (Month & Day)")
    use_gregorian = st.checkbox("Include Annual Birthday", value=True)
    months = list(calendar.month_name)[1:]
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

    st.header("4. Your App Base URL")
    app_base_url = st.text_input(
        "Deployed App URL (for Calendar Sync link)",
        value="https://streamlit.app",
        help="Paste your live Streamlit URL here to generate your personal calendar subscription link."
    ).rstrip("/")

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

# Build personalized subscription URL for the current user
params = urllib.parse.urlencode({
    "city": city_input,
    "days": days_map[period_label],
    "use_bday": "1" if use_gregorian else "0",
    "month": selected_month_num,
    "day": selected_day,
    "nak": janma_nak,
    "tithi": janma_tithi,
})
personal_feed_url = f"{app_base_url}/calendar.ics?{params}"

with st.expander("📲 Live Auto-Sync Calendar Link (Google Calendar & iOS)", expanded=True):
    col_url, col_help = st.columns([4, 1])
    with col_url:
        st.write("Copy your personalized calendar feed URL:")
    with col_help:
        with st.popover("ℹ️ Sync Steps", use_container_width=True):
            st.markdown("### 📅 How to Auto-Sync Your Calendar")
            st.markdown("""
            **1. Copy your personal URL** from the box on the left.

            ---
            #### 🟦 Google Calendar (Web & Android/iPhone App)
            1. Open [https://google.com](https://google.com) on a computer or mobile browser (Desktop mode).
            2. On the left panel, find **Other calendars** and click the **`+`** icon.
            3. Select **From URL**.
            4. Paste your personal link and click **Add calendar**.
            5. *(Optional)* Click the three dots next to the new calendar → **Settings** to rename it or set default notifications.

            ---
            #### 🍎 Apple Calendar (iPhone & iPad)
            1. Open the **Calendar** app on your iPhone/iPad.
            2. Tap **Calendars** at the bottom center of the screen.
            3. Tap **Add Calendar** (bottom left) → **Add Subscription Calendar**.
            4. Paste your personal link and tap **Subscribe**.
            5. Set **Auto-Refresh** to **Every Day** or **Every Week**, then tap **Add**.

            ---
            💡 *Tip: Any changes you make in the sidebar (city, birthday, lookahead) update the URL above automatically—copy the new link whenever you change settings.*
            """)

    st.code(personal_feed_url, language="text")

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
        st.download_button(
            "📅 Download One-Time Calendar (.ics)",
            build_ics_string(rows, city_input).encode("utf-8"),
            file_name=f"tarpana_restricted_{city_input.split(',')[0].strip()}.ics",
            mime="text/calendar"
        )
else:
    st.success("No restricted dates found in this window!")
