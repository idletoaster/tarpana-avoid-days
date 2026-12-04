import datetime
import pytz
import swisseph as swe
from geopy.geocoders import Nominatim
from timezonefinder import TimezoneFinder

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

def get_location_details(place_name: str):
    geolocator = Nominatim(user_agent="tarpana_panchang_checker_v2")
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

    diff = (moon_lon - sun_lon) % 360.0
    tithi_idx = int(diff // 12.0)
    tithi_num_in_paksha = (tithi_idx % 15) + 1
    nak_idx = int(moon_lon // (360.0 / 27.0))

    return {
        "tithi_name": TITHIS[tithi_idx],
        "tithi_num": tithi_num_in_paksha,
        "nakshatra": NAKSHATRAS[nak_idx]
    }

def find_restricted_dates(
    loc_data: dict,
    lookahead_days: int,
    bday_month: int = None,
    bday_day: int = None,
    janma_nakshatra: str = "None",
    janma_tithi: str = "None"
):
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
        reasons = []
        weekday = current_date.weekday()

        # Standard Shastra Rules
        if weekday == 6 and panchang["tithi_num"] == 7:
            reasons.append("Sunday + Saptami Tithi")
        if weekday == 4 and panchang["tithi_num"] in (1, 6, 11):
            reasons.append(f"Friday + Nanda Tithi ({panchang['tithi_name']})")
        if weekday == 6 and panchang["nakshatra"] in ("Bharani", "Krittika", "Magha"):
            reasons.append(f"Sunday + {panchang['nakshatra']} Nakshatra")

        # Personal Birthday Rules (Gregorian & Lunar)
        if bday_month and bday_day and current_date.month == bday_month and current_date.day == bday_day:
            reasons.append("Gregorian Birthday")
        if janma_nakshatra != "None" and panchang["nakshatra"] == janma_nakshatra:
            reasons.append(f"Janma Nakshatra ({janma_nakshatra})")
        if janma_tithi != "None" and panchang["tithi_name"] == janma_tithi:
            reasons.append(f"Janma Tithi ({janma_tithi})")

        if reasons:
            restricted_rows.append({
                "Date": current_date.strftime("%Y-%m-%d"),
                "Month": current_date.strftime("%B %Y"),
                "Day": current_date.strftime("%A"),
                "Tithi (at Sunrise)": panchang["tithi_name"],
                "Nakshatra (at Sunrise)": panchang["nakshatra"],
                "Restriction Reason": " & ".join(reasons),
                "Drik Panchang URL": f"https://www.drikpanchang.com/panchang/day-panchang.html?date={current_date.strftime('%d/%m/%Y')}"
            })

    return today_local, restricted_rows
mport datetime
import pytz
import swisseph as swe
from geopy.geocoders import Nominatim
from timezonefinder import TimezoneFinder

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

def get_location_details(place_name: str):
    geolocator = Nominatim(user_agent="tarpana_panchang_checker_v2")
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

    diff = (moon_lon - sun_lon) % 360.0
    tithi_idx = int(diff // 12.0)
    tithi_num_in_paksha = (tithi_idx % 15) + 1
    nak_idx = int(moon_lon // (360.0 / 27.0))

    return {
        "tithi_name": TITHIS[tithi_idx],
        "tithi_num": tithi_num_in_paksha,
        "nakshatra": NAKSHATRAS[nak_idx]
    }

def find_restricted_dates(
    loc_data: dict,
    lookahead_days: int,
    bday_month: int = None,
    bday_day: int = None,
    janma_nakshatra: str = "None",
    janma_tithi: str = "None"
):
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
        reasons = []
        weekday = current_date.weekday()

        # Standard Shastra Rules
        if weekday == 6 and panchang["tithi_num"] == 7:
            reasons.append("Sunday + Saptami Tithi")
        if weekday == 4 and panchang["tithi_num"] in (1, 6, 11):
            reasons.append(f"Friday + Nanda Tithi ({panchang['tithi_name']})")
        if weekday == 6 and panchang["nakshatra"] in ("Bharani", "Krittika", "Magha"):
            reasons.append(f"Sunday + {panchang['nakshatra']} Nakshatra")

        # Personal Birthday Rules (Gregorian & Lunar)
        if bday_month and bday_day and current_date.month == bday_month and current_date.day == bday_day:
            reasons.append("Gregorian Birthday")
        if janma_nakshatra != "None" and panchang["nakshatra"] == janma_nakshatra:
            reasons.append(f"Janma Nakshatra ({janma_nakshatra})")
        if janma_tithi != "None" and panchang["tithi_name"] == janma_tithi:
            reasons.append(f"Janma Tithi ({janma_tithi})")

        if reasons:
            restricted_rows.append({
                "Date": current_date.strftime("%Y-%m-%d"),
                "Month": current_date.strftime("%B %Y"),
                "Day": current_date.strftime("%A"),
                "Tithi (at Sunrise)": panchang["tithi_name"],
                "Nakshatra (at Sunrise)": panchang["nakshatra"],
                "Restriction Reason": " & ".join(reasons),
                "Drik Panchang URL": f"https://drikpanchang.com{current_date.strftime('%d/%m/%Y')}"
            })

    return today_local, restricted_rows
