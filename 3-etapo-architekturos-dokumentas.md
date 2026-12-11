# Architektūros dokumentas

**Projektas**  Kandidatų atitikties vertinimo sistema – SaaS sistema įmonių HR darbuotojams ir kandidatams. Kandidatas pateikia CV duomenis pasirinktai pozicijai, sistema įvertina, kiek jis atitinka pozicijos reikalavimus, ir HR darbuotojui grąžina atitikties balą, rekomendaciją, paaiškinimą bei silpniausius kriterijus. HR kuria, redaguoja ir trina pozicijas bei keičia kandidatūros būseną. Kiekviena organizacija mato tik savo pozicijas ir kandidatus ir gali nustatyti savo ribinę zoną rankinei peržiūrai.

## Projektavimas galutinėje sistemoje

**Naudotojo veiksmas**  Prisijungęs „UAB Kodo Dirbtuvės“ HR darbuotojas (`kodo_hr`) pozicijai „Python programuotojas“ pateikia kandidato duomenis: Python 3, SQL 1, Docker 1, patirtis 2 m., lūkestis 2500. Vertinimo variklis apskaičiuoja balą 60 ir pritaiko **prisijungusios organizacijos** ribinę zoną. Kai zona 50–65 (numatytoji), rezultatas yra PERŽIŪRĖTI RANKINIU BŪDU. Kai organizacijos administratorius zoną pakeičia į 50–55, tas pats kandidatas gauna TINKAMAS.

### Sistemos schema

```mermaid
flowchart LR
    N["HR darbuotojas"] -->|"vardas, įgūdžiai, patirtis, lūkestis"| S["Sąsaja<br>app/static/index.html"]
    S -->|"POST /api/positions/1/candidates<br>Authorization: Bearer žetonas"| A["API<br>app/api.py"]
    A -->|"1. žetonas → naudotojas ir organization_id<br>2. pozicija pagal organization_id ir id<br>3. organizacijos ribinė zona"| D[("SQLite<br>app/storage.py")]
    A -->|"kandidatas, pozicija, ribinė zona"| M["Vertinimo variklis<br>app/domain/engine.py"]
    M -->|"kiekvienam kriterijui score(kandidatas)"| K["Kriterijai<br>app/domain/criteria/"]
    M -->|"balas, rekomendacija, paaiškinimas<br>(čia taikoma ribinės zonos taisyklė)"| A
    A -->|"įrašo kandidatą ir rezultatą su organization_id"| D
```

| Komponentas schemoje | Atsakomybė šiame scenarijuje | Vieta galutiniame kode |
| --- | --- | --- |
| Sąsaja | Prisijungimo metu gauna žetoną, siunčia kandidato duomenis su `Authorization` antrašte, parodo rezultatą | `app/static/index.html`, funkcijos `api()` ir formos `submit` apdorojimas |
| API | Pagal žetoną nustato naudotoją ir jo organizaciją, suranda poziciją tik toje organizacijoje, paima organizacijos ribinę zoną, iškviečia variklį, išsaugo rezultatą | `app/api.py`: `current_user`, `find_position`, `submit_candidate` |
| Vertinimo variklis | Patikrina svorius ir privalomus įgūdžius, sudeda svorinį balą, pagal gautą ribinę zoną priskiria rekomendaciją, išrenka silpniausius kriterijus | `app/domain/engine.py`: `evaluate`, `decide`, `find_weakest` |
| Kriterijai | Kiekvienas kriterijus pats apskaičiuoja savo procentą arba grąžina „nežinoma“ | `app/domain/criteria/skill.py`, `experience.py`, `salary.py`, `education.py`; registras `CRITERION_TYPES` faile `criteria/__init__.py` |
| Duomenų saugykla | Visose užklausose filtruoja pagal `organization_id`, saugo naudotojus, žetonus ir organizacijos nustatymus | `app/storage.py`: `get_user_by_token`, `get_position`, `get_review_zone`, `add_candidate` |

**Pasirinkimas ir jo pagrindimas**  Kiekvienas kriterijus yra atskira klasė, įgyvendinanti bendrą bazinę klasę `Criterion` (`app/domain/models.py`), o variklis tik iteruoja per kriterijų sąrašą ir kviečia `criterion.score(candidate)` (`engine.py`, `evaluate`). Tai Strategijos šablonas ir Atviro-uždaro (OCP) principas: naujas kriterijus pridedamas nauja klase ir viena eilute registre `CRITERION_TYPES`, o variklis ir esami kriterijai nekeičiami. Antras sprendimas – organizacijos ribinė zona perduodama varikliui kaip parametras (`evaluate(candidate, position, review_zone)`). Taip variklis nežino nei apie duomenų bazę, nei apie organizacijas, todėl jį galima testuoti be DB (`tests/test_engine.py`), o kiekvienos organizacijos nustatymą parenka API.

**Nedidelis pakeitimas ir testas**  Dabar ribinės zonos abi ribos yra imtinai: balas, lygus viršutinei ribai, siunčiamas rankinei peržiūrai. Jei viršutinė riba turėtų būti neimtinai, `app/domain/engine.py` funkcijoje `decide` pakeisčiau `min_score <= score <= max_score` į `min_score <= score < max_score`. Testas: kandidatas su balu 60 (kaip `test_organization_review_zone_changes_recommendation`) ir zona 50–60 – dabar rezultatas PERŽIŪRĖTI RANKINIU BŪDU, po pakeitimo turi būti TINKAMAS.

II etapo testai (`tests/test_engine.py`, pirmi keturi) liko nepakeisti ir praeina. `test_organization_review_zone_changes_recommendation` įrodo, kad ta pati įvestis su skirtinga organizacijos zona duoda skirtingą rekomendaciją.

## Pagrindinis kokybės atributas

**Atributas ir įgyvendintas sprendimas**  Palaikomumas (plečiamumas), kaip numatyta I etape. Skirtingos organizacijos norės skirtingų vertinimo kriterijų, todėl naują kriterijų turi būti galima pridėti nekeičiant esamų kriterijų ir variklio. Sprendimas: kiekvienas kriterijus – atskiras failas `app/domain/criteria/` kataloge, visi įgyvendina `Criterion` sąsają, o kriterijus pagal tipą sukuria registras `CRITERION_TYPES`.

**Pakartojamas bandymas**  Veiksmas: į sistemą pridedamas naujas kriterijus „įgūdžių skaičius“ (klasė `SkillCountCriterion`: balas = min(kandidato įgūdžių skaičius / reikalaujamas skaičius, 1) × 100 %), o ta pati pozicija su tuo pačiu kandidatu įvertinama prieš tai ir po to. Aplinka: Python 3.14, pytest 9.2.0; duomenų bazės nereikia, nes tikrinamas tik domeno kodas. Pradiniai duomenys: kandidatas Jonas – Python 3, SQL 2, Docker 2, patirtis 4 m., lūkestis 2500; pozicija – privalomas Python, kriterijai SQL (lygis 3), Docker (lygis 2), patirtis (min. 3 m.), atlyginimas (2000–2800). „Prieš“ svoriai 0,2 / 0,2 / 0,2 / 0,4, „po“ – po 0,2 penkiems kriterijams (naujam kriterijui reikalaujami 4 įgūdžiai), abiem atvejais suma 1,0. Naujas kriterijus aprašytas pačiame teste ir užregistruojamas viena eilute `monkeypatch.setitem(CRITERION_TYPES, "skill_count", SkillCountCriterion)`; tikrame kode tai būtų nauja klasė faile `app/domain/criteria/` ir viena eilutė registre `CRITERION_TYPES`. Komandos: `pytest tests/test_extensibility.py -v` ir visų testų `pytest`; pakartojimas aprašytas README skyriuje „Kokybės atributo bandymas“.

| Sėkmės kriterijus (I etapo 4 skyrius) | Faktinis rezultatas | Išvada ir įrodymas |
| --- | --- | --- |
| Naujas kriterijus yra atskira klasė su bendra `Criterion` sąsaja, įtraukiama viena eilute registre, o variklis jį įvertina | Su registro eilute paaiškinime atsirado `"įgūdžių skaičius": 75` (3 įgūdžiai iš 4), balas 88,33. Kontrolė: pašalinus tą eilutę, bandymas krenta su `KeyError: 'skill_count'` | Pasiekta. Variklis kriterijų gauna per `create_criterion` ir jo keisti nereikėjo; registras yra vienintelė integracijos vieta. Testas `test_new_criterion_is_added_with_one_registry_line_and_old_results_stay_the_same` |
| Esamų kriterijų elgesys nepasikeičia | SQL 67, Docker 100, patirtis 100, atlyginimas 100 – tie patys prieš ir po naujo kriterijaus | Pasiekta. Tas pats testas palygina kiekvieno seno kriterijaus procentą prieš ir po |
| Variklis nepriklauso nuo konkrečių kriterijų, todėl jo keisti nereikia | `engine.py` tekste nėra nė vieno iš 4 registruotų kriterijų klasės pavadinimo | Pasiekta. Testas `test_engine_does_not_mention_any_registered_criterion_class` |
| Visi anksčiau buvę testai lieka žali (100 %) | `pytest`: 22 praėjo, 0 nepraėjo (20 buvusių ir 2 nauji) | Pasiekta. Bandymas gamybinio kodo nekeičia: nauji tik du testai faile `tests/test_extensibility.py` |
| Kodo pakeitimai apsiriboja vienu nauju failu, esamos klasės nepakeistos | `git log --stat -1 -- tests/test_extensibility.py`: bandymo commit'e pakeistas 1 failas – `tests/test_extensibility.py` | Pasiekta. Kriterijų failai ir `engine.py` tame commit'e nepaliesti; komanda aprašyta README skyriuje „Kokybės atributo bandymas“ |

**Bandymo riba**  Bandymo kriterijus naudoja jau esamus kandidato duomenis (`candidate.skills`). Jei kriterijui reikia naujo kandidato lauko, kaip išsilavinimui, papildomai keičiasi `Candidate` (`app/domain/models.py`), `app/storage.py`, `app/api.py` ir forma `app/static/index.html`; variklis ir `skill.py`, `experience.py`, `salary.py` išlieka nepakeisti (išsilavinimo jie nemini). Naujas kriterijus aprašytas teste, o ne `app/domain/criteria/` kataloge, todėl kodo palyginimas parodo tik tai, kad senų failų keisti nereikėjo.

## SaaS veikimas ir paleidimas

**Prisijungimas ir klientų izoliacija**  Prisijungus (`POST /api/login`) serveris sukuria atsitiktinį žetoną ir išsaugo jį lentelėje `tokens`. Kiekvienoje užklausoje `current_user` (`app/api.py`) pagal žetoną suranda naudotoją ir jo `organization_id`; organizacija niekada neimama iš užklausos parametrų. Visos saugyklos užklausos filtruoja pagal šią organizaciją (`app/storage.py`, pvz. `get_position`: `WHERE organization_id = ? AND id = ?`). Kai „UAB Duomenų Namai“ naudotojas nurodė „UAB Kodo Dirbtuvės“ pozicijos id `1` ir bandė perskaityti (`GET`) bei pridėti kandidatą (`POST`), abu kartus gavo `404 Pozicija nerasta`, o duomenys nepasikeitė. Įrodymas: `tests/test_isolation.py`, `test_organization_cannot_read_or_change_data_of_another_organization`.

**Rolės**  Veiksmas – organizacijos ribinės zonos keitimas (`PUT /api/settings`). Rolę tikrina funkcija `check_admin` (`app/api.py`). Su `admin` role atsakymas `200` ir zona pakeista; su `hr` role – `403 Veiksmas leidžiamas tik administratoriui`, zona nepakeista. Įrodymas: `tests/test_settings.py`, `test_hr_cannot_change_settings_but_admin_can`. Antras patikrinimas – `check_staff`: rolė `kandidatas` gali tik pateikti CV, o kandidatų sąrašo, būsenos keitimo ir pozicijų valdymo užklausos grąžina `403 Veiksmas leidžiamas tik HR darbuotojams`; be to, kandidatui API negrąžina balo (`submit_candidate`). Įrodymas: `tests/test_positions.py`, `test_candidate_cannot_manage_positions` (403) ir `tests/test_candidates.py`, `test_candidate_submits_cv_without_seeing_score_and_hr_sees_it` (kandidatas balo nemato).

**Kliento konfigūracija**  „UAB Kodo Dirbtuvės“ administratorius pakeitė ribinę zoną iš 50–65 į 40–50. Tas pats kandidatas (balas 58,33) toje organizacijoje gavo TINKAMAS, o „UAB Duomenų Namai“, kur zona liko 50–65, – PERŽIŪRĖTI RANKINIU BŪDU. Nustatymas saugomas `organizations` lentelės eilutėje, todėl keičiasi tik vienos organizacijos elgesys. Įrodymas: `tests/test_settings.py`, `test_review_zone_change_affects_only_own_organization`; rankinis bandymas – README 7 žingsnis. Pakeitus zoną, API iš naujo įvertina jau esamus organizacijos kandidatus (`reevaluate_candidates`).

**API užklausa**  `GET /api/positions/1/candidates` su `kodo_hr` žetonu (`Authorization: Bearer <žetonas>`). API naudotoją randa pagal žetoną duomenų bazėje, poziciją ir kandidatus – taip pat duomenų bazėje. Serverio proceso atmintyje tarp užklausų nieko nesaugoma, todėl užklausą gali aptarnauti bet kuris procesas. Konteineryje paleisti du Uvicorn procesai (`WEB_CONCURRENCY=2`); kai vienu metu išsiunčiama 30 užklausų, visos atsako `200`, o atsakymo antraštė `x-process-id` rodo, kad tą patį žetoną sėkmingai priėmė abu procesai (README 9 žingsnis). Kiekviena serverio gija naudoja savo SQLite ryšį (`app/storage.py`, `Storage.connection`): vienas bendras ryšys lygiagrečiose užklausose sukeldavo klaidas.

**Vietinis paleidimas**  Po Docker Desktop įdiegimo – `docker compose up --build` (README „Paleidimas konteineriuose“). `compose.yaml` perduoda aplinkos kintamuosius `DATABASE_PATH` ir `WEB_CONCURRENCY` (reikšmes galima pakeisti `.env` faile, pavyzdys – `.env.example`); `app/storage.py` skaito `DATABASE_PATH`, o Uvicorn pats skaito `WEB_CONCURRENCY`. Duomenų bazė saugoma Docker tome `data`, todėl išlieka perkrovus konteinerį.

## Architektūros dokumentas ir AI

### Kas pasikeitė nuo I etapo ir kodėl

**Pradinis projektas**  [I etapo projektavimo dokumentas](1-etapo-projektavimo-dokumentas.md), 2–5 skyriai.

| I etapo planas | Galutinis sprendimas | Pakeitimo priežastis ir pasekmė |
| --- | --- | --- |
| Ribinė zona fiksuota – 50–65 visoms pozicijoms | Ribinė zona yra organizacijos nustatymas (numatytoji 50–65), keičia administratorius | I etape tai buvo įvardyta kaip rizika („neaišku, kaip nustatyti ribas“). Perkėlus į organizacijos nustatymą, variklis gauna zoną parametru ir nepriklauso nuo DB; kiekviena organizacija gali pasirinkti, kiek kandidatų tikrinti rankiniu būdu |
| Naudotojai – HR darbuotojas ir kandidatas | Trys rolės: `kandidatas` (pateikia CV), `hr` (pozicijos, kandidatai, būsenos) ir papildoma `admin` (dar ir organizacijos nustatymai) | Kandidatas priskirtas organizacijai, todėl jam galioja ta pati izoliacija: jis mato tik tos organizacijos pozicijas. Kandidatas nemato savo balo ir kitų kandidatų – sprendimą priima HR, kaip numatyta I etape. Administratoriaus rolė atsirado, nes organizacijos nustatymą turi keisti ne kiekvienas HR darbuotojas |
| Pozicijos reikalavimų valdymas – kūrimas ir redagavimas (I etapo 2 skyrius) | Pilnas CRUD: `POST`, `GET`, `PUT`, `DELETE /api/positions` (`app/api.py`); sąsajoje forma su laukeliais kiekvienam kriterijui ir mygtuku „Išvalyti formą“ | Kriterijai sukuriami per registrą `CRITERION_TYPES`, todėl API nepriklauso nuo konkrečių kriterijų. Klaidingos reikšmės (lygis ne 1–5, svoriai ne 1,0) atmetamos jau išsaugant poziciją. Naujas sprendimas, kurio I etape nebuvo: pakeitus poziciją, jos kandidatai įvertinami iš naujo (`reevaluate_candidates`), nes kitaip sąraše liktų pasenę balai. Ištrinant poziciją, ištrinami ir jos kandidatai |
| Kandidatūros būsenos keitimas (I etapo 2 skyrius) | `PUT /api/candidates/{id}/status`: NEPERŽIŪRĖTA, PATVIRTINTA, ATMESTA, TOLESNEI PERŽIŪRAI | Būsena saugoma atskirai nuo variklio rekomendacijos: rekomendacija lieka sistemos siūlymu, būsena – HR sprendimu. Perskaičiavus balą būsena nesikeičia |
| Išsilavinimas – tik prielaidoje (I etapo 1 skyrius), taisyklių nebuvo | Kriterijus `EducationCriterion` (`app/domain/criteria/education.py`): lygių eilė vidurinis – daktaras, balas = min(kandidato eilės nr. / reikalaujamo eilės nr., 1) × 100 % | Taisyklę sukūriau pagal įgūdžio kriterijaus (2 taisyklė) pavyzdį, kad elgesys būtų nuoseklus. Pridėtas kaip naujas failas ir viena eilutė registre; variklis nepakeistas |
| Ribinio scenarijaus „silpniausi kriterijai“ (I etapo 3 skyrius) | Variklis grąžina `weakest_criteria`: nežinomi kriterijai ir žemiausią procentą turintys (jei mažiau nei 100 %) | I etape tai buvo tik scenarijaus aprašyme, taisyklės nebuvo; apibrėžiau taip, kad scenarijaus pavyzdys duotų „SQL (33 %), Docker (nežinoma)“ (`tests/test_engine.py`) |
| Kriterijų sąrašas variklyje | Kiekvienas kriterijus atskirame faile, registras `CRITERION_TYPES` | II etape visi kriterijai ir `if` grandinė buvo viename faile, todėl naujas kriterijus keistų esamą failą. Išskaidžius, naujam kriterijui nebereikia keisti nei variklio, nei esamų kriterijų failų (žr. „Pagrindinis kokybės atributas“) |
| Kokybės atributo bandymas: naujas kriterijus „sertifikatai“, pridedamas atskiru commit'u, o `git diff` rodo nepakeistus senus failus | Kriterijaus „sertifikatai“ neįgyvendinau. Atributas ir sėkmės kriterijus tie patys, bet bandymas automatizuotas: `tests/test_extensibility.py` prideda kriterijų „įgūdžių skaičius“ ir palygina rezultatus | Sertifikatams reikėtų naujo kandidato lauko ir papildomų pakeitimų saugykloje, API ir formoje, o sistemai jie nereikalingi. Testą galima paleisti viena komanda bet kuriame repozitorijos būvyje, o ne tik prieš ir po tam skirto commit'o. Kodo palyginimas išliko: testas įkeltas atskiru commit'u |
| SQLite „pradiniam prototipui“ | SQLite liko ir galutinėje versijoje, failas Docker tome | Vienas konteineris ir paprastas paleidimas. Kelis procesus palaiko, nes būsena faile, o ne atmintyje. Apribojimas: visi procesai turi būti toje pačioje mašinoje; keliems serveriams reikėtų PostgreSQL |

### AI panaudojimas

| Įrankis ir užduotis | Kas sugeneruota ir panaudota | Ką atmetėte ar perrašėte ir kodėl | Kaip patikrinote |
| --- | --- | --- | --- |
| Claude Code – II etapo prototipo testai | Variklio, API, saugyklos, sąsajos testų kodas pagal I etapo taisykles | Man patiko sugeneruoti testai, todėl juos ir palikau. Mano manymu, jie gerai patikrino funkcionalumą ir atitiko reikalavimus | Palyginau pagal reikalavimus ir paleidau testus pagal I etapo scenarijų lentelę |
| Claude Code – III etapo SaaS dalis | Prisijungimas su žetonais, rolės (įskaitant kandidatą), išsilavinimo kriterijus, pozicijų CRUD su forma, Docker failai | AI siūlė dalį I etapo funkcijų (pozicijų redagavimą, būsenas, kandidato rolę) tik paaiškinti dokumente – nusprendžiau jas įgyvendinti, kad sistema atitiktų I etapo planą.  | `pytest` (visi testai praeina), rankinis bandymas su `curl` ir naršykle: svetima pozicija – 404, HR keičiant nustatymus – 403 |
| Claude Code – III etapo README ir ataskaita | Paprašiau, kad sugeneruotų README ir ataskaitos failų tekstus pagal markdown formatavimą | Kai kuriuos dalykus perrašiau savais žodžiais, nes man nepatiko formulavimas, pasirodė kiek nenatūralus  | Perskaičiau ir įvertinau |

**AI kaip sistemos funkcija**  Sistemoje AI nenaudojamas – sprendimą priima taisyklėmis pagrįstas variklis.
