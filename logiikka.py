"""Lumen luokittelu ja voide-/rakennesuositus. Ei riippuvuuksia Streamlitiin."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from tuotteet import KAAD_RULLAT, NESTELUISTOT, POHJA_LAJI


@dataclass
class Saa:
    lampo: float                 # ilman lämpötila nyt, °C
    kosteus: float               # suhteellinen kosteus nyt, %
    sade_48h: float = 0.0        # sademäärä viim. 48 h, mm
    max_7vrk: float | None = None  # korkein lämpötila viim. 7 vrk, °C
    max_48h: float | None = None   # korkein lämpötila viim. 48 h, °C
    kastepiste: float | None = None


@dataclass
class Suositus:
    lumen_lampo: float
    lumityyppi: str
    lumityyppi_selitys: str
    kosteusluokka: str
    voide: dict | None
    pintavoide: dict | None
    vaihtoehdot: list = field(default_factory=list)
    rulla: str | None = None
    rulla_selitys: str = ""
    rulla_paine: str = ""
    huomiot: list = field(default_factory=list)


def tiivista_tunnit(tunnit: list[dict]) -> dict:
    """[{aika, sade, tmax}] → 48 h sademäärä ja lämpömaksimit viimeisimmästä tunnista taaksepäin."""
    if not tunnit:
        return {"sade_48h": 0.0, "max_48h": None, "max_7vrk": None}
    from datetime import timedelta
    raja48 = tunnit[-1]["aika"] - timedelta(hours=48)
    raja7 = tunnit[-1]["aika"] - timedelta(days=7)
    sade = sum(t["sade"] for t in tunnit if t["aika"] > raja48)
    t48 = [t["tmax"] for t in tunnit if t["aika"] > raja48 and t["tmax"] is not None]
    t7 = [t["tmax"] for t in tunnit if t["aika"] > raja7 and t["tmax"] is not None]
    return {"sade_48h": round(sade, 1), "max_48h": max(t48) if t48 else None,
            "max_7vrk": max(t7) if t7 else None}


def kastepiste(t: float, rh: float) -> float:
    """Magnus-kaava."""
    a, b = 17.62, 243.12
    g = math.log(max(rh, 1) / 100) + a * t / (b + t)
    return b * g / (a - g)


def lumen_lampotila(s: Saa) -> float:
    """Karkea arvio lumen pintalämmöstä: ei koskaan yli 0 °C, säteilyjäähtyminen
    painaa pintaa kohti kastepistettä kuivalla ilmalla."""
    td = s.kastepiste if s.kastepiste is not None else kastepiste(s.lampo, s.kosteus)
    arvio = 0.5 * s.lampo + 0.5 * min(td, s.lampo)
    return round(min(0.0, arvio), 1)


def lumityyppi(s: Saa) -> tuple[str, str]:
    if s.lampo >= 0.5 or (s.lampo > -1 and s.kosteus >= 90):
        if s.sade_48h >= 1:
            return "märkä uusi", "Lämpötila nollassa tai yli ja tuoretta sadetta"
        return "märkä vanha", "Lämpötila nollassa tai yli – lumi on märkää"
    if s.sade_48h >= 1 and (s.max_48h is None or s.max_48h <= 0.5):
        return "uusi", f"Sadetta {s.sade_48h:.1f} mm viim. 48 h pakkasella"
    if s.max_7vrk is not None and s.max_7vrk > 0.5:
        return "jäätynyt", f"Suojaa viikon sisällä (max {s.max_7vrk:+.1f} °C), nyt pakkasta – lumi uudelleen jäätynyttä/karkeaa"
    return "vanha kuiva", "Ei tuoretta sadetta eikä suojaa – vanha pakkaslumi"


def kosteusluokka(rh: float) -> str:
    if rh < 70:
        return "kuiva"
    if rh < 85:
        return "normaali"
    return "kostea"


def _pisteet(t: dict, temp: float, tyyppi: str, kost: str) -> float:
    lo, hi = t["min"], t["max"]
    if not (lo - 1 <= temp <= hi + 1):
        return -1e9
    keski = (lo + hi) / 2
    leveys = max(hi - lo, 1)
    p = 10 - abs(temp - keski) / leveys * 6       # mitä keskemmällä aluetta, sitä parempi
    p -= leveys * 0.12                              # kapea erikoisvoide voittaa laajan yleisvoiteen
    if not (lo <= temp <= hi):
        p -= 4                                      # vain asteen verran alueen ulkopuolella
    tags = t["tags"]
    if tyyppi == "uusi" and "uusi" in tags:
        p += 4
    if tyyppi == "märkä uusi" and "uusi" in tags:
        p += 2
    if "karkea" in tags:
        p += {"märkä vanha": 3, "jäätynyt": 3}.get(tyyppi, 0)
    if tyyppi in ("jäätynyt", "vanha kuiva") and "kulutus" in tags:
        p += 2.5 if tyyppi == "jäätynyt" else 1
    if tyyppi in ("märkä uusi", "märkä vanha") and "kostea" in tags:
        p += 3
    if kost == "kostea" and "kostea" in tags:
        p += 1.5
    if temp <= -10 and "kulutus" in tags:
        p += 2
    if t["sarja"] in ("NF", "RCX"):
        p += 0.5                                    # kilpasarja hieman ennen G/Originalia
    return p


def valitse_rulla(lumen_t: float, ilma_t: float, tyyppi: str, kost: str, omat_rullat: list[str]) -> tuple[str | None, str]:
    """Valitsee ensimmäisen omista rullista toivejärjestyksestä."""
    hyvin_marka = ilma_t >= 3 or (tyyppi == "märkä vanha" and ilma_t >= 2)
    if tyyppi.startswith("märkä") and hyvin_marka:
        toive = ["L3,0", "X2,0", "X1,0", "V1,0"]
    elif tyyppi == "märkä vanha":
        toive = ["V1,0", "X1,0", "L3,0", "V0,8"]       # karkea märkä lumi → havu
    elif tyyppi == "märkä uusi":
        toive = ["X1,0", "V1,0", "L3,0", "V0,8"]
    elif tyyppi == "jäätynyt":
        toive = ["V0,8", "V0,4", "V1,0"] if lumen_t > -8 else ["V0,4", "V0,8"]
    elif tyyppi == "uusi":
        if kost == "kostea" and lumen_t > -3:
            toive = ["V0,8", "L0,4", "V0,4"]           # kostea uusi lumi nollan tuntumassa
        else:
            toive = ["L0,4", "V0,4"]
    else:  # vanha kuiva
        toive = ["V0,4", "L0,4"] if lumen_t <= -8 else ["V0,8", "V0,4", "L0,4"]
    for r in toive:
        if r in omat_rullat:
            return r, KAAD_RULLAT[r]
    return None, ""


def suosittele(s: Saa, omat_voiteet: list[str], omat_rullat: list[str]) -> Suositus:
    lumen_t = lumen_lampotila(s)
    tyyppi, selitys = lumityyppi(s)
    kost = kosteusluokka(s.kosteus)
    huomiot: list[str] = []

    pohjat = [t for t in NESTELUISTOT if t["id"] in omat_voiteet and "pinta" not in t["tags"]]
    pinnat = [t for t in NESTELUISTOT if t["id"] in omat_voiteet and "pinta" in t["tags"]]

    # Rexin alueet ovat ilman lämpötiloja → valinta ilman lämmön mukaan
    arvio = sorted(((_pisteet(t, s.lampo, tyyppi, kost), t) for t in pohjat), key=lambda x: -x[0])
    sopivat = [t for p, t in arvio if p > -1e8]
    voide = sopivat[0] if sopivat else None

    pinta = None
    parhaat_pinnat = sorted(((_pisteet(t, s.lampo, tyyppi, kost), t) for t in pinnat), key=lambda x: -x[0])
    parhaat_pinnat = [t for p, t in parhaat_pinnat if p > -1e8]
    if parhaat_pinnat:
        pinta = parhaat_pinnat[0]
        if voide is None:
            voide, pinta = pinta, None
            huomiot.append("Sopivaa pohjanestettä ei löytynyt – käytä NFX-voidetta yksinään.")

    if voide is None:
        huomiot.append("Yksikään valitsemasi voide ei sovi tähän lämpötilaan. Lisää voiteita sivupalkista.")

    rulla, rulla_sel = valitse_rulla(lumen_t, s.lampo, tyyppi, kost, omat_rullat)
    if tyyppi.startswith("märkä") or tyyppi == "jäätynyt":
        paine = "Painele reilusti – syvempi kuvio poistaa vettä / pitää karkealla lumella."
    elif tyyppi == "uusi" and lumen_t <= -6:
        paine = "Kevyt paine – kylmällä uudella lumella matala kuvio riittää."
    else:
        paine = "Keskitasoinen paine. Takaosaan hieman enemmän kuin kärkeen."
    if rulla is None:
        huomiot.append("Sopivaa rullaa ei ole valittuna – jätä rillaus tekemättä tai lisää rulla sivupalkista.")

    if s.lampo <= -15:
        huomiot.append("Kova pakkanen: anna nesteen kuivua huoneenlämmössä kunnolla ennen harjausta.")
    if tyyppi == "jäätynyt":
        huomiot.append("Jäätynyt latu kuluttaa voidetta – ota NF41/G41 tai kerroksia pitkälle lenkille.")
    if abs(s.lampo) < 1.5 and not tyyppi.startswith("märkä"):
        huomiot.append("Lämpötila nollan tuntumassa – keli voi muuttua nopeasti, tarkista ennuste.")

    return Suositus(
        lumen_lampo=lumen_t,
        lumityyppi=tyyppi,
        lumityyppi_selitys=selitys,
        kosteusluokka=kost,
        voide=voide,
        pintavoide=pinta,
        vaihtoehdot=sopivat[1:3],
        rulla=rulla,
        rulla_selitys=rulla_sel,
        rulla_paine=paine,
        huomiot=huomiot,
    )


def valitse_pohja(lammot: list[float], tyyppi_nyt: str, omat: list[str]) -> tuple[list[str], str] | None:
    """Pohjavoide seuraaville päiville: lammot = ennusteen tuntilämpötilat (48 h).
    Pääosin pakkasta alle -5 °C tai kuluttava lumi → Hard Black, muuten White.
    Palauttaa valitun lajin omat tuotteet (kuumavoide ja/tai neste) ja perustelun."""
    if not omat or not lammot:
        return None
    jarj = sorted(lammot)
    mediaani = jarj[len(jarj) // 2]
    vali = f"seuraavat 48 h {min(lammot):+.0f}…{max(lammot):+.0f} °C"
    if mediaani <= -5 or (tyyppi_nyt == "jäätynyt" and max(lammot) < 0):
        toive, syy = ["HB", "W"], f"{vali} – kylmä tai kuluttava lumi"
    else:
        toive, syy = ["W", "HB"], f"{vali} – nollakeli tai vaihteleva"
    nimet = {"HB": "SISU Hard Black", "W": "SISU White"}
    for laji in toive:
        tuotteet = [p for p in omat if POHJA_LAJI.get(p) == laji]
        if tuotteet:
            huom = "" if laji == toive[0] else f" (parempi olisi {nimet[toive[0]]})"
            return tuotteet, syy + huom
    return None
