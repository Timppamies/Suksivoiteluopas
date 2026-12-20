"""Weather Underground PWS -rajapinta (api.weather.com v2)."""
from __future__ import annotations

from datetime import datetime, timedelta

import requests

BASE = "https://api.weather.com/v2/pws"


def _get(path: str, station: str, api_key: str, **extra) -> dict:
    params = {"stationId": station, "format": "json", "units": "m", "apiKey": api_key, **extra}
    r = requests.get(f"{BASE}/{path}", params=params, timeout=15)
    r.raise_for_status()
    return r.json() if r.text else {}


def hae_nykytila(station: str, api_key: str) -> dict:
    obs = _get("observations/current", station, api_key, numericPrecision="decimal")["observations"][0]
    m = obs["metric"]
    return {
        "aika": obs.get("obsTimeLocal"),
        "lampo": m["temp"],
        "kosteus": obs["humidity"],
        "kastepiste": m.get("dewpt"),
        "sade_tanaan": m.get("precipTotal") or 0.0,
        "lat": obs.get("lat"),
        "lon": obs.get("lon"),
    }


def hae_historia(station: str, api_key: str) -> list[dict]:
    """Tuntihavainnot viim. 7 vrk: [{aika, tmax, tmin, sade_kertyma}]"""
    data = _get("observations/hourly/7day", station, api_key, numericPrecision="decimal")
    rivit = []
    for o in data.get("observations", []):
        m = o["metric"]
        rivit.append({
            "aika": datetime.strptime(o["obsTimeLocal"], "%Y-%m-%d %H:%M:%S"),
            "tmax": m.get("tempHigh"),
            "tmin": m.get("tempLow"),
            "sade_kertyma": m.get("precipTotal") or 0.0,  # vuorokauden kertymä, nollautuu keskiyöllä
        })
    return sorted(rivit, key=lambda r: r["aika"])


def tuntirivit(historia: list[dict]) -> list[dict]:
    """Muuntaa vuorokausikertymän tuntikohtaisiksi sademääriksi: [{aika, sade, tmax}]."""
    rivit, edellinen = [], None
    for r in historia:
        k = r["sade_kertyma"]
        if edellinen is None or r["aika"].date() != edellinen["aika"].date():
            lisays = k
        else:
            lisays = max(0.0, k - edellinen["sade_kertyma"])
        rivit.append({"aika": r["aika"], "sade": lisays, "tmax": r["tmax"]})
        edellinen = r
    return rivit


def tiivista(historia: list[dict], nyt: datetime | None = None) -> dict:
    """Laskee 48 h sademäärän ja lämpömaksimit tuntihistoriasta."""
    if not historia:
        return {"sade_48h": 0.0, "max_48h": None, "max_7vrk": None}
    nyt = nyt or historia[-1]["aika"]
    raja48 = nyt - timedelta(hours=48)
    tunnit = tuntirivit(historia)
    sade48 = sum(t["sade"] for t in tunnit if t["aika"] > raja48)
    tmax48 = [t["tmax"] for t in tunnit if t["aika"] > raja48 and t["tmax"] is not None]
    tmax7 = [t["tmax"] for t in tunnit if t["tmax"] is not None]
    return {
        "sade_48h": round(sade48, 1),
        "max_48h": max(tmax48) if tmax48 else None,
        "max_7vrk": max(tmax7) if tmax7 else None,
    }
