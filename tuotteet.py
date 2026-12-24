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
    # --- Vauhti ---
    # HF LDR: fluoripitoinen pitkän matkan neste, laaja alue, vanha/tykkilumi.
    # Kaupan sivulla ristiriitaiset tiedot (-5…-20 / +5…-20) – käytetään +5…-20.
    {"id": "VAUHTI_HF_LDR", "nimi": "Vauhti HF LDR", "min": -20, "max": 5, "sarja": "Vauhti", "tags": ["karkea", "kulutus"]},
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
# Setissä viisi rullaa: V-havut 0,4 / 0,8 / 1,0 mm ja suorat 0,4 / 3,0 mm.
# Numero = urien väli mm. 4KAAD kertoo käyttöalueen itse vain X-rullille (märkä lumi,
# märkä lumisade, vesisade); muiden sijoittelu perustuu yleisiin rillausperiaatteisiin:
# hieno ja suora kylmälle hienojakoiselle lumelle, havu karkealle/vanhalle lumelle,
# karkeampi märälle, 3 mm suora vedelle ja sohjolle.
KAAD_RULLAT = {
    "L0,4": "Suora 0,4 mm – uusi hienojakoinen lumi, pakkaskeli",
    "V0,4": "Havu 0,4 mm – kylmä vanha, karkea tai tykkilumi",
    "V0,8": "Havu 0,8 mm – pikkupakkanen, vanha muuntunut tai jäätynyt lumi",
    "V1,0": "Havu 1,0 mm – märkä ja karkea vanha lumi",
    "X1,0": "Ristihavu 1,0 mm – märkä uusi tai vanha lumi, märkä lumisade",
    "L3,0": "Suora 3,0 mm – erittäin märkä, sohjo tai vettä pinnalla",
    "X2,0": "Ristihavu 2,0 mm – erittäin märkä, sohjo tai vesi pinnalla (lisärulla)",
}

# Oma setti (5 rullaa) + X1,0. X2,0 on valittavissa lisärullana.
KAAD_PERUSSETTI = ["L0,4", "V0,4", "V0,8", "V1,0", "L3,0", "X1,0"]

# Oletuksena valitut voiteet
OLETUSVOITEET = ["RCX_MUSTA", "RCX_SININEN", "RCX_PINKKI"]

# Pohjavoiteet: SISU-sarja kuumavoiteena (silitetään) ja nesteenä (ei silitystä).
# Pohja tehdään harvemmin – usealle hiihtokerralle.
# Hard Black: kovempi, kylmälle/kuivalle ja kuluttavalle lumelle.
# White: kestävä yleispohja, nollakelit ja vaihtelevat kelit.
POHJAVOITEET = {
    "SISU_HB": "Rex NF SISU Hard Black – kuumavoide",
    "SISU_HB_N": "Rex NF SISU Hard Black – neste",
    "SISU_W": "Rex NF SISU White – kuumavoide",
    "SISU_W_N": "Rex NF SISU White – neste",
}
POHJA_LAJI = {"SISU_HB": "HB", "SISU_HB_N": "HB", "SISU_W": "W", "SISU_W_N": "W"}
POHJA_NESTEET = {"SISU_HB_N", "SISU_W_N"}
OLETUSPOHJAT = ["SISU_HB", "SISU_HB_N", "SISU_W", "SISU_W_N"]
