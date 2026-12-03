# Innebandy för Home Assistant

> **Varning:** Integrationen använder inget officiellt, dokumenterat API. Den kan
> sluta fungera utan förvarning, och användningen kan stå i strid med
> innebandy.se:s villkor – använd på eget ansvar.

Visar matcher för en innebandyhall eller ett lag från stats.innebandy.se som
kalender och sensorer i Home Assistant.

## Installation (HACS)
1. HACS → Integrationer → ⋮ → Anpassade arkiv → lägg till repot som *Integration*.
2. Installera **Innebandy** och starta om Home Assistant.
3. Inställningar → Enheter & tjänster → Lägg till integration → **Innebandy**.
4. Välj hall eller lag och sök på namnet.

## Vad den gör
**Kalender** per hall eller lag med alla matcher för säsongen.

**Sensorer**
| Sensor | Värde | Attribut i urval |
|---|---|---|
| Nästa match | starttid | lag, hall, tävling, koordinater, TV- och biljettlänk, domare |
| Pågående match | ställning | periodresultat, skott, utvisningar, senaste mål |
| Senaste resultat | slutresultat | periodresultat, utfall, publik |
| Senaste utfall (lag) | vinst/oavgjort/förlust | – |
| Tabell *tävling* (lag) | placering | poäng, matcher, målskillnad, hela tabellen |
| *Spelare* (lag, valfritt) | poäng | mål, assist, matcher, utvisningsminuter |

Matchsensorerna visar lagets logga. Hela tabellen (`table`) sparas inte i
historiken. Tabellsensorer skapas för lagets tävlingar vid start; en ny
tävling under säsongen kräver omladdning av integrationen.

**Event**
- `innebandy_match_event`: `goal`, `assist`, `penalty`, `match_started`,
  `period_ended`, `period_started`, `match_ended` – med match, ställning,
  period, tid och (för mål, assist, utvisning) spelare och lag.
- `innebandy_match_changed`: `time`, `venue`, `cancelled`, `postponed` –
  med gammalt och nytt värde.

Händelser som redan fanns när Home Assistant startade skickas inte.

**Uppdatering**
- Matcher var 15:e minut. Från 30 minuter före avspark och under match var
  30:e sekund – för lag bara via `livematches` för den aktuella tävlingen.
- Mål, utvisningar och skott för pågående matcher.
- Tabell och spelarstatistik var 6:e timme och direkt efter slutsignal.

**Alternativ** (kugghjulet): säsongs-ID (0 = automatiskt) och, för lag,
spelar-ID:n att följa. Byt hall/lag: ⋮ → *Konfigurera om*.

Exempel på automationer finns i `examples/`.

## API
Integrationen använder IBIS API v2 (api.innebandy.se). Specen finns här:
<https://api.innebandy.se/v2/swagger/v2/swagger.json>

## Tider
Matchtider från API:et saknar tidszon och tolkas som svensk lokal tid
(Europe/Stockholm) samt normaliseras till UTC internt.

## Felsökning
- **Debugloggning:** Inställningar → Enheter & tjänster → Innebandy → ⋮ →
  *Aktivera felsökningsloggning*. Loggar varje anrop (metod, sökväg, HTTP-status,
  svarstid), token-förnyelser, retries och en sammanfattning
  per uppdatering (antal matcher, live, antal anrop, nästa intervall).
  Token, hemligheter och request-body loggas aldrig. Alternativt i YAML:
  ```yaml
  logger:
    logs:
      custom_components.innebandy: debug
  ```
- **Diagnostik:** ⋮ → *Ladda ned diagnostik*. Innehåller status för
  coordinator och autentisering, API-räknare (anrop, retries, fel, senaste status)
  och antal matcher per status – inga namn, ID:n eller hemligheter.
