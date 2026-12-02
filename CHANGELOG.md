# Changelog

## [0.0.7] - 2026-11-29
### Tillagt
- Ikon på kalenderentiteten via `icons.json`: `mdi:hockey-sticks` som standard, `mdi:record-circle` när en match är live (state "on")
- Entitetsnamnet flyttat till översättning (`_attr_translation_key` + `entity.calendar.kalender.name` i strings.json/en.json) istället för hårdkodat `_attr_name`

## [0.0.6] - 2026-11-29
### Ändrat (arkitektur, enligt projektets uppdaterade kvalitetskrav)
- `ConfigEntry.runtime_data` istället för `hass.data` – ny modul `runtime.py` med `IbisRuntimeData`
- All filtrering/sortering/tidsjämförelse flyttad ut ur entity-properties till ren, HA-fri logik i `summaries.py` (live-match, nästa match, matcher i intervall)
- Match-parsing bruten ut till egen `parsing.py` (ren funktion, ingen aiohttp-import) – testbar isolerat
- `models.py`: `Match` och `IbisData` som frozen dataclasses med `slots=True`, inga HA/aiohttp-beroenden
- `StrEnum` för `ObjectType` (venue/team), `IntEnum` för `MatchStatus` och `ObjectTypeId` (ersätter lösa int-konstanter)
- `Final`-typade konstanter i `const.py`
- Coordinatorn beräknar och lagrar `IbisData` en gång per uppdatering – entities gör noll beräkning
- Repairs: skapar en issue (`object_not_found`) om konfigurerad hall/lag inte längre hittas (HTTP 404), med instruktion att lägga till integrationen på nytt
- 18 pytest-tester för parsing och live/nästa-match-logik (körs utan nätverk, utan Home Assistant, utan aiohttp)

### Känd begränsning
- `auth.py`, `api.py`, `coordinator.py`, `config_flow.py`, `calendar.py`, `__init__.py` kräver aiohttp/Home Assistant för att köras – endast syntaxkontrollerade (py_compile) i den här sessionen, ej körda. Förväntas fungera i en miljö med dessa paket installerade.

## [0.0.5] - 2026-11-29
### Ändrat
- Namnsökning i config flow – användaren skriver hallens/lagets namn, väljer sedan bland träffarna
- Rättade objekttyp-konstanter: OBJECT_TYPE_TEAM=1, OBJECT_TYPE_VENUE=8 (bekräftade från search-API)
- Tydligare felmeddelanden med HTTP-statuskod i loggen

## [0.0.4] - 2024-11-22
### Fixat
- TOKEN_EXPIRY_BUFFER saknades i const.py (ImportError vid start)

## [0.0.3] - 2024-11-22
### Ändrat
- Samma som 0.0.2 (testversion)

## [0.0.2] - 2024-11-22
### Tillagt
- Stöd för lag i config flow
- Kalenderentitet för lag

## [0.0.1] - 2024-11-20
### Tillagt
- Kalenderentitet för anläggning
- Config flow med hall-ID
- Auth: startkit + handshake
- Dynamisk polling (30s live / 15min idle)
