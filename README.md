# Kandidatų atitikties vertinimo sistema

Kursinio darbo III dalis: galutinis SaaS sprendimas.

Sistema įvertina, kiek kandidatas atitinka darbo pozicijos reikalavimus: apskaičiuoja svorinį balą (0–100), priskiria rekomendaciją (TINKAMAS / NETINKAMAS / PERŽIŪRĖTI RANKINIU BŪDU) ir parodo, kiek prie balo prisidėjo kiekvienas kriterijus. Taisyklės aprašytos [I etapo dokumente](1-etapo-projektavimo-dokumentas.md) (3 skyrius), galutinė architektūra – [III etapo architektūros dokumente](3-etapo-architekturos-dokumentas.md).

## Reikalingi įrankiai

- Docker Desktop (Docker Engine 24 arba naujesnė versija su `docker compose`) – paleidimui konteineriuose
- Python 3.10 arba naujesnė versija (kurta ir tikrinta su Python 3.14) – testams ir paleidimui be Docker
- Bibliotekos surašytos `requirements.txt`: FastAPI 0.163.0, Uvicorn 0.54.0, pytest 9.2.0, httpx 0.28.1
- Duomenų bazė – SQLite, ji yra Python dalis, atskirai diegti nereikia

## Paleidimas konteineriuose

Pradinis paruošimas: įdiegti ir paleisti Docker Desktop. Tada projekto aplanke:

```bash
docker compose up --build
```

Naršyklėje atidaryti <http://localhost:8000>. Pirmo paleidimo metu konteineris sukuria duomenų bazę Docker tome `data` ir įrašo pavyzdinius duomenis. Norint grąžinti pradinius duomenis: `docker compose down -v` ir paleisti iš naujo.

## Konfigūracija

Konfigūracija perduodama aplinkos kintamaisiais. `compose.yaml` juos perduoda konteineriui, numatytosios reikšmės nurodytos ten pat. Norint pakeisti, nukopijuoti `.env.example` į `.env` ir pakeisti reikšmes.

| Kintamasis        | Numatytoji reikšmė                      | Paskirtis                                                   |
| ----------------- | --------------------------------------- | ----------------------------------------------------------- |
| `DATABASE_PATH`   | `/data/data.db` (be Docker – `data.db`) | Kur saugoma SQLite duomenų bazė; skaitomas `app/storage.py` |
| `WEB_CONCURRENCY` | `2`                                     | Kiek serverio procesų paleidžia Uvicorn                     |

API raktų nereikia.

## Paleidimas be Docker

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m app.sample_data
uvicorn app.api:app
```

Jei liko senesnis `data.db` failas, jį reikia ištrinti, nes pasikeitė duomenų bazės schema (Docker atveju – `docker compose down -v`).

## Testai

```bash
pytest
```

- `tests/test_engine.py` – vertinimo variklio testai (II etapo): įprastas, ribinis ir klaidos atvejai; organizacijos ribinės zonos poveikis; silpniausi kriterijai.
- `tests/test_criteria.py` – kiekvieno kriterijaus (įgūdžio, patirties, atlyginimo, išsilavinimo) atskiras testas.
- `tests/test_positions.py` – kandidato rolė negali kurti ir trinti pozicijų.
- `tests/test_candidates.py` – kandidato rolė pateikia CV ir nemato balo, o HR jį mato sąraše.
- `tests/test_isolation.py` – klientų izoliavimas: kitos organizacijos naudotojas negali nei perskaityti, nei pakeisti duomenų.
- `tests/test_settings.py` – rolės ir kliento nustatymas: HR negali keisti nustatymų, administratorius gali; pakeistas nustatymas veikia tik savo organizaciją.
- `tests/test_extensibility.py` – kokybės atributo (plečiamumo) bandymas, aprašytas žemiau.

## Kokybės atributo bandymas (plečiamumas)

Atributas, sėkmės kriterijai, bandymo sąlygos ir faktinis rezultatas aprašyti [III etapo dokumento skyriuje „Pagrindinis kokybės atributas“](3-etapo-architekturos-dokumentas.md#pagrindinis-kokybės-atributas). Bandymas parodo, kad naują vertinimo kriterijų galima pridėti nekeičiant variklio ir esamų kriterijų.

Pakartoti (nereikia nei Docker, nei duomenų bazės, tik įdiegtos bibliotekos iš `requirements.txt`):

```bash
pytest tests/test_extensibility.py -v
```

Tikėtinas rezultatas – abu testai `PASSED`:

- `test_new_criterion_is_added_with_one_registry_line_and_old_results_stay_the_same` – prideda kriterijų „įgūdžių skaičius“ viena eilute registre `CRITERION_TYPES`; variklis jį įvertina (`"įgūdžių skaičius": 75`, balas `88.33`), o SQL, Docker, patirties ir atlyginimo procentai (67, 100, 100, 100) tokie patys kaip be naujo kriterijaus.
- `test_engine_does_not_mention_any_registered_criterion_class` – `app/domain/engine.py` tekste nėra nė vieno kriterijaus klasės pavadinimo.

Tada paleisti visus testus ir įsitikinti, kad senieji liko žali: `pytest` → `22 passed`.

Kodo pakeitimų palyginimas: bandymas įkeltas atskiru commit'u, todėl ši komanda parodo, ką tas commit'as pakeitė:

```bash
git log --stat -1 -- tests/test_extensibility.py
```

Tikėtinas rezultatas: `1 file changed`, sąraše tik `tests/test_extensibility.py` – kriterijų failai ir `app/domain/engine.py` nepakeisti.

Kontrolė, kad bandymas nėra tuščias: faile `tests/test_extensibility.py` užkomentavus eilutę `monkeypatch.setitem(CRITERION_TYPES, "skill_count", SkillCountCriterion)`, pirmas testas krenta su `KeyError: 'skill_count'`.

## Rolės

| Veiksmas                                            | `admin`          | `hr`             | `kandidatas`       |
| --------------------------------------------------- | ---------------- | ---------------- | ------------------ |
| Pateikti kandidato CV                               | taip (mato balą) | taip (mato balą) | taip (balo nemato) |
| Matyti kandidatų sąrašą, keisti kandidatūros būseną | taip             | taip             | ne (403)           |
| Kurti, redaguoti, trinti pozicijas                  | taip             | taip             | ne (403)           |
| Keisti organizacijos ribinę zoną                    | taip             | ne (403)         | ne (403)           |

## Pavyzdiniai duomenys

Įkeliami iš `app/sample_data.py`. Visų naudotojų slaptažodis – `demo123`.

| Organizacija       | Naudotojai (rolė)                                               | Pozicija (id)                                                 | Kandidatai                                                               |
| ------------------ | --------------------------------------------------------------- | ------------------------------------------------------------- | ------------------------------------------------------------------------ |
| UAB Kodo Dirbtuvės | `kodo_admin` (admin), `kodo_hr` (hr), `kandidatas` (kandidatas) | Python programuotojas (1)                                     | Ona Onaitė (60, PERŽIŪRĖTI RANKINIU BŪDU), Petras Petraitis (NETINKAMAS) |
| UAB Kodo Dirbtuvės |                                                                 | Testuotojas – klaidos pavyzdys, svoriai nesusumuoja į 1,0 (2) | –                                                                        |
| UAB Kodo Dirbtuvės |                                                                 | Sistemų analitikas, su išsilavinimo kriterijumi (4)           | Tomas Tomaitis (82,5, TINKAMAS)                                          |
| UAB Duomenų Namai  | `duomenu_admin` (admin), `duomenu_hr` (hr)                      | Duomenų analitikas (3)                                        | Rasa Rasaitė (76,36, TINKAMAS)                                           |

Abiejų organizacijų ribinė zona pradžioje yra 50–65. Išsilavinimo lygiai: vidurinis, profesinis, bakalauras, magistras, daktaras. Išsilavinimo balas = min(kandidato lygio eilės nr. / reikalaujamo lygio eilės nr., 1) × 100 %, pvz. bakalauras (3) prie reikalaujamo magistro (4) – 75 %.

## Demonstravimo žingsniai

1. **Kandidatas pateikia CV.** Prisijungti kaip `kandidatas`. Matoma tik paraiškos forma. Pozicija „Sistemų analitikas“, įvesti: vardas `Kęstutis Kandidatas`, SQL `4`, UML `3`, patirtis `3`, lūkestis `2400`, išsilavinimas `magistras`, paspausti „Pateikti paraišką“. Rezultatas: „Paraiška pateikta“ – balo kandidatas nemato.
2. **HR peržiūri ir keičia būseną.** „Atsijungti“, prisijungti kaip `kodo_hr`, pozicija „Sistemų analitikas“. Sąraše: Kęstutis Kandidatas – balas `100`, TINKAMAS; Tomas Tomaitis – `82,5`, silpniausias kriterijus `UML (67 %)`. Stulpelyje „Būsena“ Kęstučiui pasirinkti PATVIRTINTA.
3. **Pagrindinis scenarijus ir silpniausi kriterijai.** Pozicija „Python programuotojas“. Įvesti: Python `3`, SQL `2`, Docker `2`, patirtis `4`, lūkestis `2500` → balas `90`, TINKAMAS, silpniausias `SQL (67 %)`. Tie patys duomenys, bet SQL `1` ir Docker tuščias → balas `60`, PERŽIŪRĖTI RANKINIU BŪDU, silpniausi `SQL (33 %), Docker (nežinoma)`.
4. **Pozicijų valdymas.** Pasirinkus „Sistemų analitikas“ – „Redaguoti“: forma užpildoma, UML lygį pakeisti į `4`, „Išsaugoti poziciją“. Kandidatų balai perskaičiuojami (Kęstutis `92,5`, Tomas `77,5`), būsena išlieka. Nauja pozicija kuriama ta pačia forma („+ Pridėti įgūdį“ – papildomas įgūdis; kriterijus įtraukiamas, jei nurodytas svoris; svorių suma rodoma formoje). „Išvalyti formą“ – išvalo visus laukus. „Ištrinti“ – ištrina pasirinktą poziciją su jos kandidatais.
5. **Klaidos atvejai.** Pozicija „Testuotojas (klaidos pavyzdys…)“, bet kokie duomenys → `Klaida: Neteisingi pozicijos svoriai`. Formoje įvedus svorius, kurių suma ne 1,0, pozicija neišsaugoma su ta pačia klaida. CV su įgūdžio lygiu `6` arba neigiama patirtimi atmetamas.
6. **Rolės.** Kaip `kodo_hr` nustatymų laukai neaktyvūs. Bandymas per API:

   ```bash
   TOKEN=$(curl -s -X POST localhost:8000/api/login -H "Content-Type: application/json" -d '{"username":"kodo_hr","password":"demo123"}' | python3 -c "import sys, json; print(json.load(sys.stdin)['token'])")
   curl -X PUT localhost:8000/api/settings -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d '{"min_score":50,"max_score":55}'
   ```

   Atsakymas: `{"detail":"Veiksmas leidžiamas tik administratoriui"}` (403). Kandidato rolė kandidatų sąrašo gauti negali: `403 Veiksmas leidžiamas tik HR darbuotojams`.

7. **Kliento nustatymas.** Prisijungti kaip `kodo_admin`, ribinę zoną pakeisti į `50`–`55`, išsaugoti. Pozicijai „Python programuotojas“ įvesti: Python `3`, SQL `1`, Docker `1`, patirtis `2`, lūkestis `2500`. Rezultatas: balas `60`, TINKAMAS (60 > 55). Tada prisijungti kaip `duomenu_admin` (zona liko 50–65) ir pozicijai „Duomenų analitikas“ įvesti: SQL `1`, Excel `3`, Python `1`, patirtis `2`, lūkestis `3000`. Rezultatas: balas `60`, PERŽIŪRĖTI RANKINIU BŪDU, „Balas ribinėje zonoje (50–65)“. Tas pats balas, skirtingas sprendimas – „UAB Kodo Dirbtuvės“ nustatymas nepaveikė „UAB Duomenų Namai“. Pakeitus zoną, jau esamų organizacijos kandidatų rekomendacijos perskaičiuojamos.
8. **Klientų izoliavimas.** Su `kodo_hr` žetonu (6 žingsnis) bandyti pasiekti „UAB Duomenų Namai“ poziciją (id `3`):

   ```bash
   curl -i localhost:8000/api/positions/3/candidates -H "Authorization: Bearer $TOKEN"
   ```

   Atsakymas: `404 {"detail":"Pozicija nerasta"}`. Organizacija imama iš žetono, todėl identifikatoriaus pakeitimas užklausoje nepadeda. Tas pats su `PUT` ir `DELETE /api/positions/3`.

9. **API be būsenos.** Nuosekliai siunčiamas užklausas dažnai aptarnauja tas pats procesas, todėl užklausos siunčiamos vienu metu. Su `kodo_hr` žetonu (6 žingsnis) išsiųsti 30 užklausų vienu metu ir suskaičiuoti atsakymus pagal būseną ir antraštę `x-process-id`:

   ```bash
   seq 30 | xargs -P 30 -I{} curl -s -o /dev/null -D - localhost:8000/api/positions/1/candidates -H "Authorization: Bearer $TOKEN" | tr -d '\r' | grep -i -e '^HTTP' -e '^x-process-id' | sort | uniq -c
   ```

   Rezultatas (procesų numeriai ir jų skaičiai kiekvieną kartą skiriasi):

   ```text
     30 HTTP/1.1 200 OK
     14 x-process-id: 9
     16 x-process-id: 10
   ```

   Visi 30 atsakymų sėkmingi ir juos aptarnavo du skirtingi procesai: žetonas tikrinamas duomenų bazėje, o ne proceso atmintyje.

10. **Testai.** `pytest`.
11. **Kokybės atributas.** `pytest tests/test_extensibility.py -v` (žr. skyrių „Kokybės atributo bandymas“).
