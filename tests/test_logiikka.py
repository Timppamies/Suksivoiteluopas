import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import wu  # noqa: E402
from logiikka import Saa, suosittele  # noqa: E402
from tuotteet import KAAD_PERUSSETTI  # noqa: E402

NF = ["NF11", "NF21", "NF21G", "NF41"]
KAIKKI_RULLAT = KAAD_PERUSSETTI + ["X2,0"]


def s(**kw):
    return suosittele(Saa(**kw), NF, KAIKKI_RULLAT)


def test_uusi_lumi_pakkanen():
    r = s(lampo=-5, kosteus=85, sade_48h=4, max_48h=-3, max_7vrk=-3)
    assert r.lumityyppi == "uusi"
    assert r.voide["id"] == "NF21G"
    assert r.rulla == "L0,4"


def test_kylma_vanha():
    r = s(lampo=-14, kosteus=70, sade_48h=0, max_48h=-10, max_7vrk=-8)
    assert r.lumityyppi == "vanha kuiva"
    assert r.voide["id"] == "NF41"
    assert r.rulla == "V0,4"


def test_keskipakkanen_vanha():
    r = s(lampo=-6, kosteus=75, max_48h=-4, max_7vrk=-3)
    assert r.voide["id"] == "NF21"


def test_marka():
    r = s(lampo=2, kosteus=95, sade_48h=5, max_48h=3, max_7vrk=3)
    assert r.lumityyppi.startswith("märkä")
    assert r.voide["id"] == "NF11"
    assert r.rulla in ("X1,0", "L3,0")


def test_jaatynyt():
    r = s(lampo=-4, kosteus=80, sade_48h=0, max_48h=-1, max_7vrk=3)
    assert r.lumityyppi == "jäätynyt"
    assert r.rulla.startswith("V")


def test_pintavoide():
    r = suosittele(Saa(lampo=-5, kosteus=80, max_7vrk=-3), NF + ["NFX21"], KAIKKI_RULLAT)
    assert r.pintavoide["id"] == "NFX21"


def test_ei_sopivaa():
    r = suosittele(Saa(lampo=-18, kosteus=60), ["NF11"], [])
    assert r.voide is None and r.rulla is None


def test_sadekertyma():
    t0 = datetime(2026, 12, 20, 12)
    hist = []
    for h in range(60, -1, -1):
        aika = t0 - timedelta(hours=h)
        hist.append({"aika": aika, "tmax": -2, "tmin": -3, "sade_kertyma": 0.0})
    # sadetta 2 mm eilen klo 10-12 ja 1 mm tänään
    for r in hist:
        if r["aika"].date() == datetime(2026, 12, 19).date() and r["aika"].hour >= 12:
            r["sade_kertyma"] = 2.0
        if r["aika"].date() == t0.date() and r["aika"].hour >= 6:
            r["sade_kertyma"] = 1.0
    out = wu.tiivista(hist)
    assert out["sade_48h"] == 3.0
    assert out["max_7vrk"] == -2


import ennuste as fmi  # noqa: E402

XML = """<?xml version="1.0" encoding="UTF-8"?>
<wfs:FeatureCollection xmlns:wfs="http://www.opengis.net/wfs/2.0" xmlns:BsWfs="http://xml.fmi.fi/schema/wfs/2.0">
""" + "".join(
    f"""<wfs:member><BsWfs:BsWfsElement><BsWfs:Time>2026-12-20T{h:02d}:00:00Z</BsWfs:Time>
<BsWfs:ParameterName>{p}</BsWfs:ParameterName><BsWfs:ParameterValue>{v}</BsWfs:ParameterValue>
</BsWfs:BsWfsElement></wfs:member>"""
    for h in (10, 11, 12)
    for p, v in (("Temperature", 1.0 if h == 11 else -3.0), ("Humidity", 90), ("Precipitation1h", 0.5))
) + "</wfs:FeatureCollection>"


def test_parsi_ennuste_ja_hetki():
    rivit = fmi.parsi_ennuste(XML)
    assert len(rivit) == 3
    assert rivit[0]["aika"] == datetime(2026, 12, 20, 12)  # UTC 10 -> Helsinki 12
    hav = [{"aika": datetime(2026, 12, 20, 11) - timedelta(hours=h), "sade": 0.0, "tmax": -5.0} for h in range(100, -1, -1)]
    saa = fmi.saa_hetkelle(datetime(2026, 12, 20, 14), hav, rivit)
    assert saa.lampo == -3.0
    assert saa.sade_48h == 1.5
    assert saa.max_7vrk == 1.0  # ennustettu suojahetki klo 13
    from logiikka import suosittele as su
    assert su(saa, NF, KAIKKI_RULLAT).lumityyppi in ("jäätynyt", "uusi")


RCX = ["RCX_MUSTA", "RCX_SININEN", "RCX_PINKKI"]


def r(**kw):
    return suosittele(Saa(**kw), RCX, KAAD_PERUSSETTI)


def test_rcx_uusi():
    assert r(lampo=-5, kosteus=85, sade_48h=4, max_48h=-3, max_7vrk=-3).voide["id"] == "RCX_MUSTA"


def test_rcx_vanha_pakkanen():
    assert r(lampo=-6, kosteus=75, max_48h=-4, max_7vrk=-3).voide["id"] == "RCX_SININEN"


def test_rcx_jaatynyt_ja_kylma():
    assert r(lampo=-4, kosteus=80, max_48h=-1, max_7vrk=3).voide["id"] == "RCX_PINKKI"
    assert r(lampo=-15, kosteus=70, max_48h=-12, max_7vrk=-10).voide["id"] == "RCX_PINKKI"


def test_rcx_marka():
    assert r(lampo=2, kosteus=95, sade_48h=5, max_48h=3, max_7vrk=3).voide["id"] == "RCX_MUSTA"
    assert r(lampo=1, kosteus=95, sade_48h=0, max_48h=3, max_7vrk=5).voide["id"] == "RCX_PINKKI"


def test_v10_marka_vanha():
    rullat = KAAD_PERUSSETTI
    x = suosittele(Saa(lampo=0.8, kosteus=95, sade_48h=0, max_48h=2, max_7vrk=3), RCX, rullat)
    assert x.lumityyppi == "märkä vanha" and x.rulla == "V1,0"
    y = suosittele(Saa(lampo=1, kosteus=95, sade_48h=4, max_48h=1, max_7vrk=1), RCX, rullat)
    assert y.rulla == "X1,0"  # märkä uusi lumi → ristihavu edelleen
    ilman_v10 = [r for r in KAAD_PERUSSETTI if r != "V1,0"]
    z = suosittele(Saa(lampo=0.8, kosteus=95, max_48h=2, max_7vrk=3), RCX, ilman_v10)
    assert z.rulla == "X1,0"  # ilman V1,0:aa kuten ennen


from logiikka import valitse_pohja  # noqa: E402

POHJAT = ["SISU_HB", "SISU_HB_N", "SISU_W", "SISU_W_N"]


def test_pohja():
    assert valitse_pohja([-8, -10, -6, -12], "vanha kuiva", POHJAT)[0] == ["SISU_HB", "SISU_HB_N"]
    assert valitse_pohja([-2, 0, 1, -1], "vanha kuiva", POHJAT)[0] == ["SISU_W", "SISU_W_N"]
    assert valitse_pohja([-3, -4, -2], "jäätynyt", ["SISU_HB_N", "SISU_W"])[0] == ["SISU_HB_N"]
    p = valitse_pohja([-8, -10], "uusi", ["SISU_W_N"])
    assert p[0] == ["SISU_W_N"] and "parempi olisi SISU Hard Black" in p[1]
    assert valitse_pohja([-5], "uusi", []) is None


def test_vauhti_uf_ldr():
    omat = RCX + ["VAUHTI_UF_LDR"]
    # lämmin märkä vanha lumi: RCX Pinkki (max +2) jää alueen reunalle → LDR
    x = suosittele(Saa(lampo=3.5, kosteus=95, max_48h=4, max_7vrk=5), omat, KAAD_PERUSSETTI)
    assert x.voide["id"] == "VAUHTI_UF_LDR"
    # pakkasella uusi lumi → edelleen RCX Musta
    y = suosittele(Saa(lampo=-5, kosteus=85, sade_48h=4, max_48h=-3, max_7vrk=-3), omat, KAAD_PERUSSETTI)
    assert y.voide["id"] == "RCX_MUSTA"
