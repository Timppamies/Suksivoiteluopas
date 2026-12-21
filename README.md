# Luistosuositus

Streamlit-sovellus, joka hakee sääaseman (WU, oletuksena IETELSUO12) lämpötilan, kosteuden
ja 7 vrk historian sekä Ilmatieteen laitoksen 48 h ennusteen, arvioi lumen tyypin ja
suosittelee Rex-nesteluiston sekä 4KAAD-rullan nyt tai valitulle tulevalle tunnille.

## Käyttöönotto (kuten Kodin_kulutus)
1. Uusi yksityinen GitHub-repo, lataa nämä tiedostot sinne.
2. Streamlit Cloud → New app → `app.py`.
3. Settings → Secrets: kopioi `.streamlit/secrets.toml.example` ja lisää oma WU API -avain.

Paikallisesti: `pip install -r requirements.txt && streamlit run app.py`

## Tiedostot
- `tuotteet.py` – voiteet, lämpötila-alueet ja rullat. Muokkaa vapaasti.
- `logiikka.py` – lumen luokittelu ja pisteytys.
- `wu.py` – Weather Underground -haku.
- `fmi_havainnot.py` – lähin IL:n havaintoasema ja sen 7 vrk historia (kun ollaan yli 15 km omasta asemasta).
- `ennuste.py` – Ilmatieteen laitoksen avoin ennuste (ei avainta), yhdistys aseman historiaan.
  Ennustepiste secretissä `FMI_LATLON` (oletus Veikkola 60.27,24.46).
- `tests/` – `pytest`.

Omat voiteet ja rullat valitaan sivupalkista; valinnat jäävät osoiteriville → kirjanmerkki.

## Sijainti
Sovellus kysyy selaimelta sijainnin (luvalla). Enintään 15 km omasta asemasta → oma asema, muuten lähin
IL:n havaintoasema. Ennuste haetaan aina sijaintiin. Sijainti pyöristetään ~1 km:iin eikä sitä tallenneta.

## Paikka
Sivupalkin Paikka-valikosta voi valita hiihtopaikan (`paikat.py`) oman sijainnin sijaan; logiikka on sama
(oma asema ≤ 15 km, muuten lähin IL:n asema; ennuste paikan kohdalle). Valinta jää osoiteriville (`?paikka=`).
