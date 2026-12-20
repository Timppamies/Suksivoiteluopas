import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import fmi_havainnot as ilh  # noqa: E402
from logiikka import tiivista_tunnit  # noqa: E402


def sarja(fmisid, nimi, lat, lon, param, arvot):
    tvp = "".join(
        f"<wml2:point><wml2:MeasurementTVP><wml2:time>{t}</wml2:time><wml2:value>{v}</wml2:value>"
        f"</wml2:MeasurementTVP></wml2:point>" for t, v in arvot)
    return f"""<wfs:member><omso:PointTimeSeriesObservation gml:id="obs-{fmisid}-{param}">
<om:featureOfInterest><sams:SF_SpatialSamplingFeature>
<sam:sampledFeature><target:LocationCollection><target:member><target:Location>
<gml:identifier codeSpace="http://xml.fmi.fi/namespace/stationcode/fmisid">{fmisid}</gml:identifier>
<gml:name codeSpace="http://xml.fmi.fi/namespace/locationcode/name">{nimi}</gml:name>
<gml:name codeSpace="http://xml.fmi.fi/namespace/locationcode/geoid">-1</gml:name>
</target:Location></target:member></target:LocationCollection></sam:sampledFeature>
<sams:shape><gml:Point gml:id="point-{fmisid}"><gml:name>{nimi}</gml:name><gml:pos>{lat} {lon} </gml:pos></gml:Point></sams:shape>
</sams:SF_SpatialSamplingFeature></om:featureOfInterest>
<om:result><wml2:MeasurementTimeseries gml:id="obs-obs-1-1-{param}">{tvp}</wml2:MeasurementTimeseries></om:result>
</omso:PointTimeSeriesObservation></wfs:member>"""


def kokoelma(*jasenet):
    return ('<?xml version="1.0" encoding="UTF-8"?><wfs:FeatureCollection '
            'xmlns:wfs="http://www.opengis.net/wfs/2.0" xmlns:gml="http://www.opengis.net/gml/3.2" '
            'xmlns:om="http://www.opengis.net/om/2.0" xmlns:omso="http://inspire.ec.europa.eu/schemas/omso/3.0" '
            'xmlns:sams="http://www.opengis.net/samplingSpatial/2.0" xmlns:sam="http://www.opengis.net/sampling/2.0" '
            'xmlns:target="http://xml.fmi.fi/namespace/om/atmosphericfeatures/1.1" '
            'xmlns:wml2="http://www.opengis.net/waterml/2.0">' + "".join(jasenet) + "</wfs:FeatureCollection>")


T = [("2026-12-20T15:00:00Z", None), ("2026-12-20T16:00:00Z", None), ("2026-12-20T17:00:00Z", None)]


def tv(*arvot):
    return [(t, v) for (t, _), v in zip(T, arvot)]


XML = kokoelma(
    # lähin asema, mutta ei kosteutta -> ei kelpaa
    sarja("101", "Lähi Ilman Kosteutta", 61.50, 23.80, "t2m", tv(-5, -5, -5)),
    sarja("101", "Lähi Ilman Kosteutta", 61.50, 23.80, "rh", tv("NaN", "NaN", "NaN")),
    # kelpaava asema
    sarja("202", "Tampere Härmälä", 61.47, 23.75, "t2m", tv(-6.0, -6.5, -7.1)),
    sarja("202", "Tampere Härmälä", 61.47, 23.75, "rh", tv(85, 86, 88)),
    sarja("202", "Tampere Härmälä", 61.47, 23.75, "r_1h", tv(0.4, 0.6, "NaN")),
    # kauempana
    sarja("303", "Kauka", 62.40, 25.60, "t2m", tv(-9, -9, -9)),
    sarja("303", "Kauka", 62.40, 25.60, "rh", tv(80, 80, 80)),
)


def test_parsinta_ja_lahin():
    asemat = ilh.parsi_timevaluepair(XML)
    assert set(asemat) == {"101", "202", "303"}
    assert asemat["202"]["nimi"] == "Tampere Härmälä"
    assert asemat["101"]["sarjat"]["rh"] == {}  # NaN pois
    lahin = ilh.valitse_lahin(asemat, 61.50, 23.80)
    assert lahin["fmisid"] == "202" and lahin["km"] < 5


def test_nykytila_ja_tunnit():
    a = ilh.parsi_timevaluepair(XML)["202"]
    nyt, tunnit = ilh.nykytila_ja_tunnit(a)
    assert nyt["lampo"] == -7.1 and nyt["kosteus"] == 88
    assert tunnit[-1]["aika"] == datetime(2026, 12, 20, 19)  # UTC 17 -> Helsinki 19
    h = tiivista_tunnit(tunnit)
    assert h["sade_48h"] == 1.0 and h["max_7vrk"] == -6.0


def test_etaisyys():
    assert 14 < ilh.etaisyys_km(60.27, 24.46, 60.27, 24.73) < 16
