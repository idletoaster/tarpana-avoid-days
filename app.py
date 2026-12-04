import datetime
import pytz
import pandas as pd
import streamlit as st
import swisseph as swe
from geopy.geocoders import Nominatim
from timezonefinder import TimezoneFinder

# Set Sidereal Mode to Lahiri (Chitra Paksha), standard for Drik Panchang
swe.set_sid_mode(swe.SIDM_LAHIRI)

TITHIS = [
    "Shukla Pratipada", "Shukla Dwitiya", "Shukla Tritiya", "Shukla Chaturthi",
    "Shukla Panchami", "Shukla Shashthi", "Shukla Saptami", "Shukla Ashtami",
    "Shukla Navami", "Shukla Dashami", "Shukla Ekadashi", "Shukla Dwadashi",
    "Shukla Trayodashi", "Shukla Chaturdashi", "Purnima",
    "Krishna Pratipada", "Krishna Dwitiya", "Krishna Tritiya", "Krishna Chaturthi",
    "Krishna Panchami", "Krishna Shashthi", "Krishna Saptami", "Krishna Ashtami",
    "Krishna Navami", "Krishna Dashami", "Krishna Ekadashi", "Krishna Dwadashi",
    "Krishna Trayodashi", "Krishna Chaturdashi", "Amavasya"
]

NAKSHATRAS = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra",
    "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni", "Uttara Phalguni",
    "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha",
    "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta",
    "Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada", "Revati"
]

@st.cache_data(show_spinner=False)
def get_location_details(place_name: str):
    geolocator = Nominatim(user_agent="tarpana_panchang_checker")
    loc = geolocator.geocode(place_name)
    if not loc:
        return None
    tf = TimezoneFinder()
    tz_name = tf.timezone_at(lng=loc.longitude, lat=loc.latitude) or "UTC"
    return {
        "address": loc.address,
        "lat": loc.latitude,
        "lon": loc.longitude,
        "tz": tz_name
    }

def get_sunrise_jd(year: int, month: int, day: int, lat: float, lon: float, tz_str: str):
    local_tz = pytz.timezone(tz_str)
    midnight_local = local_tz.localize(datetime.datetime(year, month, day, 0, 0, 0))
    midnight_utc = midnight_local.astimezone(pytz.utc)
    jd_start = swe.julday(
        midnight_utc.year, midnight_utc.month, midnight_utc.day,
        midnight_utc.hour + midnight_utc.minute / 60.0
    )
    geopos = (lon, lat, 0.0)
    res, tret = swe.rise_trans(jd_start, swe.SUN, swe.CALC_RISE | swe.BIT_DISC_CENTER, geopos)
    return tret[0] if res == 0 else jd_start + 0.25

def get_panchang_at_jd(jd: float):
    flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL
    sun_lon = swe.calc_ut(jd, swe.SUN, flags)[0][0]
    moon_lon = swe.calc_ut(jd, swe.MOON, flags)[0][0]

    # Tithi: each is 12 degrees of Moon-Sun elongation
    diff = (moon_lon - sun_lon) % 360.0
    tithi_idx = int(diff // 12.0)  # 0 to 29
    tithi_num_in_paksha = (tithi_idx % 15) + 1  # 1 to 15

    # Nakshatra: each is 13 deg 20 min (360 / 27)
    nak_idx = int(moon_lon // (360.0 / 27.0))

    return {
        "tithi_name": TITHIS[tithi_idx],
        "tithi_num": tithi_num_in_paksha,
        "nakshatra": NAKSHATRAS[nak_idx]
    }

def check_restrictions(date_obj: datetime.date, panchang: dict, bday_month: int, bday_day: int):
    reasons = []
    weekday = date_obj.weekday()  # Monday=0 ... Friday=4, Saturday=5, Sunday=6

    # Rule 1: Sunday + Saptami (7th tithi)
    if weekday == 6 and panchang["tithi_num"] == 7:
        reasons.append("Sunday + Saptami Tithi")

    # Rule 2: Friday + Nanda Tithi (1st, 6th, 11th)
    if weekday == 4 and panchang["tithi_num"] in (1, 6, 11):
        reasons.append(f"Friday + Nanda Tithi ({panchang['tithi_name']})")

    # Rule 3: Sunday + Bharani, Krittika, or Magha
    if weekday == 6 and panchang["nakshatra"] in ("Bharani", "Krittika", "Magha"):
        reasons.append(f"Sunday + {panchang['nakshatra']} Nakshatra")

    # Rule 4: User's Birthday
    if date_obj.month == bday_month and date_obj.day == bday_day:
        reasons.append("Your Birthday")

    return reasons

# --- Streamlit UI ---
st.set_page_config(page_title="Tarpana Restriction Calendar", page_icon="🪔", layout="wide")
st.title("🪔 Tarpana Restriction Date Finder (Drik Ganita)")
st.caption("Identifies dates where sesame-seed Tarpana should be avoided for your selected city and lookahead window.")

with st.sidebar:
    st.header("Settings")
    city_input = st.text_input("Location (City, State, Country)", value="Irvine, CA, USA")
    period_label = st.selectbox(
        "Forward Lookup Period",
        options=["1 Month", "3 Months", "6 Months", "1 Year"],
        index=1
    )
    days_map = {"1 Month": 30, "3 Months": 90, "6 Months": 180, "1 Year": 365}
    lookahead_days = days_map[period_label]

    st.subheader("Personal Birthday Rule")
    bday = st.date_input("Select your Birthday (Year is ignored)", value=datetime.date(1990, 1, 1))

loc_data = get_location_details(city_input)

if not loc_data:
    st.error("Could not find that location. Try entering 'City, State, Country' (e.g., 'Irvine, CA, USA').")
    st.stop()

st.info(f"**Location:** {loc_data['address']} | **Timezone:** `{loc_data['tz']}`")

tz = pytz.timezone(loc_data["tz"])
today_local = datetime.datetime.now(tz).date()
restricted_rows = []

for offset in range(lookahead_days + 1):
    current_date = today_local + datetime.timedelta(days=offset)
    jd_sunrise = get_sunrise_jd(
        current_date.year, current_date.month, current_date.day,
        loc_data["lat"], loc_data["lon"], loc_data["tz"]
    )
    panchang = get_panchang_at_jd(jd_sunrise)
    reasons = check_restrictions(current_date, panchang, bday.month, bday.day)

    if reasons:
        restricted_rows.append({
            "Date": current_date.strftime("%Y-%m-%d"),
            "Month": current_date.strftime("%B %Y"),
            "Day": current_date.strftime("%A"),
            "Tithi (at Sunrise)": panchang["tithi_name"],
            "Nakshatra (at Sunrise)": panchang["nakshatra"],
            "Restriction Reason": " & ".join(reasons),
            "Verify on Drik Panchang": f"https://drikpanchang.com{current_date.strftime('%d/%m/%Y')}"
        })

st.subheader(f"Restricted Dates for Sesame Tarpana ({period_label} from {today_local})")
if restricted_rows:
    df = pd.DataFrame(restricted_rows)
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Verify on Drik Panchang": st.column_config.LinkColumn("Drik Panchang Link", display_text="Open Date ↗")
        }
    )
    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Download Dates as CSV", csv, f"tarpana_restricted_{city_input.split(',')[0]}.csv", "text/csv")
else:
    st.success("No restricted dates found in this period!")
