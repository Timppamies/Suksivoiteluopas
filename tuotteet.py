"""Rex-nesteluistot ja 4KAAD-rullat.

Muokkaa tätä tiedostoa vapaasti: lisää omat voiteesi, korjaa lämpötila-alueet
pullon kyljen mukaan tai poista ne, joita et käytä.

Lämpötila-alueet ovat ilman lämpötiloja (°C), kuten Rex ne ilmoittaa.
Lähteet: Rex 25/26 -tuotekatalogi ja jälleenmyyjien tuotesivut (joulukuu 2026).
G-sarjan alueet on oletettu samoiksi kuin vastaavien NF-voiteiden – tarkista pullosta.
"""

# ominaisuudet (tags):
#   "uusi"     = tehty uudelle / sataneelle lumelle (grafiitti, G-versiot)
#   "kostea"   = hyvä kostealla tai märällä lumella
#   "kulutus"  = kulutusta kestävä, karkea/vanha/kylmä hankaava lumi (UHW)
#   "pinta"    = pintavoide (top coat), käytetään pohjavoiteen päälle
#   "karkea"   = karkea, likainen, tykki- tai hidas pakkaslumi ja vanha sohjo
NESTELUISTOT = [
    # --- RCX-sarja (Racing Service, PFOA-vapaa fluori) – oletusvoiteet ---
    {"id": "RCX_MUSTA", "nimi": "Rex RCX Musta (uusi lumi)", "min": -10, "max": 5, "sarja": "RCX", "tags": ["uusi"]},
    {"id": "RCX_SININEN", "nimi": "Rex RCX Sininen", "min": -12, "max": -2, "sarja": "RCX", "tags": []},
    {"id": "RCX_PINKKI", "nimi": "Rex RCX Pinkki UHW", "min": -20, "max": 2, "sarja": "RCX", "tags": ["karkea", "kulutus"]},
    # --- NF-sarja (fluoriton kilpasarja) ---
    {"id": "NF11", "nimi": "Rex NF11 Keltainen", "min": -2, "max": 10, "sarja": "NF", "tags": ["kostea"]},
    {"id": "NF21", "nimi": "Rex NF21 Sininen", "min": -12, "max": -2, "sarja": "NF", "tags": []},
    {"id": "NF21G", "nimi": "Rex NF21G Musta (uusi lumi)", "min": -12, "max": 2, "sarja": "NF", "tags": ["uusi"]},
    {"id": "NF41", "nimi": "Rex NF41 Pinkki/Vihreä UHW", "min": -20, "max": 5, "sarja": "NF", "tags": ["kulutus"]},
    # --- NFX-sarja (pintavoiteet NF-pohjan päälle) ---
    {"id": "NFX21", "nimi": "Rex NFX21 Sininen", "min": -10, "max": -2, "sarja": "NFX", "tags": ["pinta"]},
    {"id": "NFX21G", "nimi": "Rex NFX21G Musta", "min": -8, "max": 3, "sarja": "NFX", "tags": ["pinta", "uusi"]},
    {"id": "NFX41", "nimi": "Rex NFX41 Pinkki/Vihreä", "min": -20, "max": 10, "sarja": "NFX", "tags": ["pinta", "kulutus"]},
    # --- G-sarja (edullisempi kilpaneste) ---
    {"id": "G11", "nimi": "Rex G11 Keltainen", "min": -2, "max": 10, "sarja": "G", "tags": ["kostea"]},
    {"id": "G21", "nimi": "Rex G21 Sininen", "min": -12, "max": -2, "sarja": "G", "tags": []},
    {"id": "G21G", "nimi": "Rex G21G Musta (uusi lumi)", "min": -12, "max": 2, "sarja": "G", "tags": ["uusi"]},
    {"id": "G41", "nimi": "Rex G41 Pinkki/Vihreä UHW", "min": -20, "max": 5, "sarja": "G", "tags": ["kulutus"]},
    # --- Original-nesteet ---
    {"id": "ORIG_VIOLETTI", "nimi": "Rex Original Violetti", "min": -2, "max": 5, "sarja": "Original", "tags": ["kostea"]},
    {"id": "ORIG_SININEN", "nimi": "Rex Original Sininen", "min": -15, "max": -2, "sarja": "Original", "tags": []},
]

# 4KAAD World Cup -rakennetyökalun rullat.
# 4KAAD kertoo itse vain X-rullien käyttöalueen (märkä uusi/vanha lumi, märkä lumisade, vesisade);
# muiden rullien sijoittelu perustuu yleisiin rillausperiaatteisiin: hieno ja lineaarinen
# kylmälle hienojakoiselle lumelle, V-kuvio karkealle/vanhalle lumelle, karkeampi märälle.
KAAD_RULLAT = {
    "L0,5": "Suora 0,5 mm – kylmä, hienojakoinen uusi lumi",
    "L0,7": "Suora 0,7 mm – keskilämpötilat, hieno–keskikarkea lumi",
    "V0,5": "Havu 0,5 mm – kylmä tai viileä vanha, karkea tai tykkilumi",
    "V0,7": "Havu 0,7 mm – keskilämpötilat, vanha muuntunut tai jäätynyt lumi",
    "V1,0": "Havu 1,0 mm – märkä ja karkea vanha lumi",
    "X1,0": "Ristihavu 1,0 mm – märkä uusi tai vanha lumi, märkä lumisade",
    "X2,0": "Ristihavu 2,0 mm – erittäin märkä, sohjo tai vesi pinnalla (lisärulla)",
}

# Oma 4KAAD World Cup -setti: kaksi suoraa ja kolme havua (V0,5, V0,7, V1,0)
# sekä X1,0-ristihavu. X2,0 on lisärulla.
KAAD_PERUSSETTI = ["L0,5", "L0,7", "V0,5", "V0,7", "V1,0", "X1,0"]

# Oletuksena valitut voiteet
OLETUSVOITEET = ["RCX_MUSTA", "RCX_SININEN", "RCX_PINKKI"]
