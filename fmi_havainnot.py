"""Ilmatieteen laitoksen havaintoasemat: lähimmän aseman haku ja sen 7 vrk historia.

IL:n havaintohaut eivät ota koordinaattia (latlon), vaan alueen (bbox) tai aseman
tunnisteen (fmisid). Siksi haku on kaksivaiheinen:
  1. asemat käyttäjän ympäriltä bbox-haulla, lähin jolla on lämpö + kosteus
  2. sen aseman tuntihistoria fmisid-haulla
Muoto timevaluepair, koska siinä tulevat mukana aseman nimi, fmisid ja sijainti.
"""
from __future__ import annotations

import math
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import requests

FMI_WFS = "https://opendata.fmi.fi/wfs"
QUERY = "fmi::observations::weather::timevaluepair"
TZ = ZoneInfo("Europe/Helsinki")
PARAMS = "t2m,rh,r_1h"


def etaisyys_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(a))


def _paikallinen(s: str) -> datetime:
    t = datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    return t.astimezone(TZ).replace(tzinfo=None)


def _ln(el: ET.Element) -> str:
    """Elementin nimi ilman nimiavaruutta."""
    return el.tag.rsplit("}", 1)[-1]


def parsi_timevaluepair(xml_text: str) -> dict[str, dict]:
    """→ {fmisid: {nimi, lat, lon, sarjat: {param: {aika: arvo}}}}  (NaN-arvot pois)"""
    root = ET.fromstring(xml_text)
    asemat: dict[str, dict] = {}
    for obs in root.iter():
        if _ln(obs) != "PointTimeSeriesObservation":
            continue
        fmisid = nimi = pos = None
        for el in obs.iter():
            n = _ln(el)
            cs = el.get("codeSpace", "")
            if n == "identifier" and "fmisid" in cs and fmisid is None:
                fmisid = el.text.strip()
            elif n == "name" and "locationcode/name" in cs and nimi is None:
                nimi = el.text.strip()
            elif n == "pos" and pos is None:
                pos = el.text.split()
        sarja = next((el for el in obs.iter() if _ln(el) == "MeasurementTimeseries"), None)
        if fmisid is None or pos is None or sarja is None:
            continue
        param = sarja.get("{http://www.opengis.net/gml/3.2}id", "").rsplit("-", 1)[-1]
        arvot = {}
        for tvp in sarja.iter():
            if _ln(tvp) != "MeasurementTVP":
                continue
            aika = arvo = None
            for el in tvp:
                if _ln(el) == "time":
                    aika = el.text.strip()
                elif _ln(el) == "value":
                    arvo = el.text.strip() if el.text else "NaN"
            try:
                v = float(arvo)
            except (TypeError, ValueError):
                continue
            if aika and v == v:
                arvot[_paikallinen(aika)] = v
        a = asemat.setdefault(fmisid, {"fmisid": fmisid, "nimi": nimi or fmisid,
                                       "lat": float(pos[0]), "lon": float(pos[1]), "sarjat": {}})
        a["sarjat"][param] = arvot
    return asemat


def _hae(**params) -> str:
    base = {"service": "WFS", "version": "2.0.0", "request": "getFeature",
            "storedquery_id": QUERY, "parameters": PARAMS, "timestep": 60}
    r = requests.get(FMI_WFS, params={**base, **params}, timeout=30)
    r.raise_for_status()
    return r.text


def _aikaraja(tunnit: int) -> tuple[str, str]:
    loppu = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    alku = loppu - timedelta(hours=tunnit)
    return alku.strftime("%Y-%m-%dT%H:%M:%SZ"), loppu.strftime("%Y-%m-%dT%H:%M:%SZ")


def valitse_lahin(asemat: dict[str, dict], lat: float, lon: float) -> dict | None:
    """Lähin asema, jolla on tuoreet lämpö- ja kosteusarvot."""
    ehdokkaat = []
    for a in asemat.values():
        if a["sarjat"].get("t2m") and a["sarjat"].get("rh"):
            ehdokkaat.append((etaisyys_km(lat, lon, a["lat"], a["lon"]), a))
    if not ehdokkaat:
        return None
    km, a = min(ehdokkaat, key=lambda x: x[0])
    return {**a, "km": round(km, 1)}


def hae_lahin_asema(lat: float, lon: float) -> dict | None:
    """Etsii lähimmän IL:n aseman kasvattamalla hakualuetta tarvittaessa."""
    alku, loppu = _aikaraja(3)
    for dlat, dlon in ((0.5, 1.0), (1.5, 3.0)):  # n. 55 km ja 165 km
        bbox = f"{lon - dlon:.3f},{lat - dlat:.3f},{lon + dlon:.3f},{lat + dlat:.3f}"
        lahin = valitse_lahin(parsi_timevaluepair(_hae(bbox=bbox, starttime=alku, endtime=loppu)), lat, lon)
        if lahin:
            return lahin
    return None


def hae_historia(fmisid: str) -> dict:
    """7 vrk tuntisarjat yhdeltä asemalta."""
    alku, loppu = _aikaraja(7 * 24)
    asemat = parsi_timevaluepair(_hae(fmisid=fmisid, starttime=alku, endtime=loppu))
    return asemat.get(fmisid, {"sarjat": {}})


def nykytila_ja_tunnit(asema: dict) -> tuple[dict, list[dict]]:
    """Muuntaa sarjat sovelluksen muotoon:
    nyt = {aika, lampo, kosteus, kastepiste}, tunnit = [{aika, sade, tmax}] (kuten wu.tuntirivit)."""
    t2m, rh, sade = (asema["sarjat"].get(p, {}) for p in ("t2m", "rh", "r_1h"))
    yhteiset = sorted(set(t2m) & set(rh))
    if not yhteiset:
        raise ValueError("asemalta ei saatu lämpötilaa ja kosteutta")
    viim = yhteiset[-1]
    nyt = {"aika": f"{viim:%d.%m. klo %H:%M}", "lampo": t2m[viim], "kosteus": rh[viim], "kastepiste": None}
    tunnit = [{"aika": t, "sade": max(0.0, sade.get(t, 0.0)), "tmax": t2m[t]} for t in sorted(t2m)]
    return nyt, tunnit
