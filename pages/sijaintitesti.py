"""Sijaintikokeilu: saako sovellus puhelimen sijainnin Streamlit Cloudissa?

Kokeilee kahta lisäosaa, koska iframen sisällä toimivuus vaihtelee selaimittain.
Väliaikainen sivu – poistetaan, kun sijaintilogiikka on tehty.
"""
from __future__ import annotations

import math

import streamlit as st
from streamlit_geolocation import streamlit_geolocation
from streamlit_js_eval import get_geolocation

import wu

st.set_page_config(page_title="Sijaintitesti", page_icon="📍")
st.title("📍 Sijaintitesti")
st.caption("Sijaintia ei tallenneta mihinkään – se näkyy vain tällä sivulla.")

try:
    ASEMA = st.secrets.get("WU_STATION_ID", "IETELSUO12")
except Exception:  # noqa: BLE001 – secrets.toml puuttuu
    ASEMA = "IETELSUO12"
RAJA_KM = 15


@st.cache_data(ttl=3600)
def aseman_koordinaatit(asema: str, avain: str):
    obs = wu._get("observations/current", asema, avain)["observations"][0]
    return obs["lat"], obs["lon"]


def etaisyys_km(lat1, lon1, lat2, lon2) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


try:
    avain = st.secrets["WU_API_KEY"]
    alat, alon = aseman_koordinaatit(ASEMA, avain)
    st.write(f"Asema {ASEMA}: {alat:.4f}, {alon:.4f}")
except Exception as e:  # noqa: BLE001
    alat = alon = None
    st.warning(f"Aseman koordinaatteja ei saatu ({e}).")


def nayta(nimi: str, lat, lon, tarkkuus):
    st.success(f"**{nimi}: sijainti saatu** – {lat:.4f}, {lon:.4f} (tarkkuus ±{tarkkuus:.0f} m)")
    if alat is not None:
        km = etaisyys_km(lat, lon, alat, alon)
        if km <= RAJA_KM:
            st.info(f"{km:.1f} km asemalta {ASEMA} → käytettäisiin omaa asemaa.")
        else:
            st.info(f"{km:.1f} km asemalta {ASEMA} → käytettäisiin lähintä IL:n havaintoasemaa.")


st.subheader("Tapa 1: streamlit-js-eval")
st.caption("Kysyy sijaintia automaattisesti sivun latautuessa.")
tulos = get_geolocation()
if tulos is None:
    st.write("Odotetaan selaimen vastausta… (salli sijainti, jos puhelin kysyy)")
elif "coords" in tulos:
    c = tulos["coords"]
    nayta("Tapa 1", c["latitude"], c["longitude"], c.get("accuracy") or 0)
else:
    st.error(f"Tapa 1 ei toiminut: {tulos.get('error', tulos)}")

st.subheader("Tapa 2: streamlit-geolocation")
st.caption("Paina painiketta – sijaintia kysytään vasta painalluksesta.")
loc = streamlit_geolocation()
if loc and loc.get("latitude") is not None:
    nayta("Tapa 2", loc["latitude"], loc["longitude"], loc.get("accuracy") or 0)
elif loc and loc.get("error"):
    st.error(f"Tapa 2 ei toiminut: {loc['error']}")
else:
    st.write("Ei vielä sijaintia.")

with st.expander("Raakavastaukset"):
    st.json({"tapa1": tulos, "tapa2": loc})
