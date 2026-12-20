"""Ilmatieteen laitoksen avoin ennuste (virallinen, meteorologien muokkaama pisteennuste)
ja sen yhdistäminen sääaseman historiaan."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import requests

from logiikka import Saa

FMI_WFS = "https://opendata.fmi.fi/wfs"
QUERY = "fmi::forecast::edited::weather::scandinavia::point::simple"
TZ = ZoneInfo("Europe/Helsinki")
NS = {"wfs": "http://www.opengis.net/wfs/2.0", "BsWfs": "http://xml.fmi.fi/schema/wfs/2.0"}


def hae_ennuste(latlon: str, tunteja: int = 48) -> list[dict]:
    """Palauttaa tuntiennusteen [{aika (paikallinen, naive), lampo, kosteus, sade}]."""
    alku = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    params = {
        "service": "WFS", "version": "2.0.0", "request": "getFeature",
        "storedquery_id": QUERY, "latlon": latlon,
        "parameters": "Temperature,Humidity,Precipitation1h", "timestep": 60,
        "starttime": alku.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "endtime": (alku + timedelta(hours=tunteja)).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    r = requests.get(FMI_WFS, params=params, timeout=20)
    r.raise_for_status()
    return parsi_ennuste(r.text)


def parsi_ennuste(xml_text: str) -> list[dict]:
    root = ET.fromstring(xml_text)
    tunnit: dict[datetime, dict] = {}
    for el in root.iter("{http://xml.fmi.fi/schema/wfs/2.0}BsWfsElement"):
        aika_utc = datetime.strptime(el.find("BsWfs:Time", NS).text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        aika = aika_utc.astimezone(TZ).replace(tzinfo=None)
        nimi = el.find("BsWfs:ParameterName", NS).text
        arvo = float(el.find("BsWfs:ParameterValue", NS).text)
        avain = {"Temperature": "lampo", "Humidity": "kosteus", "Precipitation1h": "sade"}.get(nimi)
        if avain and arvo == arvo:  # NaN-suodatus
            tunnit.setdefault(aika, {"aika": aika})[avain] = arvo
    rivit = [r for r in tunnit.values() if "lampo" in r and "kosteus" in r]
    for r in rivit:
        r.setdefault("sade", 0.0)
    return sorted(rivit, key=lambda r: r["aika"])


def saa_hetkelle(hetki: datetime, havainnot: list[dict], ennuste: list[dict]) -> Saa | None:
    """Rakentaa Saa-olion tulevalle hetkelle: lämpö ja kosteus ennusteesta,
    48 h sade ja lämpömaksimit yhdistettynä havaituista ja ennustetuista tunneista.
    havainnot: [{aika, sade, tmax}] (wu.tuntirivit), ennuste: hae_ennuste()."""
    kohde = next((e for e in ennuste if e["aika"] == hetki), None)
    if kohde is None:
        return None
    raja48, raja7 = hetki - timedelta(hours=48), hetki - timedelta(days=7)
    viim_havainto = havainnot[-1]["aika"] if havainnot else datetime.min

    sade48, tmax48, tmax7 = 0.0, [], []
    for h in havainnot:
        if h["aika"] > raja48:
            sade48 += h["sade"]
            if h["tmax"] is not None:
                tmax48.append(h["tmax"])
        if h["aika"] > raja7 and h["tmax"] is not None:
            tmax7.append(h["tmax"])
    for e in ennuste:
        if viim_havainto < e["aika"] <= hetki:
            if e["aika"] > raja48:
                sade48 += e["sade"]
                tmax48.append(e["lampo"])
            tmax7.append(e["lampo"])

    return Saa(
        lampo=kohde["lampo"], kosteus=kohde["kosteus"], sade_48h=round(sade48, 1),
        max_48h=max(tmax48) if tmax48 else None, max_7vrk=max(tmax7) if tmax7 else None,
    )
