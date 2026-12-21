"""Luistosuositus – Rex-nesteluisto + 4KAAD-rakenne oman sääaseman datasta ja IL:n ennusteesta."""
from __future__ import annotations

from datetime import datetime, timedelta

import pandas as pd
import streamlit as st

from streamlit_js_eval import get_geolocation

import ennuste as fmi
import fmi_havainnot as ilh
from paikat import HIIHTOPAIKAT
import wu
from logiikka import Saa, suosittele, tiivista_tunnit, valitse_pohja
from tuotteet import (KAAD_PERUSSETTI, KAAD_RULLAT, NESTELUISTOT, OLETUSPOHJAT, OLETUSVOITEET,
                      POHJA_NESTEET, POHJAVOITEET)

st.set_page_config(page_title="Luistosuositus", page_icon="⛷️", layout="centered")

def salaisuus(avain: str, oletus: str) -> str:
    try:
        return st.secrets.get(avain, oletus)
    except Exception:  # noqa: BLE001 – secrets.toml puuttuu kokonaan
        return oletus


ASEMA = salaisuus("WU_STATION_ID", "IETELSUO12")
API_KEY = salaisuus("WU_API_KEY", "")
LATLON = salaisuus("FMI_LATLON", "60.27,24.46")  # Veikkola – ennustepiste, jos sijaintia ei ole
RAJA_KM = 15  # tätä lähempänä käytetään omaa asemaa
NIMET = {t["id"]: t["nimi"] for t in NESTELUISTOT}
VKP = ["ma", "ti", "ke", "to", "pe", "la", "su"]


def aikateksti(t: datetime) -> str:
    return f"{VKP[t.weekday()]} {t:%d.%m. klo %H}"


# --- Omat varusteet muistetaan URL:ssa (lisää kirjanmerkiksi) ---
qp = st.query_params
oletus_voiteet = qp.get("v", ",".join(OLETUSVOITEET)).split(",")
oletus_rullat = qp.get("r", " ".join(KAAD_PERUSSETTI)).split(" ")
oletus_pohjat = qp.get("p", ",".join(OLETUSPOHJAT)).split(",")
OMA = "Oma sijainti"
PAIKKAVALINNAT = [OMA] + sorted(HIIHTOPAIKAT, key=str.lower)
oletus_paikka = qp.get("paikka", OMA)

with st.sidebar:
    st.header("Omat varusteet")
    voiteet = st.multiselect(
        "Rex-nesteluistot", options=list(NIMET), default=[v for v in oletus_voiteet if v in NIMET],
        format_func=lambda i: NIMET[i],
    )
    rullat = st.multiselect(
        "4KAAD-rullat", options=list(KAAD_RULLAT), default=[r for r in oletus_rullat if r in KAAD_RULLAT],
    )
    pohjat = st.multiselect(
        "Pohjavoiteet (SISU)", options=list(POHJAVOITEET),
        default=[p for p in oletus_pohjat if p in POHJAVOITEET], format_func=lambda i: POHJAVOITEET[i],
    )
    qp["v"] = ",".join(voiteet)
    qp["p"] = ",".join(pohjat)
    qp["r"] = " ".join(rullat)  # rullien nimissä on pilkku
    st.caption("Valinnat tallentuvat osoiteriville – tallenna sivu kirjanmerkiksi.")
    st.divider()
    tila = st.radio("Säätiedot", ["Sääasema + ennuste", "Syötä itse"], horizontal=True)
    if "paikka_valinta" not in st.session_state:  # osoiterivin paikka vain ensimmäisellä latauksella
        st.session_state["paikka_valinta"] = oletus_paikka if oletus_paikka in PAIKKAVALINNAT else OMA
    paikka = st.selectbox("Paikka", PAIKKAVALINNAT, key="paikka_valinta")
    if paikka == OMA:
        qp.pop("paikka", None)
        kayta_sijaintia = st.toggle("Käytä sijaintiani", value=True,
                                    help=f"Yli {RAJA_KM} km päässä omasta asemasta käytetään lähintä IL:n asemaa.")
    else:
        qp["paikka"] = paikka
        kayta_sijaintia = False
    pakota_oma = st.checkbox("Käytä silti omaa asemaa", value=False)


@st.cache_data(ttl=300, show_spinner="Haetaan sääaseman tietoja…")
def hae_asemalta(asema: str, avain: str):
    nyt = wu.hae_nykytila(asema, avain)
    historia = wu.hae_historia(asema, avain)
    return nyt, wu.tiivista(historia), wu.tuntirivit(historia)


@st.cache_data(ttl=1800, show_spinner="Haetaan Ilmatieteen laitoksen ennustetta…")
def hae_ennuste(latlon: str):
    return fmi.hae_ennuste(latlon, tunteja=48)


@st.cache_data(ttl=900, show_spinner="Etsitään lähintä Ilmatieteen laitoksen asemaa…")
def hae_il_asema(lat: float, lon: float):
    lahin = ilh.hae_lahin_asema(lat, lon)
    if lahin is None:
        return None
    hist = ilh.hae_historia(lahin["fmisid"])
    hist.update({k: lahin[k] for k in ("fmisid", "nimi", "lat", "lon", "km")})
    return hist


def esimerkkidata():
    t0 = datetime.now().replace(minute=0, second=0, microsecond=0)
    tunnit = [{"aika": t0 - timedelta(hours=h), "sade": 0.3 if 10 <= h < 20 else 0.0, "tmax": -2.0}
              for h in range(7 * 24, -1, -1)]
    nyt = {"aika": "esimerkki", "lampo": -4.2, "kosteus": 88, "kastepiste": None, "lat": None, "lon": None}
    return nyt, {"sade_48h": 3.0, "max_48h": -2.0, "max_7vrk": -2.0}, tunnit


def hae_sijainti() -> tuple[float, float] | None:
    """Selaimen sijainti (kysyy luvan). Pyöristetään ~1 km:iin; ei tallenneta minnekään."""
    if "sijainti" in st.session_state:
        return st.session_state["sijainti"]
    tulos = get_geolocation()
    if tulos and "coords" in tulos:
        c = tulos["coords"]
        st.session_state["sijainti"] = (round(c["latitude"], 2), round(c["longitude"], 2))
        return st.session_state["sijainti"]
    if tulos and "error" in tulos:
        st.session_state["sijainti_virhe"] = True
    return None


st.title("⛷️ Luistosuositus")

ennusterivit: list[dict] = []
if tila == "Sääasema + ennuste":
    if not API_KEY:
        st.warning("WU_API_KEY puuttuu Streamlitin secreteistä – sääasemana esimerkkidata.")
        nyt, hist, tunnit = esimerkkidata()
    else:
        try:
            nyt, hist, tunnit = hae_asemalta(ASEMA, API_KEY)
        except Exception as e:  # noqa: BLE001
            st.error(f"Sääaseman haku epäonnistui: {e}")
            st.stop()

    # --- Lähteen valinta sijainnin perusteella ---
    lahde = f"Oma asema {ASEMA}"
    ennustepiste = LATLON
    if paikka != OMA:
        sijainti = HIIHTOPAIKAT[paikka]
    else:
        sijainti = hae_sijainti() if kayta_sijaintia else None
    if sijainti:
        ennustepiste = f"{sijainti[0]:.2f},{sijainti[1]:.2f}"
        km_oma = (ilh.etaisyys_km(sijainti[0], sijainti[1], nyt["lat"], nyt["lon"])
                  if nyt.get("lat") is not None else 0.0)
        lahde = f"Oma asema {ASEMA} · {km_oma:.0f} km"
        if km_oma > RAJA_KM and not pakota_oma:
            try:
                il = hae_il_asema(*sijainti)
            except Exception as e:  # noqa: BLE001
                il = None
                st.info(f"IL:n havaintoja ei saatu ({e}) – käytetään omaa asemaa.")
            if il and il["km"] >= km_oma:
                il = False  # oma asema on lähempänä kuin yksikään IL:n asema
            if il:
                try:
                    nyt, tunnit = ilh.nykytila_ja_tunnit(il)
                    hist = tiivista_tunnit(tunnit)
                    lahde = f"IL:n asema {il['nimi']} · {il['km']:.0f} km (oma asema {km_oma:.0f} km)"
                    if not il["sarjat"].get("r_1h"):
                        st.caption("Tällä asemalla ei ole sademittausta – tuoreen lumen arvio on epävarma.")
                except ValueError as e:
                    st.info(f"IL:n asemalta ei saatu tietoja ({e}) – käytetään omaa asemaa.")
            elif il is None:
                st.info("Läheltä ei löytynyt IL:n asemaa – käytetään omaa asemaa.")
    elif kayta_sijaintia and st.session_state.get("sijainti_virhe"):
        st.caption("Sijaintia ei saatu – käytetään omaa asemaa ja Veikkolan ennustetta.")
    elif kayta_sijaintia:
        st.caption("Haetaan sijaintia…")

    try:
        ennusterivit = [e for e in hae_ennuste(ennustepiste) if e["aika"] > datetime.now()]
    except Exception as e:  # noqa: BLE001
        st.info(f"Ennustetta ei saatu ({e}) – näytetään vain nykyhetki.")

    st.markdown(f"📍 **{paikka} → {lahde}**" if paikka != OMA else f"📍 **{lahde}**")
    vaihtoehdot = ["Nyt"] + [e["aika"] for e in ennusterivit]
    hetki = st.select_slider(
        "Milloin hiihdät?", options=vaihtoehdot,
        format_func=lambda v: "Nyt (havainto)" if v == "Nyt" else aikateksti(v),
    )
    if hetki == "Nyt":
        saa = Saa(lampo=nyt["lampo"], kosteus=nyt["kosteus"], kastepiste=nyt["kastepiste"],
                  sade_48h=hist["sade_48h"], max_48h=hist["max_48h"], max_7vrk=hist["max_7vrk"])
        st.caption(f"Havainto {nyt['aika']}")
    else:
        saa = fmi.saa_hetkelle(hetki, tunnit, ennusterivit)
        st.caption(f"Ilmatieteen laitoksen ennuste ({paikka if paikka != OMA else 'sijaintisi'}) · {aikateksti(hetki)} · historia havaintoasemalta"
                   if sijainti else f"Ilmatieteen laitoksen ennuste (Veikkola) · {aikateksti(hetki)}")
else:
    c1, c2 = st.columns(2)
    lampo = c1.number_input("Ilman lämpötila °C", -30.0, 10.0, -5.0, 0.5)
    kosteus = c2.number_input("Kosteus %", 20, 100, 80, 1)
    c3, c4 = st.columns(2)
    sade = c3.number_input("Sadetta viim. 48 h (mm)", 0.0, 50.0, 0.0, 0.5)
    suoja = c4.checkbox("Suojaa viim. 7 vrk aikana", value=False)
    saa = Saa(lampo=lampo, kosteus=kosteus, sade_48h=sade, max_48h=-5.0,
              max_7vrk=2.0 if suoja else lampo)

s = suosittele(saa, voiteet, rullat)

m1, m2, m3 = st.columns(3)
m1.metric("Ilma", f"{saa.lampo:+.1f} °C")
m2.metric("Kosteus", f"{saa.kosteus:.0f} %")
m3.metric("Lumi (arvio)", f"{s.lumen_lampo:+.1f} °C")
st.markdown(f"**Lumi:** {s.lumityyppi} · ilma {s.kosteusluokka}  \n<small>{s.lumityyppi_selitys}</small>",
            unsafe_allow_html=True)

pohjan_lammot = [e["lampo"] for e in ennusterivit] if ennusterivit else [saa.lampo]
pohja = valitse_pohja(pohjan_lammot, s.lumityyppi, pohjat)
if pohja:
    st.subheader("Pohja")
    st.success("  \n".join(f"**{POHJAVOITEET[p]}**" for p in pohja[0]))
    if len(pohja[0]) > 1:
        tapa = "Kuumavoide silittäen (kestävin) tai neste nopeasti ilman silitystä."
    elif pohja[0][0] in POHJA_NESTEET:
        tapa = "Neste: levitä, anna kuivua ja harjaa – ei silitystä."
    else:
        tapa = "Kuumavoide: silitä, anna jäähtyä, kaavi ja harjaa."
    st.caption(pohja[1][:1].upper() + pohja[1][1:] + f". {tapa} Tehdään harvemmin – usealle hiihtokerralle.")

st.subheader("Luisto")
if s.voide:
    st.success(f"**{s.voide['nimi']}**  ({s.voide['max']:+d}…{s.voide['min']:+d} °C)")
    if s.pintavoide:
        st.info(f"Pintaan: **{s.pintavoide['nimi']}** ({s.pintavoide['max']:+d}…{s.pintavoide['min']:+d} °C)")
    if s.vaihtoehdot:
        st.caption("Vaihtoehdot: " + ", ".join(v["nimi"] for v in s.vaihtoehdot))

st.subheader("4KAAD-rakenne")
if s.rulla:
    st.success(f"**{s.rulla}** – {s.rulla_selitys}")
    st.caption(s.rulla_paine)

for h in s.huomiot:
    st.warning(h)

# --- Ennustenäkymä seuraaville 48 tunnille ---
if ennusterivit:
    st.subheader("Ennuste 48 h")
    df = pd.DataFrame(ennusterivit).set_index("aika")
    st.line_chart(df[["lampo"]].rename(columns={"lampo": "Lämpötila °C"}), height=180)
    if df["sade"].sum() > 0:
        st.bar_chart(df[["sade"]].rename(columns={"sade": "Sade mm/h"}), height=120)

    rivit = []
    for e in ennusterivit:
        if e["aika"].hour % 3:
            continue
        sh = fmi.saa_hetkelle(e["aika"], tunnit, ennusterivit)
        r = suosittele(sh, voiteet, rullat)
        rivit.append({
            "Aika": aikateksti(e["aika"]),
            "Ilma": f"{sh.lampo:+.0f}°",
            "RH": f"{sh.kosteus:.0f}%",
            "Lumi": r.lumityyppi,
            "Luisto": (r.voide["id"] if r.voide else "–") + (f" + {r.pintavoide['id']}" if r.pintavoide else ""),
            "Rulla": r.rulla or "–",
        })
    st.dataframe(pd.DataFrame(rivit), hide_index=True, width="stretch")

with st.expander("Työjärjestys"):
    st.markdown(
        "**Pohja (harvemmin):** SISU-kuumavoide silittäen, jäähtyminen, kaavinta ja harjaus (teräs/pronssi → nylon) – "
        "tai SISU-neste: levitys, kuivuminen ja harjaus.\n\n"
        "**Ennen hiihtoa:**\n\n"
        "1. Puhdista luistopinta tarvittaessa (Rex Glide Cleaner) ja anna kuivua.\n"
        "2. Levitä nesteluisto ohueksi kerrokseksi, anna kuivua huoneenlämmössä (n. 10–15 min).\n"
        "3. Harjaa tai korkkaa, sitten nylonharja.\n"
        "4. Pintavoide samoin, jos käytössä.\n"
        "5. Rillaa 4KAAD-rullalla kärjestä kantaan, tasaisella paineella – ei pitoalueelle.\n"
        "6. Kevyt viimeistelyharjaus."
    )

st.caption(
    "Suositus perustuu Rexin ilmoittamiin lämpötila-alueisiin ja yleisiin rillausperiaatteisiin. "
    "Lumen lämpö on arvio. Ennuste: Ilmatieteen laitos, avoin data (CC BY 4.0). "
    f"Päivitetty {datetime.now():%d.%m.%Y %H:%M}."
)
