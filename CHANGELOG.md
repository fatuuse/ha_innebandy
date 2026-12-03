# Changelog

## [0.1.0] - 2026-12-03
### Fixat
- `MatchStatus` följer API-specen: 2 = pågår, 3 = periodpaus. Tidigare räknades bara 3 som live och pågående matcher (2) blev okända
- Aktuell säsong läses från `IsCurrentSeason` (enligt specen)
- Integrationen stänger inte längre HA:s aiohttp-session själv (HA förbjuder det; sessionen stängs av HA vid avstängning). Config flow använder en session per flöde
- Matchdetaljer och tabeller kastas inte bort om klassen laddats på nytt (kontroll mot undantag i stället för typ)
- mypy-fel i `summaries.py` (typ för tabellattributet)

### Tillagt
- Sensor **Senaste resultat** (slutresultat, periodresultat, utfall) och för lag **Senaste utfall** (vinst/oavgjort/förlust)
- Tabellsensor per tävling för lag (placering, poäng, målskillnad; hela tabellen som attribut som inte sparas i historiken)
- Spelarsensorer: följ spelare via spelar-ID i alternativen (poäng, mål, assist, matcher, utvisningsminuter, bild)
- Fler attribut: periodresultat, TV- och biljettlänk, domare, publik, hallens koordinater, lagets logga som bild
- Pågående match: skott, utvisningar per lag och senaste mål
- Fler event-typer i `innebandy_match_event`: `penalty`, `match_started`, `period_ended`, `period_started`, `match_ended`
- Nytt event `innebandy_match_changed` när en match får ny tid eller hall, ställs in eller skjuts upp
- Snabbpolling från 30 min före avspark; för lag via `livematches` för aktiva tävlingar
- Mål och utvisningar känns igen via `/matcheventtypes` (reserv: ställningen ökar)
- Tabell och spelarstatistik hämtas var 6:e timme och efter slutsignal
- Event `innebandy_match_event` för varje nytt mål och assist under pågående match, från `matches/{id}` (`Events`). Mål som fanns före start skickas inte
- Debugloggning per API-anrop (metod, sökväg, status, svarstid), token-förnyelse, retries och sammanfattning per uppdatering – utan token/hemligheter
- `diagnostics.py`: coordinator-status, autentiseringsstatus, API-räknare (`ApiStats`) och matchstatistik, utan namn/ID:n
- `exceptions.py`: `IbisError`, `IbisApiError`, `IbisConnectionError`, `IbisAuthError`
- `entity.py`: gemensam basklass (`has_entity_name`, `unique_id`, `DeviceInfo` som tjänst)
- Översatta felmeddelanden (`exceptions`) för `UpdateFailed`/`ConfigEntryError`, översatt typval (selector) och options-strängar
- `async_migrate_entry`-stub, update listener som laddar om vid ändrad säsong
- Automatisk säsong: options-värde 0 (standard) hämtar aktuell säsong från `/public/seasons`, fallback 44
- Reconfigure-flöde: byt hall/lag utan att ta bort integrationen (Repairs-texten pekar dit)
- Live-polling för lag hämtar bara tävlingar med pågående match och slår ihop med övriga
- HA-tester i `tests_ha/` (config flow, reconfigure, options, setup/unload, sensorer, retry, Repairs, diagnostik) och CI-jobb `pytest-ha`
- `examples/spelare_mal_assist/`: blueprint och automation för notis när en spelare gör mål eller assist
- Nya tester: saknat lag/hall ger 404-fel, cache av tävlingar, timeout → `IbisConnectionError`, startkit-fel → `IbisAuthError`, API-räknare
- Brand-ikon i `custom_components/innebandy/brand/` (`icon.png`, `icon@2x.png`) för HACS och Home Assistant
- `categories` i `manifest.json`

### Ändrat
- Sensorer: `entity_description`; **Nästa match** är `TIMESTAMP` (datetime), ingen `state_class`, `None` i stället för "none"
- Nätverksfel, timeouts och token-fel fångas och blir `UpdateFailed` (retry) i stället för ohanterade undantag; config flow visar `cannot_connect`
- Egen aiohttp-session per config entry (egen cookiejar för handshake), stängs vid unload; config flow använder kortlivade sessioner
- Lagets tävlingar cachas i 6 h och tävlingarnas matcher hämtas parallellt
- 404 för hall/lag ger fel (och Repairs-issue) i stället för tom lista
- Repairs-issue-ID baseras på entry-ID
- `strings.json` på engelska; `sv.json`/`en.json` kompletta
- Entity-attribut förberäknas i coordinatorn (`IbisData`), inga beräkningar i properties
- Inga `assert` eller `# type: ignore` kvar i integrationen; options flow utan egen `__init__`
- `hacs.json`: kräver Home Assistant 2025.2; `manifest.json`: `integration_type: service`
- Testdata använder påhittade namn och ID:n
- Alla exempel ligger direkt i `examples/` med egna filnamn
- HACS installerar från release-zippen `innebandy.zip` (`zip_release`) i stället för repots källkod
