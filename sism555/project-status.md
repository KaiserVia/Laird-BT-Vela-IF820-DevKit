# Project Status – IF820 Integration in sism555

Stand: 2026-06-16
Strategie: **Klein anfangen.** Zuerst nur prüfen, dass Verdrahtung + Toolchain laufen
(Lebenszeichen vom Modul). Alle größeren HW-/SW-Änderungen sind als Backlog notiert und
werden später Stück für Stück abgearbeitet. Detail-Hintergrund: `Doku/IF820_EZSerial_Konzept_Mapping.md`.

---

## ⚠ Merker: Spannungsversorgung instabil (2026-06-21)

**Unbedingt merken / noch offen.** Symptom: Der PC findet `VIASIS_12SC3456` nur schlecht und
**verliert die Verbindung wieder**; zeitweise erscheinen **gleichzeitig** `Fehler Bluetooth`
*und* `Fehler GSM/GPRS` (Version 5.88 läuft).

Verdacht: **Brownout auf der gemeinsamen 3,3-V-Versorgung.** Das IF820 wird über Fly-Leads
(J4/J5) aus der Hauptplatine gespeist; Sende-Stromspitzen von BT und/oder LTE lassen die Schiene
einbrechen → Modul(e) resetten → Gerät „verschwindet" und kommt wieder. Frühere Indizien:
flackeriger Loopback (erst 1/6 Byte) = marginale Kontakte/Versorgung.

To-Do, wenn wir das angehen:
- DVK testweise über **eigenes USB** versorgen (nur GND + UART teilen) → bleibt es stabil, ist
  es die 3,3-V-Speisung/Kontaktierung.
- **3,3 V unter Last messen** (Oszi/Logikanalysator), Stromreserve prüfen, Stützkondensatoren,
  solide Kontakte an J4/J5.
- Wechselwirkung mit **LTE-Modem-TX** prüfen (gemeinsame Schiene? gleichzeitiges Wegbrechen
  beider Funkmodule deutet darauf hin).
- Optional Firmware-Diagnose: `@E,…,BOOT,…`-Events mitlesen (= Reset-Nachweis); Sleep testweise
  aus (`SSLP,L=00`).

---

## Phase 0 – Bring-up / Lebenszeichen (JETZT)

**STATUS 2026-06-16: ERREICHT.** `/PING` -> `@R,001D,/PING,0000,R=0000006C,F=A6DC` bei
115200 empfangen (45 Byte, sauber), IF820 erkannt ("Bluetooth IF820: 115200"). Ursache der
anfaenglichen RX=0-Fehler: die UART-Kabel waren nicht gekreuzt (RTS<->CTS und TxD<->RxD
vertauscht). Nach korrekter Kreuzung (MCU-CTS<->BT-RTS, MCU-TxD<->BT-RxD) lief der /PING
sofort durch. CTS liegt jetzt auf LOW. TxD/RxD, Pegel, Baudrate und
Toolchain damit bestaetigt.

**Update 5.84:** Flow Control (STU F=1) + CTS/RTS-Leitungen verifiziert: CTS=LOW unter FlowCtl
(Modul treibt RTS aktiv), `/PING` ueber Normalpfad (CTS respektiert) liefert `@R`. 4-Draht-UART
komplett ok. CTS-Bypass-Hack damit nicht mehr noetig. Wurzelursache war nicht gekreuzte
Verkabelung (RTS<->CTS, TxD<->RxD).

**Update 5.85/5.86:** Erkennung auf Normalpfad aufgeraeumt (Debug-Probe + CTS-Bypass entfernt).
Generische Flow-Control-Verwaltung eingebaut: `bt_get_flowcontrol()` / `bt_set_flowcontrol()` /
`bt_ensure_flowcontrol()` mit Dispatch je Modultyp + `default`-Fangnetz (neues Modul wird nicht
still durchgewunken). IF820 voll implementiert: GTU-Abfrage -> bei Bedarf STU F=01 + /SCFG ->
Verifikation per GTU. Flash-Write nur wenn noetig (schont Flash). RN4678/Laird als TODO-Stubs.

**Update 5.87:** BT-Name generisch (Name = VIASIS_<serno>): `bt_get_name()` / `bt_set_name()` /
`bt_ensure_name()`, gleiche Dispatch-Logik + `default`-Fangnetz. IF820: GDN-Abfrage -> bei Bedarf
`SDN$` (schreibt direkt RAM+Flash) -> Verifikation per GDN. Schreibt nur, wenn Name noch nicht
VIASIS_<serno> ist; ohne gesetzte Seriennummer wird uebersprungen. RN4678/Laird als TODO-Stubs.

**Update 5.88:** Bugfix Name. `SDN`/`GDN` haben einen Typ-Parameter `T` (0=BLE, 1=BT-Classic).
Bisher nur BLE-Name (T=0 default) gesetzt -> PC sah im SPP-Scan weiter den Werks-Classic-Namen
"EZ-Serial <MAC>_BT". Jetzt werden BEIDE gesetzt (`SDN$,T=00` und `SDN$,T=01`) und beide
geprueft. Hinweis: BLE-Name ist sofort aktiv, der BT-Classic-Name wird ggf. erst nach
Modul-Power-Cycle im Inquiry sichtbar (SDN$ persistiert in Flash).

Ziel: `/PING` an den IF820 senden und `@R,...,/PING,0000` zurückbekommen. Damit sind
UART-Verdrahtung, Pegel und Toolchain bewiesen. Bewusst **ohne** Steuerpins, ohne SPP-Verbindung.

### Hardware (DVK, Chip-Antennen-Variante)

Versorgung **nur über USB** (einfachster Fall, kein externes 3,3 V):

| Jumper | Stellung | Zweck |
|--------|----------|-------|
| J6 (Ext 5V) | **gesteckt** | 5 V von USB → Onboard-LDO |
| J4 (VBAT) | **gesteckt** (wieder einsetzen) | LDO 3,3 V → Modul VBAT |
| J5 (VDDC/VDDIO) | **gesteckt** (wieder einsetzen) | LDO 3,3 V → Modul VDDIO |
| J9 (Strommessung) | gesteckt | Modulversorgung geschlossen |

PUART zum Mainboard – diese **4 Jumper ABZIEHEN** und Fly-Leads auf die **Modulseite** legen
(trennt den RP2040 von den Leitungen):

| Signal | DVK-Header | → Mainboard (LPC1766 / MUX) |
|--------|-----------|------------------------------|
| P_UART_TXD | J1.24 | RXD1 (P2.1) |
| P_UART_RXD | J1.20 | TXD1 (P2.0) |
| P_UART_RTS | J1.22 | CTS (P2.2) |
| P_UART_CTS | J1.18 | RTS (P1.15) |
| GND | J2.1 | GND (gemeinsame Masse Pflicht) |

Hinweise:
- TX/RX gekreuzt (Modul-TXD → MCU-RXD usw.).
- Für `/PING` reicht prinzipiell TXD/RXD/GND; RTS/CTS trotzdem mitverdrahten, weil
  `Init_BT_ch()` den CTS-Pegel prüft. Flow Control bleibt in SW aber AUS (Default F=00).
- **Während des Tests kein Handy/PC per Bluetooth verbinden** → Modul bleibt im Kommandomodus
  (CYSPP-Pin floating = Command Mode), sonst antwortet `/PING` nicht.
- CYSPP-/CONNECTION-/CP_ROLE-/LP_MODE-Pins bleiben **unverdrahtet** (floating).

### Software (sism555)

- [ ] `btio.h`: Modultyp-Konstante `#define IF820 82` (oder freier Wert), siehe Frage 6 unten.
- [ ] `btio.h`: für Testphase **Baudrate 115200** für BT **und** LTE.
      `BT_BAUD` → 115200, `GSM_BAUD` → 115200 (temporär, später zurück auf 307200/460800).
- [ ] `btio.h`: EZ-Serial-Textmakros: `/PING`, Antwort-Token `@R` / `,0000` / `/PING`.
- [ ] Modulerkennung erweitern (siehe Frage 5): im Auto-Detect bei 115200 `/PING` senden,
      auf `@R,...,/PING,0000` prüfen, bei Erfolg `fp.btmodem=IF820`.
- [ ] Security: **nur SSP „Just Works"** (Factory-Default-SSP belassen), Legacy-PIN
      (`SBTPIN` / `AT+BTK`) **auskommentieren**.
- [ ] Power: Modul **dauerhaft an** lassen – keine Enable-/Power-Cycle-Logik (siehe Frage 4).

### Erfolgskriterium Phase 0
Firmware flashen → über RS232-Terminal die BT-Init/Detect anstoßen → `/PING` geht raus,
`@R,...,/PING,0000` kommt zurück → „IF820 erkannt". Mehr nicht.

---

## Backlog – später, Stück für Stück

### HW-Erweiterungen (verschoben, weil zu viele Änderungen auf einmal)
- [ ] **CONNECTION-Pin** (aktiv LOW) an MCU-Eingang / I2C-Expander → Verbindungserkennung
      (ersetzt RN4678-Status-GPIO). *Voraussetzung für sauberes Connect/Disconnect.*
- [ ] **CYSPP-Pin** an MCU-GPIO (Output) → Daten/Kommandomodus umschalten + SPP-Trennen.
      *Voraussetzung für Reconfig zur Laufzeit und für den 6-Min-Timeout-Disconnect.*
- [ ] **CP_ROLE-Pin** fest HIGH (Peripheral) oder floating.
- [ ] **LP_MODE-Pin** (nur falls Stromsparen gewünscht).
- [ ] **Power/Enable-Konzept**: Modulversorgung (VBAT/VDDIO) schaltbar **oder** Deep Sleep
      (`SSLP` + LP_MODE) statt komplettem Power-Cycle.

### SW-Erweiterungen
- [ ] **Zielbaudrate** 307200 bzw. 460800 mit Flow Control: `STU,B=<hex>,F=01` → Host-Baud
      nachziehen → `/SCFG`. **Vorher mit Oszi prüfen** (nicht-Standard-Baud, Taktfehler <3 %).
- [ ] **Legacy-PIN** wieder aktivieren (`SBTPIN`, 6-stellig aus Seriennummer) – falls SSP
      Just Works nicht reicht.
- [ ] **Persistenz**: vollständige Konfig per `/SCFG` in Flash sichern.
- [ ] **SPP-Datenmodus-Handling**: transparenter Betrieb, Verbindungs-/Trenn-Logik über
      CYSPP/CONNECTION (ersetzt `$$$`/`---`-Logik in `btio.c`).
- [ ] **Gerätename** `SDN,N=VIASIS_<serno>` setzen (BT-Classic-Anzeige bekommt `_BT`).
- [ ] **Sendeleistung** `STXP` auf Max.
- [ ] `btio.c`-Funktionen anpassen: `test_BT`, `send_bt_info`, `set_bt_name`, `set_bt_pin`,
      Timeout-Disconnect in `measure.c`.

### Eval-Tests (aus `Doku/BT-Evalkit-Tasks.md`) – nach Phase 0
- [ ] Test 1 Grundkommunikation transparent
- [ ] Test 2 Flow Control CTS/RTS
- [ ] Test 3 Baudratenwechsel + persistent
- [ ] Test 4 Command-/Datenmodus (CYSPP-Pin)
- [ ] Test 5 Factory Reset + Rekonfig
- [ ] Test 6 Verbindungserkennung (CONNECTION-Pin)
- [ ] Test 7 Xmodem-1K Durchsatz
- [ ] Test 8 Power Cycling
- [ ] Test 9 CTS-Pause (UART1-Sharing)
- [ ] Test 10 BLE Discovery + Classic SPP
- [ ] Test 11 Reichweite / Leistung
- [ ] Test 12 Timing nach Reboot


---

## Fehler-Codes (DTC) — Mechanismus & Registry  (ab Version 5.09)

> **Altes Schema (DTCBASE + `__LINE__`) abgelöst ab Version 5.09.**
> Siehe `Doku/Diagnose-Codes_Konzept.md` und den vollständigen Katalog `Doku/Diagnose-Codes.csv`.

Jeder Fehler hat einen **festen, lesbaren, stabilen** 5-stelligen Code (11001–99999), der sich
bei Quellcode-Änderungen nicht verschiebt. Der Code identifiziert Subsystem und Fehlerart.

**Ausgabe am Terminal:** `Fehler <Code> <Subsystem>` (z. B. `Fehler 11001 Bluetooth`).
Der Code wird zusätzlich in den Flash protokolliert (`protocol(code)`).

**Subsystem-Bereiche:**

| Bereich | Subsystem | Datei |
|---------|-----------|-------|
| 11xxx | Bluetooth | btio.c |
| 12xxx | GSM/LTE | gsmio.c |
| 13xxx | Menue/Kommunikation | sicom.c |
| 14xxx | MQTT | mqtt.c |
| 15xxx | GPS | gpsio.c |
| 16xxx | Flash/Speicher | flash.c |
| 17xxx | System | main.c |
| 18xxx | Hardware/libtool | libtool.c |
| 19xxx | USB | USB_tools.c |
| 20xxx | Systemtest | sictst.c |

**Neuen Code anlegen:** Nächste freie laufende Nummer im Subsystem-Bereich wählen →
Zeile in `Doku/Diagnose-Codes.csv` eintragen → `dtc_codes.h` per `tools/gen_dtc.py`
neu generieren (oder Header manuell ergänzen) → Konstante an der Fehlerstelle verwenden.

**Technisch:** `dtc_codes.h` definiert die Konstanten (`DTC_BT_PING = 11001` usw.) und
die Makros `puterror(code,v)` / `dtcerr(code)`. `sio.c` leitet den Subsystem-Text aus
`code/1000` ab. `dtc.h` ist leer (Tombstone).


## Update 5.90 — IF820-Zweige + GSM-Baudrate variabel

**Vier BT-Funktionen IF820-fähig gemacht** (`btio.c`): `test_BT`, `send_bt_info`, `set_bt_name`,
`set_bt_pin`. Ursache der DTC10384 war, dass `fp.btmodem>Laird` für IF820 (=82) wahr ist und in
den RN4678-Pfad (`$$$`) lief. Jetzt hat jede Funktion einen eigenen `if (fp.btmodem==IF820)`-Zweig:
- `test_BT`: Lebenstest per `/PING`.
- `send_bt_info`: `/PING` + Ausgabe „Bluetooth IF820".
- `set_bt_name`: setzt eingegebenen Namen per `SDN$,T=00` und `SDN$,T=01` (BLE + Classic).
- `set_bt_pin`: PIN ungenutzt (Just Works) → Hinweis, kein Fehler.

**GSM_BAUD jetzt einstellbar:** war hart auf 115200 (Testphase), ist jetzt die Variable
`gsmbaud` (in `hard.c`, `extern` in `hard.h`), Default **460800** (= ursprünglicher Wert, passt
zu `AT+IPR=460800`). Damit könnte auch DTC20311 zusammenhängen, falls es ein Baud-Mismatch war.
`gsmbaud` ist eine RAM-Variable; für persistente Einstellung müsste sie ins `fp`-Parameterblock
(Flash-Layout-Änderung – separat zu machen).


---

## Update 5.91 — /RBT-Automatik nach Namens-Schreiben

`bt_set_name()` (IF820) sendet nach erfolgreichem `SDN$,T=00`+`T=01` ein `/RBT` und wartet per
Dot-Schleife auf das Boot-Signal. Damit geht der **BT-Classic-Inquiry-Name sofort live** (er wird
beim Modul-Boot aus dem Flash gelesen) — kein manuelles Power-Cycle mehr noetig. Reboot nur, wenn
der Name tatsaechlich (neu) geschrieben wird (einmalig bei Konfiguration).

Offen: **SPP-Datenmodus / "verbinden"** — Geraet wird gefunden/gepairt (Name VIASIS_<serno>), aber
der transparente SPP-Datenkanal braucht die CYSPP/CONNECTION-Steuerpins (HW-Backlog). Das ist der
naechste grosse Schritt.


---

## ⚠ HW-Check offen: Pull-up auf CYSPP-Leitung (IC54 Bit7)

CYSPP (DVK J1.14) ist auf die bestehende BT-Status-Leitung **IC54 Bit7** (= Software-Bit
`BT_LINK`, low-aktiv) gelegt, damit die vorhandene Connect-Logik (`communication_change()` in
libtool.c) die SPP-Verbindung erkennt.

**Zu prüfen / ggf. nachrüsten:** CYSPP **floatet**, wenn keine Verbindung besteht – das Modul
treibt den Pin **nur bei SPP-Connect auf LOW**. Damit „nicht verbunden" zuverlässig als **HIGH**
gelesen wird, braucht die Leitung einen **Pull-up (~10 kΩ gegen 3,3 V)**.

Wichtig: Der alte RN4678-Status-Pin trieb HIGH **aktiv** (push-pull) – die Leitung hat daher
evtl. **keinen** Pull-up. Ohne Pull-up → erratische/falsche Verbindungserkennung (BT_LINK
flackert). Also: Pegel der CYSPP/IC54-Bit7-Leitung im **unverbundenen** Zustand messen; ist er
nicht sauber HIGH, **10 kΩ gegen 3,3 V** ergänzen.

(Sauberer waere der dedizierte CONNECTION-Pin des IF820 – der ist aber am DVK nicht als
Header-Pin herausgefuehrt.)


---

## MEILENSTEIN (5.92): SPP-Datenmodus + Menue ueber Bluetooth funktioniert

Mit **CYSPP (DVK J1.14) -> IC54 Bit7** (ohne harten Pull-up) laeuft die volle Menuebedienung
ueber Bluetooth Classic (SPP):
- Bei SPP-Connect treibt das **Modul CYSPP selbst auf LOW** -> Datenmodus aktiv (transparenter
  UART), und IC54 Bit7 liest LOW -> `BT_LINK` aktiv -> `communication_change()` routet das
  Hauptmenue an UART1. Eingaben funktionieren problemlos.
- Geraetenamen: BLE = `VIASIS_<serno>`, Classic = `VIASIS_<serno>_BT`.

Wichtig: **Keinen harten Pull-up** auf die CYSPP/IC54-Leitung legen — ein erzwungenes HIGH sagt
dem Modul "Kommandomodus" und kann den SPP-Connect verhindern. Das Modul treibt die Leitung
selbst.

**Residual / noch zu beobachten:** Im **unverbundenen** Zustand floatet CYSPP -> IC54 Bit7 kann
erratisch lesen -> evtl. sporadisch falsches `BT_LINK` / Fremdzeichen / Spontan-DTC (z. B. das
fruehere DTC31405). Falls das stoert: in SW abfangen (BT_LINK entprellen / nur stabile Flanke
werten, bzw. EZ-Serial-Events filtern) — NICHT per Pull-up (Konflikt mit SPP-Connect).


---

## Update 5.93 — Geraetename vereinheitlicht (kein _BT)

Auf Wunsch einheitliches Verhalten fuer BEIDE Chips: BLE **und** BT-Classic heissen jetzt gleich
`VIASIS_<serno>` (das `_BT`-Suffix aus 5.88/5.92 wieder entfernt). Hintergrund: der RN4678 kann
gar keine getrennten BLE/Classic-Namen (`SN` setzt EINEN Namen fuer beide, lt.
RN4678-Command-Reference). Damit IF820 und RN4678 gleich aussehen, beim IF820 ebenfalls ein Name
fuer beide (`SDN$,T=00` und `SDN$,T=01` -> identisch). Beim naechsten BT-Init schreibt
`bt_set_name` den Classic-Namen einmal um (+/RBT), danach zeigen beide Transporte `VIASIS_<serno>`.


---

## Update 5.95 - Sicheres Pairing = bestehende App-Layer-PIN (fuer IF820 aktiviert)

Entscheidung Sicherheit: KEIN BT-Pairing-Passkey (beim IF820 headless nur ueber den als
"obsolete" markierten Fixed-Passkey moeglich; Classic braeuchte einen Laufzeit-BTPIN-Handler).
Stattdessen die **bereits vorhandene, erprobte App-Layer-PIN** nutzen - sie sitzt auf der
Menue-/Datenebene und ist damit transportunabhaengig (wirkt identisch ueber Classic SPP, BLE,
RS232 -> gleich auf Windows, Android, iOS).

Mechanik (war fuer RN4678 schon aktiv):
- communication_change() setzt bei BT-Verbindung bt_pininit=1 -> statt Menue wird T_pin-Prompt
  gesendet (libtool.c).
- PIN-Eingabe-Handler in sicom.c (~2128-2150): Ziffern als '*' quittiert, Vergleich gegen
  fp.btpin (6-stellig aus Seriennummer). Treffer -> Hauptmenue. 6 Fehlversuche -> Reset.
  Trennen -> bt_pininit=0.

Aenderungen 5.95:
- libtool.c:1044: Bedingung erweitert -> `fp.btmodem==Roving || fp.btmodem==IF820`.
- btio.c IF820-Zweig: fp.btpin (=atoi(serno)*10000 + letzte4Digits) jetzt auch fuer IF820
  berechnet (vorher erst nach dem IF820-Early-Return, also uebersprungen).

Hinweis: PIN schuetzt nur BT-Verbindungen, nicht den lokalen RS232-Zugang (wired = trusted).
Verschluesselung des Funklinks (LE Secure Connections + Bonding) kann spaeter zusaetzlich ueber
SSBP konfiguriert werden, ist aber von der Zugangs-PIN unabhaengig.


---

## Update 5.96 - BT_BAUD IF820 = 460800, zentral an EINER Stelle

Einzige Stellschraube: `#define IF820_BAUD 460800` in btio.h. Alles leitet sich ab:
- `BT_BAUD` nutzt IF820_BAUD.
- STU-Kommando wird zur Laufzeit aus IF820_BAUD gebaut (8 Hex-Ziffern), kein hartcodierter
  Baud-String mehr (T_stuf1 entfernt -> T_stu_post = nur noch Suffix A/C/F/D/P/S).
- Erkennung/Erstkonfiguration nutzen IF820_BAUD bzw. IF820_FACTORY_BAUD (115200, fix).

Baudwechsel-Mechanik (laut Doku Example 1 / Abschnitt 2.5.3 "protected settings"):
STU ist protected. Ablauf: STU (RAM) auf alter Baud senden -> Antwort kommt noch auf alter Baud
-> Host auf Zielbaud umstellen (Init_BT_ch(IF820_BAUD)) -> /SCFG auf neuer Baud -> Flash +
verifiziert. So kann kein Lockout entstehen (Flash-Write nur wenn Kommunikation auf neuer Baud
klappt). Umgesetzt in bt_set_flowcontrol() (STU setzt Baud UND F=01 zusammen).

Erkennung (init_bluetooth): zuerst /PING @ IF820_BAUD (konfiguriertes Modul), sonst @ 115200
(Werksmodul). Bei Werks-Baud wird per bt_set_flowcontrol() auf Zielbaud umgestellt+gesichert.
Erstinbetriebnahme laeuft automatisch: main.c:160 ruft bei fehlendem test_BT() init_bluetooth().

Aendern auf z. B. 921600: nur IF820_BAUD anpassen. Hinweis Doku: nicht-Standard-Baud <3 %
Taktfehler, mit Oszi/Logikanalysator pruefen; LPC1766-UART1-Teiler muss die Rate sauber treffen.


---

## Update 5.97 - Bugfix: Baud-Selbstheilung (Modul hing auf alter Baud)

Symptom (5.96): nach Umstellung auf 460800 kam ueber die BT-Verbindung nur Muell an.
Ursache: fp.btmodem=IF820 war aus alter Version im Flash; das Modul stand physisch noch auf
115200. init_bluetooth() bricht am Guard (fp.btmodem!=0) ab, und der Start rief bei gesetztem
btmodem gar kein init_bluetooth() auf (nur syserror++). Folge: Firmware sendet 460800, Modul-PUART
liest auf 115200 -> Muell, der transparent ueber SPP an den PC weitergereicht wird.

Wichtig: Bei echtem Bluetooth-SPP ist die Baud des virtuellen COM-Ports am PC (viagraph 115200)
KOSMETISCH - die Strecke ist byte-transparent. Der Mismatch lag auf der WIRED PUART (LPC1766 <-> IF820).

Fix (main.c): schlaegt test_BT() fehl, wird fp.btmodem=0 gesetzt und init_bluetooth() erneut
gerufen -> Zwei-Baud-Erkennung findet das Modul auf 115200 und stellt per STU+/SCFG auf
IF820_BAUD (460800) um. Selbstheilung beim naechsten Boot, danach laeuft alles auf 460800.

Manuelle Alternative (ohne Reflash, mit 5.96): im Konfig-Menue BT deinstallieren (BT? Nein ->
fp.btmodem=0), dann Konfig erneut, BT? Ja -> init_bluetooth() laeuft und stellt um.


---

## Update 5.98 - IF820-Erkennung scannt mehrere Baudraten (+ Parser-Flush)

Symptom (5.97): beim Konfigurieren schlug /PING auf beiden Baudraten fehl (/PING/PING im Log),
danach lief die Laird/RN4678-Kaskade und endete mit DTC10395.

Zwei Ursachen behoben:
1. Modul-Parser verstopft: der /PING-Versuch auf der falschen Baud schickt dem Modul Muell, der
   bis zum naechsten CR im Eingabepuffer bleibt -> der folgende /PING wird angehaengt und nicht
   erkannt. Fix: vor jedem /PING ein CR senden (bt_command(T_CR,...,-60)) -> Modul schliesst die
   (Muell-)Zeile ab, Puffer sauber.
2. Erkennung war zu eng (nur 2 Baudraten). Jetzt scannt die IF820-Erkennung - analog zu den
   Laird/RN4678-Kaskaden - eine Liste: { IF820_BAUD, 115200, 921600, 307200, 230400, 9600 }.
   Erster Treffer gewinnt (detbaud), danach Umstellung auf IF820_BAUD via bt_set_flowcontrol(),
   falls noetig. Zielbaud steht zuerst -> schnellster Treffer bei bereits konfiguriertem Modul.

Wird auf Werks- oder Zwischen-Baud gefunden, stellt init_bluetooth automatisch auf IF820_BAUD um
(STU + Host-Umschaltung + /SCFG).


---

## HW-Aenderungswunsch: CYSPP geraeteseitig treibbar (Timeout-Disconnect + Reconfig im Betrieb)

**Ziel:** Die Hauptplatine soll eine bestehende BT-Verbindung aktiv trennen koennen
(Inaktivitaets-Timeout wie beim RN4678) und den Command-Mode erzwingen koennen, um das Modul
auch waehrend des Betriebs zu (re)konfigurieren.

**Hintergrund (aus EZ-Serial Guide + DVK-Guide verifiziert):**
- CYSPP ist bidirektional. CYSPP HIGH = Command-Mode; CYSPP LOW = Daten-/SPP-Mode.
- Bei SPP-Verbindung treibt das Modul CYSPP selbst auf LOW. Treibt ein externer Master CYSPP auf
  HIGH, wird die SPP-Verbindung beendet und das System geht in den Command-Mode zurueck.
- DVK-Guide, Note 1 zu CYSPP (J1.14, Chip-Antennen-Variante): "Required for dropping an SPP
  connection in EZ-Serial transparent parse mode." -> exakt unser Pin.
- Wichtig: CYSPP muss beim BOOT HIGH oder floating sein, sonst ist der Command-Parser inaktiv.

**Verdrahtung - KEINE Umverdrahtung noetig:**
- CYSPP (J1.14) ist bereits an IC54 = PCA9554PW, Bit 7 angeschlossen (bisher nur als Eingang
  gelesen = Verbindungsstatus / BT_LINK).
- Der PCA9554PW hat ECHTE Push-Pull-Ausgaenge (anders als PCF8574) und kann den Pin per I2C
  zwischen Eingang und Ausgang umschalten und aktiv HIGH treiben. Die vorhandene Leitung reicht.

**Optionale HW-Massnahme (Schutz, nicht zwingend):**
- Serienwiderstand ~470 Ohm in die CYSPP-Leitung (PCA9554 Bit7 <-> J1.14) gegen den kurzen
  Treiber-Konflikt, bis das Modul SPP beendet und CYSPP loslaesst. Das DVK-Referenzdesign treibt
  direkt (ohne Widerstand), also ist Direktbetrieb vorgesehen; der Widerstand ist reine Vorsicht.
- KEIN harter Pull-up auf CYSPP (frueheres Problem: falsches BT_LINK / Modul kann LOW nicht
  durchsetzen). Boot-Zustand: PCA9554 startet mit allen Pins als Eingang -> CYSPP floatet ->
  Command-Mode. Firmware darf Bit 7 beim Start nicht auf Ausgang-LOW setzen.

**Firmware-Teil (eigentliche Arbeit, noch offen):**
1. Helfer bt_cmdmode() = PCA9554 Bit 7 als Ausgang HIGH (CYSPP HIGH -> SPP trennen / Command-Mode);
   bt_release() = Bit 7 zurueck auf Eingang (Status lesen, bereit fuer naechste Verbindung).
   I2C-Zugriff analog get_com_status() auf IC54 (Direction- + Output-Register des PCA9554).
2. Inaktivitaets-Timeout-Disconnect: an bestehende bt_time/BT_TIMEOUT-Logik (measure.c) haengen ->
   bei Timeout CYSPP HIGH pulsen -> SPP getrennt -> wieder loslassen.
3. Reconfig im Betrieb: in init_bluetooth vor dem Senden ggf. bt_cmdmode() (Command-Mode erzwingen),
   danach bt_release(). Loest zugleich das Problem "Konfiguration scheitert, weil PC verbunden ist"
   (Befehle gingen sonst transparent ueber SPP an den PC statt ans Modul).

**Status:** Wunsch dokumentiert. Firmware-Umsetzung noch offen (auf Freigabe wartend).


---

## Update 5.99 - CYSPP-Steuerung: Timeout-Disconnect + Reconfig-im-Betrieb (Firmware)

Setzt den HW-Aenderungswunsch in SW um - OHNE Umverdrahtung (PCA9554 Bit 7 ist Push-Pull).

Neu (btio.c, Prototypen in btio.h):
- bt_cmdmode(): PCA9554 IC54 Bit 7 als Ausgang HIGH -> CYSPP HIGH -> laufende SPP-Verbindung
  trennen + Command-Mode erzwingen. (Output-Reg 0x01 Bit7=1, dann Config-Reg 0x03 = 0x7F.)
- bt_release(): Config-Reg 0x03 = 0xFF -> Bit 7 wieder Eingang -> Status lesbar, bereit fuer
  naechste Verbindung. (= Init-/Werkszustand.)

Eingebaut:
1. Inaktivitaets-Timeout-Disconnect (measure.c): wenn bt_time/BT_TIMEOUT abgelaufen, bei
   fp.btmodem==IF820 zusaetzlich bt_cmdmode()->osDelay(100)->bt_release() -> SPP physisch getrennt
   (nicht nur virtuell wie bisher). Parity zum RN4678.
2. Reconfig im Betrieb (init_bluetooth): ist fp.btmodem bereits IF820, wird am Anfang
   bt_cmdmode() ausgefuehrt (CYSPP HIGH -> SPP trennen + Command-Mode), die virtuelle Verbindung
   geloest und fp.btmodem=0 gesetzt -> die Baud-Scan-Erkennung laeuft erneut und kann
   konfigurieren, auch wenn vorher ein PC verbunden war. Loest zugleich das Problem
   "Konfiguration scheitert, weil PC verbunden ist" (Befehle gingen sonst transparent ueber SPP).
3. bt_release() am Ende des IF820-Blocks und als Fallback vor der Laird/RN4678-Kaskade, damit
   Bit 7 nie als Ausgang haengenbleibt (auch wenn nach erzwungenem Command-Mode kein IF820
   erkannt wird).

Boot bleibt sicher: PCA9554 startet mit allen Pins als Eingang -> CYSPP floatet -> Command-Mode.

Offen/optional (HW): Serienwiderstand ~470 Ohm in der CYSPP-Leitung als Schutz gegen den kurzen
Treiber-Konflikt beim HIGH-Treiben (DVK-Referenz treibt direkt, daher nicht zwingend).


---

## Update 6.00 - Verzoegerter BT-Reconfig ueber die BT-Schnittstelle (+ Hinweis)

Problem: Reconfig ueber BT kappt die eigene SPP-Verbindung (Command-Mode noetig). Loesung:
- Neues Flag bt_reconfig_pending (hard.c/hard.h).
- Trigger (sicom.c, "Bluetooth (J/N)?"): ist man UEBER BT verbunden
  ((connect&(UART1|BT_LINK))==(UART1|BT_LINK)), wird NICHT sofort konfiguriert (das wuerde den
  Link mitten in der Menuesequenz kappen). Stattdessen: Flag setzen + kurze Hinweis-Nachricht
  "BT-Modul wird beim Trennen neu konfiguriert - kurz keine Verbindung". Ueber RS232/USB laeuft
  init_bluetooth() wie bisher direkt.
- Ausfuehrung (measure.c, nach communication_change): sobald die BT-Verbindung getrennt ist
  (manuell oder per 6-Min-Timeout), feuert die verzoegerte Konfiguration:
  if (bt_reconfig_pending && !(connect&(UART1|BT_LINK))) { bt_reconfig_pending=0; init_bluetooth(); }
  init_bluetooth erzwingt selbst den Command-Mode (bt_cmdmode) und konfiguriert das Modul.

Ablauf fuer den Anwender: ueber BT "Bluetooth konfigurieren" waehlen -> Hinweis erscheint ->
Menue normal zuende -> BT-Verbindung trennen -> Modul wird automatisch neu konfiguriert ->
wieder verbinden.


---

## Update 5.02 - Durchsatz: SPP-Baud erhoeht; BLE-Analyse

Classic SPP (Android/Windows): PUART war mit 460800 (~368 kbit/s) der Engpass gegenueber dem
BR/EDR-Luftdurchsatz. IF820_BAUD -> 921600 (eine Stelle in btio.h; STU/Erkennung/Self-Heal leiten
sich ab; 921600 ist im Baud-Scan enthalten -> Recovery moeglich). Hinweis Doku: nicht-Standard
sauber, aber bei 921600 Bit-Timing der LPC1766-UART1 mit Oszi pruefen (<3% Fehler). Zurueck auf
460800 = nur IF820_BAUD aendern.

BLE (iOS/Android) - Recherche-Ergebnis:
- MTU, Data-Length-Extension, 2M-PHY werden vom Stack beim Connect automatisch ausgehandelt -
  kein Config-Befehl beim IF820 (kein set_mtu/set_phy im API).
- Dominanter Faktor = Connection Interval, bestimmt vom Handy (iOS deckelt bei 30 ms; Android
  startet 48,75 ms, ab 4.4.3 bis 7,5 ms). Als Peripheral kann das Modul nur per /UCP zur Laufzeit
  ein kuerzeres Intervall anfordern - kollidiert mit dem transparenten CYSPP-Datenmodus.
- Einziger sauberer Config-Hebel: Sleep im Connection abschalten (.CYSPPSP P=0) - modest, da der
  Engpass das Handy/Intervall bleibt. Power egal (Geraet ist versorgt).
- Voller BLE-Durchsatz (kurzes Intervall erzwingen) braucht die aufgeschobene Event-Parsing-
  Architektur: CYSPP NICHT auto-starten -> Connect-Event im Command-Mode parsen -> /UCP senden ->
  CYSPP-Datenpipe starten (.CYSPPSTART). iOS bleibt trotzdem bei 30 ms.

Status: SPP umgesetzt (5.02). BLE-Config-/Architektur-Schritte offen (auf Anwender-Entscheidung).


---

## BLE-Durchsatz: moegliche Schritte (Backlog, noch NICHT umgesetzt)

Ausgangslage / Fakten (verifiziert aus EZ-Serial Guide, Abschnitt 3.8.1):
- MTU, Data-Length-Extension (DLE) und 2M-PHY werden beim Connect vom Stack AUTOMATISCH
  ausgehandelt. Der IF820 hat dafuer KEINEN API-Befehl -> hier ist nichts zu tun/optimieren.
- Dominanter Durchsatz-Faktor = Connection Interval. Das bestimmt der Central (das Handy):
  iOS deckelt hart bei 30 ms; Android startet bei 48,75 ms, ab 4.4.3 bis 7,5 ms anforderbar.
- Geraet ist Peripheral -> kann ein kuerzeres Intervall nur per gap_update_conn_parameters
  (/UCP, ID=4/3) zur LAUFZEIT anfordern; Central darf ablehnen (ohne Rueckmeldung -> nur
  ausbleibendes CU-Event zeigt Ablehnung).
- Problem: Im transparenten CYSPP-Datenmodus kann die Firmware keine /UCP-Kommandos senden
  (alles geht als Daten ueber die Luft).

### Option A - No-Sleep waehrend der Verbindung (klein, config-only)
Nutzen: modest (haelt das Modul wach -> mehr Pakete pro Intervall moeglich). Engpass bleibt
Handy/Intervall. Power egal (Geraet ist versorgt).
To-Do:
1. .CYSPPSP (p_cyspp_set_parameters, ID=10/3) mit allen Werks-Defaults, aber P=00 senden:
   `.CYSPPSP,E=02,G=00,C=0131,L=00000000,R=00000000,M=00000000,P=00,S=00,F=02`
   (Werks-Defaults: E=2 enable+autostart, G=0 peripheral, C=0x0131, L/R/M=0, P=1 sleep,
   S=0, F=0x02 RX-flow.)
2. Mit /SCFG persistieren; Antwort-Token "CYSPPSP,0000" pruefen.
3. Sauber als ensure-Muster (erst Get .CYSPPGP/GCYSPPSP, nur schreiben wenn P!=0) -> schont Flash.
4. In init_bluetooth (IF820-Block) einhaengen, byte-sicher (ISO-8859), Versionsbump.
Risiko: gering, aber .CYSPPSP setzt die GANZE CYSPP-Config -> Default-Werte exakt treffen,
sonst koennte CYSPP brechen. Vorher .CYSPPGP auslesen und Ist-Werte uebernehmen.

### Option B - Kurzes Intervall erzwingen via /UCP (gross, Architektur)
Nutzen: hoch auf Android (bis 7,5 ms). iOS bleibt bei 30 ms (Hard-Cap) -> dort kein Gewinn.
Voraussetzung: die aufgeschobene EZ-Serial-Event-Parsing-Architektur auf UART1.
To-Do:
1. CYSPP NICHT auto-starten: .CYSPPSP E=01 (enable, ohne autostart) statt E=02.
2. Firmware muss im Command-Mode die GAP-Events auf UART1 mitlesen und parsen:
   - gap_connected (C/CONNECTED-Event) -> Verbindung erkannt.
3. Direkt nach Connect /UCP senden, z. B. Android: `/UCP,C=<conn>,I=6,L=0,O=64` (6*1,25=7,5 ms),
   iOS: I=18 (30 ms). Conn-Handle aus dem Connect-Event.
4. Auf gap_connection_updated (CU)-Event warten (bestaetigt; Ausbleiben = abgelehnt).
5. Erst danach CYSPP-Datenpipe starten: .CYSPPSTART (p_cyspp_start, ID=10/2).
6. Beim Disconnect zurueck in den Wart-/Advertise-Zustand.
Aufwand: deutlich. Bedingt einen UART1-Event-Parser (loest zugleich das alte Problem
"Modul-Events plappern in die Menue-Eingabe"). Gut mit der CYSPP-Steuerung (bt_cmdmode/
bt_release) kombinierbar.

### Empfehlung / Reihenfolge
- iOS: kein lohnender BLE-Durchsatz-Hebel (30-ms-Cap) -> so lassen.
- Android-BLE: wenn wirklich noetig, Option B; sonst Option A als kleiner Schritt.
- Classic SPP (Android): bereits per PUART 921600 optimiert (Update 5.02).


---

## Update 5.03 - 921600 zurueckgenommen (Hardware-Limit), zurueck auf 460800

Symptom nach Flash von 5.02 (921600): wieder Datenmuell. Ursache NICHT der Baud-Mismatch
(den loest die Selbstheilung), sondern dass 921600 auf dem LPC1766 offenbar nicht mit
ausreichend kleinem Taktfehler erzeugt wird -> physikalisch unsauberer Link, unabhaengig davon
worauf sich beide Seiten einigen. (Genau der zuvor markierte Oszi-Vorbehalt.)

Fix: IF820_BAUD zurueck auf 460800 (bewaehrt, ~368 kbit/s, lief stabil). 5.02-SPP-Optimierung
damit verworfen. Empfehlung: SPP bei 460800 belassen - in der Praxis ausreichend. Hoehere Baud
NUR nach Verifikation mit Oszi/Logikanalysator (LPC1766-UART1-Bit-Timing <3% Fehler);
Fractional-Divider-Wert pruefen. Single-Point-Design: spaeter ggf. wieder testbar ueber IF820_BAUD.

Recovery: Modul stand vermutlich noch auf 460800 (der 921600-Reconfig duerfte am /SCFG bei 921600
gescheitert sein). Nach Flash von 5.03 findet der Baud-Scan das Modul auf 460800 -> stabil.


---

## Update 5.04 - Verzoegerten BT-Reconfig (5.00) wieder entfernt (war SW-Bug)

Symptom: Bei Konfiguration ueber RS232 (mit parallel offener BT-Verbindung) wurde BT NICHT
initialisiert - statt init_bluetooth kam nur "BT module will be reconfigured after disconnect".
Spaeter feuerte der verzoegerte Reconfig mitten im Testmenue, flutete die RS232 mit dem
/PING-Scan + Laird/Micro-Kaskade und scheiterte (LTE war da schon aktiv).

Ursache: Trigger-Bedingung (connect & BT_LINK) feuert, sobald IRGENDEINE BT-Verbindung offen ist
- auch wenn der Anwender tatsaechlich ueber RS232 konfiguriert. "Konfiguration laeuft ueber BT"
ist mit dem connect-Status nicht zuverlaessig unterscheidbar. Der verzoegerte Reconfig richtete
mehr Schaden an als Nutzen.

Fix: Deferred-Reconfig (5.00) komplett zurueckgebaut:
- sicom.c: case 1 wieder `init_bluetooth();` direkt.
- measure.c: verzoegerten Check entfernt.
- hard.c/hard.h: Flag bt_reconfig_pending entfernt.
Damit laeuft init_bluetooth direkt beim "Bluetooth?y" - also VOR der GSM-Aktivierung -> saubere
Erkennung, kein zufaelliges Spaeter-Feuern.

Konsequenz/Einschraenkung: BT-Modul-Reconfig ueber eine reine BT-Verbindung kappt weiterhin die
eigene Verbindung mitten in der Sequenz (init_bluetooth -> bt_cmdmode). BT-Konfiguration daher
ueber RS232 durchfuehren. (Akzeptierte Einschraenkung statt des fehleranfaelligen Deferrals.)


---

## Vorgehen: BT-Modul (re)konfigurieren  (bestaetigte Prozedur, Stand 5.04)

Das IF820 kann nur im COMMAND-Mode konfiguriert werden. Solange eine BT/SPP-Verbindung offen ist,
ist das Modul im DATENMODUS (CYSPP LOW) und reicht /PING & Co. transparent durch -> die Erkennung
scheitert auf ALLEN Baudraten (kein echtes Antworten).

Zuverlaessige Prozedur:
1. BT-Verbindung TRENNEN (z. B. viagraph/Handy disconnect).
2. Dann konfigurieren (Bluetooth?y / init_bluetooth) -> Modul im Command-Mode, /PING-Scan greift.
3. Danach wieder verbinden.

Alternativ: Konfiguration komplett ueber RS232 (vom BT-Status unabhaengig).

Hinweis: Reflashen des LPC1766 (SWD) setzt das IF820 NICHT zurueck. Haengt das Modul in einem
seltsamen Zustand, hilft ein echter Power-Cycle (ganzes Geraet inkl. IF820-Versorgung stromlos).

(Der frueher versuchte automatische "verzoegerte Reconfig" wurde in 5.04 entfernt, weil sein
Trigger ueber connect&BT_LINK nicht zuverlaessig "Konfiguration laeuft ueber BT" erkennen konnte.)


---

## Update 5.05 - init_bluetooth kappt jetzt IMMER aktive BT-Verbindung (vorher Luecke)

Problem: bt_cmdmode() (SPP ueber CYSPP/IC54 Bit7 kappen + Command-Mode erzwingen) wurde NUR im
Zweig `if (fp.btmodem==IF820)` aufgerufen. Nach einer fehlgeschlagenen Erkennung ist fp.btmodem=0
-> Block uebersprungen -> nicht gekappt -> Modul blieb im Datenmodus -> /PING scheiterte auf allen
Baudraten. Deshalb half nur manuelles Trennen.

Fix (btio.c init_bluetooth):
- Alten Guard `if ((connect&UART1)|(fp.btmodem!=0)) return;` ersetzt durch `if (uart1_owner==MUX_GSM)
  return;` (nur noch Konfliktschutz gegen aktive GSM-Nutzung von UART1).
- Danach IMMER: bt_cmdmode() -> osDelay(600) (statt 200) -> connect&=~(UART1|BT_LINK) -> fp.btmodem=0
  -> Scan. So wird vor jeder Erkennung der Command-Mode erzwungen, egal ueber welchen Pfad
  (Menue, Self-Heal, nach Fehlversuch).
- bt_release() am Ende / Fallback bleibt (CYSPP zurueck auf Eingang).

Status-Frage: zuverlaessiger "Command-Mode erreicht"-Status ist die /PING-Antwort selbst (der Scan).
IC54 Bit7 zuruecklesen taugt nicht, solange wir ihn selbst HIGH treiben.

OFFEN/zu testen: ob das PCA9554-HIGH das modul-seitige CYSPP-LOW (bei aktiver SPP) elektrisch
UEBERSTEUERT. Wenn der Auto-Drop bei verbundener BT-Verbindung jetzt funktioniert -> Luecke war
rein SW. Wenn NICHT -> elektrisches Override-Problem -> Serienwiderstand (~470 Ohm) in CYSPP noetig
bzw. manuelles Trennen beibehalten.


---

## Update 5.06 - SDN$ (Namensetzen) gegen Flash-Write-Timing abgehaertet

Bestaetigt: Auto-Kill (5.05) funktioniert - Erkennung lief bei NICHT getrennter BT-Verbindung
sauber durch (BT-COM still statt Muell). Verbliebenes intermittierendes Problem: SDN$,T=01
(Classic-Name) -> DTC10185, nach Neuverbinden weg.

Ursache: bt_set_name sendet zwei SDN$ direkt hintereinander; jedes schreibt Flash. Waehrend des
Flash-Writes blockt das Modul (bei Flow Control) den Eingang. Wenn T=01 + Flash-Write den 500-ms-
Timeout ueberschritt, schlug bt_command fehl.

Fix (btio.c bt_set_name, IF820): Timeout 500 -> 1500 ms, 300 ms Settle-Pause zwischen T=00 und T=01,
und 1 Retry fuer T=01. Damit robust gegen Flash-Write-Timing.

Gesamtstand BT-(Re)Init: Auto-Kill der aktiven SPP-Verbindung beim Initialisieren funktioniert
(5.05), Namensetzen robust (5.06). Manuelles Trennen ist nicht mehr noetig.


---

## Update 5.07 - Bluetooth-Deinstallation trennt jetzt auch die Verbindung

Beobachtung: "config -> Bluetooth -> n" (deinstallieren) liess die aktive BT/SPP-Verbindung
bestehen - nur die Firmware-Flags (fp.btmodem=0, BT_LINK) wurden zurueckgesetzt. Das Handy/COM
blieb "verbunden", waehrend das Geraet BT ignorierte. Inkonsistent.

Fix (sicom.c, case -1): vor dem Zuruecksetzen der Flags bei IF820 die SPP-Verbindung kappen
(bt_cmdmode -> osDelay(300) -> bt_release) und connect&=~(UART1|BT_LINK). Deinstallieren =
Verbindung wird jetzt auch physisch getrennt.


---

## Update 5.08 - Verbindung aktiv per /DIS trennen + Verifikation vor Reboot

Wichtiger Hinweis vom Anwender: die BT-Verbindung war waehrend der Konfiguration NOCH AKTIV.
Erkenntnis: bt_cmdmode (CYSPP HIGH) schaltet nur die PUART in den Command-Mode (Modul antwortet
auf Kommandos, BT-COM wird still = nichts mehr durchgepiped) - terminiert aber die SPP-Verbindung
NICHT. Die aktive Classic-Verbindung stoerte das Setzen/Lesen des Classic-Namens
(SDN$,T=01 brauchte Retry, GDN,T=01-Verifikation schlug fehl, DTC10189).

Fixes:
1. Nach der Erkennung wird die offene Verbindung jetzt AKTIV per Kommando geschlossen:
   gap_disconnect /DIS (T_dis/T_disok) -> @R,...,/DIS,0000. Das beendet die SPP wirklich
   (was CYSPP-HIGH bei unserer Beschaltung nicht tut). Best-effort (kein Connect -> Timeout egal).
2. Namens-Verifikation laeuft jetzt VOR dem Reboot: bt_set_name setzt nur noch (SDN$ T=00/T=01,
   kein /RBT mehr). bt_ensure_name: set -> verify (Modul stabil, keine Verbindung mehr) -> erst
   DANN bt_reboot() (neuer Helfer) um den Classic-Namen live zu machen. Vorher lief die
   Verifikation direkt nach /RBT (Modul am Booten) -> GDN,T=01 unzuverlaessig.

Ablauf bei Config mit aktiver Verbindung jetzt: bt_cmdmode (Command-Mode) -> Scan/Erkennung ->
/DIS (Verbindung schliessen) -> Flow Control -> Name setzen+verifizieren -> /RBT (Classic live).


---

## Update 5.09 - Diagnose-Codes vereinheitlicht (alt+neu) mit Typ-Praefix F/W/I

Umgesetzt (Vorschlag des Anwenders: alte Eintraege in CSV migrieren, alte Tabellen abl: oesen):

Katalog (Doku/Diagnose-Codes.csv) - EINE Quelle fuer alles:
- Neue Spalte Typ (F=Fault, W=Warning, I=Info/Ereignis, englische Konvention).
- 68 neue Fehlercodes (11xxx-20xxx) = Typ F.
- 14 Ereignisse (alte evtxt, Nummern 1-50) = Typ I, Status aktiv (werden weiter geschrieben).
- 28 Alt-Fehlercodes (alte errtxt, Nummern 201-1001) = Typ F, Status veraltet (nur fuer
  Bestands-Logs). Alte und neue Nummern ueberschneiden sich nicht (alt <=1001, neu >=11001).

Generator (tools/gen_dtc.py): liest die CSV -> erzeugt dtc_text.h (Code -> Typ + Kurztext,
110 Eintraege). Einzige Quelle = CSV, kein Drift. dtc_text.h wird NUR in sio.c per #include
eingebunden (kein Keil-Projekt-Eintrag noetig).

Firmware:
- sio.c: dtc_text(code,&typ) Lookup ueber die generierte Tabelle; put_dtc(code) gibt einheitlich
  "F<code> <Kurztext>" aus (Kurztext aus Tabelle, sonst Subsystem). Die drei Fehler-Ausgaben
  (puterrstr_dtc/dctext/puterror_dtc) nutzen jetzt put_dtc. Ausgabe also z. B. "F11001 PING keine Antwort".
- sicom.c: Protokoll-Anzeige nutzt dtc_text -> "<Typ><Code> <Kurztext>" (F/W/I) bzw. nur Nummer
  bei unbekanntem Code. errtxt/evtxt/number_exists werden hier nicht mehr verwendet.
- sio.h: Prototypen dtc_text/put_dtc.

OFFEN (Cleanup, Build-sicher spaeter): die alten Tabellen errtxt/errno/evtxt/evno (+ ggf.
number_exists) sind jetzt UNBENUTZT, aber noch definiert (sprachen/*.c, sictxt.h). Koennen
spaeter entfernt werden - bewusst NICHT jetzt, um den Build nicht blind ueber mehrere
Sprachdateien zu brechen.

WICHTIG: Firmware-Aenderungen konnten hier nicht kompiliert werden -> in Keil bauen und testen.
Neue Diagnose hinzufuegen: Zeile in CSV -> tools/gen_dtc.py laufen lassen -> dtc_text.h aktuell;
Konstante in dtc_codes.h ergaenzen und an der Fehlerstelle verwenden.


---

## Update 5.10 - TEMP Bring-up neues Mainboard (eigener Git-Branch, spaeter zuruecknehmen)

Kontext: neues Mainboard, Verkabelung TXD/RXD/CTS/RTS unklar, Modul-Firmware unklar.
Alle Aenderungen TEMPORAER, ueber EINEN Schalter rueckbaubar. Plan: Doku/Bringup_Plan.md.

Schalter: #define BRINGUP_DEBUG 1 in btio.h. (0 = normales Verhalten.)

Aenderungen:
- main.c: Auto-Init (BT-nicht-gefunden -> init_bluetooth + automatische Konfiguration) unter
  #if BRINGUP_DEBUG DEAKTIVIERT (else syserror++). Bei unklarer Verkabelung nichts auto-konfigurieren.
- btio.c: neue CTS-UNABHAENGIGE Debug-Konsole bt_bringup() (#if BRINGUP_DEBUG): sendet direkt
  ueber U1->THR (Auto-RTS/CTS aus, kein CTS-Warten); Antworten roh als hex+ascii. Funktionen:
  Loopback (TXD<->RXD-Jumper), /PING, Baud-Scan /PING (9600..921600), eigenes Kommando, Baud+.
- btio.h: BRINGUP_DEBUG-Schalter + Prototyp bt_bringup.
- sicom.c: Menue-Hook - "Bluetooth (j/n)? j" startet bei BRINGUP_DEBUG bt_bringup() statt init_bluetooth().

Bedienung: RS232/HyperTerminal -> Konfig -> Bluetooth? j -> Debug-Konsole.
Test-Reihenfolge: Loopback (Jumper) -> /PING 115200 -> Baud-Scan -> eigene Kommandos (AT/$$$/PING).

RUECKBAU vor Merge: BRINGUP_DEBUG auf 0; bt_bringup() (btio.c), Prototyp (btio.h),
Menue-Hook (sicom.c) und main.c-#if-Guard entfernen. Alle Stellen mit BRINGUP markiert.
ACHTUNG: Firmware hier nicht kompiliert -> in Keil bauen.


---

## Update 5.11 - Bring-up zurueckgebaut -> normale Software

Neues Mainboard verkabelt + Bluetooth bestaetigt (/PING ok). Die temporaeren Bring-up-Aenderungen
(5.10) sind vollstaendig entfernt - zurueck auf normalen Stand:
- main.c: Auto-Init wieder aktiv (Self-Heal + automatische Konfiguration; #if-Guard entfernt).
- sicom.c: "Bluetooth (j/n)? j" ruft wieder direkt init_bluetooth() (Menue-Hook entfernt).
- btio.c: Debug-Konsole bt_bringup() entfernt.
- btio.h: Schalter BRINGUP_DEBUG + Prototyp entfernt.
Verifiziert: keine BRINGUP-Reste mehr (grep leer), Encoding ISO-8859/CRLF, kein \r\r\n.

Doku/Bringup_Plan.md bleibt als Vorlage erhalten - falls ein weiteres Board in Betrieb genommen
werden muss, einfach wieder anwenden (BRINGUP_DEBUG-Schalter + bt_bringup-Konsole).

## Update 5.12 - F11001-Rauschen im Fehlerspeicher unterdrueckt

**Beobachtung:** Im Protokoll stand `F11001 PING keine Antwort` zeitgleich mit `I1 Eingeschaltet`,
obwohl BT danach laeuft. Ursache: `test_BT()` (btio.c) macht beim Boot **einen** /PING auf 460800
und loggte bei Fehlschlag sofort `F11001` - erst danach heilt `main.c` per `init_bluetooth()`.
Der Fehler ist also ein **selbstheilender Transient** (frisches Modul noch auf Werksbaud, oder
kalter Erst-Ping).

**Aenderung (btio.c, test_BT, IF820-Zweig):**
- CR-Flush + **ein Retry** vor dem Urteil (killt den kalten Erst-Ping).
- `puterror(DTC_BT_PING)` **entfernt** - die Boot-Probe loggt nichts mehr. Echte Defekte meldet
  weiterhin `init_bluetooth` als `F11005 Kein BT-Modul gefunden` (-> `syserror++`).
- `send_bt_info()` (benutzerinitiierte Info-Ausgabe) bleibt unveraendert - dort ist ein
  Ping-Fehler ein echter, zu meldender Fehler.

Hinweis: btio.c ist ISO-8859/CRLF -> **nur byte-sicher per Skript editieren** (das Edit-Tool
interpretiert die Datei als UTF-8 und zerstoert Umlaute). Nach versehentlicher Korruption alle
20 Umlaut-Bytes aus dem Kontext wiederhergestellt; Encoding verifiziert (ISO-8859, kein \r\r\n).

## Update 5.13 - Mehrstufige automatische Zeitsynchronisation

Umgesetzt nach Doku/Zeitsync_Plan.md. Eine zentrale Funktion, vier Quellen mit Rang/Drift,
Nutzer-Steuerung. Uhr stellt sich selbst (kein "2015"/Build-Datum mehr noetig sobald eine
Quelle da ist).

**Zentrale Funktion (rtc.c):** `clock_set(dd,mm,yyyy,hh,mi,ss, utc_off, src, flags)` -
validiert (dayofweek + Bereiche), Rang-/Drift-Pruefung (RESYNC_STUNDEN=12), UTC->Lokal
(CLK_FROM_UTC via fp.utc), Offset-Update (CLK_SET_UTC), schreibt RTC nur bei >3 s Abweichung,
Info-Ereignis nur bei Quellenwechsel (clock_logsrc). CLK_FORCE umgeht Rang/Drift/Auto-Aus.
Globals g_timesrc/g_timesync_h (RAM, kein fp-Eingriff). Raenge: NONE0 / LTE1 / GPS2=MANUAL2 / MQTT3.

**Quellen:**
- Backend/MQTT (mqtt.c): Inline-RTC-Block -> clock_set(...,SRC_MQTT,CLK_SET_UTC).
- GPS-RMC (gpsio.c): bei gueltigem Fix Feld1=hhmmss, Feld9=ddmmyy -> clock_set(...,SRC_GPS,CLK_FROM_UTC).
- LTE-NITZ (gsmio.c): neue Funktion gsm_nettime(force) - AT+QLTS=2 parsen (Lokalzeit+Zeitzone in
  Viertelstunden) -> clock_set(...,SRC_LTE,CLK_SET_UTC). best-effort, in test_registration mit 0 gerufen.
- Build-Datum (rtc.c InitRTC): Fallback bei ungestellter Uhr (5.12).
- Manuell (sicom.c Datum/Zeit-Menue): nach set_date/set_time -> clock_mark_manual() (SRC_MANUAL).

**Nutzer (sicom.c Information und Zeit):**
- Anzeige "Zeitquelle: Backend/GPS/Netz/manuell/ungestellt" (time_source_text()).
- Menuepunkt 7 "Zeit jetzt synchronisieren": gsm_nettime(1) erzwungen (Code 0x0067).
- Menuepunkt 8 "Automatische Zeit ein/aus": fp.autotime_off umschalten (Code 0x0068).
- "zurueck" jetzt Item 9 (Return 0x0069); select('9',1).

**Persistenz:** fp-Reserve 'fillbytes[2]' -> 'autotime_off' (==1 = aus, sonst ein; Default ein,
robust gegen 0x00 und 0xFF). Layout unveraendert (keine gespeicherten Parameter gebrochen).

**Codes:** 4 Info-Ereignisse 17050-17053 (Typ I) in Diagnose-Codes.csv; dtc_text.h neu generiert
(114 Eintraege). EV_TIME_* in rtc.h.

Encoding aller geaenderten ISO-8859-Dateien verifiziert (kein \r\r\n, keine neuen Replacement-
Zeichen; gsmio.h/sictxt.c hatten je vorbestehende). Version -> 5.13. In Keil bauen und testen.

HINWEIS: AT+QLTS wirkt nur, wenn das Modem gerade auf dem GSM-MUX-Kanal eingebucht ist (sonst
liefert "Zeit jetzt synchronisieren" "Keine Netzzeit"); der automatische Pfad laeuft nach der
Registrierung in test_registration.

## Update 5.14/5.15 - CTS-Timeout begrenzt + Warning-Log, fruehe Seriennummer-Pruefung

**Problem 1:** Ohne/falsch verdrahtetes CTS (RTS/CTS vertauscht) blockierte putb() pro Byte fast
eine ganze Watchdog-Periode -> MCU "haengt brutal", danach F11009. Ursache: CTS geht nie LOW.

Fix (sio.c putb): CTS-Warteschleife auf `CTS_WAIT_MS` (200 ms, an EINER Stelle einstellbar)
begrenzt statt ~WDT-Periode. Bei Ablauf wird Byte verworfen, globales Flag `cts_timeout` gesetzt
(KEIN Logging in putb -> keine Rekursion/Flut). In bt_command() wird daraus EINMAL (throttled 2 s,
nicht ueber die BT-UART) eine Warnung + Protokolleintrag: neuer Code **W11015 "CTS Timeout"** (Typ W).
Zusatz: `put_dtc()` gibt jetzt den echten Typ-Praefix (F/W/I) aus statt hart 'F'.

**Problem 2:** Wenn das Geraet noch keine gueltige Seriennummer hat, kann BT-Name/PIN nicht gesetzt
werden -> Init lief bisher erst halb durch und scheiterte spaet.

Fix (btio.c init_bluetooth): FRUEHE Pruefung ganz am Anfang (vor jeder Modul-Interaktion) -
`!isdigit(serno[0]) || last4==0` -> `F11008 "Seriennummer nicht gesetzt"` (Code existierte bereits)
auf Konsole + ins Protokoll, dann sauberer Abbruch. Kein sinnloses Scannen/Umkonfigurieren mehr.

Codes: W11015 in Diagnose-Codes.csv (Typ W) + dtc_text.h neu generiert (115 Eintraege) +
DTC_BT_CTS_TIMEOUT in dtc_codes.h. F11008 unveraendert (nur frueher ausgeloest). Version -> 5.15.
Hinweis: CTS_WAIT_MS ggf. erhoehen, falls bei sehr langsamer BT-Gegenstelle im Normalbetrieb
W11015 faelschlich kommt.


---

## Update 5.16 - Selbstheilende BT-Init mit CTS-Bootstrap (Werksmodul/Modultausch)

**Problem:** Ab 5.14/5.15 wartet `putb()` vor JEDEM Byte an UART1 auf CTS-LOW. Ein Modul im
**Werkszustand** (Flow Control AUS, `F=00`) treibt seine RTS-Leitung aber nicht als "ready" ->
die MCU-CTS (P2.2) bleibt HIGH. Folge: die Firmware kann nicht einmal das `/PING` zur Erkennung
senden, geschweige denn das `STU,...,F=01`, das Flow Control ueberhaupt erst einschaltet ->
`W11015 CTS Timeout` auf allen Baudraten -> `F11009 BT UART Init fehlgeschlagen`. **Deadlock:**
Zum Einschalten von Flow Control muesste gesendet werden, aber Senden ist bis zum Einschalten
blockiert. (Das Debug-Tool 5.10 lief nur, weil dessen `putb()` die CTS-Pruefung noch nicht hatte.)

**Fix:** Neues globales Flag `cts_bypass` (sio.c/sio.h). In `putb()` ist die CTS-Warteschleife
jetzt mit `if (!cts_bypass)` geklammert -> waehrend Bring-up/Erst-Konfiguration kann ohne
CTS-Handshake gesendet werden (gefahrlos, da das Modul bei `F=00` seinerseits keine Flow Control
macht).

`init_bluetooth()` (btio.c) neu dreistufig & selbstheilend - erkennt auch **Werksreset oder
Modultausch**, weil es sich nie auf gespeicherte Werte verlaesst:
- **Phase 0 (Schnellpfad, CTS scharf):** Nur wenn CTS bereits LOW -> `/PING @ IF820_BAUD` +
  `GTU`-Pruefung `F=01`. Erfolg -> `fastpath`, Phase A/B/C entfallen (schnellster Fall, kein
  unnoetiges W11015 auf Werksmodulen, da nur bei CTS-LOW versucht).
- **Phase A (Baud-Scan, CTS AUS):** `cts_bypass=1`, `/PING` ueber
  `{460800,115200,921600,307200,230400,9600}`. Findet auch das Werks-/getauschte Modul (115200/F=00).
- **Phase B (Konfig, CTS AUS):** Wenn nicht auf Zielbaud ODER `F!=01`: `bt_set_flowcontrol()`
  (`STU B=460800,F=01` -> Host 460800 -> `/SCFG`) + `bt_reboot()` (`/RBT`, Modul kommt sauber mit
  `F=01` aus dem Flash hoch).
- **Phase C (Verifikation, CTS scharf):** `cts_bypass=0`, `/PING` mit echtem CTS-Handshake.
  Antwort -> Handshake elektrisch bewiesen -> weiter mit Name/PIN. **Kein** `/PING` trotz
  `F=01`+Reboot -> `F11009` "CTS/RTS pruefen" + sauberer Abbruch = **echter Verdrahtungsfehler**
  (unterscheidet heilbaren Werkszustand von HW-Defekt).

`cts_bypass` wird auf ALLEN Austrittspfaden wieder auf 0 gesetzt (kein Haengenbleiben). Die alte
`bt_ensure_flowcontrol()` bleibt definiert, wird hier aber nicht mehr aufgerufen (durch Phase B/C
ersetzt). Version -> 5.16 (`sprachen/sictxt.c` `T_version`).

**Noch zu tun:** In Keil kompilieren + auf Hardware verifizieren (Werksmodul-Fall: erst Scan,
dann automatische Umkonfiguration auf 460800/F=01 + Reboot, danach Menue ueber BT).


---

## Update 5.17 - Gebremste + diagnosefaehige IF820-Erkennung (Scan haengt nicht mehr)

**Symptom (5.16 auf HW):** Kein W11015 mehr (cts_bypass greift, Senden frei), aber der Baud-Scan
lieferte 6x `/PING` ohne Antwort und brauchte **~10 min**, dann `F11009`. Modul lebt (GTU im
5.10-Debugtool antwortet).

**Ursache:** `wait_message()` verlaengert bei JEDEM empfangenen Byte den Timeout
(`ltime=mstimer+timeout/2`). Bei falscher Baud kommt Muell herein -> die Warteschleife lief pro
Baud sehr lange, statt sauber abzubrechen. Ausserdem sendete der Scan die Zielbaud (460800)
zuerst -> Werksmodul (115200) bekam erst Muell, was den Modul-Parser verstopfte.

**Fix (btio.c):** Neuer Helfer `bt_scan_ping(baud)` fuer die Erkennung (Phase A):
- **Harte Zeitgrenze** 250 ms pro Baud ueber eigenen `mstimer`-Deadline-Loop - unabhaengig von
  RX-Aktivitaet (kein Verlaengern durch Muell mehr) -> Gesamt-Scan ~1,5 s statt Minuten.
- **CR-Flush + RX-Puffer leeren** vor jedem `/PING` (gegen Parser-Verstopfung, 5.98).
- **Roh-RX-Dump** am Terminal: ` scan <baud>: <empfangene Zeichen>` (nicht darstellbare Bytes als
  '.') bzw. `(keine Antwort)`. Damit sieht man pro Baud, WAS das Modul liefert - Kern der
  Ferndiagnose.
- Scan-Reihenfolge: **115200 (Werksbaud) zuerst**, dann 460800, dann die uebrigen -> ein frisch
  zurueckgesetztes/getauschtes Modul wird ohne Muell-Vorlauf sauber getroffen.

Phasen 0/B/C unveraendert (5.16). Version -> 5.17.

**Test:** Ueber RS232 `Bluetooth? j` -> die ` scan <baud>: ...`-Zeilen mitlesen. Antwortet das
Modul bei 115200 mit `@R,...,/PING,0000` -> Erkennung greift, dann Phase B (STU F=01+/SCFG+/RBT)
und Phase C (Verifikation mit CTS). Was pro Baud zurueckkommt, sagt uns, falls es noch klemmt,
genau wo.


---

## Update 5.18 - Ablaufmeldungen fuer die BT-Init (sichtbar, wo es haengt)

Diagnose-Helfer `bt_msg()` / `bt_msgnum()` (btio.c): Klartext-Zeilen NUR ans Terminal
(`connect=concpy & ~UART1`, nicht ins Modul). `init_bluetooth()` gibt jetzt jeden Schritt aus,
sodass die LETZTE Zeile im Terminal immer zeigt, wo der Ablauf steht:

```
BT 5.18 init: Command-Mode ok, Erkennung startet
 Phase 0: Schnellpfad-Ping (CTS ist LOW)          (nur falls CTS schon LOW)
 Phase A: Baud-Scan (ohne CTS-Handshake):
 scan 115200: @R,...,/PING,0000,...               (Roh-RX-Dump je Baud, aus 5.17)
 scan 460800: (keine Antwort)
 -> IF820 erkannt bei Baud 115200
 Phase B: Flow Control setzen (STU F=01 + /SCFG)...
 Phase B: Modul-Reboot (/RBT), warte auf Boot...
 Phase C: Verifikation /PING mit CTS-Handshake...
 Phase C: OK - CTS-Handshake funktioniert
 Name setzen/pruefen (VIASIS_<serno>)...
BT-Init fertig: IF820, 460800, F=01
```

Fehlerfaelle bleiben wie gehabt (`F11009` bei CTS-Fehler in Phase C, `-> kein IF820 gefunden`
wenn keine Baud antwortet). Version -> 5.18.

Damit ist bei der Ferndiagnose sofort erkennbar, welcher Schritt haengt bzw. was das Modul pro
Baud liefert.


---

## Update 5.19 - Schritt-Marker im Scan + TX-Wait begrenzt (Haenger lokalisieren)

**Symptom (5.18):** Ausgabe blieb bei ` Phase A: Baud-Scan` stehen - der Ablauf haengt INNERHALB
`bt_scan_ping`, noch vor der ersten ` scan`-Zeile. Also entweder in `Init_BT_ch` oder beim Senden
auf UART1.

**Zwei Massnahmen:**
1. `bt_scan_ping` gibt jetzt VOR jeder Aktion Marker aus: ` scan @<baud>` -> `  [ch] sende CR`
   -> `  [CR] sende /PING` -> `  [PING] warte 250ms` -> `  rx: <daten>`. Die letzte sichtbare
   Zeile lokalisiert den Haenger exakt.
2. `putb()` (sio.c): die TX-FIFO-Warteschleife (`while(!(U1->LSR&THRE))`) hat jetzt eine harte
   50-ms-Grenze (`mstimer`). Bislang konnte sie ewig haengen, wenn der Watchdog von einem anderen
   Thread gefuettert wird und THRE nie gesetzt wird (z. B. UART1-TX nicht bereit). Kein Dauerhang
   mehr beim Senden.

Version -> 5.19. Naechster Lauf zeigt an den Markern, ob es beim Kanalwechsel (`Init_BT_ch`) oder
beim Senden klemmt.


---

## Update 5.20 - TX-Steckt-Zaehler (TX-Sendeproblem vs. stummes Modul trennen)

**Erkenntnis (5.19):** Haenger weg (TX-Wait auf 50 ms begrenzt), aber `rx: (nichts)` auf ALLEN
Baudraten. Marker `sende CR/PING` beweisen NICHT, dass Bytes rausgingen - `putstr` kehrt jetzt auch
nach TX-Timeout zurueck. Verdacht: UART1-TX zum Modul geht nicht raus (der alte 10-min-Haenger war
`putb()` an der THRE-Warteschleife). Das "/PING" in alten Logs war nur das Terminal-Echo von
`bt_command`.

**Diagnose-Erweiterung:** globaler Zaehler `bt_tx_stuck` (sio.c) - wird erhoeht, wenn die
TX-FIFO-Warteschleife (`THRE`) in den 50-ms-Timeout laeuft. `bt_scan_ping` nullt ihn pro Baud und
haengt an die Ausgabe `[TXsteckt=<n>]`.

Auswertung beim naechsten Lauf:
- `[TXsteckt>0]` -> Sender kommt nicht raus (UART1-TX/MUX/PCONP/Baud-Divisor oder HW). Modul
  bekommt gar kein /PING.
- `[TXsteckt=0]` + `rx:(nichts)` -> TX ok, Modul antwortet nicht (Command-Mode? RX-Verdrahtung?
  Modul stumm?).

Version -> 5.20. Damit ist die naechste Weiche eindeutig.


---

## Update 5.21 - WURZELURSACHE: Hardware-Auto-CTS blockierte TX (Werksmodul)

**Beweis (5.10-Debugtool vs. 5.20 auf gleicher HW):** Debugtool: Loopback ok, `/PING` -> Modul
antwortet (`@E,...,ERR,E=0203`), `GTU` -> `@R,...,B=0001C200,...,F=00,...` = Modul lebt, 115200,
**F=00**. Produktiv 5.20: `[TXsteckt=6]` auf jeder Baud - der Sender kam gar nicht raus.

**Ursache:** `Init_UART1()` (hard.c) schaltete IMMER `U1->MCR |= (1<<7)|(1<<6)` = **Hardware
Auto-RTS/Auto-CTS** der LPC1766-UART1 ein. Auto-CTS haelt den Sender HARDWARESEITIG an, solange
CTS HIGH ist. Werksmodul F=00 -> RTS wird nicht als "ready" getrieben -> CTS HIGH -> TX komplett
blockiert, `THRE` nie gesetzt -> `[TXsteckt]`. Der `cts_bypass` (5.16) umging nur die SOFTWARE-
CTS-Schleife in `putb()`; die HARDWARE-Auto-CTS im MCR blieb aktiv und blockierte weiter. Deshalb
half der Bypass nicht. (Das 5.10-Debugtool aktiviert Auto-CTS nicht -> sendet immer.)

**Fix (hard.c Init_UART1):** MCR-Flusssteuerung an `cts_bypass` gekoppelt:
- `cts_bypass=1` (Bring-up/Scan): `U1->MCR &= ~((1<<7)|(1<<6))` -> Auto-CTS AUS -> TX sendet auch
  bei CTS HIGH (Werksmodul erreichbar).
- `cts_bypass=0` (Normalbetrieb/Phase C): `U1->MCR |= (1<<7)|(1<<6)` -> HW RTS/CTS an.

Damit schaltet `cts_bypass` jetzt BEIDE CTS-Ebenen (Software-Warteschleife in putb + Hardware
Auto-CTS im MCR). `extern volatile uchar cts_bypass;` in hard.c ergaenzt (sio.h ist dort
auskommentiert). Version -> 5.21.

**Erwartung:** Phase A findet das Modul jetzt bei 115200 (`rx: @R,...,/PING,0000`, TXsteckt=0) ->
Phase B stellt auf 460800/F=01 + /RBT -> Phase C verifiziert mit echtem CTS-Handshake.

**BESTAETIGT auf Hardware (5.21):** Werksmodul (115200/F=00) laeuft vollstaendig selbstheilend
durch: `scan @115200 -> @R,/PING,0000 [TXsteckt=0]` -> erkannt -> Phase B `STU F=01`+`/SCFG`+`/RBT`
-> Phase C `/PING` mit CTS-Handshake OK -> Name `VIASIS_<serno>` gesetzt+verifiziert ->
"BT-Init fertig: IF820, 460800, F=01". Der komplette Bring-up-Deadlock (5.15-5.20) ist geloest;
Wurzelursache war die HW-Auto-CTS im MCR.

Kleiner Restpunkt (kosmetisch): `bt_show_name()` gab "Geraetename = ?" aus, obwohl GDN
`N=VIASIS_26SC9993...` lieferte - vermutlich Parse-/Puffer-Timing beim Auslesen direkt nach dem
Setzen. Nicht funktional (Name ist gesetzt+gesichert). Bei Gelegenheit die Anzeige nachziehen.


---

## Update 5.22 - /SCFG-Persistenz haerten + Idempotenz sichtbar machen

**Beobachtung (2. Lauf):** Init lief beim WIEDERHOLEN erneut komplett durch (STU/SCFG/RBT),
obwohl scheinbar schon konfiguriert. Ursache: Der Scan fand das Modul beim 2. Lauf wieder bei
**115200/F=00** - es war also erneut im Werkszustand. Im Log fehlt nach `/SCFG` das
`@R,...,SCFG,0000`. Verdacht: **/SCFG persistiert nicht**, weil es DIREKT nach dem Baud-Wechsel
gesendet wird, bevor das Modul seine UART auf 460800 umgestellt hat -> /SCFG verpufft, Flash
behaelt 115200/F=00; `/RBT` behaelt nur die RAM-Werte (deshalb war Phase C ok), aber der naechste
Kaltstart ist wieder Werkszustand.

**Wichtig:** Die gewuenschte Idempotenz ("wenn alles passt, nichts tun") ist bereits vorhanden -
Phase B schreibt nur bei `Baud!=460800 || F!=01`, Name nur bei Abweichung, Phase 0 (Schnellpfad)
beendet sofort. Sie greift nur nicht, solange das Modul nach jedem Kaltstart wieder auf 115200
faellt.

**Fix (btio.c bt_set_flowcontrol):**
- nach dem STU (Antwort @ alter Baud) `osDelay(80)` -> Modul stellt eigene UART auf Zielbaud um,
- dann `Init_BT_ch(IF820_BAUD)` (Host), `osDelay(20)` + CR-Flush,
- dann erst `/SCFG` (Antwort `SCFG,0000` wird geprueft).
- Rueckgabewert wird in Phase B jetzt gemeldet: " STU + /SCFG OK -> in Flash gesichert" bzw.
  " /SCFG FEHLGESCHLAGEN -> NICHT persistiert!". Skip-Fall meldet
  " bereits 460800/F=01 -> nichts schreiben/rebooten".

Version -> 5.22. Naechster Test zeigt, ob /SCFG jetzt bestaetigt (SCFG OK) und - nach echtem
Power-Cycle - ob das Modul auf 460800/F=01 bleibt (dann greift der Schnellpfad und Init endet sofort).


---

## Update 5.23 - Auto-RTS bleibt immer an (Modul kann bei F=01 antworten) + MUX-Verdacht

**Beobachtung:** `/SCFG FEHLGESCHLAGEN`, Phase C `W11015`/`F11009`. Bei F=00 laeuft alles (Debug-
Tool, Phase A) - sobald F=01 aktiv ist, wird das Modul STUMM.

**Zwei zusammenwirkende Ursachen:**
1. **Eigener Fehler (5.21):** Beim `cts_bypass` hatte ich BEIDE MCR-Bits geloescht - Auto-CTS (7)
   UND Auto-RTS (6). Auto-RTS ist aber das Signal, mit dem die MCU dem Modul "empfangsbereit"
   meldet. Ohne assertiertes RTS sendet ein F=01-Modul seine Antwort (z. B. `/SCFG`-Ack) NICHT ->
   `/SCFG` scheitert. Fix (hard.c): **Auto-RTS immer an**, nur Auto-CTS per `cts_bypass` schalten.
2. **Hardware/MUX (Anwender-Hinweis):** CTS/RTS laufen auf dem Mainboard ueber einen MUX
   (IC36/IC39, CSAF/CSBF) - anders als auf dem DVK (direkte 4-Draht, wo Flow Control lief, s.
   Update 5.84). Ob der LPC-RTS1-Pin (P2.7) das Modul-CTS ueber den MUX wirklich erreicht, ist
   offen. Fehlerbild (Modul stumm sobald F=01) passt zu "RTS-Handshake kommt nicht durch".

**Test 5.23:** Wenn Fix 1 reicht (RTS1 erreicht Modul via MUX) -> `/SCFG` meldet OK, Modul
antwortet bei F=01, Persistenz haelt. Wenn NICHT -> MUX gibt den RTS-Handshake nicht durch ->
Entscheidung noetig: HW-seitig RTS-Routing klaeren ODER Modul auf **F=00** betreiben (im Debug-
Tool voll funktionsfaehig, bidirektional). Version -> 5.23.


---

## Update 5.24 - Ueberfluessigen /RBT aus Phase B entfernt (Phase C pingte zu frueh)

**Beobachtung (5.23):** `/SCFG` OK (persistiert!), aber Phase C danach `W11015`/`F11009`.
`/RBT.` (nur 1 Punkt = Boot-Byte kam schnell) -> Phase C pingte 300 ms spaeter, da war das Modul
noch am Booten -> RTS/CTS noch HIGH -> W11015.

**Ursache:** Der `/RBT` in Phase B war UEBERFLUESSIG. `STU` aktiviert 460800/F=01 sofort im RAM;
`/SCFG` sichert es in Flash. Das Modul LAEUFT danach bereits auf 460800/F=01 (es hat ja gerade
`@R,/SCFG,0000` geantwortet). Der Reboot nahm es nur kurz offline, und Phase C traf das noch
bootende Modul.

**Fix:** `bt_reboot()` aus Phase B entfernt. Phase C verifiziert direkt am laufenden Modul ->
CTS ist LOW (Modul empfangsbereit) -> `/PING` -> `@R` -> OK. Version -> 5.24.

Stand: Erkennung + Persistenz + Verifikation sollten jetzt ohne Reboot-Timingluecke durchlaufen.


---

## Update 5.25 - Konfiguriertes Modul wird in Phase 0 erkannt (kein Fehl-Fallback) + Legacy gekuerzt

**Symptom (5.24-Log):** Phase 0 pingte das Modul erfolgreich bei 460800 (`@R,/PING,0000`,
Persistenz greift also!), fiel aber trotzdem in Phase A -> dort `rx:(nichts)` -> "kein IF820" ->
**Laird/RN4678-Fallback** -> `F11010`. Aergerlich, weil das Modul offensichtlich da war.

**Ursache:** Ein Modul mit **F=01** kommuniziert nur mit vollem Handshake (Auto-CTS an). Phase 0
(Auto-CTS an) fand es -> aber die Detbaud-Bedingung haing zusaetzlich an `bt_get_flowcontrol()==1`;
schlug die GTU-Abfrage fehl, wurde `detbaud` NICHT gesetzt -> Bypass-Scan (Phase A, Auto-CTS AUS)
-> der kann ein F=01-Modul nicht ansprechen -> nichts -> Fallback.

**Fix (btio.c Phase 0):** `detbaud=IF820_BAUD` wird jetzt schon gesetzt, sobald `/PING@460800`
antwortet (Modul gefunden). Die F=01-Pruefung entscheidet nur noch, ob Phase B noch nachkonfiguriert
(`fastpath`). Damit landet ein bereits konfiguriertes Modul nie mehr faelschlich im Legacy-Fallback.

**Timeout-Korrektur (wichtig):** In `bt_command` ist ein Timeout **>10000** ein CRLF-Flag
(`|pause|-10000`), KEIN 10-s-Wert. `10300` = "CRLF + 300 ms". Der Laird/RN4678-Fallback dauert
real also ~5-6 s (nichts gefunden), nicht Minuten (frueher falsch dargestellt).

**Legacy wie gewuenscht ueberarbeitet:**
- Fallback jetzt mit Trace `" Fallback: kein IF820 -> kurze Laird/RN4678-Erkennung"`.
- Wartezeiten gekuerzt: Laird-Loop osDelay 300->150 ms, RN4678-Silence-Gap 500->250 ms.
- Neue Info-Codes: **I11016 "Laird-Modul nicht erkannt"**, **I11017 "RN4678-Modul nicht erkannt"**
  (Doku/Diagnose-Codes.csv + dtc_codes.h + dtc_text.h via gen_dtc.py regeneriert). Werden im
  Fallback geloggt; finaler Sammelcode bleibt F11010.

Version -> 5.25.


---

## Update 5.26 - GTU-Abfrage robust (falsches "F noch nicht 01" in Phase 0 behoben)

**Beobachtung (5.25):** Modul persistent auf 460800/F=01 (Phase-B-GTU zeigt `F=01`, "nichts
schreiben/rebooten"). ABER Phase 0 meldete faelschlich "F noch nicht 01" -> deshalb liefen /DIS,
Phase B, Phase C durch, obwohl alles passt. F=01 wird also KORREKT gespeichert - nur die ERSTE
GTU-Abfrage (direkt nach dem /PING) kam ohne Antwort zurueck (-1 = unbekannt).

**Ursache:** `bt_get_flowcontrol()` fragte GTU genau einmal ab. Direkt nach dem /PING ist die
UART-Antwort noch nicht sauber lesbar (Puffer-/Timing-Nachlauf) -> Timeout -> -1 -> Code wertete
das als "nicht F=01".

**Fix (btio.c bt_get_flowcontrol):** bis zu 3 Versuche mit RX-Flush (`bxi=rxi`), Timeout 300->400 ms
und 60 ms Settle zwischen den Versuchen. Damit liest Phase 0 F=01 zuverlaessig ->
`fastpath` greift -> "bereits konfiguriert (F=01) -> fertig" -> /DIS/Phase B/Phase C entfallen.

Version -> 5.26. Erwartung: ein konfiguriertes Modul ist ueber Phase 0 (fast) sofort durch,
ohne Nachkonfiguration.


---

## Hinweis: btio.c war abgeschnitten (Build-Fehler) - wiederhergestellt

Symptom (Keil): `btio.c(765): error #67: expected a "}"` + "last line of file ends without a
newline". Ursache: die Datei war am Ende abgeschnitten - mitten in `set_bt_pin` (Laird-Zweig),
4 schliessende Klammern fehlten (Editor/Linter-Artefakt, keine inhaltliche Ursache).

Behebung: Der hintere, NIE geaenderte Teil (`set_bt_pin` bis Dateiende) wurde aus dem Git-Stand
(`git show HEAD:sism555/btio.c`) zurueckgeholt und an den unveraenderten Kopf (alle 5.16-5.26-
Aenderungen) angehaengt. Ergebnis: 783 Zeilen, 127/127 Klammern, alle Funktionen vorhanden.
Die `concopy`-Warnung (unbenutzte Variable) stammt aus dem Originalcode und ist harmlos.


---

## Update 5.27 - init_bluetooth als klarer Prüf-dann-fixe-Ablauf (Anwender-Struktur)

Neu strukturiert nach Anwender-Vorgabe - jede Eigenschaft einzeln pruefen, nur bei Bedarf
setzen, am Ende genau EINMAL speichern/rebooten wenn etwas geaendert wurde:

- **Erkennung:** Modul + Baud finden. Erst `/PING@460800` MIT Handshake (konfiguriertes Modul,
  F=01). Kommt nichts -> Baud-Scan OHNE CTS (Werksmodul F=00 haelt CTS HIGH - deshalb zwingend
  ohne Handshake).
- **Schritt 1/2:** Baud 460800 + Flow Control F=01. `STU` setzt BEIDES gemeinsam (ein Kommando),
  `GTU` liest beides. Nur wenn `Baud!=460800 || F!=01` -> `bt_set_flowcontrol()` (STU + /SCFG),
  `changed=1`, danach Handshake-Modus.
- **Schritt 3:** Name. `bt_get_name()` prueft; nur bei Abweichung `bt_set_name()` (SDN$ schreibt
  Flash direkt), `changed=1`.
- **Schritt 4:** Nur wenn `changed` -> `/RBT` + Verifikation `/PING` MIT Handshake (scheitert ->
  F11009). Wenn nichts geaendert -> sofort fertig (kein Speichern, kein Reboot).

**Wichtige Korrektur ggue. 5.16-5.26:** Die `GTU`-Abfrage laeuft jetzt NACH `/DIS` (nicht mehr
direkt nach dem `/PING` wie im alten Phase 0) -> zuverlaessig. Damit verschwindet das falsche
"F noch nicht 01". Der `fastpath`-Zweig entfaellt; die Idempotenz kommt jetzt sauber ueber
`changed`.

Ergebnis: konfiguriertes Modul -> Erkennung(Handshake) + GTU + GDN, alles ok, `changed=0` ->
"nichts geaendert -> fertig" (kein Reboot). Werksmodul -> Scan(ohne CTS) -> setzen -> speichern ->
Reboot -> verifizieren. Version -> 5.27.


---

## Update 5.28/5.29 - Saubere cmd-Ausgabe (formatierte Echos) + Reboot-Verifikation robust

**Formatierung (Anwenderwunsch: Echos behalten, aber lesbar):** `bt_command` spiegelt Kommando/
Antwort nicht mehr roh (alles zusammengeklebt), sondern schickt das Kommando NUR ans Modul und gibt
formatiert je eine eigene Zeile am Terminal aus: `  > <gesendet>` und `  < <empfangen>`. (Das
kurzzeitige `bt_quiet`-Experiment wieder entfernt - Echos bleiben sichtbar.)

**Reboot-Bug behoben (W11015 nach Namensaenderung):** Nach `/RBT` war das Modul beim Verifikations-
`/PING` noch am Booten -> CTS HIGH -> W11015 -> F11009. Fix:
- `bt_reboot()` wartet nach dem Boot-Signal zusaetzlich 1,5 s (Modul-UART/RTS erst dann bereit).
- Schritt-4-Verifikation pingt bis zu 4x mit 400 ms Pause statt nur einmal.

**Hinweis Datei-Truncation:** btio.c wurde zwischendurch MEHRFACH am Ende abgeschnitten (mitten in
set_bt_pin, 4 fehlende Klammern -> Keil `#67 expected "}"`). Ursache extern (Editor/Linter/Sync auf
PC-Seite, nicht der Code). Jeweils via `git show HEAD:sism555/btio.c` (unveraenderter Schwanz)
wiederhergestellt. Falls es erneut auftritt: sicherstellen, dass btio.c nicht parallel in einem
anderen Editor offen ist/gespeichert wird. Version -> 5.29.


---

## Update 5.30 - WURZELURSACHE "kann nicht verbinden": CYSPP haing als Ausgang (IC54/PCA9554)

**Symptom:** Nach Flashen von 5.29 auf dem Eval-Kit (wo SPP frueher lief) war das Geraet zwar
sichtbar (VIASIS_...), aber Classic-SPP-Verbindung scheiterte. Nach vollem **Power-Cycle** ging es.

**Ursache:** CYSPP laeuft ueber IC54 (PCA9554) Bit 7. Ein frueherer `bt_cmdmode()` (bei
Konfiguration) setzt Bit 7 als **Ausgang HIGH**. Der PCA9554 behaelt seine Register ueber einen
LPC-Reflash hinweg - nur ein echter Power-Cycle setzt ihn auf "alle Eingaenge". Beim 5.29-Boot war
`test_BT()` erfolgreich -> `init_bluetooth()` (und damit `bt_release()`) lief NICHT -> CYSPP blieb
als Ausgang HIGH -> das Modul konnte die Leitung beim SPP-Connect nicht auf LOW ziehen ->
Verbindung scheitert. Power-Cycle setzt PCA9554 zurueck -> Modul kann treiben -> Verbindung geht.

**Fix (main.c, Boot):** `if (fp.btmodem==IF820) bt_release();` am Anfang des BT-Boot-Blocks (vor
test_BT). Damit ist CYSPP nach jedem Start garantiert Eingang -> Modul kann die Leitung treiben,
auch nach reinem Reflash ohne Power-Cycle. Version -> 5.30.


---

## Update 5.31 - CYSPP/BT_LINK Live-Monitor im Testmenue (HW-Diagnose Mainboard)

Symptom: SPP-Connect geht auf dem Eval-Kit, NICHT auf dem Mainboard mit Chip-Modul -> Verdacht
CYSPP-Leitung (Mainboard war fuer RN4678-Statuspin ausgelegt; IF820-CYSPP muss auf IC54 Bit 7
liegen).

Neu: `bt_cyspp_monitor()` (btio.c) - liest IC54 Bit 7 (CYSPP/BT_LINK) alle ~120 ms und gibt bei
Zustandswechsel eine Zeile aus (`CYSPP bit7 = HIGH/LOW`), Ende per Tastendruck (max ~30 s).
Erreichbar ueber: Menue -> 6 Component tests -> 8 CYSPP/BT_LINK monitor. (Ende-Taste im Component-
Menue jetzt '9'.)

Anwendung am Mainboard: Monitor starten, per BT verbinden.
- springt auf LOW -> Modul treibt CYSPP, Signal kommt am MCU/IC54 an -> Leitung ok.
- bleibt HIGH (obwohl Modul-Pin laut Oszi LOW zieht) -> Signal kommt nicht an -> CYSPP-Netz/
  falscher Modul-Pin auf dem Mainboard (RN4678-Statuspin != IF820-CYSPP-Position pruefen).

Dateien: btio.c (+bt_cyspp_monitor), btio.h (Prototyp), sictxt.h (T_comp +Punkt 8),
sicom.c (compmenu case '8', Ende '9'). Version -> 5.31.


---

## Update 5.32 - CYSPP-Monitor ins richtige Testmenue (Hauptmenue->3) verschoben

5.31 hatte den Monitor faelschlich ins "Component tests" (Konfig-/Werksmenue) gelegt. Jetzt im
normalen "Testfunktionen"-Menue (Hauptmenue -> 3) als Punkt 7 (zurueck -> 8). Umsetzung
sprachunabhaengig ohne Eingriff in die mehrsprachigen Menuetexte: in sicom.c case 0x0003 nach
putstr(T_estmenu) ein putstr("\n7. CYSPP monitor") + select('8',1); neuer case 0x0037 ->
bt_cyspp_monitor(). Navigation korrekt (unbelegter Code 0x0038 -> default menu>>=4 + Post-Switch
menu>>=4 -> Hauptmenue). compmenu wieder auf 7 Punkte/Ende '8' zurueckgebaut. Version -> 5.32.


---

## Update 5.37 - CYSPP-Steuerung per Schalter abschaltbar (Testmodus)

Neuer Schalter `#define BT_CYSPP` in btio.h: 1=normal, 0=Testmodus. Bei 0 sind `bt_cmdmode()`
(CYSPP HIGH/Command-Mode erzwingen) und `bt_release()` (Bit7 Eingang) per `#if BT_CYSPP`
ausgeklammert -> Firmware treibt IC54 Bit7 NICHT mehr. Lesen (BT_LINK/get_com_status,
bt_cyspp_monitor) bleibt aktiv. Aktuell auf 0 (Test); spaeter wieder 1.
Hinweis: mit 0 erzwingt init_bluetooth keinen Command-Mode ueber CYSPP -> beim Konfigurieren keine
offene BT-Verbindung; nach Flash einmal Power-Cycle (PCA9554 auf Eingang). Version -> 5.37.


---

## Update 5.39 - CYSPP als Pflicht bestaetigt -> BT_CYSPP zurueck auf 1

Test mit BT_CYSPP=0 (5.37): keine BT-Verbindung moeglich, wenn die CYSPP-Leitung unterbrochen ist.
Fazit: CYSPP (IC54 Bit7 <-> Modul) ist ZWINGEND fuer den SPP-Datenmodus - das Modul schaltet ohne
CYSPP nicht in den Datenmodus. Damit ist das Mainboard-Problem erklaert: dort ist die CYSPP-Leitung
unterbrochen -> HARDWARE-Fix noetig (Modul-CYSPP-Pin sauber auf IC54 Bit7 fuehren). BT_CYSPP wieder
auf 1 (normal). Version -> 5.39.


---

## Update 5.41 - System-Freeze bei BT-Verbindung behoben (CTS-Busy-Spin -> Taskwechsel)

**Symptom:** Geraet laeuft normal; SOBALD per BT verbunden wird, wird binnen kurzem ALLES traege
(auch RS232: ~1 Zeichen / 0,5 s), BT quasi tot. Nach Power-Cycle wieder ok.

**Ursache:** Bei aktiver BT-Verbindung geht die Ausgabe an UART0+UART1. In `putb()` wartet der
UART1-Zweig vor jedem Byte auf CTS=LOW - als **Busy-Spin ohne Taskwechsel** (bis CTS_WAIT_MS=200 ms).
Bei BT-Backpressure (Gegenstelle/Luftrate langsamer als 460800, oder marginale CTS-Leitung) bleibt
CTS HIGH -> jedes Byte blockiert die volle Wartezeit und der Spin frisst die CPU -> der kooperative
RTOS-Loop wird ausgehungert -> systemweit traege; RS232 haengt mit, weil es im selben putb steckt
(~0,5 s/Zeichen = genau der CTS-Timeout).

**Fix (sio.c putb):** In der CTS-Warteschleife `osDelay(1)` -> Taskwechsel zulassen (kein
Busy-Spin), CTS_WAIT_MS 200 -> 50. Damit friert das System bei Backpressure nicht mehr ein; nur
die BT-Ausgabe pacet sich ggf. langsamer. Version -> 5.41.

Offen/separat: warum CTS bei Verbindung dauerhaft HIGH wird (Peer liest nicht / BT-Luftrate <
460800 UART / CTS-Leitung marginal). Fuer sauberes Verhalten waere langfristig eine gepufferte/
ISR-getriebene UART1-Ausgabe (nicht-blockierend) die Idealloesung.


---

## Update 5.42 - KORREKTUR: CTS/RTS laufen ueber Analog-MUX (IC13), nicht "direkt"

**Befund (Schaltplan bestaetigt):** Die alte Doku (BT-Evalkit-Tasks.md) war falsch - dort stand
CTS/RTS "direkt" und MUX "IC55/IC56". Tatsaechlich:

- **IC18 (TS5A23157DGSR)** = MUX fuer Datenleitungen (RXD/TXD).
- **IC13 (TS5A23157DGSR)** = MUX fuer **Flusssteuerung RTS/CTS**.
  - MCU-CTS (P2.2, das putb() pollt) kommt ueber IC13 2Z(Pin6)<-2Y0 von BLT-CTS.
  - MCU-RTS (P1.15) geht ueber IC13 1Z(Pin10)->1Y0 nach BLT-RTS.
- Select beider Switches = **CS-A-FUNK = CSAF (P0.1)**: LOW=BT, HIGH=LTE/Funk.
- **VCC beider Switches = V+D** (gemeinsame 3,3-V-Schiene).

**Bedeutung fuer den "Board langsam nach ~1 min"-Fehler:** Beim DVK liegt CTS direkt am
USB-Bridge; beim Mainboard laeuft CTS durch den Analog-Switch IC13. Sackt V+D beim BT-Senden ab
(Brownout gemeinsame Schiene), wird IC13 hochohmig/undefiniert -> P2.2 liest HIGH -> putb()
blockiert (bis CTS_WAIT_MS) -> System traege, RS232 troepfelt. Erholt sich die Spannung / BT
trennt -> wieder normal. ~1 min ist KEIN Firmware-Timer (BT_TIMEOUT=6 min) -> elektrisch.

**HW-Test:** im langsamen Abschnitt V+D am IC13/Modul + P2.2(CTS) mit Oszi ansehen: bricht V+D ein
und geht CTS dabei HIGH -> Ursache bestaetigt. Abhilfe: eigener LDO/Stuetz-Elko fuers BT-Teil
(wie beim DVK) bzw. Versorgung des Analog-MUX absichern.

**Bezug BT-only-Sonderversion:** CSAF dauerhaft LOW zu halten (IC18/IC13 fest auf BT) beseitigt
Umschalt-Glitches auf dem CTS/RTS-MUX - aber NICHT den Brownout (V+D bleibt geteilt).


---

## Update 5.43 - KORREKTUR der Isolierung: Board-Pfad ist ok, Verdacht = Onboard-Modul (RF/Power)

**Neuer Testaufbau (Nutzer):** Das externe Eval-Kit-Modul wird MIT DEN BOARD-PINS versorgt und
angesteuert (RxD, TxD, CTS, RTS, CYSPP auf die Eval-Kit-Bruecken). In diesem Aufbau laeuft BT
einwandfrei. Das AUFGELOETETE Onboard-Modul dagegen wird nach ~1 min langsam.

**Schlussfolgerung (korrigiert):** Damit durchlaeuft das funktionierende Eval-Kit-Modul dieselbe
Board-Elektronik/Versorgung wie das defekte Onboard-Modul. Der frueher vermutete MUX (IC13) und
der UART1-Pfad sind also NICHT der Unterschied - sie treiben das Eval-Kit-Modul sauber.
Die Aussage aus 5.42 ("Eval-Kit umgeht IC13") gilt fuer diesen Aufbau NICHT.

**Neuer Hauptverdacht = Onboard-Modul + unmittelbares Umfeld:**
1. RF/Antenne: schlechte Funkstrecke -> Retransmits -> Luftrate << 460800 UART -> Modul-TX-Puffer
   voll -> Modul zieht RTS -> unser CTS HIGH -> putb() bremst -> RS232 troepfelt; nach ~1 min
   bricht Verbindung ab -> normal. (Passt exakt zum Zeitverhalten.)
2. Lokale Versorgung/Entkopplung am Onboard-Modul (Eval-Kit hat eigene LDO+Stuetz-Cs).

**Tests:** (a) Peer 5-10 cm neben Onboard-Modul -> laenger stabil? = RF. (b) INT-ANT vs EXT-ANT
Variante + Ground-Plane/Keep-out pruefen. (c) V+D direkt am Onboard-Modul beim Senden per Oszi
vs. Eval-Kit-Modul.

Hinweis: IC13/IC18 (TS5A23157DGSR) als CTS/RTS- bzw. Daten-MUX bleiben korrekt dokumentiert
(Schaltplan) - nur die Fehler-Zuordnung war falsch.

**Nachtrag 5.43:** Nutzer versorgt Eval-Kit-Modul auch mit Board-VBAT/VDDIO -> gleiche Rails,
laeuft. ABER: das Eval-Kit haengt damit auch seine grossen Stuetz-Cs an die Board-Schiene ->
stabilisiert die Versorgung selbst. Onboard-Modul hat diese lokale Pufferung evtl. nicht ->
lokaler Spannungseinbruch NUR am Modul beim TX-Peak (an der Quelle/Schiene nicht sichtbar).
Billiger Entscheidungstest: Bulk-Elko 10-47 uF + 100 nF direkt an VBAT/VDDIO des Onboard-Moduls.
Weg = Entkopplung/Power bestaetigt. Zusatz: Peer 5-10 cm ans Modul = RF/Antenne-Check;
INT-ANT-Variante? Ground-Plane/Keep-out pruefen.

**Nachtrag 5.43 (Datenblatt EZ-DS-Vela IF820 v2_2, Abschnitt 12):** INT-ANT-Variante, Peer nur
40 cm entfernt -> Ausfall ist KEIN Reichweitenproblem. Zwei konkrete Datenblatt-Vorgaben zu pruefen:
- 12.2 Antennen-Layout INT-ANT: (1) Modulkante buendig mit PCB-Kante; (2) >=15 mm GND-Flaeche
  seitlich neben dem Modul. 12.1: keine Bauteile/High-Speed-Leitungen UNTER dem Funkteil, kein
  Metall ueber der Antenne. -> Verstoss = verstimmte Antenne = schon auf 40 cm schlechte RF.
- 12.1 Entkopplung woertlich: "put a 100nF capacitor on EACH power pin, as close as possible"
  (VBAT + VDDIO) fuer korrekte interne PMU. Fehlt das/zu weit weg -> sporadischer Einbruch unter Last.
Pruefreihenfolge Board: (1) Antennenzone (Rand? 15 mm GND frei? Kupfer/Bauteil unter Antenne?),
(2) 100 nF je Power-Pin direkt am Modul + Bulk-Elko 10-47 uF. Eval-Kit erfuellt beide Regeln,
Custom-Board vermutlich nicht -> erklaert "Eval-Kit ok, Onboard nach 1 min langsam".


---

## Update 5.44 - BT-Chip: Firmware-Version + Einstellungen abfragbar (Menue Bluetooth -> Information)

**Wunsch:** Firmware des IF820 und dessen Einstellungen aus dem Geraet heraus auslesen.

**Umsetzung:** `send_bt_info()` (btio.c) im IF820-Zweig erweitert. Bisher nur /PING. Jetzt zusaetzlich:
- `/QFV` -> Firmware-/Stack-/Protokoll-/HW-Version (E=/S=/P=/H=). E byteweise hex = Version,
  z. B. E=010412 12 -> 1.4.18.18.
- `GTU`  -> UART-Einstellungen: Baud (B=), Flow Control (F=01 an / F=00 aus), 8N1 (D=08 etc.).
- `GDN,T=00` -> BLE-Name; `GDN,T=01` -> Classic-Name.
Antworten erscheinen als "> gesendet / < empfangen" am Terminal (bestehende Spiegelung in bt_command).

**Bedienung:** Menue **Bluetooth -> Information** (sicom.c case 0x0511, ruft send_bt_info()).
Kein neuer Menuepunkt noetig - semantisch die richtige Stelle. Neues Kommando-Text-Makro
`T_qfv`/`T_qfvok` in btio.h.

Hinweis: laeuft im Command-Mode (nicht waehrend aktiver CYSPP-SPP-Datenverbindung). Version -> 5.44.

**Nachtrag 5.45:** send_bt_info() zusaetzlich MAC + CYSPP-Parameter:
- `GBA` -> Bluetooth MAC-Adresse (A=<MAC>).
- `.CYSPPGP` -> CYSPP-Parameter (E=enable, G=role, C=connkey, L=local_key, R=remote_key, M=mask).
Neue Makros T_gba/T_gbaok, T_cypget/T_cypgetok in btio.h. Version -> 5.45.

**Nachtrag 5.46 - FIX: BT-Info liess RX-Bytes ins Menue laufen (Menue raste durch):**
Symptom: nach "Bluetooth -> Information" sprang das Menue wild zwischen Hauptmenues, phantom "0".
Ursache: Eingabe- und Modul-Lesefunktionen teilen denselben RX-Ring (rbuf/bxi/rxi). bt_command
matchte das Kommando-ECHO und kehrte zurueck, bevor die @R-Antwort ("...,0000,...") komplett da
war -> die "0000"-Bytes blieben im Puffer und wurden vom Menue als Tasten gelesen.
Fix: neue Helper bt_query_show() (Muster bt_scan_ping): Kommando senden, feste 400 ms warten,
KOMPLETTE Roh-Antwort ans Terminal, danach bxi=rxi (Puffer leeren). Zusaetzlich finaler Flush
(osDelay(50); bxi=rxi) vor uart1_release. Zeigt jetzt auch die vollen Werte (vorher am Match
abgeschnitten). Version -> 5.46.


---

## Update 5.47 - BEFUND: Onboard-Module haben ALTE Firmware (1.4.12.12) vs Eval-Kit (1.4.18.18)

Mit der neuen "Bluetooth -> Information"-Abfrage (5.46) beide Module verglichen. EINZIGER echter
Unterschied = Firmware-Version des Chips (/QFV E-Feld):
- Eval-Kit:  E=01041212 -> 1.4.18.18  (aktuelle GA3, = Projekt-Firmware in SupplierSourceCode)
- Onboard:   E=01040C0C -> 1.4.12.12  (alt)
Alles andere identisch: GTU B=460800, F=01 (Flow Control AN), 8N1; CYSPPGP E=02,G=00,C=0131,...;
Stack S=03010000; Protokoll P=0104; HW H=F1. (Name/MAC erwartungsgemaess unterschiedlich.)

PCN #2E (Release 1.4.18.18) behebt genau passende Bugs:
- "Fix a lockup issue due in heavy UART loading."  <-- passt zu "laeuft 1 min, dann traege".
- "Implement SBTP,F=1 to disable sniff feature. This improves SPP throughput."
- "Add using CYSPP pin to exit SPP MODE (pull CYSPP high) -> back to command mode."  <-- unser
  bt_cmdmode() setzt CYSPP HIGH; dieses Feature gibt es erst ab 1.4.18.18 -> erklaert, warum
  CYSPP-HIGH auf altem 1.4.12.12 die SPP-Verbindung nicht trennte.

=> HEISSER Kandidat fuer den "Board wird nach 1 min langsam"-Fehler, unabhaengig von Power/Antenne.
Massnahme: Onboard-Module auf 1.4.18.18 flashen. Hinweis: Flashen ueber HCI-UART (BT_UART
TXD/RXD/CTS/RTS) + Reset (Flow Control zwingend, CTS beim Reset LOW), if820_flasher_cli fuer
lose/aufgeloetete Module (GUI nur DVK/Dongle). HCI-Pins am Mainboard herausgefuehrt? -> pruefen.

**Nachtrag 5.47 - Downgrade-Test:** Um zu bestaetigen, dass die alte Modul-Firmware der Grund ist,
soll testweise 1.4.12.12 aufs Eval-Kit (INT-ANT) geflasht werden.
Download (GA1, interne Antenne):
  https://github.com/Ezurio/Vela_IF820_Firmware/releases/download/v1.4.12.12/IF820_INT_ANT_v1.4.12.12.zip
Flashen mit vorhandenem SupplierSourceCode/if820_flasher_gui-Windows-v2.1.0 (GUI erkennt DVK auto)
oder CLI: if820_flasher_cli.exe -ce -f <..._141212_..._download.hex>. -ce setzt Konfig auf Werk zurueck
-> Geraete-FW rekonfiguriert beim Boot (F=01, Name). Kontrolle via "Bluetooth -> Information": E=01040C0C.
Erwartung: bricht Eval-Kit mit 1.4.12.12 auch nach ~1 min ein -> Firmware = Ursache -> Onboard-Module
auf 1.4.18.18 flashen. Bleibt stabil -> doch Hardware (Power/Antenne).

**Nachtrag 5.47 - 32-kHz-Quarz (Datenblatt EZ-DS v2_2):** IF820 hat internen 32-kHz-LPO, laeuft
also OHNE externen Quarz. Ezurio empfiehlt aber externen 32,768-kHz-Quarz (XTALI_32K/XTALO_32K,
Pin 4/5) ausdruecklich: "lowest power and highest timing accuracy" und - wichtig - "if not, LINK
ISSUE may be occurred". => Fehlender Quarz ist ein weiterer heisser Kandidat fuer BT-Instabilitaet.
Firmware: ohne Quarz -> int-lpo-Variante noetig; mit Quarz -> normale Variante. TODO: pruefen ob
Onboard-Design 32-kHz-Quarz hat + passende Firmware-Variante. USB-Dongle hat keinen Quarz (int-lpo).


---

## Update 5.47b - BT-Timeout trennt Verbindung jetzt SAUBER per /DIS (statt nur virtuell)

**Problem:** Der Inaktivitaets-Timeout (measure.c) trennte bisher nur virtuell: bt_cmdmode()
(CYSPP-Puls) + Flags loeschen. Die SPP-Verbindung blieb am Modul oft bestehen (CYSPP blieb LOW,
Peer nicht informiert, SPP-Slot belegt) - im CYSPP-Monitor beobachtet.

**Fix:** Neue Funktion `bt_disconnect()` (btio.c), aufgerufen im Timeout-Pfad (measure.c):
1. bt_cmdmode()  -> CYSPP HIGH -> PUART in Command-Mode
2. osDelay(150)  -> Modul: SPP-Datenmodus -> Command-Mode
3. bt_command(T_dis, T_disok, -300) -> `/DIS` (gap_disconnect): Modul baut Verbindung aktiv ab
4. osDelay(50); bt_release(); bxi=rxi (RX-Reste verwerfen)
Deklariert in btio.h. Defensiv: /DIS-Quittung egal -> es wird immer freigegeben (nie schlechter
als vorher). Version -> 5.47.

Abhaengigkeit: Schritt 1 (CYSPP-HIGH -> Command-Mode aus SPP heraus) ist erst ab Modul-FW
1.4.18.18 zuverlaessig; auf 1.4.12.12 kann /DIS das Modul evtl. nicht erreichen -> weiteres
Argument fuers Firmware-Update. Geaenderte Dateien: btio.c, btio.h, measure.c, sictxt.c.


---

## Update 5.48 - BT-Terminal-Junk bei MUX-Wechsel auf GSM/GPS unterdruecken (Software, versionssicher)

**Symptom:** Auf einem per HyperTerminal verbundenen BT-Terminal erscheint 0xFF-Junk, sobald das
Modem/GSM initialisiert. RS232 (UART0) zeigt gleichzeitig sauberen Modem-Start (EG91). => Modem/GSM
sind in Ordnung; der Junk ist ein Nebeneffekt des geteilten UART1-MUX.

**Ursache:** uart1_request(MUX_GSM/GPS) schaltet den Analog-MUX (IC18) weg von BT. Damit floatet
die IF820-RXD (BLT-RXD). Das IF820 bleibt im SPP-Datenmodus und leitet das Leitungsrauschen
transparent ueber Bluetooth weiter -> 0xFF-Flut am BT-Terminal.

**Fix (hard.c, uart1_request):** Symmetrisches Command-Mode-Handling:
- BT->GSM/GPS und BT verbunden (connect&BT_LINK) und IF820: vor dem MUX-Wechsel bt_cmdmode()
  (CYSPP HIGH) -> Modul stoppt SPP-Weiterleitung.
- Rueckkehr GSM/GPS->BT (prev_owner GSM/GPS) und IF820: bt_release() -> Weiterleitung/Status wieder aktiv.
Guard ueber prev_owner, damit die init_bluetooth-Sequenz (eigenes cmdmode) NICHT gestoert wird;
fp.btmodem==IF820 nur. I2C-Aufrufe ausserhalb der Critical Section.

**Versionssicher:** CYSPP-HIGH-zum-SPP-Verlassen wirkt erst ab Modul-FW 1.4.18.18. Auf 1.4.12.12
bleibt der Junk (Feature fehlt), aber der Code macht nichts kaputt. Firmware-unabhaengige Alternative
bleibt ein HW-Pull-up auf der IF820-RXD. Version -> 5.48. Geaenderte Datei: hard.c, sictxt.c.

---

## Update 5.49 - FIX: bt_disconnect() korrumpierte connect (concpy nicht gesetzt)

**Symptom:** Nach einer BT-Verbindung + Inaktivitaets-Timeout „ging das Modul/Terminal nicht mehr".
**Ursache:** bt_disconnect() (5.47) ruft bt_command() auf; bt_command() stellt am Ende
`connect=concpy` her. bt_disconnect setzte `concpy` aber NICHT -> im Timeout-Kontext war concpy
veraltet -> `connect` wurde nach dem Timeout auf einen falschen Wert gesetzt -> Terminal/BT-Routing
kaputt bis Reboot.
**Fix:** bt_disconnect() setzt jetzt `concpy=connect` vor bt_command() und `connect=concpy` danach
-> connect bleibt definiert/unveraendert; measure.c maskiert anschliessend nur die BT-Bits.
Version -> 5.49. Geaenderte Datei: btio.c, sictxt.c.

**Nachtrag 5.49 - Modul-Defekt, SW entlastet:** Nach Power-Cycle antwortete ein IF820 auf KEINER
Baud (rx:(none), TXstuck=0 -> LPC-TX ok, Modul stumm) -> F11009. Mit einem ANDEREN Modul und
derselben Firmware 5.49 laeuft es. => defektes Modul bzw. dessen Verdrahtung/Versorgung, NICHT die
Software. Vermutliche Ursache wie beim DVK: externe Einspeisung/Brownout. Merker: nur EINE
Versorgungsquelle (DVK-USB ODER Board), VBAT/VDDIO nicht gegeneinander speisen, Modul beim Umstecken
stromlos machen.

## Update 5.50 - SIM-Karte nicht erkannt -> eigener Fehlercode F12009

**Anforderung:** Fehlende/nicht erkannte SIM soll einen eigenen Fehlercode bekommen und
in der Kommunikation angezeigt werden.

**Ursache/Luecke:** atcpin() unterschied bisher nur "READY" (PIN ok) und "incorrect"
(falsche PIN). Der Fall "keine SIM" fiel still durch (nur interne Marke mqtt_con_err=41),
ohne Diagnose-Code und ohne gezielte Meldung.

**Fix:** Neuer Code DTC_GSM_SIM_NF=12009 "SIM-Karte nicht erkannt" (Typ F, Subsystem 12).
Erkennung ueber AT+QSIMSTAT? (physischer Steckstatus, unabhaengig von PIN) via neue
statische Hilfsfunktion sim_inserted() in gsmio.c, aufgerufen in atcpin() direkt nach
modem_start() (deckt PIN- und Kein-PIN-Pfad ab). Bei insert=0 -> dtcerr(DTC_GSM_SIM_NF)
(gibt "F12009 SIM-Karte nicht erkannt" aus + protokolliert), Modem aus. QSIMSTAT ohne
eindeutige Antwort (-1, z. B. altes Modem) loest bewusst KEINEN Fehler aus (kein Fehlalarm);
insert=2 ("wird erkannt") gilt als vorhanden.

**Geaenderte Dateien:** dtc_codes.h, dtc_text.h, Doku/Diagnose-Codes.csv, gsmio.h, gsmio.c,
sprachen/sictxt.c (Version -> 5.50). Details in Doku/LTE_Fix.md.

**Hinweis:** dtc_text.h ist generiert (tools/gen_dtc.py aus der CSV); Generator liegt nicht
im Repo -> CSV und Header parallel von Hand gepflegt. Firmware hier nicht kompiliert -> in
Keil bauen; QSIMSTAT-Antwortformat und Verhalten mit/ohne SIM am Geraet verifizieren
(Checkliste in LTE_Fix.md).

---

## Update 5.51 - FIX: CYSPP blieb als Ausgang HIGH haengen -> BLE/SPP-Datenkanal unmoeglich

**Symptom (von der App-Seite gemeldet, `Doku/ble-new-chip-bringup.md`):** iOS-App verbindet
sich per BLE auf `VIASIS_<serno>_BLE` einwandfrei, Service Discovery und MTU-Negotiation (515)
laufen, Writes werden mit ATT-Success quittiert - **aber sobald der Client Notifications oder
Indications aktiviert (CCCD-Write `0x2902`), trennt das Modul die Verbindung sofort.**
Reproduzierbar 3 von 3 Laeufen, unabhaengig von der Characteristic. Zusaetzlich: Writes
vor dem Subscribe bewirken nichts (keine Antwort vom Geraet).

**Ursache:** Der von der App entdeckte Service `65333333-a115-11e2-9e9a-0800200ca100` ist der
**CYSPP-Service** des IF820. Der CCCD-Write ist der dokumentierte Trigger, der den
CYSPP-**Datenmodus** startet. Laut EZ-Serial-Doku bleibt die Datenpipe offen, *"until the
peripheral device disconnects, **or the CYSPP pin is de-asserted locally**"* - CYSPP ist
low-aktiv, ein vom Host getriebenes HIGH bedeutet also "Datenkanal beenden".

Genau das tat unsere Firmware: `uart1_request()` (hard.c) ruft bei Verdraengung von BT durch
GSM/GPS bewusst `bt_cmdmode()` (CYSPP HIGH, Junk-Unterdrueckung beim MUX-Wechsel, Update
5.48), gab die Leitung aber **nur auf dem Rueckweg GSM/GPS -> MUX_BT** wieder frei
(Guard `prev_owner`). Faellt `BT_LINK` weg, waehrend GSM/GPS UART1 haelt, laeuft der Release
in den else-Zweig von `uart1_release()` -> `uart1_owner = MUX_NONE` -> dieser Rueckweg kommt
nie mehr -> **CYSPP bleibt bis zum Reboot als Ausgang HIGH.** Das ist selbstverriegelnd: das
erzwungene HIGH trennt die BT-Verbindung, der Verbindungsverlust verhindert die Freigabe.
Ergebnis: weder Classic-SPP noch BLE-CYSPP koennen danach einen Datenkanal aufbauen. Writes
werden vom GATT-Server weiter mit ATT-Success quittiert, aber ohne Datenmodus verworfen -
daher "Schreiben geht, Lesen nie".

**Fix (3 Teile):**
1. `btio.c` / `btio.h`: neuer Zustandsmerker `bt_cyspp_out` - wird in `bt_cmdmode()` gesetzt,
   in `bt_release()` geloescht. Damit ist jederzeit bekannt, ob der Host die Leitung treibt.
2. `hard.c`, `uart1_release()` else-Zweig: fuer Nicht-BT-Requester CYSPP freigeben, wenn es
   noch getrieben wird. Kein Verlass mehr auf `prev_owner`. Guard `requester != MUX_BT`, damit
   die `init_bluetooth()`-Sequenz (haelt CYSPP bewusst ueber eigene
   `Init_BT_ch`/`uart1_release`-Paare HIGH) nicht gestoert wird.
3. `measure.c`, Minutentick: Selbstheilung - besteht kein `BT_LINK` und ist
   `uart1_owner != MUX_BT`, wird CYSPP freigegeben. **Bewusst ohne `bt_cyspp_out`-Abfrage:**
   der Merker liegt im RAM (nach Reset 0), der PCA9554 haelt sein Config-Register aber ueber
   Reset/Reflash - nur ohne Flag-Abfrage heilt auch ein aus der Vor-Reset-Phase
   stehengebliebenes Hardware-HIGH. `bt_release()` ist idempotent (1x/Minute).
   Damit ist diese ganze Bugklasse auf "heilt binnen einer Minute" reduziert, statt bis
   zum Reboot BT-tot zu sein.

**Haertung aus dem Code-Review (gleiche Version):**
- `main.c`: `bt_release()` vor `get_com_status()` - laeuft bei **jedem** Reset-Grund.
  `InitI2C_Devices()` (setzt Config 0xFF) ist bei `FIRM_UP_RES`/`SLEEP_RES` ausgeklammert
  (`main.c` Zeile ~96) und das bisherige `bt_release()` hing nur am POR-Zweig - nach einem
  **Reflash** blieb ein stehengebliebenes HIGH also bestehen (deckt sich mit dem bereits
  dokumentierten Befund "PCA9554 haelt Register ueber Reflash").
- `bt_release()`: loescht `bt_cyspp_out` **nur bei erfolgreichem I2C-Zugriff** - sonst gelten
  die Sicherungen als erledigt, obwohl die Leitung weiter getrieben wird.
- `bt_cyspp_out` ist `volatile` (wird auch aus dem GSM-/MQTT-Thread via `uart1_request()`
  gesetzt, gelesen im Main-Thread).
- `uart1_request()` `default:`-Zweig (ungueltiger Requester): gibt CYSPP frei statt getrieben
  zurueckzukehren.

**Vom Review geprueft und in Ordnung:** keine Rekursion (`uart1_release` -> `uart1_request`
maximale Tiefe 1), kein CYSPP-Flattern (neuer Guard sitzt im else-Zweig und verlangt
`!(connect&BT_LINK)`, ein neues `bt_cmdmode()` verlangt `bt_displaced` d. h. `BT_LINK` - schliesst
sich gegenseitig aus), Include-Ketten vollstaendig, bei `BT_CYSPP 0` konsistent (Flag bleibt 0,
Guards feuern nie). `init_bluetooth()`/`bt_disconnect()`/Minutentick laufen alle im Main-Thread,
der Minutentick kann sie also nicht unterbrechen. Alle vier `bt_cmdmode()`-Aufrufpfade
(btio.c init_bluetooth + bt_disconnect, sicom.c, hard.c) sind jetzt auf jedem Ausgang dicht.

**Geaenderte Dateien:** btio.c, btio.h, hard.c, measure.c, main.c, sprachen/sictxt.c
(Version -> 5.51), Doku/ble-chip-response.md (neu, Antwort an die App-Seite).

**Am Geraet zu verifizieren (nicht kompiliert/getestet):**
- Testmenue `bt_cyspp_monitor()` (IC54 Bit7) ueber RS232 laufen lassen, waehrend die App
  verbindet und subscribed: Bit7 muss beim Notify-Enable auf **LOW** gehen und dort bleiben.
- Vorher-Nachweis der Ursache: nach einer GSM/LTE-Session mit zwischenzeitlichem
  BT-Verbindungsverlust muss Bit7 in der **alten** Firmware dauerhaft HIGH stehen.
- Reihenfolge Provokation: BT verbinden -> GSM-Aktion ausloesen (UART1-Verdraengung) ->
  BT trennen lassen -> GSM-Session beenden -> erneut per App verbinden + subscriben.

**Offen / separat:** Read-Timeout auf `a47f7608-...` (Service 2, moduleigene GATT-DB) und
Manufacturer-Payload im Advertising (`00 00 00 00`) - beides niedrige Prioritaet, siehe
`Doku/ble-chip-response.md`.

---

## Update 5.52 - bt_cmdmode() modul-geguarded (kein Pegelkonflikt bei RN4678 / BT730)

**Befund (Vorbedingung, nicht durch 5.51 entstanden):** IC54 Bit 7 ist bei **allen drei**
BT-Modulen dieselbe physische Leitung (`BT_LINK`, hard.h). Nur beim IF820 ist sie
**bidirektional** (CYSPP) und darf vom Host getrieben werden. Beim **RN4678** und beim
**Laird BT730** ist sie ein reiner **Status-Ausgang des Moduls**.

`init_bluetooth()` rief `bt_cmdmode()` bisher **unbedingt** auf - also auch, wenn ein RN4678
oder BT730 steckt - und hielt die Leitung dann mindestens 600 ms als Ausgang HIGH gegen den
Modulausgang. Folge: Pegelkonflikt fuer die Dauer der Init, und `BT_LINK` liest waehrenddessen
faelschlich "nicht verbunden". In der Praxis bisher harmlos (laeuft beim Boot, wenn keine
Verbindung besteht), aber unnoetig.

**Fix:** Guard **in `bt_cmdmode()` selbst** (nicht an der Aufrufstelle), damit alle heutigen
und kuenftigen Aufrufer automatisch abgedeckt sind:
`if ((fp.btmodem==Roving) || (fp.btmodem==Laird)) return;`
-> beim RN4678/BT730 ein No-Op. `fp.btmodem==0` (Erstboot, Modultausch, Erkennung noch nicht
gelaufen) bleibt **bewusst erlaubt**: dort muss der Command-Mode erzwingbar sein, sonst
scheitert die IF820-Erkennung an einem Modul, das noch im Datenmodus steht. Die Reihenfolge in
`init_bluetooth()` passt dazu - `fp.btmodem` gilt beim Aufruf noch aus dem Flash und wird erst
danach auf 0 gesetzt.

`bt_release()` bleibt bewusst **ungeguarded**: "alle Pins Eingang" ist der Werks-/Init-Zustand
von IC54 (identisch `i2cm.c`) und fuer RN4678/BT730 genau der benoetigte Zustand.

**Konsistenz-Nebeneffekt:** Da `bt_cyspp_out` nur in `bt_cmdmode()` gesetzt wird, bleibt der
Merker bei RN4678/BT730 dauerhaft 0 - die drei Sicherungen aus 5.51 (uart1_release,
Minutentick, default-Zweig) sind dort ohnehin per `fp.btmodem==IF820` geguarded und feuern nie.

**Modul-Vertraeglichkeit von 5.51/5.52 geprueft:** IC54 wird projektweit nur an drei Stellen
beschrieben (`bt_cmdmode`, `bt_release`, `i2cm.c` Init) - es gibt also keinen weiteren Ausgang
auf diesem Expander, der durch "alle Pins Eingang" umkonfiguriert werden koennte. Alle
Neuerungen aus 5.51 sind entweder `fp.btmodem==IF820`-geguarded oder (Boot-`bt_release()` in
main.c) modul-neutral bis leicht positiv.

**Geaenderte Dateien:** btio.c, sprachen/sictxt.c (Version -> 5.52).

**Nicht kompiliert, nicht am Geraet verifiziert.** RN4678 und BT730 sind auf diesem Branch
seit Monaten nicht mehr am Geraet getestet - 5.52 verschlechtert dort nichts, ein echter
Regressionstest der beiden Module steht aber weiter aus.

---

## Update 5.53 - BT-Download 3x langsamer: Diagnose eingebaut + USB-Endlosschleife begrenzt

**Symptom (Anwender):** Messdaten-Download (~400 000 Werte) ueber Classic SPP dauert **45 min**,
frueher **15 min**. Dieselben Daten ueber **RS232: 13 min**.

**Rechnung (X/Y-Modem, 1024-Byte-Bloecke, stop-and-wait, ein ACK pro Block, ~9 MB):**

| | RS232 @115200 | BT @460800 |
|---|---|---|
| Zeit | 13 min | 45 min |
| Bloecke | ~8 800 | ~8 800 |
| Drahtzeit/Block | 89 ms | 22 ms |
| Ist/Block | 89 ms | 307 ms |
| **Totzeit/Block** | ~0 ms | **~285 ms** |

RS232 ist exakt drahtgebunden - die Round-Trip-Zeit ist dort vernachlaessigbar. Ueber BT waere
der Draht 4x schneller, es dauert aber 3,5x laenger. Das Problem ist also **Latenz, nicht
Bandbreite**, und das Geraet ist entlastet (RS232 beweist, dass es die Daten viel schneller
liefern kann).

**Verdaechtiger 1 (eigener Code, `sio.c` `putb()`):** Der UART1-Zweig wartet **pro Byte** auf
CTS und schlaeft dabei `osDelay(1)`. Ein Byte braucht bei 460800 Baud ~22 us - ein `osDelay(1)`
kostet mindestens das 45-fache. Bei einem Bulk-Transfer bremst das Modul permanent (der
Luftweg ist langsamer als der Draht), also trifft es sehr viele Bytes. `git log -S` datiert
diese Zeile auf **94d175a, 2026-07-27** - genau das Zeitfenster der Verschlechterung. Der
UART0-Zweig wartet dagegen mit engem Busy-Wait ohne `osDelay` - deshalb ist RS232 schnell.
Bemerkenswert: Auto-CTS ist in Hardware aktiv (`U1->MCR |= (1<<7)`), die Softwareschleife ist
fuer die Korrektheit also gar nicht noetig, nur fuer die Erkennung eines steckenden Moduls.

**Verdaechtiger 2 (Modul, aus der Ezurio-Kommandoreferenz):** `SBTP` (bt_set_parameters, 14/10)
hat ein Flags-Feld: *"Bit 0 - Disable sniff mode ... 0: Enable sniff mode (factory default)"*.
**Sniff-Mode ist ab Werk AN.** Das ist genau die Signatur von ~300 ms Latenz pro Block.

Beide wirken zusammen: Sniff macht den Luftweg langsam/schubweise -> CTS bremst haeufig ->
`osDelay(1)` pro Byte verstaerkt es massiv.

**Diese Version aendert das Sendeverhalten NICHT** (bewusste Anwenderentscheidung: erst messen,
dann eingreifen). Eingebaut wurde:

1. **Diagnosezaehler in `putb()`** (`sio.c`/`sio.h`): `bt_tx_bytes` (an UART1 gesendet),
   `bt_cts_wait` (Bytes, die bremsen mussten), `bt_cts_sleep` (`osDelay(1)`-Durchlaeufe
   ~= verlorene Millisekunden). Nullstellung bei jedem neuen BT-Connect
   (`libtool.c`, `communication_change()`) -> Zaehler gelten je BT-Sitzung.
2. **Anzeige** `bt_show_counters()` im BT-Info-Menue: `TX bytes / ctswait / sleeps / lost=<s> /
   ctsTO / TXstuck / USBstuck`. Steht `lost` in der Groessenordnung der Downloaddauer, ist
   Verdaechtiger 1 bewiesen.
3. **Zwei neue Modulabfragen** im BT-Info-Menue: `GBTDC` (14/13, Class of Device) und `GBTP`
   (14/11, Classic-Parameter inkl. Sniff-Flag). Damit ist Verdaechtiger 2 pruefbar und die
   Windows-Fehlklassifikation (siehe unten) auslesbar.
4. **USB-Endlosschleife begrenzt** (Variante 4): `putb()` wiederholte
   `USBD_CDC_ACM_PutChar()` **unbegrenzt und ohne Taskwechsel**. Steckt ein USB-Kabel, ist CDC
   enumeriert, holt aber niemand die Daten ab, drehte das pro Byte endlos und blockierte das
   System. Jetzt: Timeout `USB_WAIT_MS`=50 ms, Zaehler `usb_tx_stuck`, und `osThreadYield()`
   statt `osDelay(1)` - CPU abgeben ohne 1-ms-Zwangspause je Byte.

**Nebenbefund Windows-Fehlklassifikation:** Der PC zeigt `VIASIS_26SC9996` als **Audiogeraet**
und legt keinen SPP-COM-Port automatisch an. Recherche in der Ezurio-Kommandoreferenz
(`Documentation/EZ-GUIDE-EZ-SERIAL-VELA-IF820_v2_2.pdf`, 220 S.): Die EZ-Serial-Firmware hat
**ueberhaupt keine Audio-Profile** - 0 Treffer fuer A2DP/AVRCP/HFP/Audio in Guide und
Datenblatt; ab Werk laufen genau **Classic SPP + CYSPP (BLE)**. Die Fehlklassifikation kann
also nur aus der **Class of Device** kommen -> mit `GBTDC` auslesen, ggf. per `SBTDC,C=<hex>`
+ `/SCFG` korrigieren. Ein Windows-seitiger Haken im Dienste-Reiter ist **keine** Loesung
(Kundenzumutung), sondern nur ein Messinstrument.

**Ausserdem geklaert:** Der Infineon-Guide fuer den CYW20822 ist BLE-only (keine
Classic-Kommandos). Die maßgebliche Referenz fuer den IF820 ist die **Ezurio**-Datei oben, die
bereits im Repo unter `Documentation/` liegt. Classic-Kommandos: **BT-Gruppe ID=14**, SPP-Gruppe
ID=19. BLE-Advertising stoppt nach 30 s + 60 s = **90 s** (aus den `SAP`-Werksdefaults
`D=0x1E`, `O=0x3C`); per `SAP,D=0000,O=0000` unbegrenzt stellbar.

**Geaenderte Dateien:** sio.c, sio.h, btio.c, btio.h, libtool.c, sprachen/sictxt.c (-> 5.53).

**Naechste Schritte (in dieser Reihenfolge):**
1. 5.53 bauen/flashen, BT-Download wiederholen, danach BT-Info-Menue aufrufen und
   `lost=<s>`, `GBTDC` und `GBTP` notieren.
2. Ist `lost` gross -> CTS-Wait umbauen (erst kurz eng pollen, dann erst schlafen; Freeze-Schutz
   und Timeouts behalten). Ist `F=0` in `GBTP` -> `SBTP,F=1` (Sniff aus) + `/SCFG`.
3. `GBTDC`: Major Device Class 0x04 oder Service-Bit 0x200000 -> `SBTDC` auf eine
   unkategorisierte/serielle Klasse, damit Windows das Geraet richtig einordnet.

---

## Update 5.54 - Sniff-Mode aus + Class of Device seriell (Init, selbstheilend)

**Grundlage:** Messung aus 5.53 am Geraet (Firmware-Modul 1.4.12.12, QFV E=01040C0C):

- `TX bytes=458961 ctswait=37 sleeps=661 lost=0s TXstuck=28` -> der `osDelay(1)`-CTS-Pfad in
  `putb()` ist **entlastet** (nur 0,66 s ueber 459 kB). Mein urspruenglicher Hauptverdacht war
  falsch - gut, dass gemessen wurde, statt Variante 1 blind zu bauen.
- `GBTP ... F=00` -> **Sniff-Mode ist ab Werk AN.** Da putb ausscheidet, bleibt die Zeit nur im
  Warten auf die X/Y-Modem-ACKs haengen (stop-and-wait, ein ACK je 1k-Block). Sniff blaeht den
  Round-Trip pro Block auf ~300 ms auf -> aus ~3 min werden ~45-67 min. Passt zur gemessenen
  Rate von ~1 kB/s (0,3 MB in 5 min).
- `GBTDC C=00240418` -> dekodiert Major Class 0x04 (Audio/Video), Minor 0x06 (Kopfhoerer),
  Service-Bits Audio+Rendering. **Das** ist der Grund, warum Windows das Geraet als Audiogeraet
  fuehrt und keinen SPP-COM-Port anlegt.
- `TXstuck=28`: 28 Bytes wurden nach 50 ms THRE-Timeout verworfen -> je verworfenes Byte ein
  X/Y-Modem-Blockneuversand. Zweiter, unabhaengiger Bremsfaktor (separat, siehe unten).

**Warum das intermittierend ist:** Sniff wird **ausgehandelt**, meist vom PC. `F=00` heisst nur
"Modul erlaubt Sniff"; ob es aktiv wird, entscheidet der Windows-BT-Stack/die Energieverwaltung.
Daher dasselbe Modul am einen PC schnell, am anderen zaeh (Eval-Board 18.18 ok, ein 12.12-Board
gestern ok, dieses heute langsam). Ein Firmware-Upgrade auf 18.18 ist damit **kein** verlaesslicher
Fix - die Variable liegt auf der PC-Seite.

**Robuste Loesung (5.54):** Dem Modul Sniff **verbieten** (`SBTP,F=01`) -> es lehnt jede
Sniff-Anforderung ab und bleibt voll empfangsbereit, unabhaengig vom PC. Zusaetzlich Class of
Device auf seriell/unkategorisiert (`SBTDC,C=001F00`), damit Windows das Geraet richtig einordnet
und den COM-Port anlegt. Beides selbstheilend im Init gesetzt, wie Name und Flow Control.

**WICHTIGE Korrektur aus dem Code-Review (bevor committed):** Das GBTP-Flags-Feld ist laut
Ezurio-Doku *"always set to 0 in the current release"* -> der **Sniff-Zustand ist nicht ueber
GBTP ruecklesbar** (deckt sich mit dem Geraetedump: `F=00` trotz Werksdefault). Ein
Idempotenz-Check ueber das Sniff-Flag haette daher bei JEDEM Boot fehlgeschlagen und jedes Mal
Flash-Write + Reboot erzwungen. Die Pruefung laeuft deshalb ueber die **Class of Device**
(GBTDC), die zuverlaessig lesbar ist. Da CoD und Sniff immer gemeinsam geschrieben werden, ist
"CoD == Zielwert" ein verlaesslicher Indikator, dass auch Sniff bereits aus ist.

**Umsetzung (analog `bt_ensure_flowcontrol`/`bt_ensure_name`):**
- `bt_get_cod()`: liest `GBTDC` per Raw-Tail-Read (wie `bt_show_name`, weil `C=` das LETZTE Feld
  ist -> kein Folge-Anker fuer `wait_message`) und vergleicht die 8 Hex-Ziffern mit `IF820_COD`
  ("00001F00"). -1=keine Antwort, 0=abweichend, 1=Zielwert. Beleg, dass GBTDC auf 12.12
  funktioniert: der 5.53-Menue-Dump lieferte `GBTDC,0000,C=00240418`.
- `bt_set_btcfg()`: `SBTDC,C=00001F00` (CoD, 8 Hex wie Readback) -> `SBTP,...,F=01,...`
  (Sniff aus, uebrige Felder = beobachteter Werksdefault T=7D00,D=02,C=01,S=02,V=0000,N=0000)
  -> CR-Flush -> `/SCFG`. Struktur identisch zu `bt_set_flowcontrol()`.
- `bt_ensure_btcfg()`: Pruefen ueber `bt_get_cod()`, bei Bedarf setzen, per `bt_get_cod()`
  verifizieren.
- Eingehaengt als **Schritt 3b** in `init_bluetooth()` (nach Name, vor dem /RBT), Idempotenz
  ueber `bt_get_cod()`. Setzt `changed=1` -> der bestehende Reboot+Verify aus Schritt 4 macht
  CoD/Name live.
- **Fehlschlag ist NICHT fatal:** nur Warnung per `putln`, kein `dtcerr`, Init laeuft weiter -
  Sniff/CoD sind Optimierung, keine Korrektheit. Kein neuer DTC-Code, keine Aenderung an den
  generierten DTC-Tabellen.

**Wirkungsbereich (bewusst eng):** Nur IF820. Sniff ist ein reines **Classic**-Konzept -> BLE/App
unberuehrt. Sniff gilt nur waehrend einer aktiven Verbindung -> unverbundene Batteriegeraete
(kein BT-Peer) sind im Stromverbrauch **nicht** betroffen; der Ruhe-/Advertising-/Deep-Sleep-
Verbrauch haengt an anderen Parametern, die hier nicht angefasst werden.

**Geaenderte Dateien:** btio.c, btio.h, sprachen/sictxt.c (-> 5.54).

**Am Geraet zu verifizieren (nicht kompiliert, nicht getestet):**
1. 5.54 bauen/flashen. Beim BT-Init muss "Step 3b: disable sniff + set serial CoD" erscheinen,
   danach der Reboot. Bei erneutem Init "Step 3b: ... already ok" (kein zweiter Flash-Write).
2. BT-Info-Menue: `GBTDC` muss jetzt `C=00001F00` zeigen. (`GBTP` zeigt weiterhin `F=00` -
   das Flag ist nicht ruecklesbar; das ist erwartet und KEIN Fehler. Ob Sniff wirklich aus ist,
   zeigt sich nur am Durchsatz.)
3. Download wiederholen -> Zeit sollte einbrechen (Zielgroesse: RS232-nah, ~wenige Minuten).
   `bt_show_counters` gegenpruefen. Windows sollte das Geraet nicht mehr als Audiogeraet fuehren
   und einen SPP-COM-Port anlegen (ggf. altes gekoppeltes Geraet einmalig entfernen).

**Noch offen (separat):** `TXstuck` (50-ms-Byte-Drop in `putb()` verwirft Bytes bei laengerer
CTS-Blockade -> X/Y-Modem-Neuversand). Sitzt an einer heiklen Stelle, daher eigene Version, erst
nachdem 5.54 gemessen ist - moeglicherweise ist der Drop nach dem Sniff-Fix gar nicht mehr
relevant.

---

## Update 5.55 - BLE-Advertising dauerhaft + BESTAETIGUNG: Download-Problem geloest

**Erfolgsmeldung zuerst:** Nach 5.54 (Sniff aus) konnten **4 MB in unter 15 Minuten** ueber
Classic SPP heruntergeladen werden - vorher waeren das bei ~1 kB/s ueber eine Stunde gewesen.
Der Sniff-Mode war die Ursache, der Fix ist am Geraet bestaetigt. Geraetedump nach 5.54:
`GBTDC C=00001F00` (CoD seriell), `GBTP F=01` (Sniff aus - auf 12.12 IST das Flag ruecklesbar,
anders als der v2.2-Guide fuer "current release" behauptet), `TXstuck=0` (keine verworfenen
Bytes/Blockneuversande mehr), `lost=4s` ueber 519 kB (klein; der Anstieg von 0s auf 4s ist sogar
ein SCHNELLIGKEITSindikator: die Daten fliessen jetzt schnell genug, dass der Modulpuffer
volllaeuft und die CTS-Flusskontrolle einspringt).

**Anforderung 5.55:** BLE muss **dauerhaft** advertisen - "man weiss nie, wann ein Kunde ans
Geraet kommt". Ab Werk stoppt das Modul nach ~90 s (SAP-Default D=001E=30s High + O=003C=60s Low).

**Umsetzung (Muster wie 5.54):** Neuer Schritt 3c in `init_bluetooth()`.
- `bt_set_adv()`: `SAP,T=03,C=07,H=0030,D=001E,L=0800,O=0000,F=01` -> Low-Duty-Dauer O=0000
  (unendlich) + F=01 (Auto-Advertising bei Boot UND Disconnect). Ergebnis: erste 30 s schnelles
  High-Duty-Advertising, danach dauerhaft im stromsparenden Low-Duty-Intervall (1,28 s). Dann CR-
  Flush + `/SCFG`.
- `bt_get_adv()`: liest `GAP`, prueft das O-Feld (Anker `,F=` -> O komplett in cbuf, da O vor F).
  Idempotenz zuverlaessig, da GAP im Gegensatz zum SBTP-Sniff-Flag ruecklesbar ist.
- `bt_ensure_adv()`: pruefen/setzen/verifizieren.
- Fehlschlag NICHT fatal (nur `putln`, kein `dtcerr`).

**Bewusst fuer ALLE IF820-Geraite** (kein Netz/Batterie-Guard) - so gewuenscht. L=0800 (1,28 s
Low-Duty) ist der Strom-Kompromiss; falls Batterielaufzeit kritisch wird, L vergroessern.

**Geaenderte Dateien:** btio.c, btio.h, sprachen/sictxt.c (-> 5.55).

**Am Geraet zu verifizieren (nicht kompiliert, nicht getestet):**
1. Beim Init erscheint "Step 3c: set permanent advertising", danach Reboot; beim naechsten Init
   "already ok".
2. BT-Info-Menue: `GAP` muss `O=0000` zeigen.
3. Geraet laeuft >90 s, dann per App/BLE-Scanner pruefen: **muss weiterhin auffindbar sein.**
4. Einmalig die reale GAP-Antwort gegenlesen und bestaetigen, dass das F-Feld hinter O steht
   (Parser-Annahme; ueber EzSerialPort.py-Enums und das GTU-Muster erschlossen, nicht am Geraet
   verifiziert).

**Fuer die App-Seite** ist das die Antwort auf "BLE dauerhaft an" - siehe aktualisiertes
`Doku/ble-chip-response.md`, Abschnitt 3b.

---

## Update 5.56 - Low-Duty-Advertising-Intervall auf 3 s

**Entscheidung:** Das dauerhafte Low-Duty-Advertising aus 5.55 laeuft jetzt mit **3 s** statt
1,28 s. Hintergrund: Es gibt firmware-seitig **kein** verlaessliches Merkmal, ob ein Geraet netz-
oder batteriebetrieben ist (nur die gemessene Versorgungsspannung, die beim Boot nicht
zwischen "geladene Batterie" und "Netz" unterscheidet). Daher EIN einheitlicher Wert fuer alle
Geraete, bewusst richtung stromsparend gewaehlt.

**Aenderung:** In `T_sap` (btio.h) `L=0800` (1,28 s) -> `L=12C0` (4800 * 0,625 ms = 3,0 s).
Sonst unveraendert: T=03, D=001E (30 s High-Duty schnell), O=0000 (unendlich), F=01 (Auto-Adv).
Erste 30 s nach Boot/Disconnect also weiterhin schnell auffindbar, danach dauerhaft im 3-s-Takt.

**Geaenderte Dateien:** btio.h, sprachen/sictxt.c (-> 5.56). Nicht kompiliert, nicht getestet.

---

## Update 5.57 - App-Config im Init: Echo aus (A1), CYSPP-Paketierung (A2), Just-Works (A5)

Umsetzung von drei Kandidaten aus `Doku/IF820_Config_Kandidaten.md`, selbstheilend im Init
(Muster wie 5.54/5.55: get -> bei Bedarf set -> /SCFG, Idempotenz ueber ein ruecklesbares Feld).

- **A1 Command-Echo aus** (`SPEM,M=0`): Der Guide empfiehlt Echo-aus fuer MCU-Hosts - der LPC
  parst dann nur noch Antworten, nicht sein eigenes Echo. Werksdefault ist Echo AN, A1 schreibt
  also beim ersten Init. Betrifft nur den UART-Command-Mode, nicht SPP/CYSPP-Daten. Gate: GPEM
  M=00 (Raw-Tail-Read mit Retry, da M das letzte Feld ist).
- **A2 CYSPP-Paketierung** (`.CYSPPSK,M=01,W=01,L=14,E=0D`): Werks-Wartewert 5 ms ist bei 460800
  zu traege ("Safe Wait" laut Guide = 1 ms). Nur W -> 1 ms, uebrige Felder = Default. Verbessert
  den BLE-Datenfluss Geraet->App. Gate: .CYSPPGK W=01 (Anker ",L=").
- **A5 Just-Works festschreiben** (`SSBP,M=00,B=00,K=10,P=00,I=03,F=01`): sichert, dass NIE ein
  OS-Pairing-Dialog erzwungen wird (No Input/No Output, kein MITM/Bond, Auto-Accept). Ist der
  Werksdefault, wird nur explizit festgeschrieben. Gate: GSBP M=00 (Anker ",B=").

Alle drei: Fehlschlag NICHT fatal (nur `putln`, kein `dtcerr`), Init laeuft weiter. Eingehaengt
als Schritte 3d/3e/3f (nach 3c Advertising, vor Schritt 4 Reboot). `changed=1` -> bestehender
Reboot+Verify macht sie live.

**Code-Review (Subagent): commit-faehig.** Parsing/Anker/Feldreihenfolge gegen die Doku
(ezserial.txt) bestaetigt (GPEM M letztes Feld; .CYSPPGK M,W,L,E; GSBP M,B,K,P,I,F). Graceful-
Fail bestaetigt: fehlt ein Kommando auf 1.4.12.12, matcht der Antwort-Token nicht -> bt_command
FALSE -> non-fatal. Nachbesserungen eingebaut: Retry in bt_get_echo (vermeidet unnoetigen
Reboot), Kommentar zu A5 entschaerft (M-Werksdefault nicht dokumentiert).

**NICHT umgesetzt - A4 (Seriennummer in Manufacturer-Data): bewusst zurueckgestellt.**
Sicherheitsfund: die Zugangs-PIN IST die numerische Seriennummer (`fp.btpin =
atoi(serno)*10000 + atoi(serno+4)`, geprueft an sicom.c). A4 wuerde diese Zahl roh in die
Manufacturer-Data broadcasten. Sie steckt zwar schon (ableitbar) im Advertising-Namen, aber die
Entscheidung, sie zusaetzlich roh zu senden, liegt beim Nutzer. Separater eigentlicher Befund:
die App-Layer-PIN ist aus der oeffentlichen Seriennummer trivial ableitbar - schwaches Schema,
unabhaengig von A4 zu ueberdenken.

**Geaenderte Dateien:** btio.c, btio.h, sprachen/sictxt.c (-> 5.57).

**Am Geraet zu verifizieren (nicht kompiliert, nicht getestet):**
1. Erst-Init zeigt "Step 3d: disable command echo" und "Step 3e: set CYSPP packetization",
   Schritt 3f je nach Werksdefault. Danach Reboot; Re-Init alle drei "already ok".
2. BT-Info-Menue: `GPEM M=00`, `.CYSPPGK W=01`, `GSBP M=00`.
3. Existenz der Kommandos auf 1.4.12.12 pruefen - falls eine Warnung "could not set ..."
   erscheint, kennt die alte Modul-FW das Kommando nicht (dann per Modul-FW-Update 1.4.18.18
   nachziehen oder Schritt weglassen).

## Update 5.57b - Entscheidungen A4 / PIN-Schema (nur Doku)

- **A4 (Seriennummer in Manufacturer-Data): verworfen.** Wird nicht umgesetzt. Die App liest die
  Seriennummer aus dem Advertising-Namen; die PIN-gleiche Zahl wird nicht zusaetzlich gesendet.
- **PIN-Schema (PIN == numerische Seriennummer): wird separat behandelt** (eigener Arbeitsstrang,
  nicht Teil der IF820-Config-Liste).

Manufacturer-Data bleiben damit bewusst 00000000. Doku aktualisiert:
IF820_Config_Kandidaten.md und ble-chip-response.md.

## Update 5.57 - VERIFIKATION am Geraet (Modul-FW 1.4.12.12)

Init-Log 5.57 bestaetigt alle drei neuen Schritte + zwei bemerkenswerte Befunde:

- **Step 3d Echo aus:** SPEM,M=0 ok. Ab da zeigt der Log `< @R,...` OHNE vorangestelltes
  Echo -> Echo ist wirklich aus, bt_command laeuft weiter (Token-Match echo-unabhaengig). Wie erwartet.
- **Step 3e Paketierung:** `.CYSPPGK` lieferte **W=0A (10 ms)** als Ist-Wert - der Werksdefault
  auf 1.4.12.12 ist also 10 ms, nicht die dokumentierten 5 ms (v2.2-Guide). Umso wichtiger der Fix:
  auf W=01 (1 ms) gesetzt. Gate erkennt das kuenftig als "already ok".
- **Step 3f Security - substanzieller Befund:** `GSBP` lieferte **M=41**, NICHT M=00. Dekodiert:
  High-Nibble 4 (Classic: MITM nicht noetig, general bonding, auto-accept), **Low-Nibble 1 = BLE
  "Required - General Bond"**. Das Modul verlangte also auf der BLE-Seite **Bonding** - potenzielle
  Quelle fuer iOS-Pairing-Dialoge. A5 hat das auf M=00 (Just Works, kein Bond) gestellt. A5 war
  hier also KEINE Kosmetik, sondern eine echte Aenderung.
- **Step 4:** /RBT + Verify nach 3 Anlaeufen ok.

Alle Gates lesen jetzt den Zielwert zurueck (Adv O=0000, Echo M=00, Paket W=01, Security M=00)
-> beim naechsten Init muessen 3c-3f "already ok" liefern (kein zweiter Reflash/Reboot). DAS ist
noch zu bestaetigen: einmal erneut booten und pruefen, dass keiner der Schritte nochmal schreibt.

## Update 5.58 - BT-Info-Menue zeigt die neuen Config-Werte

send_bt_info() (Menue Bluetooth->Information) zeigt jetzt zusaetzlich GAP (Adv-Dauer O=),
GPEM (Echo M=), .CYSPPGK (Paketierung W=) und GSBP (Security M=). Damit lassen sich die
ab 5.55/5.57 gesetzten Werte direkt ablesen, ohne den Boot-Log abzuwarten:
- GAP    -> O=0000  = dauerhaftes Advertising
- GPEM   -> M=00    = Echo aus
- .CYSPPGK -> W=01  = 1 ms Paketierung
- GSBP   -> M=00    = Just Works
Nur Anzeige, keine Logikaenderung.

**Geaenderte Dateien:** btio.c, sprachen/sictxt.c (-> 5.58).

## Update 5.58 - VERIFIKATION: Idempotenz am Geraet bestaetigt

Zweiter Boot mit 5.58: alle Config-Schritte melden "already ok", kein Reflash, kein Reboot
("Step 4: nothing changed -> done"). Die Selbstheilungs-/Idempotenz-Logik ueber ALLE
Config-Bereiche ist damit am Geraet bestaetigt. Rueckgelesene Zielwerte im Info-Menue:
- GAP L=12C0, O=0000  -> Advertising dauerhaft, 3 s
- GPEM (Echo) aus     -> Log zeigt durchgehend `< @R,...` ohne Kommando-Echo
- .CYSPPGK W=01       -> 1 ms Paketierung
- GSBP M=00           -> Just Works

Damit sind 5.51-5.58 (CYSPP-Fix, Sniff aus, CoD seriell, dauerhaftes Advertising, Echo,
Paketierung, Just-Works) am Geraet verifiziert und stabil. Config-Runde abgeschlossen.

## Update 5.59 - Download wieder langsam: aggressives Advertising (High-Duty) war die Ursache

**Befund:** Nach 5.58 war der Classic-SPP-Download wieder extrem langsam. Zaehler: lost=0s
(putb sauber, NICHT die Bremse), aber TXstuck=11 (verworfene Bytes -> Blockneuversand). Die Zeit
ging ins Warten auf die X/Y-Modem-ACKs = Funkstrecke.

**Ursache = eigene Init-Aenderung (kein externer Faktor):** Das dauerhafte Advertising aus
5.55/5.56 nutzte T=03 (Undirected HIGH duty) mit H=0030 = 30 ms Intervall fuer D=30 s, und F=01
startet das bei JEDEM Disconnect neu. Der IF820 ist Dual-Mode mit EINEM Funkteil -> das
High-Duty-Advertising (alle 30 ms) funkte gegen den Classic-Download an. Bei kurzen Link-Abrissen
waehrend der Uebertragung (marginales RF / CYSPP-Float) feuerte es via F=01 immer wieder neu.
Vor 5.55 (schneller 5.54-Lauf) stoppte Advertising nach 90 s -> keine Contention.

**Hinweis:** Advertising mitten in einer Classic-Sitzung per /AX zu pausieren geht NICHT - das
Modul ist dann im transparenten Datenmodus, ein Kommando ginge als Nutzdaten an den PC. Loesung
daher rein ueber die Adv-Parameter.

**Fix (5.59):**
- **T=03 -> T=04** (Undirected LOW duty only, KEINE 30-ms-High-Duty-Phase). Advertising bleibt
  dauerhaft (O=0000) und connectable im 3-s-Takt (L=12C0), aber kaum Funkzeit -> keine Contention.
  Gate bt_get_adv prueft jetzt T=04 UND O=0000 (damit 5.55-5.58-Geraete mit T=03 sauber upgraden).
- **TXstuck-Byte-Drop behoben** (sio.c putb): THRE-Wait-Timeout 50 ms -> BT_TXWAIT_MS 1000 ms +
  osThreadYield. Bei echtem CTS-Rueckstau wird das Byte jetzt NICHT mehr verworfen (das zerstoerte
  X/Y-Modem-Bloecke -> Neuversand). Der Dead-/Werksmodul-Fall wird weiter von der CTS-Schleife
  (CTS_WAIT_MS=50) abgefangen, bevor die THRE-Schleife greift.

**Geaenderte Dateien:** sio.c, btio.c, btio.h, sprachen/sictxt.c (-> 5.59).

**Am Geraet zu verifizieren (nicht kompiliert/getestet):**
1. Init: Step 3c schreibt einmal neu (T=03 alt -> T=04), Reboot; danach "already ok".
2. Info-Menue: GAP zeigt T=04, O=0000.
3. Download wiederholen -> sollte wieder schnell sein (Richtung 5.54: 4 MB < 15 min). TXstuck
   sollte klein/0 bleiben. Falls WEITER langsam -> Advertising war doch nicht die Ursache, dann
   PC-seitiges Sniff/Energieverwaltung oder RF pruefen.

---

## Update 5.60 - BT-Diagnose im Testmenue: Event-Sniff + CYSPP-Contention-Test

**Hintergrund:** Logic-Analyzer-Messung (Anwender, 2026-08-10) an der CYSPP-Leitung
(Modulseite, IF820 Pin 12) zeigt einen klaren Unterschied zwischen Classic und BLE:
- **Classic:** CYSPP faellt beim Connect sauber auf LOW und bleibt dort (Referenz, funktioniert).
- **BLE:** CYSPP bleibt ueber die gesamte Aufzeichnung (~20 s, inkl. eines TxD/RTS-Ausschlags
  vermutlich beim Subscribe) durchgehend HIGH - faellt kein einziges Mal ab.

Das bestaetigt empirisch den Kernverdacht aus `Doku/HW_Massnahmen_Bewertung_2026-08.md`
(R77 fehlt -> nur der interne PCA9554-Pull-up haelt die Leitung HIGH). Offen bleibt aber, ob
das HIGH selbst den GATT-Disconnect ausloest: laut EZ-Serial-Guide (S. 25-26) fuehrt ein
dauerhaft HIGH stehendes CYSPP bei aktivem Autostart-Profil zu "keine Daten fliessen", nicht
zwingend zu einem sofortigen Verbindungsabbruch. Um zwischen "Pin-Ursache" (Modul trennt lokal,
gap_disconnected reason=0x0916) und "RF/Brownout" (Supervision-Timeout, reason=0x0908) zu
unterscheiden, braucht es den rohen EZ-Serial-Event-Stream waehrend eines BLE-Subscribe-Versuchs
- den gab es bisher nicht (kein UART1-Event-Parser im Projekt).

**Umsetzung - zwei rein diagnostische, reversible Testmenue-Funktionen (btio.c/btio.h):**
- `bt_event_sniff()`: liest bis zu 60 s lang roh vom UART1-RX-Ringpuffer mit (Muster wie
  `bt_query_show()`/`bt_cyspp_monitor()`: eigene Terminal-Ausgabe ueber `connect=concpy&~UART1`,
  nichts geht zurueck ans Modul), druckt alles druckbare 1:1 durch, filtert nur CR. Ziel:
  waehrend App-Subscribe live `gap_connected` (C), `gatts_data_written` (W) und vor allem
  `gap_disconnected` (DIS, mit reason=) sichtbar machen. Guard: nur `fp.btmodem==IF820` und
  `uart1_owner==MUX_BT` (sonst wuerde bei aktiver GSM/GPS-Nutzung von UART1 deren Datenstrom
  mitgelesen). Bricht bei Tastendruck/Comchange ab (Endlosschleifenschutz wie bei
  `bt_cyspp_monitor`).
- `bt_cyspp_contention_test()`: IC54 Bit7 (dieselbe Leitung wie CYSPP) fuer 500 ms aktiv als
  Ausgang LOW getrieben (Gegenstueck zu `bt_cmdmode()`, das HIGH treibt), danach sofort
  `bt_release()`. Fuer Messprotokoll Schritt 6 (`Doku/Messprotokoll_CYSPP_Diagnose.md`):
  Delta-U ueber R78 (100 Ohm) waehrenddessen messen, um eine Bus-Contention mit einem evtl.
  gleichzeitig treibenden Modul-Ausgang zu erkennen, bevor endgueltig zwischen Weg B (ohne R77)
  und Weg C (mit R77) entschieden wird.
- `bt_diag_menu()`: gemeinsamer Einstieg (ein Ziffernplatz im Testmenue war frei), fragt
  1=Event-Sniff / 2=Contention-Test ab.

**Menue:** Testmenue (`sicom.c` case 0x0003) um Punkt 8 "BT-Diagnose (Event-Sniff/Contention)"
erweitert (`case 0x0038`, ruft `bt_diag_menu()`). Die bisherige Testmenue-Return-Case-Nummer
verschiebt sich von 0x0038 auf 0x0039 (rein technisch, gleiches Verhalten wie zuvor - faellt in
den bestehenden `default`-Zweig, `menu>>=4`). CYSPP-Monitor (Punkt 7, `case 0x0037`) unveraendert.

**Bewusst NICHT invasiv:** Keine Aenderung an `init_bluetooth()`, `bt_cmdmode()`/`bt_release()`
oder sonst am produktiven BT-Ablauf - beide neuen Funktionen sind reine Diagnose, nur ueber das
Testmenue erreichbar, greifen nur waehrend ihres eigenen Aufrufs ein.

**Geaenderte Dateien:** btio.c, btio.h, sicom.c, sprachen/sictxt.c (-> 5.60).

**Am Geraet als Naechstes zu tun (nicht kompiliert/getestet):**
1. Testmenue -> 8 -> 1 (Event-Sniff) starten, dann per App BLE verbinden + auf `...ca102`
   subscriben. Erwartung: `gap_connected`/`gatts_data_written`-Events sichtbar, dann entweder
   Daten oder `gap_disconnected,...,reason=0x0916` (Pin-Theorie bestaetigt) bzw. `reason=0x0908`
   (eher RF/Brownout, siehe Massnahme 3/8 in `HW_Massnahmen_Bewertung_2026-08.md`).
2. Danach Testmenue -> 8 -> 2 (Contention-Test) fuer Messprotokoll Schritt 6: Oszi auf CH1/CH2
   (R77-Pad/R78-Pad) legen, Delta-U waehrend der 500 ms notieren.
3. Ergebnis in `Doku/Messprotokoll_CYSPP_Diagnose.md` Schritt 6 eintragen bzw. den
   Disconnect-Reason-Code hier als neues Update dokumentieren.

---

## Update 5.61 - FIX: bt_event_sniff() brach sofort ab (UART1 gehoerte GSM/GPS)

**Symptom (erster Geraetetest von 5.60):** Testmenue -> 8 -> 1 brach sofort mit "UART1 gehoert
aktuell nicht dem BT-Modul (GSM/GPS aktiv) - abgebrochen." ab, bevor ueberhaupt etwas mitgelesen
werden konnte.

**Ursache:** Denkfehler im Guard. `uart1_owner!=MUX_BT` ist der NORMALFALL im Ruhebetrieb (UART1
haengt meist an GSM), kein Fehlerzustand - die urspruengliche 5.60-Fassung wertete das faelschlich
als Abbruchgrund, statt sich die Leitung selbst zu holen.

**Fix (btio.c, `bt_event_sniff()`):** Wie `send_bt_info()` es bereits vormacht, fordert die
Funktion UART1 jetzt aktiv per `Init_BT_ch(BT_BAUD)` an (verdraengt GSM/GPS noetigenfalls ueber
den MUX, exakt das bestehende, akzeptierte Verhalten anderer BT-Diagnosefunktionen) und gibt es
am Ende per `uart1_release(MUX_BT)` wieder frei. Der vorherige Owner-Guard entfaellt komplett.

**Geaenderte Dateien:** btio.c, sprachen/sictxt.c (-> 5.61).

**Am Geraet zu verifizieren:** Testmenue -> 8 -> 1 muss jetzt bis zu 60 s laufen (Abbruch nur per
Taste), auch wenn direkt zuvor GSM aktiv war.

---

## Update 5.62 - FIX: bt_event_sniff() brach bei jedem Modul-Byte ab + verschluckte Menue-Eingaben

**Symptom (zweiter Geraetetest von 5.61):** Event-Sniff brach weiterhin fast sofort ab
("Event-Sniff beendet." kam quasi ohne Wartezeit). Zusaetzlich beobachtet: **waehrend** des
BT-Tests bekam das Hauptmenue von sich aus Eingaben ("0", "0", "3", "5", ...) und navigierte
selbststaendig, ohne dass jemand etwas eingegeben hatte.

**Ursache - zwei zusammenhaengende Effekte:**
1. `rbuf`/`bxi`/`rxi` ist EIN gemeinsamer Ringpuffer fuer UART0 (RS232-Terminal) UND UART1
   (BT/GSM-Modul) - beide Interrupt-Handler (`hard.c` `UART0_IRQHandler`/`UART1_IRQHandler`)
   schreiben hinein. `getkey()` (`sio.c`) bricht bei JEDEM neuen Byte in diesem Puffer ab, ohne
   zwischen Terminal-Tastendruck und BT-Modul-Traffic zu unterscheiden.
2. `bt_event_sniff()` (5.60/5.61) nutzte `getkey(100)` als Abbruchbedingung - bei laufendem
   BT-Verkehr (also genau dem, was beobachtet werden soll) kommt praktisch sofort neuer Byte an,
   `getkey()` bricht ab, und das dabei noch UNGELESENE Byte bleibt im Puffer stehen. Der normale
   Menue-Zeichenleser (`getc()`/`getbyte()`, dieselben `bxi`/`rxi`) liest dieses Byte beim
   naechsten Durchlauf und interpretiert es als Tastatureingabe - da EZ-Serial-Eventzeilen
   (`@E,001A,...`) haeufig Ziffern enthalten, fuehrte das zu genau der beobachteten
   selbststaendigen Menuenavigation.

**Fix (btio.c, `bt_event_sniff()`):** `getkey()` komplett entfernt. Die Funktion laeuft jetzt
FEST 30 Sekunden (300 * 100 ms `osDelay`, kein Fruehausstieg bei Traffic oder Taste), drainiert
`bxi` weiterhin fortlaufend selbst, und verwirft am Ende explizit alle Restbytes (`bxi=rxi`)
bevor sie zurueckkehrt und `connect` wiederherstellt - damit kann nichts mehr an den Menue-
Zeichenleser durchsickern.

**Geaenderte Dateien:** btio.c, sprachen/sictxt.c (-> 5.62).

**Am Geraet zu verifizieren:** Testmenue -> 8 -> 1 muss jetzt durchgehend 30 s lang Modul-Traffic
zeigen (kein vorzeitiger Abbruch), und nach Ablauf darf das Hauptmenue NICHT von selbst
weiternavigieren, auch wenn waehrenddessen viel BT-Verkehr lief.

---

## Update 5.63 - Event-Sniff mit Zeitstempel + erste echte Event-Auswertung (BLE-CYSPP)

**Erster erfolgreicher Mitschnitt (5.62, Anwender):** Waehrend `ble_cyspp_probe.py` lief, zeigte
der Event-Sniff:
```
@E,0035,C,C=01,A=9C971BE9FA3D,T=00,I=0006,L=0000,O=0064,B=00   <- gap_connected
@E,000E,ASC,S=00,R=03
@E,001A,W,C=01,H=0012,T=00,D=0100                               <- gatts_data_written = CCCD-Subscribe
@E,000C,.CYSPP,S=01                                             <- CYSPP-Datenmodus GESTARTET
@E,0010,DIS,C=01,R=0913                                         <- Disconnect
@E,000E,ASC,S=04,R=01
@E,000C,.CYSPP,S=00
```
**Wichtigster Befund:** `.CYSPP,S=01` erscheint direkt nach dem Subscribe (`W`) - CYSPP startet
also tatsaechlich. Der Disconnect (`DIS,...,R=0913` = "Remote user terminated connection")
kam laut Python-Log erst 8056 ms spaeter, exakt am Ende des Skript-eigenen 8-Sekunden-
Lauschfensters - d. h. **das Skript selbst hat getrennt**, nicht das Modul. Dieser Durchlauf war
also ein ECHTER Erfolg: CYSPP hielt die volle Beobachtungszeit.

**Neuer Datenpunkt aus dem `gap_connected`-Event:** `O=0064` = Supervision-Timeout = 0x64 * 10 ms
= **nur 1000 ms**. Ungewoehnlich kurz (ueblich sind 4-6 s) - ein einziger 1-Sekunden-Funkaussetzer
(RF/Brownout) reicht, um die Verbindung zu killen. Passt zur Beobachtung, dass es in anderen
Durchlaeufen NICHT hielt (Abbruch nach 5,1 s bzw. 5,0 s in fruaheren/spaeteren Laeufen) - eher
Symptom einer instabilen HF-/Spannungslage als eines harten CYSPP-Pin-Logikfehlers.

**Ungeklaerte Anomalie (Anwenderbeobachtung):** Beim naechsten Durchlauf erschien im RS232-Log
nur `C -> ASC -> DIS -> ASC` (OHNE `W`/`.CYSPP`), obwohl das Python-Skript zeitgleich einen
erfolgreichen Subscribe + einen ECHTEN 5,07-s-Abbruch meldete. Zeitliche Zuordnung zwischen
RS232-Log und Python-Zeitstempeln war NICHT moeglich, weil dem Sniff bisher jeglicher Zeitstempel
fehlte - die Ereignisse koennten aus einem ueberlappenden/vorherigen Verbindungszyklus stammen
(die `client.connect()`-Aufrufe brauchen im Test 13-30 s, was Ueberlappungen zwischen
Sniff-Fenster und Python-Durchlauf wahrscheinlich macht).

**Fix/Erweiterung (btio.c, `bt_event_sniff()`):** Jede Zeile bekommt jetzt einen Zeitstempel
`[NNNNms]` relativ zum Start des Sniffs (`mstimer`-Differenz), damit sich das Modul-Log kuenftig
exakt mit den Millisekunden-Zeitstempeln von `ble_cyspp_probe.py` abgleichen laesst.

**Geaenderte Dateien:** btio.c, sprachen/sictxt.c (-> 5.63).

**Am Geraet als Naechstes:** Sniff + Python-Skript nochmal parallel laufen lassen, jetzt mit
Zeitstempeln auf beiden Seiten; pruefen ob `.CYSPP,S=01` / `DIS,...,reason=` bei den
"echten" Fruehabbruechen (~5 s) ebenfalls auftaucht und mit welchem reason-Code. Danach:
Recherche, mit welchem EZ-Serial-Kommando sich der Supervision-Timeout (`O=0064`, 1000 ms) auf
einen groesseren, saferen Wert setzen laesst (vermutlich ueber die GAP-Verbindungsparameter-
Praeferenz, die die 0x2A04-Characteristic fuellt).

---

## Update 5.64 - Event-Sniff-Laufzeit 30s -> 180s

**Anmerkung Anwender:** `ble_cyspp_probe.py --runs 3` (Standard) braucht bei diesem Setup deutlich
laenger als 30 s - allein der Verbindungsaufbau dauert 13-30 s PRO Durchlauf, dazu 8 s Lauschzeit
und 6 s Pause je Durchlauf, macht in Summe leicht 1,5-2+ Minuten fuer alle drei Durchlaeufe. Die
bisherigen 30 s (5.62/5.63) deckten also nur einen Bruchteil eines kompletten Testlaufs ab.

**Fix (btio.c, `bt_event_sniff()`):** Laufzeit auf 1800*100 ms = 180 s (3 min) verlaengert - deckt
einen kompletten "--runs 3"-Durchlauf komfortabel ab. Sonst keine Verhaltensaenderung (weiterhin
feste Laufzeit ohne Fruehausstieg, siehe 5.62-Fix; Zeitstempel je Zeile, siehe 5.63).

**Geaenderte Dateien:** btio.c, sprachen/sictxt.c (-> 5.64).

---

## ⚠ KURSWECHSEL - DVK-Nachweis: CYSPP-Ursache ist Firmware, nicht Hardware (Doku-Korrektur, kein Codechange)

**Quelle:** `Doku/ble-Dvk-request.md` - Ergebnis unabhaengiger, ausfuehrlicher Tests auf einem
IF820-DVK (andere KI-Session, Debug-Probe auf GPIO 19 = If820Board.CYSPP). Reproduzierbar bei
identischer CYSPP-Konfiguration:

| Zustand der Host-CYSPP-Leitung | Ergebnis |
|---|---|
| aktiv LOW | Fehler - kein nutzbarer Datenpfad |
| aktiv HIGH | Fehler - BLE-Schreiben erscheinen als EZ-Serial-GATT-Events, nicht als UART-Nutzdaten |
| **Eingang / hochohmig** | **Pass** - CCCD 0100, UART<->BLE transparent |

**Das kippt die bisherige Kernannahme:** Ein gemessenes HIGH ist KEIN Beweis fuer den
richtigen Zustand - aktiv HIGH und hochohmig sind beide als HIGH messbar, verhalten sich am
IF820 aber nachweislich unterschiedlich. Die bisherige Verdaechtigung "R77 (Pull-down) fehlt,
daher liegt CYSPP nur ueber den PCA9554-Pull-up auf HIGH" (`HW_Massnahmen_Bewertung_2026-08.md`)
ist damit NICHT der Kernfehler. Der tatsaechliche Fehler: unsere Firmware treibt die Leitung
ueber `bt_cmdmode()` (IC54 Bit 7 als Ausgang HIGH) an mehreren Stellen AKTIV, was laut DVK-Test
explizit verboten ist - auch wenn der Pegel dabei "richtig" (HIGH) aussieht.

**Betroffene Stellen (noch NICHT geaendert, nur identifiziert):**
- `bt_disconnect()` (btio.c:449) - SPP-Trennung erzwingen
- `init_bluetooth()` (btio.c:617) - Reconfig-Command-Mode erzwingen
- `uart1_request()` (hard.c:483) - beim Verdraengen von BT durch GSM/GPS (`bt_displaced`)
- Bluetooth-Deinstallieren (sicom.c:376, case -1)

Alle vier widersprechen der DVK-bestaetigten Regel "Leitung nie aktiv treiben - auch nicht bei
UART1-Muxwechsel oder Fehler-/Timeout-Pfaden". Die DVK-Doku fordert zusaetzlich: Bit 7 muss
ab Boot/Reset sofort auf Eingang stehen (PCA9554 haelt seinen Zustand ueber einen reinen
MCU-Reflash - deckt sich mit unserem 5.51-Fund "PCA9554 haelt Register ueber Reflash"), und es
braucht eine Recovery ohne Reboot, falls Bit 7 doch mal als Output haengen bleibt.

**Wichtig - auch unser eigener `bt_cyspp_contention_test()` (5.60) bestaetigt implizit den
DVK-Befund:** aktives LOW-Treiben ist laut DVK ebenfalls ein Fehlerzustand, nicht nur HIGH.

**Konsequenz fuer die bisherige Doku:** `HW_Massnahmen_Bewertung_2026-08.md` und
`Messprotokoll_CYSPP_Diagnose.md` (Wege A/B/C, R77/P27-Umverdrahtung) sind als Loesungsweg
ueberholt - mit Hinweis-Box am Dateianfang markiert, aber nicht geloescht (Messhistorie).
**Voraussichtlich ist KEINE Hardware-Aenderung noetig**, nur eine Firmware-Ueberarbeitung von
`bt_cmdmode()`/den vier Aufrufstellen. `CLAUDE.md` entsprechend aktualisiert.

**Naechster Schritt (Entscheidung mit Anwender, noch nicht umgesetzt):** Ersatz-Mechanismus fuer
"Command-Mode erzwingen"/"SPP trennen" finden, der CYSPP NICHT aktiv treibt - z. B. ueber
`/DIS` direkt (falls im Datenmodus sendbar) oder ueber die im DVK-Dokument vorgeschlagene
Zustandsregel (Boot/Reset/Advertising/Connect/Disconnect/Muxwechsel -> immer Eingang) plus
Wartezeit statt aktivem Treiben. Betrifft moeglicherweise auch die Zuverlaessigkeit der
Classic-SPP-Trennung (Timeout-Disconnect, Reconfig-waehrend-BT-Verbindung), die bisher auf
`bt_cmdmode()` beruht - hier vorsichtig vorgehen, da Classic aktuell funktioniert.

**Umsetzungsplan (freigegeben):** 4 Aufrufstellen von `bt_cmdmode()`, ein Schritt pro Version,
jeweils mit eigenem Test am Geraet, bevor der naechste Schritt beginnt (Plan-Details siehe
Session-Verlauf): 1) `hard.c uart1_request()` GSM-Verdraengung, 2) `bt_disconnect()`
(BT-Timeout), 3) `init_bluetooth()` (Reconfig-Anfang), 4) `sicom.c` BT-Deinstallieren.
Danach 5) Recovery-Fenster in `measure.c` von 60 s auf wenige Sekunden verkuerzen, 6) Abschlussdoku.

---

## Update 5.65 - Schritt 1: kein bt_cmdmode() mehr beim GSM/GPS-Verdraengen (hard.c)

**Aenderung (hard.c, `uart1_request()`):** Der Block, der bei Verdraengung des IF820 von UART1
durch GSM/GPS waehrend einer aktiven BT-Verbindung (`bt_displaced`) `bt_cmdmode()` (CYSPP HIGH)
aufrief, ist ersatzlos entfernt (samt der jetzt ungenutzten `bt_displaced`-Variable). Dieser Pfad
feuerte bisher AUTOMATISCH und UNSICHTBAR jedes Mal, wenn GSM/GPS UART1 brauchte, waehrend BT
verbunden war - der wahrscheinlichste Erklaerungsansatz fuer die bisher beobachtete Zufaelligkeit
der BLE-Testergebnisse (mal haelt die Verbindung 8 s, mal bricht sie nach 5 s ab).

**Bewusste Nebenwirkung:** Der urspruengliche Zweck dieses Codes (Update 5.48: Terminal-Junk
unterdruecken, wenn die IF820-RXD beim Mux-Wegschalten floatet) faellt weg. Auf einem per
Classic-SPP verbundenen Terminal kann waehrend eines GSM/GPS-Mux-Wechsels wieder kurz
Zeichenmuell auftreten - rein kosmetisch, kein Verbindungsabbruch. Ein sauberer Ersatz (Host-
seitiges Verwerfen statt Treiben von CYSPP) ist separat vorgesehen, aber nicht Teil dieses
Schritts.

Der Rueckweg (GSM/GPS -> BT: `bt_release()` bei echter Rueckkehr) bleibt unveraendert - er tat
bereits das Richtige (freigeben statt treiben).

**Geaenderte Dateien:** hard.c, sprachen/sictxt.c (-> 5.65).

**Am Geraet zu testen (Reihenfolge siehe Plan):**
1. `ble_cyspp_probe.py --runs 5` parallel mit Event-Sniff (Testmenue 8->1, 180 s) - Ziel:
   `.CYSPP,S=01` haelt konsistent ueber die volle Lauschzeit, kein spontaner Abbruch mehr nach
   ~5 s.
2. Konkurrenztest: BT verbinden (Classic oder BLE), dann eine GSM-Aktion ausloesen, die UART1
   braucht, waehrenddessen `bt_cyspp_monitor` (Testmenue 7) beobachten - Bit7 darf nicht auf
   "HIGH (Ausgang)" wechseln, BT-Verbindung darf nicht abreissen.
3. Classic-SPP-Regression: normale Menuebedienung ueber Bluetooth, auch waehrend eines
   GSM-Mux-Wechsels - kurzer Zeichenmuell ist akzeptiert, ein echter Abbruch nicht.

---

## Update 5.66 - BLE robuster: kuerzeres Advertising + Verbindungsparameter-Praeferenz (PPCP)

**Anlass:** Tests zeigten sehr lange (13-47 s) und teils fehlschlagende Verbindungsaufbauten,
sowie in den Event-Logs unterschiedliche, vom Central (Windows) frei gewaehlte Supervision-
Timeouts (einmal 1 s, einmal 9,6 s) - wir hatten dafuer bisher ueberhaupt keine eigene
Konfiguration gesetzt. Anwenderwunsch: Robustheit erhoehen, Stromsparen ist aktuell zweitrangig.
Zwei unabhaengige, kleine Config-Schritte nach bekanntem A1/A2/A5-Muster (get -> set -> /SCFG
bzw. RAM -> verifizieren, Fehlschlag nicht fatal):

**1) Advertising-Intervall verkuerzt (btio.h `T_sap`):** Low-Duty-Intervall `L=` von 3 s
(0x12C0, Update 5.56) auf **200 ms** (0x0140) gesenkt - schnellerer Verbindungsaufbau. Bleibt
weit unter der 5.59-Grenze (30 ms High-Duty, die die Classic-SPP-Kontention verursacht hatte),
also keine erneute Funk-Kontention zu erwarten. `bt_get_adv()` prueft jetzt zusaetzlich das
L-Feld (vorher nur T und O) - sonst haetten bereits konfigurierte Geraete (5.55-5.59, L=12C0)
den neuen Wert nie automatisch uebernommen, weil ihr T/O bereits als "ok" gegolten haette.

**2) Verbindungsparameter-Praeferenz neu gesetzt (btio.c `bt_ensure_connparams()`):** Bisher
wurde die BLE-Standard-Characteristic "Peripheral Preferred Connection Parameters" (0x2A04,
GAP-Service) NIE beschrieben - der Central bestimmt Intervall/Latency/Timeout bisher komplett
selbst. Guide (Kap. 3.8.1.5): "select a longer supervision timeout, shorter connection
interval, and/or lower slave latency value to achieve required connection stability." Neuer
Zielwert (8 Byte, SIG-Format, little-endian): Intervall 15-30 ms, Slave-Latency 0 (nie
aussetzen), Supervision-Timeout **6 s** (vs. den beobachteten 1 s in einer BLE-Sitzung).
Geschrieben ueber die generische `/WLH` (gatts_write_handle) API auf Handle 0x0007 - laut
EZ-Serial-Guide-Referenzbeispiel (Kap. 3.8) der Value-Handle von 0x2A04 im Standard-GATT-Layout
(GAP-Service wird beim Stack-Init immer zuerst angelegt, unsere CYSPP-/App-Services bekommen
spaeter hoehere Handles). Sicherheitsnetz: `bt_get_connparams()` verifiziert vor dem Schreiben
die Antwortlaenge (PPCP ist IMMER genau 8 Byte/16 Hex-Zeichen - keine andere Standard-
Characteristic hat zufaellig dieselbe Laenge); bei unplausibler Laenge wird NICHT geschrieben
(Warnung statt moeglicher Beschaedigung einer falschen Characteristic). Kein `/SCFG`, da reiner
RAM-Wert des lokalen GATT-Servers - wird deshalb bei jedem Init neu gesetzt (kein Flash-Write,
daher unkritisch). Trotzdem nicht garantiert wirksam: der Central KANN diesen Hint ignorieren
(Windows/iOS teils eigene Defaults, Android meist zuverlaessig).

Beide Werte jetzt auch im BT-Info-Menue sichtbar (`GAP` zeigt L=, neue Zeile fuer `/RLH,H=0007`
zeigt D=).

**Geaenderte Dateien:** btio.c, btio.h, sprachen/sictxt.c (-> 5.66).

**Am Geraet zu verifizieren:**
1. BT-Info-Menue: `GAP` muss `L=0140` zeigen, neue `/RLH`-Zeile muss `D=0C00180000005802` zeigen.
2. `ble_cyspp_probe.py` mehrfach: Verbindungsaufbau sollte spuerbar schneller sein als vorher
   (13-47 s). Im Event-Sniff sollte das naechste `gap_connected`-Event (`C,...,O=`) idealerweise
   `O=0258` (6 s) zeigen, falls Windows die Praeferenz uebernimmt - falls nicht, ist das ein Hin-
   weis, dass Windows sie ignoriert (kein Fehler unsererseits, siehe Einschraenkung oben).
3. Classic-SPP-Regression weiterhin unauffaellig.

---

## Update 5.67 - Eigener BLE-Transfer-Test (Firmware-Gegenstelle + PC-Skript)

**Anlass:** Der Zulieferer-DVK-Test (`SupplierSourceCode/.../tests/Bluetooth-Simulation/ble/
cyspp_dvk_hil.py`) hat einen robusten 40-kB-CRC/ACK-Integritaetstest, laeuft aber nur gegen das
IF820-DVK (braucht dessen zweite USB-Debug-Verbindung zum Modul, `If820Board`/`common_lib`).
Gegen unser Mainboard nicht direkt lauffaehig. Anwenderwunsch: einen eigenen, gleichwertigen
Test (1. Smoke-Test mit Debug-Infos, 2. 40-kB-Datentransfer) OHNE DVK, direkt gegen das
Mainboard.

**Firmware-Gegenstelle (btio.c, `bt_transfer_echo()`, neuer Testmenue-Punkt 8->3):**
Empfaengt Frames ueber UART1 (vom PC per BLE-Write transparent durch CYSPP durchgereicht),
Wire-Format bewusst IDENTISCH zum Zulieferer-Referenztest, damit Ergebnisse vergleichbar sind:
- Frame: `"CYS1" + Sequenz(4B LE) + Groesse(2B LE) + CRC32(4B LE) + Payload`
- ACK: `"ACK1" + Sequenz(4B LE)`, geht transparent per CYSPP/BLE-Notify zurueck an den PC.

Neu implementiert: `crc32_calc()` (bitweise IEEE-802.3/zlib-kompatible CRC-32, gab es im Projekt
noch nicht) und ein kleiner Byte-Parser mit 3 Zustaenden (Sync/Header/Payload) ueber die
bekannte `bxi`/`rxi`-Ringpuffer-Schleife. **Wichtig:** ACK-Bytes werden ueber `pchar()` gesendet,
NICHT `putc()` - `putc()` wuerde jedes 0x0A-Byte in Binaerdaten faelschlich zu `\r\n` machen
(LF->CRLF-Uebersetzung, `sio.c`). Feste Laufzeit 120 s, kein Fruehausstieg (gleicher Grund wie
`bt_event_sniff`, 5.62-Fix). `bt_diag_menu()` um Option 3 erweitert (kein neuer Testmenue-Platz
noetig, war schon der Sammel-Einstieg fuer Diagnosefunktionen).

**PC-Skript (neu, `Doku/tools/ble_mainboard_test.py`):**
- `--mode smoke`: Verbindungstest mit Phasen-Timings (Scan/Connect/GATT-Discovery/Subscribe je
  in ms), volle GATT-Tabelle, haelt die Verbindung danach `--hold` Sekunden (Default 8s) und
  prueft auf Spontan-Disconnect. Braucht KEINE Firmware-Gegenstelle. JSON+Markdown-Report unter
  `Doku/tools/Testreports/`.
- `--mode transfer`: sendet `--bytes` (Default 40 kB, wie DVK-Referenz) CRC/Sequenz-Frames per
  Write-without-Response, Sliding-Window-ACK (Default Fenster 4, 3 Retries, 8000 B/s Zielrate,
  `--rate 0`/`--window 0` fuer unpaced Burst), automatische Recovery (Fenster->1, Rate halbiert)
  bei Timeout wie im DVK-Vorbild. Verifikation laeuft rein ueber die vom Mainboard per CRC
  bestaetigten ACKs - kein zusaetzlicher Kanal noetig (einfacher als beim DVK, der dafuer eine
  zweite UART-Direktverbindung brauchte).
- Referenzwert zum Vergleichen: DVK-Referenzlauf 40 kB, Fenster 4, 0 Verlust/Korruption,
  ~7900 B/s.

**Geaenderte/neue Dateien:** btio.c, btio.h, sprachen/sictxt.c (-> 5.67),
Doku/tools/ble_mainboard_test.py (neu).

**Am Geraet zu testen:**
1. `python Doku/tools/ble_mainboard_test.py --mode smoke` - sollte "passed" mit stabilen
   Phasen-Zeiten liefern (nach 5.66 idealerweise deutlich unter den bisherigen 13-47 s Connect).
2. Firmware Testmenue -> 8 -> 3 starten, dann `python Doku/tools/ble_mainboard_test.py --mode
   transfer` - Ziel: 40 kB ohne Retransmissions/Timeouts, Durchsatz in Richtung der DVK-Referenz
   (~7900 B/s). Fehlende ACKs/viele Retransmits deuten auf denselben Instabilitaets-Kandidaten
   (RF/Brownout/Supervision-Timeout) wie in den bisherigen Tests.

**⚠ Bewusst TEMPORAER (Anwenderentscheidung 2026-08-18):** `bt_transfer_echo()` ist reiner
Diagnose-Code fuer die BLE-CYSPP-Untersuchung, kein produktives Feature. Wird wieder entfernt,
sobald die CYSPP-Diagnose abgeschlossen ist (siehe Aufraeum-Punkt weiter unten im Dokument /
CLAUDE.md-Backlog). Betrifft: `bt_transfer_echo()`, `crc32_calc()`, `bt_send_ack()` (btio.c),
die zugehoerige `extern`-Deklaration (btio.h) und Menuepunkt 8->3 in `bt_diag_menu()`.

---

## Update 5.68 - FIX: bt_diag_menu() gab bei Stoerbytes kommentarlos auf

**Symptom (Anwender):** Testmenue -> 8 (BT-Diagnose) mehrfach gewaehlt, aber die Auswahl
1/2/3 kam nie zur Wirkung - direkt nach der Anzeige "BT-Diagnose: 1 = ... 3 = ..." sprang das
Menue kommentarlos zurueck zum Testmenue, ohne dass eine Ziffer sichtbar eingegeben wurde. Erst
beim vierten Versuch klappte "1" (Event-Sniff).

**Ursache:** `bt_diag_menu()` nutzte `getc()` fuer die Ziffernabfrage - `getc()`/`getbyte()`
lesen vom selben gemeinsamen UART0/UART1-Ringpuffer (`rbuf`/`bxi`/`rxi`) wie GSM-/BT-Modul-
Traffic (identische Ursache wie der 5.62-Fix bei `bt_event_sniff()`). Ein einzelnes Stoerbyte
(z. B. GSM-Chatter), das genau in dem Moment ankam, in dem der Anwender "1"/"2"/"3" eingeben
wollte, wurde als "ungueltige Eingabe" gewertet - die Funktion gab sofort auf und kehrte zum
Testmenue zurueck, ohne den Anwender ueberhaupt zum Zug kommen zu lassen.

**Fix (btio.c, `bt_diag_menu()`):** Bis zu 20 Versuche: ungueltige Zeichen werden jetzt
ignoriert und die Eingabe wiederholt, statt beim ersten Stoerbyte aufzugeben. Nur ein echter
Timeout/Comchange (kein Zeichen ueberhaupt, `getc()` liefert < 0) beendet die Schleife vorzeitig.

**Geaenderte Dateien:** btio.c, sprachen/sictxt.c (-> 5.68).

**Am Geraet zu verifizieren:** Testmenue -> 8 -> Ziffer eingeben muss jetzt zuverlaessig beim
ersten Versuch funktionieren, auch wenn GSM im Hintergrund aktiv ist.

---

## Update 5.69/5.70 - FIX comchange blockierte bt_diag_menu() vollstaendig + Diagnose-Zaehler

**Symptom (Anwender, nach 5.68):** Testmenue -> 8 -> Ziffer eingeben sprang WEITERHIN sofort
zurueck, obwohl der 5.68-Fix (20 Wiederholungen) bereits eingebaut war.

**Ursache (tiefer als 5.68 angenommen):** `getc()`/`getbyte()` (sio.c) brechen SOFORT mit -1 ab,
wenn das globale `comchange`-Flag (Schnittstellenwechsel, von `EINT1_IRQHandler` bei JEDER
IC54-Pegelaenderung gesetzt - u. a. die CYSPP/BT_LINK-Leitung) beim Aufruf bereits gesetzt ist -
NOCH BEVOR ueberhaupt einmal gewartet/yieldet wird. Der 5.68-Fix half deshalb nicht: ohne jeden
Yield dazwischen bekam nichts anderes im System die Chance, `comchange` zu loeschen - alle 20
Versuche schlugen in Mikrosekunden fehl. Etabliertes Muster aus `gpsio.c` ("Einschaltung von
GSM/GPS Versorgung kann scheinbaren Schnittstellenwechsel verursachen"): `comchange` VOR dem
Warten explizit loeschen.

**Fix (btio.c, `bt_diag_menu()`):** `comchange` wird jetzt vor jedem Versuch per
`clear_comchange()` verworfen, bevor `getc()` es sehen kann; bei Fehlschlag `osDelay(50)` statt
Busy-Spin. Nach den 20 Versuchen erscheint jetzt eine klare Meldung statt stillem Abbruch.

**Zusaetzlich (Anwenderwunsch): TEMPORAERER Diagnose-Zaehler `comchange_count`** (hard.c/.h,
volatile, in `EINT1_IRQHandler` hochgezaehlt) - zeigt, WIE OFT das IC54/CYSPP-Interrupt seit Boot
gefeuert hat. Sichtbar in `bt_diag_menu()` (Stand vor/nach der Warteschleife + Anzahl Versuche)
und in `bt_cyspp_monitor()` (Testmenue 7, Start-/Endwert + Delta). Ziel: klaeren, ob die
floatende CYSPP-Leitung (DVK-Nachweis: muss hochohmig bleiben) durch elektrisches Rauschen
tatsaechlich bouncet (viele Interrupts ohne echte Verbindungsaenderung) - das waere zugleich eine
Erklaerung fuer das bt_diag_menu()-Symptom UND ein Hinweis auf einen moeglichen Nebeneffekt von
Schritt 1 des CYSPP-Plans (5.65: CYSPP wird jetzt oefter/laenger als reiner Eingang belassen als
vorher, floatet also mehr).

**Geaenderte Dateien:** btio.c, hard.c, hard.h, sprachen/sictxt.c (-> 5.70).

**Am Geraet zu verifizieren:**
1. Testmenue -> 8 -> Ziffer muss jetzt beim ersten Versuch reagieren.
2. `comchange_count`-Werte notieren: springt er zwischen zwei Menueaufrufen (Sekunden
   auseinander) um viele hundert/tausend, ist die CYSPP-Leitung vermutlich elektrisch instabil/
   bouncet - dann Testmenue 7 (CYSPP monitor) laufen lassen und das Delta ueber ~10-30 s
   beobachten. Ein Delta nahe 0 bei ruhigem, unverbundenem Geraet waere unauffaellig.
3. Nach Abschluss der CYSPP-Diagnose: `comchange_count` ist TEMPORAERER Diagnose-Code (wie
   `bt_transfer_echo()`) und gehoert zum spaeteren Aufraeumen dazu.

**Zum Smoke-Test-Ergebnis des Anwenders (2 von 3 Laeufen "device_not_found", einer mit
manuellem Abbruch beim Verbinden):** passt weiterhin zum bekannten Bild instabiler/langsamer
Verbindungsaufbauten (siehe 5.60-5.66) - vermutlich RF/Brownout, nicht durch dieses Menue-Problem
verursacht. Bitte nach 5.68 nochmal neu testen, jetzt ohne die Menue-Fehlbedienung als Stoerfaktor.

---

## Doku-Korrektur (2026-08-18) - drei Annahmen widerlegt/korrigiert

Nach den `comchange_count`-Messungen (5x Delta=0 im Ruhezustand - CYSPP-Leitung elektrisch
sauber, kein Bounce) und drei erneut fehlgeschlagenen BLE-Connects hat der Anwender drei
Denkfehler in meiner Analyse aufgedeckt:

1. **32-kHz-Quarz Q3 ist bestueckt** (Anwender hat es am Board geprueft) - der bisher in
   CLAUDE.md gelistete Punkt "Modul laeuft auf internem LPO, Timing ungenau" entfaellt.
2. **Modul-FW-Unterschied entkraeftet:** Das Eval-Kit aus `ble-Dvk-request.md` (erfolgreicher
   BLE-Test) lief ebenfalls auf 1.4.12.12, nicht 1.4.18.18 - das war ein *anderes* Eval-Kit als
   das in Update 5.47 verglichene. Referenzboard und Mainboard laufen also auf identischer
   Modul-Firmware.
3. **Reine HW/RF-Erklaerung insgesamt unwahrscheinlich:** Classic Bluetooth laeuft auf demselben
   Board (gleicher Funkteil/Antenne/Stromversorgung) sauber - eine reine Antennen-/Entkopplungs-/
   Stromversorgungs-Erklaerung muesste Classic genauso treffen. Zusaetzlich war GSM/LTE waehrend
   der fehlgeschlagenen BLE-Tests durchgehend AUS - GSM-Interferenz scheidet fuer diese
   Fehlschlaege damit aus.

**Neue Arbeitshypothese:** Der Unterschied liegt vermutlich in BLE-spezifischen Protokoll-/
Timing-Eigenschaften, nicht in gemeinsam genutzter Hardware. BLE hat einen deutlich kuerzeren,
beobachteten Supervision-Timeout (teils nur 1 s, siehe Update 5.63) und einen zeitkritischeren
Verbindungsaufbau als Classic (reifere, fehlertolerantere Baseband-Prozedur mit laengerem
Timeout ~20 s). Fokus bleibt auf den bereits angegangenen BLE-Verbindungsparametern
(PPCP/Supervision-Timeout, Update 5.66) statt auf Antenne/Stromversorgung/GSM.

**CLAUDE.md** entsprechend aktualisiert (Abschnitt "Offene / zu beobachtende Punkte").

**Naechster Schritt:** Pruefen, ob der PPCP-Wert aus 5.66 tatsaechlich wirkt - BT-Info-Menue
(`/RLH,H=0007` sollte `D=0C00180000005802` zeigen) und beim naechsten Connect-Versuch im
Event-Sniff den `O=`-Wert im `gap_connected`-Event ablesen (Ziel: 0258 = 6 s statt der
beobachteten 1 s).

**Ergebnis Init-Log (Anwender, Modul nach langem Power-Cycle wieder online):** Advertising-
Intervall wurde erfolgreich von `L=12C0` (3 s) auf `L=0140` (200 ms) umgestellt (Update 5.66
wirkt). Der PPCP-Schreibversuch (`/WLH,H=0007,...`) schlug fehl ("Setzen fehlgeschlagen") -
Handle 0007 ist auf diesem Geraet offenbar nicht die 0x2A04-Characteristic (war eine Annahme
aus dem Guide-Beispiel, keine gepruefte Tatsache). **Entscheidung (Anwender):** PPCP/GATT-
Discovery NICHT weiterverfolgen - Aufwand (echte GATT-Discovery fuer den realen Handle) steht
in keinem Verhaltnis zum Nutzen, da unser Testaufbau (Windows-PC) PPCP-Hints oft ohnehin
ignoriert und PPCP erst NACH Verbindungsaufbau wirkt (das eigentliche Problem - Verbindungsaufbau
selbst dauert 13-47 s oder scheitert komplett - bleibt davon unberuehrt). Der fehlgeschlagene
Schreibversuch ist harmlos (schlaegt sauber fehl, aendert nichts) und bleibt vorerst im Code.

**Wichtige Zwischen-Erkenntnis (Anwender-Einwand, korrigiert mehrere Annahmen):**
Bluetooth Classic laeuft auf demselben Board sauber - eine reine Hardware-/RF-Erklaerung
(Antenne/Entkopplung/GSM-Interferenz) fuer die BLE-Verbindungsprobleme ist damit unwahrscheinlich
(gleicher Funkteil/Antenne/Versorgung wie BLE). GSM/LTE war waehrend der fehlgeschlagenen BLE-
Tests durchgehend AUS. Ausserdem: 32-kHz-Quarz Q3 ist bestueckt (frueherer CLAUDE.md-Punkt war
falsch), und das erfolgreiche Referenz-Eval-Kit (`ble-Dvk-request.md`) lief ebenfalls auf
Modul-FW 1.4.12.12 (kein FW-Unterschied zum Mainboard). Neue Arbeitshypothese: BLE-spezifische
Protokoll-/Timing-Eigenschaften (kurzer Supervision-Timeout, zeitkritischerer Verbindungsaufbau
als Classic), nicht gemeinsam genutzte Hardware. CLAUDE.md entsprechend korrigiert.

**Separat notiert (nicht Teil dieser Untersuchung):** Anwender berichtet gelegentlichen
kompletten Modul-Ausfall (`/PING` scheitert komplett), nur durch Power-Cycle mit laengerer
Stromlos-Zeit behebbar - als eigener offener Punkt in CLAUDE.md aufgenommen, moeglicher
Zusammenhang mit dem fehlenden RST_L-Zugang (R124-Pad), nicht bestaetigt.

---

## Update 5.71 - Schritt 2: kein bt_cmdmode() mehr in bt_disconnect()

**Aenderung (btio.c, `bt_disconnect()`):** Der `bt_cmdmode()`-Aufruf (CYSPP HIGH treiben, um vor
`/DIS` den Command-Mode zu erzwingen) ist entfernt. `/DIS` wird weiterhin versucht - falls das
Modul noch im Datenmodus ist, geht der Befehl einfach als Nutzdaten durch und bewirkt nichts
(kein Fehler, nur kein aktives Trennen in diesem Fall). `bt_release()` bleibt als Sicherheitsnetz
(idempotent). Genutzt vom BT-Inaktivitaets-Timeout (`measure.c`).

**Bewusste Nebenwirkung:** Ohne erzwungenen Command-Mode kann `/DIS` in einigen Faellen wirkungs-
los verhallen (Modul noch transparent) - dann bleibt nur die virtuelle Trennung (Flags loeschen),
wie vor Update 5.47b. Das ist ein Rueckbau auf ein frueher akzeptiertes Verhalten, kein neues
Risiko.

**Geaenderte Dateien:** btio.c, sprachen/sictxt.c (-> 5.71).

**Am Geraet zu testen (Schritt 2 aus dem Plan):**
1. BT-Verbindung (Classic) aufbauen, `BT_TIMEOUT` abwarten, pruefen dass die Verbindung sauber
   endet (Terminal zeigt "Bluetooth getrennt", `bt_cyspp_monitor` zeigt Bit7 zurueck auf Eingang,
   danach ist ein Neuverbinden sofort moeglich).
2. Gleiches mit BLE: Client verbinden+subscriben (KEIN eigenes Disconnect im Client), Geraet-
   seitigen Timeout abwarten lassen, pruefen ob der Client sauber getrennt wird und ein erneuter
   Connect danach klappt.
3. Falls das eben beobachtete "Verbindung trennen haengt sich auf" (Anwenderbericht vor 5.65)
   reproduzierbar war: jetzt nochmal genau denselben Ablauf testen - haelt es jetzt, war es
   dieser Bug.

---

## Update 5.72 - FIX: bt_diag_menu() (5.70) verschluckte echte BT-Disconnects dauerhaft

**Symptom (Anwender, nach 5.71):** Windows-seitiger BT-Classic-Disconnect (HyperTerminal ueber
BT-COM-Port "Trennen") hing sehr lange, endete mit Windows-Fehlern ("Kein Prozess am anderen Ende
der Pipe", "Zeitlimit fuer die Semaphore erreicht"). Danach lief das Geraet auf RS232 extrem
langsam (5 s fuer ein paar Menuezeilen). `bt_cyspp_monitor()` zeigte `CYSPP bit7 = LOW` - die
Firmware dachte weiter, sie sei verbunden, obwohl der Windows-Link laengst tot war.

**Der Anwender hat zurecht widersprochen, dass das Zufall/Ueberlastung sei - es lag tatsaechlich
an unserem eigenen Code (5.70-Fix), nicht am Modul oder an RF.**

**Ursache - schwerer Folgefehler aus dem 5.70-Fix:** `bt_diag_menu()` rief bei gesetztem
`comchange` blind `clear_comchange()` auf, um den Merker zu verwerfen (Ziel damals: `getc()`
nicht durch ein stehendes Stoerbyte sofort abbrechen lassen). Das ist aber grundlegend falsch,
wenn `comchange` durch eine ECHTE `BT_LINK`-Zustandsaenderung (z. B. einen echten Disconnect)
ausgeloest wurde: Die EINZIGE Stelle, die `comchange` tatsaechlich AUSWERTET und `connect`/
`BT_LINK` korrekt nachfuehrt, ist `communication_change()` (libtool.c), normalerweise aus
`measure.c` aufgerufen, sobald `comchange` gesetzt ist. `clear_comchange()` loescht den Merker
aber OHNE `communication_change()` je aufzurufen - die Firmware hat den echten Disconnect
dadurch NIE verarbeitet. `connect&BT_LINK` blieb fuer immer auf "verbunden" haengen (Split-
Brain-Zustand), und jede Terminalausgabe wurde weiter sinnlos Richtung UART1 gespiegelt und
wartete dort auf CTS/THRE-Timeouts (bis zu ~1 s pro Byte) - das erklaert exakt die beobachtete
Verlangsamung auf RS232.

**Fix (btio.c, `bt_diag_menu()`):** Bei gesetztem `comchange` wird jetzt `communication_change()`
selbst aufgerufen (macht die vollstaendige, korrekte Verarbeitung UND loescht `comchange`
danach) - mit derselben Schutzbedingung wie in `measure.c` (`!osActiveThread`, um einen
laufenden GSM/MQTT-Verbindungsthread nicht zu stoeren; ist ein Thread aktiv, wird ausnahmsweise
weiterhin nur `clear_comchange()` verwendet, wie zuvor).

**Wichtig fuer die laufende CYSPP-Untersuchung:** Dieser Bug war eine Nebenwirkung unserer
EIGENEN Diagnose-Tooling-Erweiterung (5.70), NICHT des DVK-Umbauplans (Schritte 1+2, 5.65/5.71)
selbst. Die zuvor vermutete "GSM-Masking"-Erklaerung fuer das fruehere Hang-Symptom war falsch
und wurde zurueckgenommen (siehe Konversation) - der tatsaechliche Fehler liegt in `bt_diag_menu()`.

**Geaenderte Dateien:** btio.c, sprachen/sictxt.c (-> 5.72).

**Am Geraet zu verifizieren:** BT-Classic verbinden, ueber Windows/HyperTerminal trennen -
`bt_cyspp_monitor()` sollte danach zuverlaessig `HIGH` zeigen (nicht mehr dauerhaft haengend
LOW), und RS232 sollte nicht mehr traege werden. Falls doch nochmal reproduzierbar: pruefen, ob
zum Zeitpunkt des Disconnects zufaellig Testmenue -> 8 offen war (das ist die einzige Stelle,
die je den fehlerhaften Pfad ausgeloest haben kann).

**Am Geraet bestaetigt:** Anwender hat BT-Classic-Connect/Disconnect via Windows/HyperTerminal
erneut getestet - funktioniert jetzt wieder sofort, kein Haengen mehr.

---

## Update 5.73 - Schritt 3 CYSPP-Plan: kein bt_cmdmode() mehr in init_bluetooth()

**Aenderung (btio.c, `init_bluetooth()`):** Der unbedingte `bt_cmdmode()`-Aufruf am Anfang
(CYSPP HIGH treiben, um vor der Modul-Erkennung/Rekonfiguration den Command-Mode zu erzwingen)
ist entfernt, ebenso das zugehoerige `osDelay(600)`.

**Bewusste Nebenwirkung (Rueckbau auf den Stand vor Update 5.05):** Besteht beim Aufruf von
`init_bluetooth()` eine aktive BT/BLE-Verbindung, wird das Modul nicht mehr zwangsweise in den
Command-Mode gebracht - die Erkennung darunter scheitert dann einfach (Modul bleibt transparent,
`/PING` kommt auf keiner Baud durch), wie vor Update 5.05 dokumentiert. Reconfig waehrend einer
aktiven Verbindung braucht dann wieder manuelles Trennen oder Konfiguration ueber RS232 (Update
5.04 hatte das bereits als akzeptierte Einschraenkung dokumentiert). Der weitaus haeufigere Fall
- Boot-Selbstheilung bzw. Reconfig OHNE aktive Verbindung - ist von dieser Aenderung nicht
betroffen: `init_bluetooth()` laeuft in dem Fall unveraendert durch.

**Geaenderte Dateien:** btio.c, sprachen/sictxt.c (-> 5.73).

**Am Geraet zu testen (Schritt 3 aus dem Plan):**
1. Normaler Boot mit bereits korrekt konfiguriertem Modul: `test_BT()` muss weiterhin sofort
   erfolgreich sein, `init_bluetooth()` wird gar nicht erst aufgerufen (unveraendertes Verhalten).
2. Erzwungene Neuerkennung (z. B. Modul auf Werksbaud zuruecksetzen oder `fp.btmodem=0` im
   Konfigmenue, OHNE aktive BT-Verbindung): `init_bluetooth()` muss weiterhin sauber durchlaufen
   (Schritte 1-4, 3a-3g).
3. Reconfig-Versuch WAEHREND aktiver BT-Verbindung (Menue "Bluetooth?y"): akzeptiertes neues
   Verhalten ist ein sauberer Fehlschlag/Hinweis statt automatischem Kill - pruefen, dass das
   nicht z. B. haengt, sondern sauber abbricht.

---

## Update 5.74 - KORREKTUR Schritt 2: bt_cmdmode() in bt_disconnect() wieder eingebaut

**Anlass:** Am Geraet reproduziert - nach Schritt 2 (5.71, kein bt_cmdmode() mehr) feuerte der
6-Minuten-Inaktivitaets-Timeout, `/DIS` erreichte das Modul nicht (Modul im Datenmodus, Befehl
verhallt wirkungslos), das Modul blieb CYSPP LOW haengen ("Bluetooth getrennt" im Log, danach
`W11015 CTS Timeout`, RS232-Terminal komplett blockiert - jede Ausgabe wartete auf CTS Richtung
eines nicht mehr antwortenden Moduls).

**Korrigierte Erkenntnis:** Der DVK-Befund ("CYSPP nie aktiv treiben") bezieht sich auf
UNGEWOLLTES Stoeren laufenden Betriebs (Schritt 1: GSM-Verdraengung; Schritt 3: Reconfig-
Erzwingen). `bt_disconnect()` ist aber eine BEWUSST GEWOLLTE, sofortige Terminierung - in diesem
Moment spielt der Transport (Classic/BLE) keine Rolle, weil die Verbindung ohnehin sofort endet.
Kurzes CYSPP-HIGH-Treiben genau in diesem Moment widerspricht dem DVK-Befund nicht.

**Aenderung (btio.c, `bt_disconnect()`):** `bt_cmdmode()` + `osDelay(150)` vor `/DIS` wieder
eingebaut (Stand wie vor 5.71). Damit erreicht `/DIS` das Modul wieder zuverlaessig, auch wenn
es sich gerade im Datenmodus befindet.

**Schritt 4 (sicom.c "Bluetooth deinstallieren") neu bewertet - KEINE Aenderung noetig:** Diese
Stelle (`bt_cmdmode(); osDelay(300); bt_release();`) ist bereits derselbe Fall wie
`bt_disconnect()` - eine bewusste, zeitlich begrenzte Trennung durch Anwenderaktion. Der
urspruengliche Plan haette das faelschlich auch entfernt (derselbe Fehler wie Schritt 2). Bleibt
unveraendert.

**Backlog-Idee dokumentiert (kein Code):** Classic/BLE-Transport-Erkennung wurde als moegliche
"sauberere" Alternative diskutiert (transport-spezifisches Verhalten statt einer pauschalen
"bei bewusstem Trennen ist Treiben ok"-Regel) - Aufwand/Risiko dafuer sind erheblich (siehe
CLAUDE.md), deckt sich mit der bereits zurueckgestellten BLE-Durchsatz-Option B. Bewusst nicht
jetzt umgesetzt.

**Geaenderte Dateien:** btio.c, sprachen/sictxt.c (-> 5.74).

**Am Geraet zu testen:**
1. BT-Verbindung aufbauen, `BT_TIMEOUT` abwarten (oder testweise verkuerzen) - Terminal darf
   danach NICHT blockieren, `bt_cyspp_monitor()` muss `HIGH` zeigen.
2. Windows-seitiges Trennen (HyperTerminal ueber BT-COM-Port) - muss weiterhin sofort klappen
   (5.72-Fix bleibt unveraendert wirksam).
3. "Bluetooth deinstallieren" waehrend aktiver Verbindung - muss weiterhin sauber trennen.

**Naechster Schritt (Schritt 5 aus dem Plan, noch offen):** Wachhund fuer den Fall, dass
`BT_LINK` trotz allem unplausibel lange aktiv bleibt (z. B. wenn auch der jetzt korrigierte
`bt_disconnect()` das Modul nicht erreicht) - Design noch abzustimmen.

**Test 1-3 am Geraet bestaetigt (Anwender):** 6-Minuten-Timeout jetzt sauber (kein CTS-Timeout,
`bit7` geht auf HIGH zurueck, RS232 bleibt schnell). Windows-Trennen weiterhin sofort. "Bluetooth
deinstallieren" ueber die BT-Verbindung selbst funktioniert; die anschliessend beobachtete
Fortsetzung des Konfigurations-Wizards (USB/Modem/Turnswitch/viaspeedcam-Abfragen) auf RS232 ist
erwartetes Verhalten (RS232 spiegelt einfach die laufende Menuefuehrung mit, kein Bug).

---

## Update 5.75 - PPCP-Setzen entfernt (schlug immer fehl, nur Anzeige bleibt)

**Anlass:** Der `/WLH`-Schreibversuch aus 5.66 schlug bei jedem Init fehl ("BT-ConnParams:
WARNUNG - Setzen fehlgeschlagen") - Handle `0007` war nur eine Annahme aus dem EZ-Serial-Guide-
Referenzbeispiel, auf unserem Geraet nicht die tatsaechliche 0x2A04-Characteristic. Da (Update
5.66-Diskussion) ohnehin entschieden wurde, keine echte GATT-Discovery dafuer zu bauen, ist der
wiederholte Fehlschlag nur noch stoerende Log-Ausgabe ohne Nutzen.

**Aenderung (btio.c/.h):** `bt_get_connparams()`, `bt_set_connparams()`, `bt_ensure_connparams()`
sowie die zugehoerigen Makros `T_wlh_ppcp`/`T_wlhok`/`IF820_PPCP_VALUE` und der Aufruf in
`init_bluetooth()` (Schritt 3g) sind entfernt. Die reine Anzeige im BT-Info-Menue
(`bt_query_show(T_rlh_ppcp)`, liest per `/RLH` nur den aktuellen Wert aus, schreibt nichts)
bleibt erhalten - harmlos, keine Fehlermeldung moeglich.

**Geaenderte Dateien:** btio.c, btio.h, sprachen/sictxt.c (-> 5.75).

**Am Geraet zu verifizieren:** Init-Log zeigt keine "BT-ConnParams"-Zeile mehr; BT-Info-Menue
zeigt weiterhin die `/RLH`-Zeile mit dem aktuellen (unveraenderten) Wert.

---

## Update 5.76 - Schritt 5 CYSPP-Plan: Recovery-Fenster 60s -> 5s

**Aenderung (measure.c):** Die bestehende Selbstheilung (5.51: "CYSPP darf im verbindungslosen
Ruhezustand NIE als Ausgang haengen" - `if ((fp.btmodem==IF820) && !(connect&BT_LINK) &&
(uart1_owner!=MUX_BT)) bt_release();`) lief bisher nur einmal pro RTC-Minutentick (`if
(minute)`). Jetzt laeuft dieselbe Pruefung unabhaengig vom Minutentick alle 5 Sekunden (eigener
`mstimer`-basierter Zaehler, wie an anderen Stellen im Code ueblich). Bewusst schlank gehalten:
keine neue Logik, nur ein kuerzeres Intervall fuer die bereits bewaehrte, idempotente Pruefung -
kein Retry-Mechanismus, keine Eskalation (das haette fuer ein Problem, das mit Bordmitteln
ohnehin nicht loesbar ist - ein wirklich haengendes Modul braucht Power-Cycle/RST, siehe
CLAUDE.md-Punkt "Modul faellt gelegentlich komplett aus" - keinen Mehrwert, nur zusaetzliches
Risiko).

**Warum das jetzt reicht:** Mit dem 5.74-Fix (bt_cmdmode() wieder in bt_disconnect()) sollte der
6-Minuten-Timeout das Modul jetzt zuverlaessig zum echten Trennen bringen. Dieser Wachhund ist
das zusaetzliche Sicherheitsnetz fuer den selteneren Fall, dass CYSPP trotzdem als Host-Ausgang
haengen bleibt (z. B. durch einen noch unbekannten Randfall) - Erholzeit jetzt 5s statt bis zu 60s.

**Damit sind alle 5 Schritte des DVK-Umbauplans umgesetzt** (Schritt 4 brauchte keine Aenderung,
siehe Update 5.74).

**Geaenderte Dateien:** measure.c, sprachen/sictxt.c (-> 5.76).

**Am Geraet zu verifizieren:** Normalbetrieb unauffaellig (Selbstheilung ist idempotent, laeuft
jetzt nur oefter). Funktional nicht einfach isoliert testbar (der Fall "Host treibt HIGH und
haengt" ist selten) - vor allem beobachten, ob Regressionen bei GSM/BT-Umschaltung auftreten.

---

## Update 5.77 - Schritt 5 TEMPORAER ZURUECKGENOMMEN (Verdacht: 5.76 verursachte erneutes Haengen)

**Symptom (Anwender, sauber reproduziert):** Geraet aus -> RS232 verbinden -> Geraet an -> BT-
Hyperterminal verbinden -> 40 s warten -> BT-Hyperterminal trennen -> haengt lange, endet mit
"Kein Prozess ist am anderen Ende der Pipe". `bt_cyspp_monitor()` zeigte danach wieder
`bit7 = LOW`, RS232 wieder traege - exakt dasselbe Symptombild wie vor dem 5.74-Fix, obwohl
5.74 das Problem bestaetigt behoben hatte (Test 2 vom Anwender explizit bestaetigt).

**Zeitliche Eingrenzung:** Zwischen dem bestaetigt funktionierenden 5.74 und dem erneuten
Auftreten liegen nur 5.75 (PPCP-Aufraeumung, inhaltlich unabhaengig von BT-Disconnect) und 5.76
(Schritt-5-Wachhund: `bt_release()`-Selbstheilung von 1x/Minute auf 1x/5s verkuerzt). Verdacht:
5.76 interferiert auf noch unbekannte Weise mit dem Disconnect-Ablauf.

**Nebenbefund geklaert (kein Bug):** Die zwischenzeitlich beobachtete zweite "Viasis 3003M..."-
Banner-Ausgabe auf RS232 war KEIN Geraete-Neustart, sondern die normale Begruessungsnachricht,
die `communication_change()` bei JEDER neuen BT-Verbindung sendet (`startmessage=1`) - wird auf
RS232 mitgespiegelt, weil beide Schnittstellen (`connect`-Bits UART0+UART1) gleichzeitig aktiv
waren. Keine Aenderung noetig.

**Aenderung (measure.c):** Schritt 5 (5.76) komplett zurueckgenommen - `bt_release()`-Selbst-
heilung wieder wie vor 5.76, nur 1x pro RTC-Minutentick. Reiner Isolationsschritt: noch NICHT
bewiesen, dass 5.76 tatsaechlich die Ursache ist, nur der naheliegendste Verdaechtige (einzige
Aenderung im relevanten Zeitraum). Ziel: pruefen, ob das Symptom mit dem alten Takt verschwindet.

**Geaenderte Dateien:** measure.c, sprachen/sictxt.c (-> 5.77).

**Am Geraet zu testen:** Exakt denselben Ablauf wie oben (RS232 + BT verbinden, 40 s warten,
BT trennen) mehrfach wiederholen.
- **Haengt es NICHT mehr:** 5.76 war tatsaechlich die Ursache - Schritt 5 muss anders (seltener
  oder mit einer Schutzbedingung) umgesetzt werden.
- **Haengt es TROTZDEM noch:** 5.76 war nicht die Ursache - dann liegt es an etwas anderem, das
  wir noch nicht gefunden haben (ggf. ein rein zeitabhaengiges/RF-Problem, das mit unserem Code
  gar nichts zu tun hat).

**Ergebnis (Anwender):** 5.76 war NICHT die Ursache - derselbe Fehler trat auf 5.77 (mit
zurueckgenommenem Schritt 5) erneut auf, in einem minimalen Reproduktionsfall (Boot -> RS232 ->
BT verbinden -> kurz warten -> trennen), OHNE jede Testmenue-Funktion. Keine unserer Aenderungen
dieser Woche liegt in diesem Codepfad (weder Schritt 1-5 noch die Diagnose-Tools) - der
Verdacht verschiebt sich Richtung "schon immer vorhandenes Verhalten in `communication_change()`/
I2C-Statuslesen" oder echtes Modul-/RF-Problem. Zusaetzlicher Beleg: beim naechsten regulaeren
6-Minuten-Timeout kam trotz 5.74-Fix (bt_cmdmode() wieder in bt_disconnect()) erneut ein
`W11015 CTS Timeout` - selbst der erzwungene Command-Mode erreichte das Modul nicht. Spricht
fuer ein echtes Modul-Haenger-Problem (siehe CLAUDE.md "Modul faellt gelegentlich komplett aus"),
nicht fuer einen Pin-Logik-Fehler unsererseits.

---

## Update 5.78 - FIX: Diagnose-Tools (Event-Sniff/Transfer-Test) verschluckten comchange

**Bestaetigter, unabhaengiger Fund (bei der Fehlersuche zum obigen Update entdeckt):**
`mainmenu()` (sicom.c, komplette Menueverarbeitung) wird SYNCHRON aus der Hauptschleife in
`measure.c` (`runcycle()`, Zeile 338) aufgerufen - im selben Single-Thread-Kontext wie die
Pruefung `if (comchange) communication_change();`, die einen ECHTEN BT-Disconnect verarbeitet.
Jede lang blockierende Testmenue-Funktion (`bt_event_sniff()` 180s, `bt_transfer_echo()` 120s)
friert dadurch die GESAMTE Hauptschleife ein, inklusive der Disconnect-Erkennung - beide
Funktionen pruefen `comchange` waehrend ihrer Laufzeit bisher gar nicht. Ein echter Disconnect
waehrend eines laufenden Tests wuerde also komplett verschluckt, bis die Funktion fertig ist -
dieselbe Bugklasse wie der bereits behobene 5.72-Fix in `bt_diag_menu()`.

**Fix (btio.c):** In beiden Funktionen wird jetzt bei jedem Schleifendurchlauf (alle 100 ms)
geprueft: `if (comchange) { if (!osActiveThread) communication_change(); else
clear_comchange(); }` - identisches Muster wie in `measure.c`/`bt_diag_menu()`.

**Wichtig - erklaert NICHT den aktuellen Haenger:** Der oben beschriebene Fehlerfall trat OHNE
jede Testmenue-Funktion auf, dieser Fix behebt also ein echtes, aber ANDERES Problem (verhindert
zukuenftig, dass unsere eigenen Diagnose-Tools das CYSPP-Bild waehrend eines Tests verfaelschen).

**Geaenderte Dateien:** btio.c, sprachen/sictxt.c (-> 5.78).

**Am Geraet zu verifizieren:** Event-Sniff/Transfer-Test starten, waehrenddessen eine BT-
Verbindung trennen - `connect&BT_LINK` sollte jetzt prompt (binnen ~100ms) korrekt aktualisiert
werden, statt erst nach Ablauf der 180s/120s.

## Update 5.79: FIX PIN-Abfrage - Endlosschleife durch Nicht-Ziffer-Bytes als Fehlversuch gezaehlt

**Symptom (Anwenderbeobachtung, RS232-Log ueber COM3, BT-Verbindung ueber COM10):** Waehrend
einer aktiven BT-Verbindung erscheint am Terminal wiederholt und automatisch, ohne jede
Tastatureingabe, `PIN = ******` (sechs Sternchen) im Sekundentakt neu - nicht Zeichen fuer
Zeichen aufgebaut, sondern komplett fertig und sofort wieder neu ausgegeben. Reproduzierbar
unabhaengig vom urspruenglichen CYSPP-Thema; trat u. a. direkt im Anschluss an einen 180s
Event-Sniff-Lauf auf, sobald `mainmenu()` nach der Sniff-Pause wieder Bytes verarbeitete.

**Ursache (`sicom.c`, `mainmenu()`, PIN-Zweig `bt_pininit>0`):** Der Fehlversuchszaehler
`bt_pininit` wurde bisher fuer **jedes** empfangene Byte erhoeht, unabhaengig davon, ob es
tatsaechlich eine Ziffer war. Waehrend einer bestehenden BT-Verbindung treffen ueber den
gemeinsam genutzten UART0/UART1-Puffer laufend irgendwelche Nicht-Ziffer-Bytes ein (Modul-/
Protokoll-Rauschen, Steuerzeichen etc.) - jedes davon zaehlte als Fehlversuch. Nach 6 solcher
Bytes: `reset_bt_pin()` (PIN-Abfrage-Reset + Neuausgabe der PIN-Aufforderung), sofort erneut
gefuettert von den naechsten 6 eintreffenden Bytes - eine Endlosschleife, die sich selbst
staendig neu antreibt, solange die Verbindung aktiv ist und Bytes eintreffen. Voellig
unabhaengig von CYSPP/Pin-Treiben; ein reiner Zaehl-Bug im PIN-Handler.

**Fix (`sicom.c`):** Die gesamte Verarbeitung (Echo, Aufbau von `menu`, Zaehler-Erhoehung,
Erfolgs-/Fehlversuchspruefung) ist jetzt komplett hinter `isdigit(c)` gestellt. Nicht-Ziffer-
Bytes (ausser `'H'` fuer den expliziten Reset) werden still verworfen und zaehlen nicht mehr
als Fehlversuch.

**Geaenderte Dateien:** sicom.c, sprachen/sictxt.c (-> 5.79).

**Am Geraet zu verifizieren:** BT verbinden, PIN-Abfrage abwarten, PIN wie gewohnt eingeben -
sollte jetzt sauber funktionieren, auch waehrend im Hintergrund andere BT-Aktivitaet
(Event-Sniff, normale Verbindungsnutzung) laeuft. Insbesondere: kein automatisches, unaufge-
fordertes Neu-Anzeigen der PIN-Abfrage mehr ohne eigene Tastatureingabe.

**Nachtrag (2026-08-18) - 5.79 allein war NICHT ausreichend, echte Ursache war woanders:**
Nach Flashen von 5.79 trat die Endlosschleife ("PIN = ******" wiederholt, ohne Tastatur-
eingabe) weiterhin auf, reproduziert direkt im Anschluss an einen Event-Sniff-Lauf (Testmenue
8->1). Direkter Vergleich mit dem normalen, ungestoerten PIN-Ablauf (RS232-Log ohne Sniffer:
PIN-Prompt erscheint genau einmal, 6 Ziffern werden als `******` echot, danach sofort das
Hauptmenue - kein Wiederholen) zeigte: das Problem liegt nicht im Ziffern-Zaehler (5.79-Fix war
zwar sachlich richtig, aber nicht die Hauptursache), sondern in `bt_event_sniff()` selbst.

## Update 5.80: FIX Event-Sniff/Transfer-Test verschlucken eine waehrenddessen ueber BT
eingegebene PIN

**Ursache:** `bt_event_sniff()` liest waehrend der festen 180s-Laufzeit ALLE eingehenden
UART1-Bytes roh mit (reine Diagnose-Ausgabe) und verwirft am Ende alles Restliche im Puffer
(`bxi=rxi;` - "nichts darf ans Menue durchsickern"). Wird waehrend dieser 180s ueber BT die
echte PIN eingegeben (bt_pininit>0, PIN-Abfrage aktiv), werden genau diese Ziffern-Bytes vom
Sniffer als Rohdaten verschluckt statt an `mainmenu()`/den PIN-Handler weitergereicht - die
Eingabe geht spurlos verloren, `bt_pininit` bleibt auf 1 haengen. Alles was danach eintrifft,
landet in einem PIN-Handler ohne je eine vollstaendige, gueltige Eingabe zu bekommen - das
erzeugte die beobachtete Dauerschleife. Dieselbe Schwachstelle besteht in `bt_transfer_echo()`.

**Fix (btio.c):** Beide Funktionen pruefen jetzt beim Start `if (bt_pininit)` und brechen mit
einer Meldung ab ("PIN-Abfrage noch offen - erst PIN ueber BT eingeben, dann erneut starten."),
statt die laufende PIN-Eingabe zu zerstoeren.

**Geaenderte Dateien:** btio.c, sprachen/sictxt.c (-> 5.80).

**Am Geraet zu verifizieren:** BT verbinden, PIN-Abfrage bewusst NICHT sofort beantworten,
stattdessen ueber RS232 Testmenue -> 8 -> 1 (Event-Sniff) versuchen zu starten - sollte jetzt
sofort mit der neuen Meldung abbrechen statt 180s zu blockieren. Danach PIN normal eingeben -
sollte wie im ungestoerten Fall sauber funktionieren (kein Wiederholen mehr).

**Nachtrag (2026-08-18) - 5.80 behob nur den Start-Fall, nicht das eigentliche Problem:**
Anwendereinwand zurecht: der Start-Guard (`if (bt_pininit) return;`) greift nur, wenn die PIN-
Abfrage schon VOR dem Sniff-Start offen ist. Im echten Reproduktionsfall war das nie so -
mainmenu() haette bei offener PIN-Abfrage RS232-Eingaben (Navigation zu Testmenue 8->1) gar
nicht zugelassen (jedes Byte wird bei bt_pininit>0 als PIN-Ziffer interpretiert, unabhaengig
von der Schnittstelle). Die PIN-Abfrage entstand immer ERST waehrend des laufenden Sniffs
(neue BT-Verbindung mitten in den 180s), der Start-Guard lief also nie. Anwendervorschlag:
Sniff soll parallel/im Hintergrund mitlesen und aufs Terminal schreiben, ohne mainmenu() zu
stoeren - das ist der richtige Ansatz und behebt die Bugklasse an der Wurzel statt sie nur
abzufangen.

## Update 5.81: Event-Sniff komplett neu gebaut - nicht-blockierend, eigener Leseindex

**Alter Aufbau (5.62-5.80):** `bt_event_sniff()` blockierte 180s lang die komplette
Hauptschleife und las dabei ueber `bxi` denselben Index, den auch `mainmenu()`/die PIN-Abfrage
zum Verarbeiten von Eingaben benutzen. Der Sniffer war damit faktisch der alleinige "Besitzer"
des gemeinsamen Ringpuffers waehrend seiner Laufzeit - jede echte Eingabe (allen voran eine
gerade laufende BT-PIN-Abfrage) wurde als Rohdaten mitgelesen und am Ende verworfen (`bxi=rxi`),
statt bei `mainmenu()` anzukommen. 5.78/5.80/5.81 (verworfen) haben das nur nachtraeglich
abgefangen (comchange durchreichen, PIN-Start-Guard, Abbruch bei bt_pininit in der Schleife) -
alles Pflaster auf derselben Architekturschwaeche, keines davon hat den Fall "PIN-Abfrage
entsteht waehrend des Sniffs" wirklich sauber geloest.

**Neuer Aufbau:** Der Sniffer bekommt einen EIGENEN, von `bxi` unabhaengigen Leseindex
(`sniff_i`), der `rxi` genauso verfolgt wie `bxi` es tut, aber `bxi` selbst nie anfasst.
`mainmenu()` bekommt dadurch exakt dieselben Bytes wie ganz ohne Sniffer - der Sniffer ist ein
reiner Mitleser, kein Verbraucher. `bt_event_sniff()` (Testmenue 8->1) setzt nur noch den
Startzustand (`sniff_i=rxi`, Zeitstempel-Referenz) und kehrt SOFORT zurueck - das Testmenue
bleibt normal bedienbar. `bt_sniff_poll()` (neu, `measure.c`'s Hauptschleife, einmal je
Durchlauf, direkt nach der `mainmenu()`-Verarbeitung) liest non-blocking nach, was seit dem
letzten Aufruf neu in `rbuf` steht, und gibt es mit Zeitstempel am RS232-Terminal aus - ganz
ohne `osDelay()` oder Blockieren. Nach 180s (`mstimer`-basiert, kein Schleifenzaehler mehr)
schaltet sich der Sniffer selbst ab und gibt UART1 wieder frei.

**Vorteil:** Eine BT-PIN-Abfrage, die waehrend des Sniffs neu entsteht (der urspruengliche
Reproduktionsfall), wird jetzt ganz normal von `mainmenu()` verarbeitet - der Sniffer bekommt
dieselben Bytes nur zusaetzlich zum Mitlesen, nimmt sie `mainmenu()` aber nie weg. Die
komchange-Durchreich-Logik (5.78) und der PIN-Start-Guard (5.80) sind damit fuer diese Funktion
hinfaellig und wurden entfernt (weniger Spezialfaelle statt mehr).

**Geaenderte Dateien:** btio.c (Neubau `bt_event_sniff()`, neue Funktion `bt_sniff_poll()`),
btio.h (Deklaration `bt_sniff_poll`), measure.c (Aufruf `bt_sniff_poll()` in `runcycle()`),
sprachen/sictxt.c (-> 5.81).

**Am Geraet zu verifizieren:** Testmenue 8->1 (Event-Sniff) starten - Menue muss SOFORT wieder
bedienbar sein (kein 180s-Warten). Waehrend der 180s ueber BT verbinden, PIN eingeben - sollte
wie im ungestoerten Fall einmalig funktionieren, waehrend gleichzeitig am RS232-Terminal die
rohen `@E,...`-Eventzeilen mit Zeitstempel erscheinen. Nach 180s: "Event-Sniff (Hintergrund)
beendet" am Terminal, UART1 wieder frei fuer GSM/GPS.

**Noch offen (bewusst zurueckgestellt):** `bt_transfer_echo()` (Transfer-Test, Testmenue 8->3)
hat dieselbe blockierende Bauweise und denselben PIN-Start-Guard (5.80) wie die alte
Event-Sniff-Fassung, wurde aber NICHT auf das neue Poll-Modell umgebaut (komplexerer
Frame-Parser mit Zustandsmaschine, aufwendiger als reines Byte-Durchreichen). Da dieser Test
ohnehin als temporaerer Diagnose-Code zur Entfernung vorgesehen ist (siehe CLAUDE.md), nur bei
konkretem Bedarf nachziehen.

## Update 5.82: FIX Hauptmenue navigiert selbststaendig beim (fremdinitiierten) BT-Trennen

**Symptom (Anwenderbeobachtung):** Klickt der verbundene Client (HyperTerminal/viagraph) auf
"Trennen", navigiert das RS232-Hauptmenue direkt danach von selbst, ohne jede Tastatureingabe -
beobachtet als Zeichenfolge `0`, `0`, `1` (aus dem Zeitmenue zurueck ins Hauptmenue, dann in
"1. Datenausgabe").

**Ursache:** Dieselbe Bugklasse wie die PIN-Endlosschleife (5.79/5.80/5.81) - der gemeinsame
UART0/UART1-Ringpuffer (`rbuf`/`bxi`/`rxi`) unterscheidet nicht zwischen echten Tastatur-
eingaben und rohem Modul-Protokolltext. Beim (fremdinitiierten) Trennen sendet das Modul noch
Event-/Statustext ueber UART1 (Ziffern darin, z. B. Teil einer Disconnect-Meldung), der beim
`communication_change()`-Uebergang "Bluetooth Verbindung beendet" bisher NICHT verworfen wurde -
im Gegensatz zu `bt_disconnect()` (unser eigenes, gezieltes Trennen ueber `/DIS`), das genau
deshalb schon immer `bxi=rxi;` am Ende macht. Der fehlende Flush im automatisch erkannten
Trennen-Zweig liess die Rohbytes unveraendert bei `mainmenu()` als Tastatureingaben ankommen.

**Fix (`libtool.c`, `communication_change()`):** Im Zweig "Bluetooth Verbindung beendet" wird
jetzt ebenfalls `bxi=rxi;` gesetzt - Rest im Puffer wird verworfen, analog zu `bt_disconnect()`.

**Geaenderte Dateien:** libtool.c, sprachen/sictxt.c (-> 5.82).

**Am Geraet zu verifizieren:** BT verbinden, PIN eingeben, dann ueber den Client (HyperTerminal/
viagraph) trennen - das RS232-Hauptmenue sollte danach unveraendert stehen bleiben, keine
selbststaendige Navigation mehr.

**Verifiziert (2026-08-18):** Beide Fixes (5.81 Hintergrund-Sniff, 5.82 Puffer-Flush beim
Trennen) am Geraet bestaetigt - PIN-Eingabe waehrend laufendem Event-Sniff funktioniert sauber,
keine Endlosschleife mehr; Trennen vom Client aus navigiert das RS232-Menue nicht mehr von
selbst.

**Nachtrag (2026-08-18) - der eigentliche 40s-Idle-Haenger ist ein SEPARATES, bereits bekanntes
Problem, kein Software-Bug von heute:** Reproduziert (BT verbinden, PIN eingeben, 40s nichts
tun, dann vom Client trennen -> Windows-Fehler "Kein Prozess ist am anderen Ende der Pipe").
RS232 wird danach extrem langsam (jede Ausgabe wartet auf CTS/THRE-Timeout Richtung UART1, weil
`connect` noch `UART1|BT_LINK` gesetzt hat - Split-Brain, siehe bereits dokumentierter
Nachtrag oben unter "Offene/zu beobachtende Punkte"). CYSPP-Monitor (Testmenue 3->7) zeigt
waehrenddessen `bit7 = LOW` (Modul haelt Datenmodus fest) mit `comchange_count` unveraendert
(Delta=0) ueber volle 2 Minuten Beobachtung - keine einzige Pegelaenderung, kein Prellen. Das
Modul reagiert in dieser Zeit also gar nicht auf den laengst toten Host-Link. Deutet auf
echten Modul-internen Lockup hin (nicht auf einen normalen, laengeren Classic-Supervision-
Timeout - der waere kuerzer als 2 Minuten). Deckt sich mit dem bereits separat gefuehrten
CLAUDE.md-Punkt "BT-Modul faellt gelegentlich komplett aus" (`/PING` scheitert komplett, nur
Power-Cycle mit laengerer Stromlos-Zeit hilft, moeglicher Zusammenhang mit fehlendem RST_L/
R124-Pad). Keine weitere Live-Diagnose heute fortgesetzt (Diminishing Returns bei manueller
Menuenavigation waehrend der Traegheit). Fuer eine kuenftige Session sinnvoll: automatisches
Mitprotokollieren von CYSPP-Zustand+Zeitstempel statt manuellem Nachschauen alle paar Minuten.

## Update 5.83: FIX gemeinsamer UART-Ringpuffer konnte volllaufen und blieb dann DAUERHAFT tot

**Der eigentliche Kernfund der heutigen Session (Anwender-Hartnaeckigkeit hat das aufgedeckt -
"das liegt am Mikrocontroller, nicht am Modul" war richtig):**

`UART1_IRQHandler()` (hard.c) deaktiviert bei vollem `rbuf` (gemeinsamer 256-Byte-Ringpuffer
fuer RS232 UND BT/GSM) den kompletten UART1-Empfangsinterrupt (`NVIC_DisableIRQ`) und setzt
`rbuf_full=1` - das ist grundsaetzlich gewollte Hardware-Flusskontrolle (Auto-RTS haelt das
Modul dann automatisch an). Codeweite Suche zeigte aber: `rbuf_full` wird nur an ZWEI Stellen
je wieder zurueckgesetzt und der Interrupt reaktiviert (`NVIC_EnableIRQ`) - `modem_terminal()`
(libtool.c, unbeteiligtes "Matrix-Controller"-Feature) und `mqtt.c`'s MQTT-Nachrichtenschleife.
Im NORMALEN BT-Betrieb (measure.c Hauptschleife, mainmenu(), communication_change()) gab es
KEINE Stelle, die das prueft. Laeuft der Puffer also waehrend einer normalen BT-Sitzung mal
voll, bleibt UART1 fuer den Rest der laufenden Betriebszeit (bis zum naechsten Power-Cycle)
komplett taub - das Modul kann nichts mehr senden (kein Event, kein `/PING`, keine Disconnect-
Meldung). Erklaert vermutlich die ganze Verwirrung der heutigen Session: nach dem ersten
Ueberlauf (reproduziert beim 40s-Idle-dann-Trennen-Test) wirkten alle nachfolgenden Tests
in derselben laufenden Sitzung wie sich verschlimmernde/neue Bugs (Datenausgabe stockt "wie
sau", BT-Menue "geht nach 10s nicht mehr") - waren aber vermutlich alle Folge desselben, seit
dem ersten Ueberlauf nie wieder reparierten toten UART1-Interrupts.

**Warum der 40kb-Transfertest (`bt_transfer_echo()`) davon nie betroffen war:** Der liest den
Puffer in einer ENGEN Schleife komplett leer (`while (bxi!=rxi)`, alle 100ms), waehrend die
normale Menue-/Verbindungsverarbeitung nur 1 Byte pro komplettem Hauptschleifendurchlauf
konsumiert (measure.c, geteilt mit Messzyklen/GPS/MQTT etc.) - reicht fuer einzelne
Tastendruecke, aber nicht fuer einen Schwall mehrerer Modul-Event-Zeilen auf einmal (z. B. beim
Trennen).

**Fix (measure.c):** Zwei Massnahmen kombiniert:
1. Bis zu 16 Bytes pro Hauptschleifendurchlauf verarbeiten statt nur 1 (senkt die
   Wahrscheinlichkeit, ueberhaupt in den Vollzustand zu geraten, deutlich).
2. `if (rbuf_full && bxi==rxi) { rbuf_full=0; NVIC_EnableIRQ(UART1_IRQn); }` nach jedem
   Durchlauf - falls es doch passiert, wird der Interrupt automatisch wieder freigegeben, sobald
   der Puffer leergelaufen ist, statt dauerhaft tot zu bleiben.

**Geaenderte Dateien:** measure.c, sprachen/sictxt.c (-> 5.83).

**Am Geraet zu verifizieren:** Nach Flashen + Power-Cycle den 40s-Idle-dann-Trennen-Test
mehrfach hintereinander wiederholen, OHNE zwischendurch neu zu starten - sollte jetzt auch bei
wiederholten Tests in derselben Sitzung nicht mehr kumulativ schlechter werden. Datenausgabe
sollte nach einem BT-Vorfall nicht mehr dauerhaft "stocken".

**Noch offen:** Der genaue Ausloeser (was am Trennen nach 40s Leerlauf konkret einen Byte-
Schwall verursacht, den 5-10s-Verbindungen nicht zeigen) ist weiterhin nicht mit einem rohen
Mitschnitt bewiesen - nur die Fix-Wirkung (Wiederfreigabe + schnelleres Draining) ist unabhaengig
vom genauen Ausloeser wirksam. Bei Interesse: Event-Sniff (jetzt nicht-blockierend, 5.81) waehrend
eines 40s-Idle-Tests mitlaufen lassen, um den tatsaechlichen Byte-Schwall zu erfassen.

## Update 5.84: TEMPORAER - Factory-Reset-Diagnose (Testmenue 8->4) fuer Alt-FW-Vergleichstest

**Anlass:** Anwender wollte pruefen, ob der 40s-Idle-Haenger auch mit einer sehr alten
Firmware (5.50, letzter Stand vor Beginn der BLE-CYSPP-Untersuchung) auftritt - dazu wurde
5.50 in einem separaten Worktree-Ordner (`../branch-550`) ausgecheckt und gebaut. Verbindungs-
versuch scheiterte aber: das Modul behaelt seine EZ-Serial-Konfiguration (Name, Advertising,
Pairing etc.) dauerhaft im eigenen Speicher, unabhaengig von der geflashten MCU-Firmware - nach
allen Aenderungen von 5.51 bis 5.83 passt der Modul-Zustand nicht mehr zu dem, was 5.50 beim
Start erwartet (RS232 lief normal, aber am Modul/BT tat sich nichts).

**Fix/Ergaenzung (btio.c/btio.h):** Neue TEMPORAERE Diagnosefunktion `bt_factory_reset()`
(Testmenue 8->4), sendet `/RFAC` (system_factory_reset) - setzt das Modul auf Werkszustand
zurueck (auch Baud -> 115200). Nach Power-Cycle sollte JEDE Firmware-Version (auch alte) das
Modul ueber die ohnehin vorhandene Werksmodul-Erkennung (F=00) wieder frisch und passend
konfigurieren.

**Geaenderte Dateien:** btio.c, btio.h, sprachen/sictxt.c (-> 5.84).

**Wieder entfernen** sobald der Alt-FW-Vergleichstest abgeschlossen ist (gleiche Kategorie wie
die anderen temporaeren Testmenue-Diagnosen, siehe CLAUDE.md-Aufraeum-Punkt).

## Update 5.85: Reboot-Verify nach Werksreset schlug fehl - Diagnose erweitert (F11018/I11019)

**Beobachtung (direkt nach dem 5.84-Factory-Reset-Test):** Die automatische Werksmodul-
Reprovisionierung (Baud, Name, Sniff aus, Advertising, CYSPP, Security) lief komplett
fehlerfrei durch bis Schritt 4 (`/RBT` - Reboot, um die neuen Einstellungen zu uebernehmen).
Danach antwortete das Modul auf kein einziges `/PING` mehr -> `F11009`. Das ist vermutlich das
erste Mal, dass wir das seit Langem vermutete "Modul faellt komplett aus"-Verhalten (CLAUDE.md)
direkt beim Auftreten erwischt haben, statt nur die Nachwirkungen zu sehen.

**Problem bei der Analyse:** `bt_reboot()` (btio.c) wartete bisher bis zu 6s auf irgendeine
Boot-Ausgabe (brach frueher ab, sobald etwas ankam), wartete pauschal weitere 1,5s und verwarf
danach den kompletten Empfangspuffer ungelesen (`bxi=rxi`) - was das Modul in dieser Zeit
tatsaechlich sagte, war nirgends sichtbar. Dieselbe Bugklasse (Modul-Ausgabe wird still
verworfen statt angezeigt) wie an mehreren anderen Stellen dieser Session.

**Fix/Ergaenzung (btio.c):**
1. `bt_reboot()` liest jetzt durchgehend ~8s lang mit und gibt alles mit Zeitstempel am
   Terminal aus (TEMPORAER, wie Event-Sniff), statt es zu verwerfen - beim naechsten
   Reboot-Verify-Fehlschlag sehen wir, was das Modul (falls ueberhaupt etwas) sendet.
2. Neuer, spezifischerer Fehlercode **F11018** "Reboot-Verifikation fehlgeschlagen" ersetzt an
   dieser Stelle das generische `DTC_BT_UART_INIT` (F11009) - landet wie gewohnt sowohl am
   Terminal als auch im persistenten Protokoll (`dctext()`/`protocol()`), auch wenn RS232 nicht
   live mitgelesen wird.
3. Neuer Info-Code **I11019** "Reboot-Verifikation nach Retries ok" wird geloggt (mit Anzahl der
   benoetigten Versuche als Wert), wenn die Verifikation zwar Wiederholungen brauchte, aber am
   Ende erfolgreich war - damit sind auch "knapp geschafft"-Faelle im Protokoll sichtbar, nicht
   nur harte Fehlschlaege.

**Geaenderte Dateien:** btio.c, dtc_codes.h, Doku/Diagnose-Codes.csv, dtc_text.h (generiert via
`tools/gen_dtc.py`), sprachen/sictxt.c (-> 5.85).

**Am Geraet zu verifizieren:** Werksreset (Testmenue 8->4) + Power-Cycle wiederholen, bis der
Reboot-Verify-Fehlschlag erneut auftritt (falls reproduzierbar) - diesmal sollte am Terminal
sichtbar sein, was das Modul nach `/RBT` tatsaechlich sendet (Boot-Banner? nichts? Fehler-Event?),
und im Protokoll sollte F11018 mit Zeitstempel auftauchen.

## Update 5.86: KORREKTUR - kein Power-Cycle zwischen Factory-Reset und Alt-FW-Flash

**Anwender-Einwand (berechtigt):** Die 5.84/5.85-Anleitung riet nach `/RFAC` zu einem Power-Cycle
VOR dem Flashen der Zielfirmware. Das ist falsch: solange danach noch die AKTUELLE Firmware
laeuft, wuerde deren eigene Werksmodul-Erkennung (`init_bluetooth()`) das frisch zurueckgesetzte
Modul beim naechsten Boot sofort wieder erkennen und automatisch mit den AKTUELLEN Einstellungen
neu konfigurieren - der Factory-Reset waere hinfaellig, bevor die gewuenschte alte Firmware
ueberhaupt zum Einsatz kommt.

**Fix (btio.c, `bt_factory_reset()`):** Meldung korrigiert - direkt nach `/RFAC` soll OHNE
Zwischen-Power-Cycle sofort die Zielfirmware geflasht werden (der Flash-Vorgang bootet direkt in
die neue Firmware, kein Zwischenlauf der aktuellen).

**Geaenderte Dateien:** btio.c, sprachen/sictxt.c (-> 5.86).

**Nachtrag (2026-08-18) - Ursache des Reboot-Verify-Fehlschlags (F11009 bei 5.84/5.50) GEKLAERT,
5.85-Fix bestaetigt:** Mit der neuen Rohausgabe (5.85) zeigt sich am Geraet:
`/RBT` wird vom Modul bei ~1s bestaetigt (`@R,...,/RBT,0000`), der eigentliche `BOOT`-Event
(`@E,...,BOOT,...,F=EZ-Serial-VELA_IF820_INT V1.4.12.12...`) kommt aber erst bei ~3s, gefolgt
von einem `ASC`-Event kurz danach. Die ALTE `bt_reboot()`-Schleife brach ihre Wartezeit ab,
sobald IRGENDEIN Byte ankam - und das war nur die `/RBT`-Bestaetigung selbst (~1s), nicht der
echte Boot. Nach nur ~2,5s (1s Fruehausstieg + pauschale 1,5s) ging es weiter zur Verify-
Schleife, obwohl der Boot erst bei ~3s abgeschlossen ist - je nach genauem Timing reichte das
Restbudget (~2,8s) mal knapp, mal nicht (genau das beobachtete unzuverlaessige Verhalten bei
5.84 und 5.50). **Kein Modul-Hardware-Problem, sondern ein Timing-/Abbruchbedingungs-Bug in
unserer eigenen Wartelogik** - durch den 5.85-Fix (kein Fruehausstieg mehr, durchgehend ~8s)
behoben. Am Geraet bestaetigt: Verifikation lief danach zuverlaessig durch (`I11019`, 1 Retry).

## Update: 40s-Idle-Haenger AUFGELOEST - Board 269996 ist defekt (Hardware, kein Firmware-Bug)

**Test-Historie:** Der 40s-Idle-dann-Trennen-Haenger wurde ausschliesslich auf **Board 269996**
reproduziert. Systematischer Vergleich auf **Board 123456**:
- 5.50 (Alt-Firmware) + 5.50-eigene Konfiguration (nach Factory-Reset): 5x sauber, kein Haenger.
- 5.50 (Alt-Firmware) + AKTUELLE Modul-Konfiguration (5.86 konfiguriert, dann 5.50 direkt
  zurueckgeflasht, ohne Zwischen-Reboot): 3x sauber, kein Haenger.
- 5.86 (aktuelle Firmware) + aktuelle Konfiguration: 3x sauber, kein Haenger.

Auf Board 123456 also unter KEINER Firmware/Konfig-Kombination reproduzierbar. Damit war die
geplante Versions-Bisektion (5.51-5.86) hinfaellig, bevor sie begonnen wurde.

**Aufloesung (Anwenderbefund):** Board 269996 ist **hardwaredefekt und nicht reparabel ohne
Bauteil-Nacharbeit** (Neuloeten erforderlich). Der 40s-Idle-Haenger war also die ganze Zeit ein
**Hardware-Defekt auf diesem einen Board** - kein allgemeiner, reproduzierbarer Firmware-Bug.
Das erklaert rueckblickend auch die widerspruechlich wirkenden Beobachtungen der letzten Stunden
(scheinbar wechselnde Reproduzierbarkeit, CYSPP bit7 dauerhaft LOW ueber 2 Minuten ohne jede
Pegelaenderung, Windows-Pipe-Fehler) - passt zu einem echten Hardware-Defekt, nicht zu einem
Timing-/Software-Problem.

**Die im Rahmen dieser Untersuchung gefundenen und behobenen Firmware-Bugs bleiben trotzdem
gueltig und wertvoll** (unabhaengig vom 269996-Defekt gefunden, auf Board 123456 nachvollzogen):
PIN-Endlosschleife (5.79), Event-Sniff verschluckte PIN (5.80, ueberholt), nicht-blockierender
Sniffer-Umbau (5.81), Selbstnavigation beim Trennen (5.82), UART-Puffer-Recovery nach Ueberlauf
(5.83), Reboot-Verify-Timing-Bug (5.85). Diese haben nur nicht den 40s-Haenger selbst verursacht
oder behoben - der sitzt auf defekter Hardware.

**Noch offen (auf Board 123456, unabhaengig vom 269996-Defekt):** Beim Trennen kommen weiterhin
vereinzelt echte Bytes (Wert '0'/0x30) ueber UART1 an, die als Menue-Zifferneingabe interpretiert
werden und kurzzeitig eine Selbstnavigation/Neuanzeige des Hauptmenues verursachen (kein Schaden,
nur optisch stoerend). Herkunft nicht abschliessend geklaert (vermutlich fortlaufende Modul-
Events/Advertising-Nachlauf nach dem Trennen, kein Beweis per Rohmitschnitt). Anwender hat einen
Mitigationsvorschlag (kurzes "Settle-Fenster" nach Trennung, eingehende Bytes kurz ignorieren)
ABGELEHNT (Menue soll nicht kurzzeitig unresponsive werden). Bleibt vorerst unbehoben, geringe
Prioritaet (rein kosmetisch).

## Rueckkehr zur urspruenglichen BLE-Frage: PC-Test (ble_mainboard_test.py) gegen 5.86/5.87

**Smoke-Test (Board 123456, 5.86):** Subscribe (CCCD-Write) in 24-28ms quittiert, Verbindung
hielt die vollen 8s inkl. Datenempfang (Boot-Banner+PIN-Prompt kommt transparent ueber CYSPP
an) - **der urspruengliche BLE-CYSPP-Bug (Subscribe -> sofortiger Disconnect) ist damit als
behoben bestaetigt.** Gefundener Nebeneffekt: das Test-Skript rief bisher vor dem Trennen
`client.stop_notify()` auf (CCCD explizit auf 0x0000 zurueckschreiben) - das loeste zuverlaessig
einen Disconnect aus (~5s Verzoegerung). Kein Firmware-Bug, sondern ein Test-Skript-Artefakt -
`stop_notify()`-Aufruf entfernt (ein echter Client wuerde beim gewollten Trennen ohnehin nicht
extra abbestellen wollen).

**PIN-Handhabung:** `ble_mainboard_test.py` um `--pin`/automatische Ableitung aus dem
Geraetenamen (`VIASIS_<serno>` -> erste 2 + letzte 4 Ziffern) erweitert - sendet die BT-PIN nach
dem Subscribe ueber den CYSPP-Kanal, damit `bt_pininit` nicht offen bleibt (das blockierte sonst
auch RS232-Navigation zum Testmenue).

## Update 5.87: FIX derselbe Puffer-Ueberlauf-Bug (5.83) jetzt auch in bt_transfer_echo()

**Symptom (Transfer-Test, PIN korrekt gesendet):** Erste 1-2 Frames wurden bestaetigt, danach
~20s komplette Stille, dann scheiterten auch alle 3 Recovery-Versuche (Fenster/Rate reduziert)
vollstaendig - "Frame 5 ueberschritt 3 Retries nach 3 Recoveries", Disconnect.

**Ursache:** `bt_transfer_echo()` (btio.c) hat exakt dieselbe Schwachstelle, die in 5.83 fuer
`measure.c`'s Hauptschleife behoben wurde, aber NICHT fuer diese Funktion: Bei vollem `rbuf`
deaktiviert `UART1_IRQHandler()` (hard.c) den Empfangsinterrupt (`rbuf_full=1`) und nirgends in
dieser Funktion wird das zurueckgesetzt. Bei der Test-Zielrate 8000 B/s (= 800 B pro 100ms-
Polling-Intervall, weit ueber den ~255 nutzbaren Bytes von `rbuf`) lief das zuverlaessig hinein -
erklaert, warum nach den ersten 1-2 ACKs GAR NICHTS mehr ankam, auch nicht bei per Recovery
reduzierter Rate (der Empfang war schon dauerhaft abgeschaltet, nicht nur langsam).

**Fix (btio.c):** Gleiche Wiederfreigabe wie in 5.83 ergaenzt:
`if (rbuf_full && bxi==rxi) { rbuf_full=0; NVIC_EnableIRQ(UART1_IRQn); }` nach jedem
Schleifendurchlauf. Die innere Drain-Schleife von `bt_transfer_echo()` liest ohnehin schon ALLES
Verfuegbare pro Durchlauf (kein "1 Byte/Durchlauf"-Problem wie bei `mainmenu()`), es fehlte nur
die Wiederfreigabe selbst.

**Geaenderte Dateien:** btio.c, sprachen/sictxt.c (-> 5.87).

**Am Geraet zu verifizieren:** Transfer-Test mit PIN-Vorabsendung wiederholen - sollte jetzt auch
nach einem kurzzeitigen Puffer-Ueberlauf weiterlaufen statt komplett stehenzubleiben. Falls der
Durchsatz bei voller Zielrate (8000 B/s) weiterhin instabil ist (Puffer laeuft schneller voll als
100ms-Polling ihn leeren kann), waere eine niedrigere `--rate` oder ein kuerzeres Polling-
Intervall der naechste Schritt - das ist aber ein Performance-/Tuning-Thema, kein Korrektheits-Bug
mehr.

## ✅ BLE-CYSPP-Bug ENDGUELTIG BEWIESEN BEHOBEN (Board 269993, Event-Sniff + BLE gleichzeitig)

**Zwischenzeitliches Ratsel:** Auf Board 123456 kamen nach mehreren erfolgreichen Tests
irgendwann gar keine BLE-Notify-Daten mehr an, auch scheinbare Schreibzugriffe (PIN, 'H') zeigten
keinerlei Reaktion mehr auf RS232 - trotz Bluetooth-Neustart, Geraet-Neustart und komplettem
Entkoppeln/Neukoppeln in Windows. Vermutung: ein Windows-seitiger BLE-Stack-/Pairing-Zustand fuer
genau dieses Geraet, verursacht durch sehr viele Reconnects waehrend der Tests (das Entkoppeln
hat zusaetzlich auch die Classic-BT-Kopplung mit zerstoert - COM-Port liess sich danach nicht
mehr oeffnen, auch nicht ueber viagraph).

**Endgueltiger Beweis auf einem zweiten, "sauberen" Board (269993):** Event-Sniff (Testmenue
8->1, nicht-blockierend seit 5.81) am RS232-Terminal gestartet, waehrend gleichzeitig per
`ble_mainboard_test.py --mode smoke` per BLE verbunden wurde. Der RS232-Mitschnitt zeigt exakt
die von der DVK-Anforderung (`ble-Dvk-request.md`) geforderte Ereigniskette:

```
@E,001A,W,C=01,H=0012,T=00,D=0100   <- CCCD-Write (Notify aktiviert) vom Modul gemeldet
@E,000C,.CYSPP,S=01                  <- CYSPP-Bridge wird AKTIV
PIN = 269993                         <- die per BLE-Write gesendete PIN kommt tatsaechlich an!
...
@E,000C,.CYSPP,S=00                  <- Bridge wird beim Trennen wieder inaktiv
```

Gleichzeitig zeigte das Python-Skript: Banner + PIN-Prompt kommen sauber per BLE-Notify an,
Verbindung haelt die vollen 8s, kein Absturz. **Damit ist bidirektionaler Datenfluss (nicht nur
"Subscribe bricht nicht mehr sofort ab") ueber BLE nachgewiesen - der urspruengliche BLE-CYSPP-
Bug (Verbindung bricht beim Subscribe ab, Gegenstand der gesamten CYSPP-Untersuchung dieser
Session) ist behoben.**

**Einordnung Board 123456:** Sehr wahrscheinlich ein Windows-/PC-seitiges Problem (kaputter
BLE-Pairing-/GATT-Zustand nach exzessivem Test-Reconnect-Verkehr), kein Firmware-Bug - auf einem
Board ohne diese Test-Vorgeschichte funktioniert der komplette Ablauf auf Anhieb.

**Lehre fuer kuenftige Tests:** Nicht zu viele schnelle BLE-Reconnects hintereinander vom
gleichen PC aus, und Windows-Geraetekopplung nicht leichtfertig entfernen (zerstoert ggf. auch
die Classic-BT-Kopplung mit).

## Update 5.88: FIX gleicher Puffer-Ueberlauf-Bug jetzt auch in bt_transfer_echo()

**Symptom (nach erfolgreichem Transfer-Test mit 178 ok/41 fehlerhaft):** Direkt nach dem
manuellen Navigieren zu Testmenue 8->1 (Event-Sniff) liefen Hauptmenue-Anzeigen von selbst
durch (Selbstnavigation `0`, `7`), gefolgt von einer automatisch erscheinenden Zeit-/Datums-
Zeile (`17:00:35;20.08.26;4`, Format aus `date_time()`, rtc.c). Ausserdem funktionierte `H`
(Reset ins Hauptmenue) danach nicht mehr zuverlaessig.

**Ursache:** Der 40kb-BLE-Transfertest sendet Nutzdaten mit ALLEN Byte-Werten 0-255 zyklisch
(`(offset+i) % 256`). Blieb nach Ende des Transfer-Tests bzw. waehrend einer noch aktiven
BLE-Verbindung Rohdatenmuell im gemeinsamen Ringpuffer stehen, wurde der beim naechsten
`mainmenu()`-Durchlauf als Tastatureingabe interpretiert - zufaellige Byte-Werte trafen dabei
auch `'0'`/`'7'` (Selbstnavigation) UND `'T'` (loest `date_time()` aus, unabhaengig vom
Menuezustand, siehe `mainmenu()`s `if (c=='T') {...}` VOR der normalen Menue-Logik). `date_time()`
kann bei aktivem viaspeedcam-Modus `online=1` setzen - und der gesamte normale Menue-Dispatch
(inkl. der `H`-Behandlung) steht hinter `if (!online && !simulation)`, was `H` dann unwirksam
machen kann.

**Fix (btio.c, `bt_diag_menu()`):** Nach dem Dispatch an Event-Sniff/Contention-Test/Transfer-
Test/Factory-Reset wird der Rest im Ringpuffer verworfen (`bxi=rxi;`), BEVOR `mainmenu()` ihn
normal weiterverarbeitet. Bei Event-Sniff (nicht-blockierend, hat zu diesem Zeitpunkt bereits
seinen eigenen Leseindex `sniff_i=rxi` gesetzt) werden dadurch nur die VOR dem Start bereits
vorhandenen Altbytes verworfen - echte Nutzereingaben danach bleiben unangetastet.

**Geaenderte Dateien:** btio.c, sprachen/sictxt.c (-> 5.88).

**Am Geraet zu verifizieren:** Transfer-Test laufen lassen, danach Testmenue 8->1 (Event-Sniff)
oder eine andere BT-Diagnose-Option starten - keine automatische Selbstnavigation mehr, `H`
funktioniert weiterhin normal.

## Update 5.89: WURZEL-FIX - UART1-Protokoll/Status strukturell von Menue-Eingabe getrennt

**Anlass:** 5.88 (und davor 5.79/5.82) haben die Selbstnavigations-Bugklasse jeweils nur an
EINEM festen Zeitpunkt geflickt (Puffer leeren beim Trennen bzw. beim Verlassen von
BT-Diagnose). Direkt danach zeigte sich erneut ein Fall, bei dem ein einfaches Trennen (ganz
ohne Testmenue-Bezug) wieder Selbstnavigation + einen `H`-Ausfall ausloeste - das Modul schickt
Protokoll-/Statusereignisse (`@E,...DIS...`, `@E,...ASC...`, `@E,...CYSPP,S=00`) teils ueber
mehrere Sekunden verteilt, ein einmaliges Leeren zu einem festen Zeitpunkt kann das grundsaetzlich
nicht zuverlaessig abfangen. Anwender hat zurecht auf einer strukturellen Loesung bestanden statt
weiterer Einzelfall-Flicken.

**Design:** Der IC54/CYSPP-Pin-Status (`connect&BT_LINK`, bereits ueber `communication_change()`
gepflegt) sagt bereits zuverlaessig, ob die transparente Datenbruecke gerade aktiv ist oder
nicht - eine einzelne Protokollzeile muss dafuer nicht inhaltlich verstanden werden. Der
UART1-Interrupt (`UART1_IRQHandler()`, hard.c) route jetzt an der Quelle in zwei getrennte
Puffer, nur fuer IF820 (`fp.btmodem==IF820`; Laird/RN4678 unveraendert, da dort BT_LINK ein
reiner Status-Ausgang ist, kein bidirektionaler CYSPP-Pin):

- **`rbuf`/`bxi`/`rxi`** (bestehend, unveraendert): RS232 (UART0) **plus** UART1, wenn die
  CYSPP-Bruecke aktiv ist (`(connect&BT_LINK) && !bt_cyspp_out`) - also echte Transparent-Daten
  (Tastatureingabe ueber Classic/BLE, oder die CRC/ACK-Frames des Transfer-Tests). Genau das
  liest `mainmenu()` weiterhin unveraendert.
- **`rbuf1`/`bxi1`/`rxi1`** (neu, gleiches Muster wie `rbuf`): UART1, wenn die Bruecke NICHT
  aktiv ist - Command-Mode: Boot-Meldungen, `/PING`-Antworten, Connect-/Disconnect-Events. Landet
  NIE mehr bei `mainmenu()`, unabhaengig vom Timing.

`bt_cyspp_out` (bereits vorhandenes Flag) deckt den Sonderfall ab, dass `bt_disconnect()` bewusst
Command-Mode erzwingt (`bt_cmdmode()`), obwohl `connect&BT_LINK` zu dem Zeitpunkt noch nicht
zurueckgesetzt ist - die `/DIS`-Antwort landet dank dieser Bedingung trotzdem in `rbuf1`.

**Wer liest was:**
- Bleiben auf `rbuf`/`bxi`/`rxi` (unveraendert): `mainmenu()`; `bt_transfer_echo()` (echte
  Transparent-Nutzdaten); `bt_diag_menu()`s eigene Ziffernabfrage per `getc()`.
- Umgezogen auf `rbuf1`/`bxi1`/`rxi1`: `bt_command()` (dafuer neue Variante `wait_message1()` in
  sio.c - `wait_message()` selbst bleibt unveraendert, wird auch von GSM/MQTT/Matrix-Controller-
  Code genutzt), `bt_get_flowcontrol()`/`bt_get_cod()`/`bt_get_echo()`, `bt_show_name()`,
  `bt_reboot()`s Boot-Wartschleife, `bt_scan_ping()`, `bt_query_show()`, sowie `bt_event_sniff()`s
  Leseindex `sniff_i` (verfolgt jetzt `rxi1` - die `@E,...`-Ereignisse, die Event-Sniff zeigen
  soll, treten per Definition nur im Command-Mode auf). Der Laird-BT730-Fallback-Pfad in
  `init_bluetooth()` bleibt komplett unangetastet (nicht IF820, siehe oben).
- `bt_diag_menu()`s bisheriger 5.88-Flush (`bxi=rxi` vor Rueckkehr) ist jetzt ueberfluessig und
  wurde entfernt - der Wurzel-Fix wirkt an der Quelle, unabhaengig davon, wie lange ein
  Diagnose-Ausflug dauert.
- Ueberlauf-Recovery fuer `rbuf1` (eigenes `rbuf1_full`-Flag) analog zum 5.83/5.87-Fix ergaenzt
  (measure.c, neben der bestehenden `rbuf_full`-Pruefung).

**Geaenderte Dateien:** hard.c, hard.h (neue Puffer/Indizes, ISR-Weiche), sio.c, sio.h (neue
`wait_message1()`), btio.c (Konsumenten umgezogen, siehe oben), measure.c (rbuf1-Ueberlauf-
Recovery), sprachen/sictxt.c (-> 5.89).

**Am Geraet zu verifizieren (beide Boards, 123456 und 269993):**
- Boot/Init unveraendert: normaler Start, `init_bluetooth()` erkennt/konfiguriert wie bisher.
- Der eigentliche Bug weg: BT verbinden (Classic und BLE), PIN eingeben, trennen - RS232 bleibt
  danach unveraendert stehen, keine Selbstnavigation mehr, `H` funktioniert weiterhin.
- Event-Sniff unveraendert nuetzlich: zeigt weiterhin die rohen `@E,...`-Events wie bisher.
- Transfer-Test unveraendert funktionsfaehig: CRC/ACK-Frames werden weiterhin korrekt
  empfangen/bestaetigt.
- Nach einem Transfer-Test direkt zu Testmenue 8->1 oder normale Navigation - keine automatische
  Selbstnavigation/`date_time()`-Ausloesung mehr.
- GSM/MQTT unbeeinflusst (MUX_GSM-Pfad in der ISR wurde nicht angefasst).

## Update 5.90: FIX Bedingung in 5.89 - fp.btmodem==IF820 erst NACH Erkennung gesetzt

**Symptom (Anwender-Log direkt nach 5.89):** Waehrend der Werksinit-Assistent ("Bluetooth
(j/n)?y") das Modul konfigurierte, erschien wirres Bild aus erkennbaren Text-Fragmenten
("/PING", "Bluetooth Laird: 460800", "AT&F1", "$$$") und rohen Binaerbytes untereinander
gemischt - sah nach kaputtem/inkonsistentem Zustand aus.

**Ursache (eigener Bug in 5.89):** Die ISR-Weiche (hard.c) hat auf `fp.btmodem==IF820` geprueft,
um Laird/RN4678 unangetastet zu lassen. Problem: `fp.btmodem` ist waehrend der ALLERERSTEN
Erkennung (bt_scan_ping() usw., ganz am Anfang von init_bluetooth()) noch `0` (unbekannt) - IF820
wird als Wert erst NACH erfolgreicher Erkennung gesetzt. Die migrierten Konsumenten
(bt_scan_ping(), bt_query_show(), bt_command() waehrend der Erkennung) lasen also bereits aus
rbuf1, waehrend die ISR die eingehenden Bytes zu diesem Zeitpunkt (fp.btmodem noch 0, nicht
IF820) weiterhin nach rbuf schrieb - Erkennung/Konfiguration lief dadurch komplett an den
tatsaechlichen Modul-Antworten vorbei, mit den beobachteten Folgeerscheinungen.

**Fix (hard.c):** Bedingung von `fp.btmodem==IF820` auf `fp.btmodem!=Laird &&
fp.btmodem!=Roving` geaendert - deckt sowohl den Erkennungszustand (0, unbekannt) als auch
bestaetigtes IF820 (82) korrekt ab. Nur bei bestaetigtem Laird/RN4678 bleibt alles beim alten
Verhalten (rbuf), wie eigentlich beabsichtigt.

**Geaenderte Dateien:** hard.c, sprachen/sictxt.c (-> 5.90).

**Wichtig fuer den Anwender:** Die im Log sichtbare wirre Ausgabe war hoechstwahrscheinlich
dieser Software-Bug (Erkennung/Konfiguration lesen am falschen Puffer vorbei), keine dauerhafte
Hardware-Beschaedigung des Moduls - vergleichbar mit den bereits mehrfach beobachteten
"Modul reagiert nicht mehr"-Faellen dieser Session, die durchgehend per Power-Cycle behoben
werden konnten. Am Geraet zu verifizieren: 5.90 flashen, Power-Cycle, Werksinit/Bluetooth-Setup
erneut durchlaufen - sollte jetzt sauber ablaufen wie vor 5.89.

## Update 5.91: FIX Puffer-Reste aus Transfer-Test/BLE-Verkehr loesten Selbstnavigation aus

**Symptom (Anwender-Log, nach 5.90):** Beim Auslesen von Messdaten ueber Bluetooth
(Hauptmenue -> 1 Datenausgabe -> XMODEM) wurde das RS232-Menue mit Datenmuell "vollgeballert"
und stuerzte ab - trat vor der 5.89/5.90-Umstellung nicht auf.

**Ursache (Luecke im 5.89-Umbau, nicht der 5.90-Bug selbst):** Der neue Command-Mode-Puffer
`rbuf1` (fuer UART1-Protokolltext, siehe 5.89) wird nur dann geleert, wenn entweder
`bt_command()` gerade eine Antwort erwartet ODER Event-Sniff aktiv laeuft. Im normalen
Betrieb (laengerer BT-Datentransfer, kein Sniff aktiv) liest **niemand** `rbuf1` - er kann
volllaufen und ueber `rbuf1_full`/`NVIC_DisableIRQ` den UART1-Empfangsinterrupt dauerhaft
abschalten (die vorhandene Wiederfreigabe in `measure.c` wartet auf vollstaendiges Leerlesen,
das aber ohne aktiven Verbraucher nie eintritt) - das killt dann auch den eigentlich ueber
`rbuf` laufenden XMODEM-Datenaustausch, weil derselbe physische UART1-Interrupt betroffen ist.

**Fix (btio.c, `bt_sniff_poll()`):** `rbuf1` wird jetzt IMMER geleert (jeder Hauptschleifen-
durchlauf, unabhaengig davon ob Event-Sniff aktiv ist) - nur die Anzeige mit Zeitstempel bleibt
an `sniff_active` gebunden. Damit kann `rbuf1` im Normalbetrieb praktisch nie mehr ueberlaufen.

**Geaenderte Dateien:** btio.c, sprachen/sictxt.c (-> 5.91).

**Am Geraet zu verifizieren:** Laengeren Datentransfer ueber BT (Datenausgabe/XMODEM oder der
40kb-BLE-Transfer-Test) durchlaufen lassen - RS232 bleibt danach normal bedienbar, kein
Datenmuell/Absturz mehr.

## Update 5.92: FIX 5.91-Ergaenzung leerte den FALSCHEN Index - Modul wirkte "komplett tot"

**Symptom (Anwender-Log, nach 5.91):** Nach 3-5 aufeinanderfolgenden BT-Classic-Verbindungs-
zyklen (verbinden, PIN eingeben, trennen, wiederholen) blieb irgendwann die PIN-Abfrage leer
(keine Sterne mehr), und ein anschliessender Werksinit-Bluetooth-Schritt fand das Modul auf
KEINER Baudrate mehr (`/PING` scheiterte komplett, alle 6 getesteten Baudraten). Sah aus wie
der bereits dokumentierte "Modul faellt komplett aus"-Hardwarefall - trat aber jetzt mehrfach
reproduzierbar nach wenigen Verbindungszyklen auf, nicht mehr zufaellig.

**Ursache (eigener Bug, Fortsetzung von 5.89/5.91):** Die 5.91-Ergaenzung liess `bt_sniff_poll()`
zwar staendig einen Index (`sniff_i`) auf dem Laufenden halten - aber das ist NICHT derselbe
Index, an dem die Ueberlauf-/Wiederfreigabe-Logik (`rbuf1_full`/`NVIC_DisableIRQ`, siehe
`UART1_IRQHandler()` und die Wiederfreigabe in `measure.c`) haengt. Diese haengt an `bxi1` - dem
Index, den `bt_command()` benutzt. `sniff_i` und `bxi1` liefen also komplett unabhaengig
nebeneinander her: `sniff_i` wurde brav aktuell gehalten, `bxi1` aber nur, wenn gerade explizit
ein `bt_command()`-Aufruf lief. Zwischen zwei BT-Verbindungszyklen (kein Kommando unterwegs,
Event-Sniff meist auch nicht aktiv) blieb `bxi1` also liegen, waehrend `rxi1` weiter durch
Boot-/Connect-/Disconnect-Ereignisse anwuchs - der Puffer lief aus `bxi1`s Sicht nach ein paar
Zyklen voll, schaltete den UART1-Empfangsinterrupt dauerhaft ab: **das Modul war nicht wirklich
tot, unsere eigene Firmware hatte sich selbst taub gemacht.**

**Fix (btio.c):** `sniff_i` als eigenstaendiger Index komplett entfernt. Event-Sniff/
`bt_sniff_poll()` benutzt jetzt denselben Index (`bxi1`) wie `bt_command()` - nur EIN
Verbraucher-Index fuer `rbuf1`, konsistent mit der Ueberlauflogik. Kein Konflikt zwischen beiden
Nutzern, da sie nie gleichzeitig laufen (einzelner Ausfuehrungsthread).

**Geaenderte Dateien:** btio.c, sprachen/sictxt.c (-> 5.92).

**Wichtig fuer die Einordnung:** Die vorherige Einschaetzung, das beobachtete "Modul-Aussetzen"
sei ein allgemeines, nicht mit den heutigen Puffer-Aenderungen zusammenhaengendes Hardware-/
Modul-Thema (siehe CLAUDE.md-Nachtrag vom 20.08.), war zu voreilig - zumindest ein erheblicher
Teil der reproduzierten Faelle heute war tatsaechlich dieser eigene Bug, nicht das Modul selbst.
Der aeltere, seit laengerem dokumentierte "Modul faellt gelegentlich aus"-Punkt (vor dem
CYSPP-Investigations-Zeitraum) bleibt als eigenstaendiges, moeglicherweise verwandtes Thema
bestehen, ist damit aber nicht abschliessend geklaert.

**Am Geraet zu verifizieren:** Mehrfach (5-10x) hintereinander BT verbinden/trennen (Classic UND
BLE) - kein Ausfall/keine "Modul tot"-Situation mehr, unabhaengig davon ob Event-Sniff dabei
aktiv war oder nicht.

## Update 5.93: Code-Review der 5.89-5.92-Umstellung - vier weitere Puffer-Weichen-Luecken behoben

Nach Abschluss von 5.92 wurde der gesamte 5.89-5.92-Diff mit dem `code-review`-Skill geprueft
(mehrere unabhaengige Review-Agenten + Verifikationspass). Ergebnis: 2 bestaetigte, 1
plausibler und 1 architektureller (zurueckgestellter) Befund. Die ersten drei sind hier behoben,
konsequent nach der in [[feedback_shared_state_review]] festgehaltenen Lehre aus 5.89-5.92:
vor dem Bauen JEDEN Verbraucher der betroffenen Variable durchgehen, nicht nur die eine gerade
bearbeitete Stelle.

**Befund 1 (bestaetigt) - Rennen in `bt_disconnect()` (btio.c):** `bt_release()` setzt
`bt_cyspp_out` zurueck auf 0, aber `connect&BT_LINK` bleibt bis zum Aufrufer (measure.c, NACH
`bt_disconnect()`) gesetzt. In diesem Fenster liest die ISR-Weiche (`UART1_IRQHandler()`,
hard.c) "Bruecke aktiv" (`connect&BT_LINK` gesetzt, `bt_cyspp_out` schon 0) und haette
Nachlauf-Bytes (Rest der `/DIS`-Antwort, spaete `@E,...`-Disconnect-Events) faelschlich nach
`rbuf` statt `rbuf1` geroutet - dort haette `mainmenu()` sie wieder als Eingabe
fehlinterpretiert (dieselbe Selbstnavigations-Bugklasse wie vor 5.89, nur ueber einen neuen Weg).
**Fix:** `bt_disconnect()` verwirft jetzt zusaetzlich `rbuf` (`bxi=rxi`, analog zum bereits
vorhandenen `bxi1=rxi1`), bevor `connect` wiederhergestellt wird - gerechtfertigt, weil eine
bewusste, sofortige Trennung ohnehin macht, dass in diesem Moment weder echte Tastatureingaben
noch echte Protokollantworten relevant sind.

**Befund 2/3 (bestaetigt) - Laird/RN4678-Erkennungspfad nicht konsistent mit der ISR-Weiche:**
`bt_command()` benutzte seit 5.89 unbedingt `rbuf1`/`bxi1`/`wait_message1()` - die ISR routet
UART1 aber nur dann nach `rbuf1`, wenn `fp.btmodem!=Laird && fp.btmodem!=Roving`. Solange
`fp.btmodem` noch 0 ist (gesamte Erkennungsphase, auch fuer Laird/RN4678) passt das noch
zusammen - sobald ein Laird- oder RN4678-Modul aber erkannt UND `fp.btmodem` dauerhaft gesetzt
ist, haetten alle spaeteren `bt_command()`-Aufrufe (z. B. `set_bt_name()`) am falschen, nie
befuellten Puffer gewartet und waeren immer per Timeout gescheitert. Zusaetzlich benutzte die
RN4678-Boot-Wartschleife in `init_bluetooth()` sowie mehrere manuelle Flush-Stellen im
Laird/RN4678-Erkennungsblock weiterhin das alte `wait_message()`/`bxi=rxi` (rbuf), obwohl
`fp.btmodem` dort noch 0 ist und die ISR bereits nach `rbuf1` routet - ein Rest der 5.89-
Migration, der in diesem (bisher nie am echten Laird/RN4678-Modul getesteten) Codepfad
uebersehen wurde. **Fix:** `bt_command()` waehlt den Puffer jetzt anhand von `fp.btmodem` -
`rbuf`/`wait_message()` nur noch fuer bereits bestaetigtes Laird/Roving, sonst (inkl. `0`/
unbekannt, also waehrend der gesamten Erkennung) `rbuf1`/`wait_message1()`, exakt wie die ISR.
Alle manuellen Flushes (`bxi=rxi`) und der direkte `wait_message()`-Aufruf im Laird/RN4678-
Erkennungsblock (btio.c, `init_bluetooth()`) wurden auf `bxi1`/`rxi1`/`wait_message1()`
umgestellt, da `fp.btmodem` dort durchgehend `0` ist, bis die Erkennung erfolgreich abschliesst.

**Befund 4 (plausibel) - Wiederfreigabe fuer `rbuf1` haette bei aktivem GSM/MQTT-Thread
blockiert bleiben koennen (measure.c):** Die `rbuf1_full`/`NVIC_EnableIRQ`-Wiederfreigabe (5.91)
stand innerhalb von `if (!osActiveThread) {...}` - das Draining von `rbuf1` ueber `bt_sniff_poll()`
(seit 5.91/5.92 unbedingt, siehe Update 5.91) laeuft aber ausserhalb dieser Bedingung. Waere
`rbuf1` waehrend eines aktiven GSM-/MQTT-Verbindungsthreads (`osActiveThread` gesetzt)
uebergelaufen, haette `bxi1` durch `bt_sniff_poll()` trotzdem `rxi1` erreicht - aber die
Wiederfreigabe-Pruefung waere nie gelaufen, der UART1-Interrupt waere dauerhaft aus geblieben
(derselbe Fehlerklasse wie 5.92, nur unter einer anderen Randbedingung ausgeloest). **Fix:** die
`rbuf1_full`-Wiederfreigabe steht jetzt direkt nach dem unbedingten `bt_sniff_poll()`-Aufruf,
also ebenfalls unbedingt - konsistent mit dem Draining, das sie ueberhaupt erst noetig macht.

**Bewusst NICHT behoben (zurueckgestellt, kein Teil dieses Updates):** der architektonische
Befund, dass die gesamte Weiche letztlich von `connect&BT_LINK` abhaengt - einem Flag, das
andernorts bereits als potenziell veraltet dokumentiert ist ("Split-Brain", siehe CLAUDE.md).
Befund 1 behebt einen konkreten, bekannten Fall dieser Klasse (bewusstes Trennen), aendert aber
nichts an der grundsaetzlichen Abhaengigkeit. Als bekanntes Risiko dokumentiert, keine akute
Aenderung noetig.

**Geaenderte Dateien:** btio.c, measure.c, sprachen/sictxt.c (-> 5.93).

**Am Geraet zu verifizieren:** normales Verbinden/Trennen (Classic + BLE) weiterhin ohne
Selbstnavigation; Laird/RN4678-Pfad ist auf diesem Board nicht real testbar (kein solches Modul
verbaut) - Aenderung ist eine reine Konsistenzkorrektur anhand der ISR-Logik, kein Verhaltens-
wechsel fuer den aktuell verwendeten IF820.

## Update 5.94: FIX F11018 auf brandneuem Board - Reboot-Verify-Budget nach Werksinit verdoppelt

**Symptom (Anwenderlog, erstes Flashen von 5.93 auf ein NEUES, unkonfiguriertes Board):**
`init_bluetooth()` erkannte das IF820 korrekt als Werksmodul ("Detection: baud scan without CTS
(factory module)"), konfigurierte es vollstaendig neu (Name, Class-of-Device, Advertising,
CYSPP-Paketierung, Just-Works-Security - ALLE Schritte 3/3b/3c/3d/3e/3f liefen, da beim
allerersten Init naturgemaess nichts schon passt), sendete `/RBT` - und danach antwortete
`/PING` trotz 4 Versuchen (mit 400 ms Wartezeit dazwischen, siehe unten) nicht mehr:
`F11018 Reboot-Verifikation fehlgeschlagen`.

**Ursache:** kein Software-Fehler in 5.93 (die dortigen Aenderungen betreffen ausschliesslich
Puffer-Routing, nicht diese Stelle) - vermutlich schlicht ein zu knappes Zeitbudget fuer DIESEN
Sonderfall. Die Retry-Schleife in `init_bluetooth()` (btio.c, Schritt 4 nach `/RBT`) ist fuer den
Normalfall ausgelegt (nur wenige Einstellungen geaendert, kurzer Reboot) - bei einem
brandneuen Modul, das beim allerersten Reboot ALLE genannten Einstellungen zum ersten Mal
dauerhaft ins Modul-Flash schreibt/uebernimmt, kann der eigentliche Neustart laenger dauern als
die bisherigen ca. 4 x (300 ms Ping-Timeout + 400 ms Pause) ≈ 2,8 s Gesamtbudget.

**Fix (btio.c):** Retry-Anzahl in der Post-`/RBT`-Verifikationsschleife von 4 auf 8 verdoppelt
(Zeilenkommentar bei der Schleife) - verdoppelt das Gesamtzeitbudget auf ca. 5,6 s, ohne die
Abfragefrequenz (400 ms) selbst zu aendern. Reine Wartezeit-Anpassung, keine Logikaenderung.

**Noch offen:** ob ein einziges Mal (dieses eine neue Board) reicht, um die Ursache sicher als
"knappes Zeitbudget" statt eines anderen, selteneren Problems zu bestaetigen, ist mit einer
einzigen Beobachtung nicht endgueltig zu sagen - falls `F11018` auf einem NEUEN Board mit dieser
Aenderung erneut auftritt, ist das ein Hinweis auf eine andere/zusaetzliche Ursache statt reiner
Zeitknappheit.

**Geaenderte Dateien:** btio.c, sprachen/sictxt.c (-> 5.94).

**Am Geraet zu verifizieren:** ein weiteres neues/werksfrisches Board erstmalig flashen und
booten lassen - Werksinit sollte jetzt auch bei einem besonders langen ersten Reboot ohne
`F11018` durchlaufen.

## Update: Modul nicht beim Pairing sichtbar - per Hardware-Massnahme behoben (2026-08-26)

**Symptom (dasselbe neue Board wie oben, nach erfolgreichem 5.94-Boot ohne F11018):** Modul
liess sich weiterhin ganz normal per RS232/UART konfigurieren und ansprechen (Werksinit,
`/PING`, `/QFV` usw. liefen einwandfrei) - erschien aber beim Bluetooth-Pairing (Classic wie
BLE) auf keinem Endgeraet. Da UART-Kommandobetrieb komplett unabhaengig vom HF-/Antennenpfad
ist, deutete das von Anfang an auf ein Problem NACH der digitalen Konfiguration (Advertising-
Ebene, Rollen-Pin oder HF-Pfad), nicht auf einen Software-/Konfigurationsfehler.

**Untersuchte Kandidaten (Diagnose per Schaltplan, ohne Platinenzugriff von hier aus):**
- `CP_ROLE` (LOW=Central, HIGH=Peripheral, laut `IF820_EZSerial_Konzept_Mapping.md` am Mainboard
  *"nicht verdrahtet"*, kein bestaetigter interner Pull-up wie bei `LP_MODE`) - potenziell
  board-abhaengig schwankender Logikpegel, der das Modul faelschlich in die Central-Rolle
  (Scannen statt Advertising) haette kippen lassen koennen. Ueber einen vom Anwender geteilten
  Schaltplanausschnitt geprueft; die zunaechst vermutete Pin-Zuordnung (`P32`) stellte sich als
  reine manuelle Markierung des Anwenders heraus, nicht als tatsaechliche Schaltungsbesonderheit
  - die Pin-Zuordnung von `CP_ROLE` auf dieser Modulvariante (`453-00171R`) bleibt offen, da die
  entsprechende Datenblatt-Pin-Funktionstabelle hier nicht renderbar war (kein PDF-Tooling in
  dieser Session).
- `VDDIO`/`3P0V`-Entkopplung (`C128`/`C58`, siehe HW_Massnahmen_Bewertung_2026-08.md) - als
  moeglicher Kandidat besprochen, aber nicht der schnellste/naheliegendste erste Check (RF-Pfad-
  Instabilitaet unter TX-Bursten waere die Wirkkette).

**Fix:** vom Anwender eigenstaendig durch eine Hardware-Massnahme direkt am Board behoben - die
genaue Massnahme wurde in dieser Session nicht im Detail mitgeteilt (nur "mit Hardware-
Aenderungen geloest, Modul laeuft jetzt"). Sollte spaeter dokumentiert werden, welche
Aenderung es konkret war (Pull-up auf `CP_ROLE`? Entkopplung ergaenzt? Antennen-/Loetstelle
korrigiert?), damit diese Board-Serie kuenftig direkt richtig bestueckt werden kann.

## Update: Umfassender End-to-End-Testlauf nach dem HW-Fix (2026-08-26) - Modul vollstaendig bestaetigt funktionsfaehig

Nach der Hardware-Korrektur (siehe oben) hat der Anwender einen erweiterten, automatisierten
Testlauf (`Doku/tools/ble_mainboard_test.py`, Modus `module-suite` - die Skriptdatei wurde
zwischen den Sessions erheblich ausgebaut: native Windows-Classic-BT-Inquiry per `ctypes`/
`BluetoothAPIs.dll`, PIN-Prompt-bewusster Smoke-Test, HTML/JSON-Suite-Report - Erweiterung liegt
noch uncommitted im Arbeitsverzeichnis) auf dem reparierten Board gefahren:

| Phase | Transport | Ergebnis | Dauer | Details |
| --- | --- | --- | ---: | --- |
| Classic Smoke | Classic | passed | 51.9 s | |
| Classic Verbindung (12 Zyklen, Haltezeiten 0-300 s) | Classic | passed | 1016.1 s | 12/12 Zyklen, PIN/Menue jedes Mal ok |
| BLE Smoke | BLE | passed | 11.7 s | |
| BLE Verbindung (12 Zyklen, Haltezeiten 0-300 s) | BLE | passed | 1063.6 s | 12/12 Zyklen, PIN/Menue jedes Mal ok |
| Flash schreiben (419430 Test-Messwerte) | - | passed | 163.1 s | |
| Classic Download 1/3 | Classic | passed | 603.6 s | 4.199.424 Byte / 4101 Bloecke, 7024 B/s, 17 Retries |
| Classic Download 2/3 | Classic | **failed** | 8.3 s | "PIN-Prompt nicht gesehen" - einmaliger Ausreisser, siehe unten |
| Classic Download 3/3 | Classic | passed | 578.4 s | 4.199.424 Byte / 4101 Bloecke, 7289 B/s, 8 Retries |
| BLE Download 1/3 | BLE | passed | 638.1 s | 4.199.424 Byte / 4101 Bloecke, 6639 B/s, 0 Retries |
| BLE Download 2/3 | BLE | passed | 687.2 s | 4.199.424 Byte / 4101 Bloecke, 6184 B/s, 0 Retries |
| BLE Download 3/3 | BLE | passed | 649.2 s | 4.199.424 Byte / 4101 Bloecke, 6537 B/s, 0 Retries |

**Gesamtergebnis der Suite:** `failed` (wegen des einen Ausreissers Classic Download 2/3), aber
10 von 11 Phasen liefen einwandfrei durch - inklusive drei vollstaendiger, echter Ymodem-
Downloads von je 4,2 MB je Transport (nicht nur der kleine 40-kB-Diagnose-Transfer-Test).

**Einordnung des einen Fehlschlags:** "Classic Download 2/3" brach nach nur 8,3 s mit "PIN-Prompt
nicht gesehen" ab - direkt zwischen zwei erfolgreichen Classic-Downloads (1/3 und 3/3 liefen
beide einwandfrei durch). Sieht nach einem einmaligen COM-Port-/Windows-SPP-Reconnect-Timing-
Problem aus (aehnlich den bereits dokumentierten Windows-Classic-Eigenheiten, siehe "Split-Brain"-
Absatz weiter oben), nicht nach einem reproduzierbaren Firmware- oder Navigationsfehler - wird
aber nicht ohne Wiederholung als endgueltig geklaert betrachtet.

**Bedeutung fuer 5.89-5.94:**
- Bestaetigt die gesamte dual-Puffer-UART1-Architektur (5.89-5.93) und das verdoppelte Reboot-
  Verify-Budget (5.94) als stabil unter echtem, wiederholtem Dauerbetrieb: 24 Connect/Disconnect-
  Zyklen (12x Classic + 12x BLE) mit Haltezeiten bis 5 Minuten, ohne einen einzigen Fall von
  Selbstnavigation, PIN-Endlosschleife oder haengengebliebenem UART1-Interrupt.
- Bestaetigt erstmals den ECHTEN Produktions-Downloadpfad (`send_vtf_file()`/Ymodem, nicht nur
  den Diagnose-Transfer-Test) Ende-zu-Ende ueber beide Transporte, inklusive einer sehr grossen
  Datenmenge (419.430 Messwerte, 4,2 MB) - die im ersten Entwurf des Download-Testmodus (siehe
  vorheriger Eintrag "ble_mainboard_test.py um BT-Classic + Cycle/Download-Modi erweitert")
  ausdrueckliche Unsicherheit ("nicht an echter Hardware verifiziert") ist damit ausgeraeumt.
- Durchsatz-Größenordnung: Classic ~7000-7300 B/s (mit vereinzelten Retries, wie unter realem
  Bluetooth-Verkehr zu erwarten), BLE ~6200-6640 B/s (durchgehend 0 Retries) - beide deutlich
  hoeher als der fruehere kleine 40-kB-Referenztransfer, da hier eine echte, große Datei
  uebertragen wurde.

**Noch offen:** die genaue Hardware-Massnahme, die das Pairing-Problem behoben hat, ist noch
nicht dokumentiert (siehe Update direkt oberhalb); der eine Classic-Download-Ausreisser sollte
bei Gelegenheit wiederholt werden, um "einmaliger Reconnect-Glitch" von "seltener aber echter
Bug" zu unterscheiden.

## Untersuchung YMODEM-Abbruch: kein Flashzeigerfehler belegt (2026-08-27)

**Korrektur eines frueheren Verdachts:** Der lange Download ist im aktuellen Modul-Suite-Lauf
erwartet. Die vor dem YMODEM-Header ausgegebene Firmwarediagnose lautet
`md_start_page=5137 md_page=5028 md_adr=500 anzmw=419430`; der Zaehlwert entspricht damit exakt
den 419430 erzeugten Test-Messwerten. Die vom Python-Empfaenger verworfenen Bytes sind dieser
Diagnosetext, nicht Flashdaten und kein YMODEM-Protokollfehler.

**Tatsaechlicher Abbruch:** Der BLE-Download lief anschliessend mit stabilen rund 6750 B/s bis
zu 2620 Bloecken beziehungsweise 2 682 880 Byte. Danach kam ein unvollstaendiger Block und die
BLE-Verbindung war bereits geschlossen (`Not connected`), sodass weder NAK noch CAN an das
Geraet gesendet werden konnten. Die folgenden BLE-Verbindungsversuche fanden die Adresse nicht
mehr. Das belegt einen Verbindungsabbruch waehrend des Transfers, aber keinen Fehler in der
Flashbereichsberechnung oder der YMODEM-Exportschleife.

**Empfaengerkorrektur:** Fuehrende Nicht-YMODEM-Bytes werden im Python-Testtool seitdem bis zum
naechsten `SOH`/`STX` ohne NAK und ohne Verbrauch des Block-Retrybudgets verworfen. Echte
Blockfehler behalten das bisherige NAK-/Retryverhalten; bei einem lokalen Abbruch sendet das Tool
`CAN CAN CAN`, sofern die Verbindung noch besteht.

**Noch zu untersuchen:** Ursache des BLE-Disconnects nach etwa sieben Minuten unter laufendem
Transfer. Die Firmware empfängt pro Block ein ACK; `UART1_IRQHandler()` setzt dabei `bt_time`
zurueck. Der 6-Minuten-Inaktivitaetstimeout erklaert den Abbruch daher nicht unmittelbar.

## Testlauf 2026-08-26: BLE-Datenkanal per Testsuite belegt + Antwort an die App-Seite

**Kein Versionssprung** - reiner Test-/Doku-Eintrag.

**Testlauf:** `ble_mainboard_test.py --mode module-suite`, Board `26SC9993`, Firmware 5.93.
Report: `Doku/tools/Testreports/mainboard-module-suite-2026-08-26_11-57-14.json` (+ `.html`).

| Phase | Transport | Ergebnis | Messwerte |
|---|---|---|---|
| Classic Smoke | classic | passed | Connect 47,2 s (COM-Port-Aufbau), Banner + PIN + Menue ok |
| Classic Verbindung | classic | passed | 12/12 Zyklen, Haltezeiten 0...300 s, Connect 45-117 ms |
| BLE Smoke | ble | passed | Connect 1383 ms, GATT 2 ms, **Subscribe 39 ms**, PIN-Prompt + Menue ok, 8 s gehalten ohne Disconnect |
| BLE Verbindung | ble | passed | **12/12 Zyklen**, Haltezeiten 0...**300 s**, Connect 3,1-6,1 s, Disconnect 126-133 ms |
| Flash schreiben | ble | passed | 419430 Messwerte, 163 s |
| Classic Download 1/3 | classic | passed | 4 199 424 B, 598 s, **7024 B/s**, 17 Retries |
| Classic Download 2/3 | classic | **failed** | Abbruch nach 8,3 s: "PIN-Prompt nicht gesehen" - siehe unten |
| Classic Download 3/3 | classic | passed | 4 199 424 B, 576 s, **7289 B/s**, 8 Retries |
| BLE Download 1-3 | ble | passed | je 4 199 424 B, 632/679/642 s, **6639/6184/6537 B/s**, **Retries 0/0/0** |

**Kernaussage:** Der BLE-CYSPP-Datenkanal ist damit nicht nur "einmal beobachtet funktionierend"
(Update 5.87 ff.), sondern ueber 12 Verbindungszyklen und 3 x 4,2 MB Nutzdaten belegt - ueber BLE
sogar fehlerfreier als ueber Classic SPP (0 statt 8-17 Ymodem-Retries). Der von der App-Seite in
`ble-retest-1-negative.md` gemeldete Fehler ("subscribe ...ca102 ok -> sofort Disconnect") ist
damit abschliessend widerlegt.

**Der einzige Fehlschlag (`Classic Download 2/3`) ist Classic-only und noch offen:** der Versuch
startete 9 s nach dem Ende eines 10-minuetigen 4,2-MB-Downloads und sah keinen PIN-Prompt; der
Wiederholungsversuch 9 s spaeter lief vollstaendig durch. Verdacht: Wiederverbinden zu kurz nach
einer langen Session (auf Classic-Seite zusaetzlich der Windows-COM-Port-Neuaufbau). Nicht
weiter untersucht - als Punkt notiert, nicht als Firmware-Bug bestaetigt.

**Nebenbefund im Testskript (kein Firmware-Problem):** In der BLE-Smoke-Phase steht
`unexpected_disconnect: true`, obwohl `disconnect_reason: hold_time_elapsed_still_connected` und
`result: passed` gemeldet werden. Ursache: der Bleak-`disconnected_callback` feuert auch bei
unserem eigenen, gewollten `client.disconnect()` im `finally`-Block, also NACH dem Setzen von
`result`. Reines Reporting-Artefakt in `ble_mainboard_test.py`; das Feld ist in dieser Phase
nicht aussagekraeftig. Sollte irgendwann bereinigt werden (Flag erst nach dem gewollten Trennen
ignorieren), aendert aber nichts am Ergebnis.

**Neues Dokument: `Doku/ble-app-integration-freigabe.md`** - Antwort/Freigabe an die App-Seite.
Enthaelt: (a) den Nachweis anhand der Zahlen oben, (b) die Richtigstellung zu deren Frage 4
(der CYSPP-Pin muss hochohmig sein, nicht aktiv LOW - ein gemessenes HIGH beweist nichts),
(c) eine vollstaendige Integrationsliste mit acht Punkten, die die App einhalten muss:
nur `...ca102` (notify + writeWithoutResponse), erst nach `PIN = ` senden (Puffer-Flush),
PIN = 2 erste + 4 letzte Ziffern der Seriennummer, nur Ziffern ohne CR/LF, Textkodierung
ISO-8859-1 statt UTF-8, Notify-Reassemblierung (20-Byte-Paketierung), Bursts unter 250 B und
Fluss ueber Geraeteantworten takten, keine Binaerdaten (globale Hotkeys), Connect-Timeout >= 15 s,
Supervision-Timeout >= 5 s selbst anfordern (Firmware setzt PPCP nicht), kein `stop_notify()`
vor dem Trennen, Reconnect-Pause, 6-Minuten-Inaktivitaets-Trennung, stille Antwortpausen bei
GSM/GPS-UART-Uebernahme. Zusaetzlich die Ymodem-Parameter fuer den Datenexport.

## Update 5.95: Diagnose + Sicherheitsnetz fuer "leere Flashseiten"-Export (Root Cause weiter offen)

**Ausgangspunkt:** siehe "Offener Firmwarefehler: Messdatenexport kann leere Flashseiten bis zum
Ringpufferende senden (2026-08-27)" weiter oben. Board 269992 reproduzierte den Fehler mehrfach
(3x Loeschen+Schreiben+Export, davon 1x mit Power-Cycle), Board 269990 nicht.

**Root-Cause-Jagd (chronologisch, alle Theorien am Ende WIDERLEGT bzw. nicht abschliessend
bestaetigt):**
1. *Fehlende Batterie auf 269992* (269990 hat eine, 269992 hatte urspruenglich keine) - passt
   zur `md_pg_adr`/GPREG4-Mechanik aus dem `vario245`-Incident (`flash.c` Zeile ~423: bei
   fehlgeschlagenem Kennung-Read wird `fp.md_start_page` aus der battery-backed GPREG-Kopie
   rekonstruiert - ohne Batterie ueberlebt das keinen Stromausfall). **Widerlegt:** Batterie
   nachgeruestet, Fehler blieb identisch reproduzierbar (3x Loeschen+Schreiben+Export, 1x mit
   Power-Cycle).
2. *Reiner Code-Bug unabhaengig vom Zustand* (Header-Laenge `anzwerte` vs. tatsaechliche
   Schleifenbegrenzung `fp.md_start_page`/`fp.md_page` laufen auseinander) - passte zur
   deterministischen Reproduktion aus (1). **Nicht bestaetigt:** `sicom.c`/`xmodem.c`/`flash.c`/
   `libtool.c` (inkl. `send_vtf_file()`, `messdaten()`, `md_simulation()`, CRC-Routinen) sind seit
   Firmware 5.55 (Commit `caab3d2`) funktional UNVERAENDERT - der grosse `libtool.c`-Diff bestand
   nachweislich nur aus Umlaut-Encoding-Rauschen in Kommentaren, keine Logikaenderung. Ein reiner
   Code-Bug haette dann auch auf 5.55 auftreten muessen.
3. **Tatsaechlicher Befund:** Zurueckflashen auf 5.55 behob den Fehler auf 269992 - ABER erneutes
   Zurueckflashen auf 5.94 behob ihn ebenfalls. Der Fehler ist also weder an eine Firmware-Version
   noch an eine deterministische Code-Logik gebunden, sondern an einen **persistenten Zustand**
   (vermutlich `fp.md_start_page`/`md_pg_adr` bzw. der Parameterblock-Kennung-Abgleich in
   `InitParameter()`), der durch den Flash-Vorgang selbst (Neustart mit vermutlicher Kennung-/
   Versions-Neuinitialisierung) zuruckgesetzt wird - unabhaengig davon, welche Firmware-Version
   geflasht wird. **Die eigentliche Ursache, WARUM `fp.md_start_page` waehrend des normalen
   Betriebs (ohne Neuflashen) von `fp.md_page` abweichen kann, ist damit weiterhin nicht
   gefunden** - jeder bisherige Reproduktionsversuch wurde durch das anschliessende Neuflashen
   (zum Testen einer Theorie) versehentlich "repariert", bevor die Zeigerwerte abgelesen werden
   konnten.

**Was diese Version aendert (zwei unabhaengige, bewusst kleine Aenderungen in `send_vtf_file()`/
`messdaten()`, `sicom.c`):**

1. **Diagnose-Ausgabe vor jedem Export:** `md_start_page`, `md_page`, `md_adr` und `anzmw` werden
   jetzt direkt vor dem Start eines Ymodem-Exports auf das Terminal geschrieben. Reine Anzeige,
   keine Verhaltensaenderung. Zweck: sollte der Fehler erneut auftreten, OHNE dass zwischendurch
   neu geflasht wird, zeigt diese Zeile die tatsaechlichen (mutmasslich auseinanderlaufenden)
   Zeigerwerte - die bisher fehlende Evidenz fuer die eigentliche Root Cause.
2. **Sicherheits-Obergrenze in der Export-Schleife:** Die Seitenschleife in `send_vtf_file()` lief
   bisher ausschliesslich, bis `seite==fp.md_page` erreicht wird - bei einem falschen/veralteten
   `fp.md_start_page` konnte das den gesamten Ringpuffer umlaufen und dabei geloeschte (`0xFF`)
   Flashseiten senden. Jetzt bricht die Schleife zusaetzlich hart ab, sobald mehr als
   `anzwerte/MD_PER_PG + 2` Seiten durchlaufen wurden (Sicherheitsmarge fuer Rundungseffekte),
   unabhaengig davon, ob `seite` jemals `fp.md_page` erreicht. Der Export schliesst dann trotzdem
   sauber mit `ymodem_close()` ab, statt bis zu einem Empfaenger-Timeout/-Abbruch (`F13010`)
   weiterzulaufen.

**Bewusst NICHT geaendert:** die eigentliche Ursache der Zeiger-Divergenz wird mit dieser Version
nicht behoben, weil sie noch nicht bekannt ist - beide Aenderungen sind Diagnose- bzw.
Schutzmassnahmen, kein Fix der Wurzelursache.

**Geaenderte Dateien:** sicom.c, sprachen/sictxt.c (-> 5.95).

**Naechster Schritt, sobald der Fehler wieder auftritt:** VOR jedem weiteren Neuflashen die
Diagnosezeile (`md_start_page=... md_page=... md_adr=... anzmw=...`) direkt vor dem fehlerhaften
Export ablesen und hier dokumentieren - das ist die fehlende Evidenz, um die eigentliche
Root Cause endlich einzugrenzen.

## Update 5.96: BEWEIS gefunden (Board 269990) - md_start_page ausserhalb des Flash-Bereichs + Bounds-Check

**Board 269990 (Serial 26SC9992), Firmware 5.94** zeigte dasselbe Symptom ("Scheisse beim
Messdaten ausgeben"). Diesmal gelang der Beweis OHNE Neuflashen, ueber bereits vorhandene,
rein lesende Diagnosewege in 5.94 (kein Risiko, den Fehler durch die Pruefung selbst zu
verdecken):

- Hauptmenue -> 1: `Anzahl Messwerte = 3507` - unauffaellig, plausibel.
- Funkmodems -> 2 -> Ctrl-G -> 5 (`get_mqtt_ind()`, alle Felder nur mit Enter durchgeklickt,
  NICHTS veraendert): `MD_start: 30913` - reproduzierbar identisch bei zweimaliger Abfrage.
- Testmenue -> 2 (Flash Speicher, Abfrage NICHT bestaetigt - waere Datenloeschung!): Ausgabe
  "4 MB Flash Speicher installiert".

**Der Beweis:** Fuer einen 4-MB-Flash-Chip gilt laut `flash.c` (`InitSPIFlash()`, Case `0x27`):
`maxpage=8191` - also sind NUR die Seiten 0...8191 real vorhanden. `fp.md_start_page=30913`
liegt fast 4x ausserhalb dieses Bereichs. Das ist keine leichte Abweichung, sondern eindeutig
und beweisbar eine ungueltige, korrupte Zeigerposition.

**Warum das nicht sofort als Absturz auffaellt:** Der vorhandene Ringpuffer-Ueberlauf-Schutz
(`if (seite==PROTOCOLPAGE) seite=MEASUREPAGE;` in `send_vtf_file()`/`put_ascii_data()`) prueft
nur auf EXAKTEN Treffer beim Hochzaehlen - ein Zeiger, der bereits weit VOR dem ersten Zaehl-
schritt ausserhalb liegt, trifft diese Grenze nie exakt und laeuft stattdessen sehr lange durch
ungueltige Seitennummern (in `put_ascii_data()` beobachtet als scheinbares "Einfrieren" - tatsaech-
lich vermutlich kein Hardware-Hang, siehe unten, sondern ein sehr langer, aber endlicher Marsch
durch ungueltige Adressen).

**Nachtrag zum vermuteten "Einfrieren":** Ein Reconnect des RS232-Terminals (ohne Reflash, ohne
Neustart - kein Boot-Banner beim Reconnect sichtbar) stellte die Verbindung wieder her, und
`MD_start` las sich danach identisch (`30913`) aus. Das Geraet lief also vermutlich die ganze
Zeit weiter - das "Einfrieren" war wahrscheinlich ein Terminal-/COM-Port-seitiges Problem
(bereits an anderer Stelle in diesem Dokument als bekannte Windows-COM-Eigenart vermerkt),
kein echter Firmware-Hang. Bleibt als Nebenbefund, nicht abschliessend geklaert.

**Root Cause der Korruption selbst: weiterhin NICHT gefunden.** Wir wissen jetzt zweifelsfrei
DASS der Zeiger korrupt wird und WIE das sich auswirkt - aber nicht WARUM/WODURCH `md_start_page`
(und wahrscheinlich `md_page`) auf einen Wert jenseits des gueltigen Flash-Bereichs gelangt.

**Fix (flash.c, `InitParameter()`):** Nach dem Laden des Parameterblocks (egal ob aus externem
Flash oder aus der LPC-internen Kopie via GPREG-Fallback) wird jetzt geprueft, ob `fp.md_page`,
`fp.md_start_page` oder `fp.md_adr` ausserhalb des durch `maxpage`/`PROTOCOLPAGE` tatsaechlich
gueltigen Bereichs liegen. Falls ja: neuer Diagnose-Code **F16003** ("Messdatenzeiger ausserhalb
des installierten Flash-Bereichs") wird protokolliert, und die Zeiger werden auf einen sicheren
Startwert (`MEASUREPAGE`, leerer Puffer) zurueckgesetzt - inklusive der GPREG-Kopien
(`MQTT_send`, `MQTT_index`, `md_pg_adr`), damit der Reset konsistent bleibt und nicht durch den
naechsten Kennung-Lesefehler wieder rueckgaengig gemacht wird.

Das ist eine Absicherung GEGEN die Auswirkung der Korruption (verhindert, dass ein bereits
kaputter Zeiger je wieder benutzt wird), aber noch nicht der Fix FUER die Korruption selbst -
die Ursache dafuer bleibt offen. Ergaenzt (nicht ersetzt) den in 5.95 eingebauten Sicherheitsnetz
in der Export-Schleife.

**Geaenderte Dateien:** flash.c, dtc_codes.h, dtc_text.h, Doku/Diagnose-Codes.csv,
sprachen/sictxt.c (-> 5.96).

**Am Geraet zu verifizieren:** 5.96 auf Board 269990 flashen (Achtung: der Reflash selbst
setzt den kaputten Zustand vermutlich zurueck, siehe fruehere Beobachtung auf Board 269992 -
das ist also KEIN Beweis, dass der Bounds-Check gegriffen hat). Der eigentliche Test des
Bounds-Checks braucht ein Board, auf dem die Korruption NACH dem Flashen von 5.96 erneut
auftritt (ohne zwischenzeitliches Neuflashen) - dann sollte F16003 im Protokoll erscheinen
und `MD_start`/`Anzahl Messwerte` nach dem naechsten Boot wieder einen sauberen, kleinen
Wert zeigen, statt die Korruption unveraendert durchzureichen.

## Update 5.97: Fix ueberarbeitet (delete_data() statt Handarbeit) + Root-Cause-Hypothese

**Ueberarbeitung des 5.96-Fixes:** Auf Nachfrage geprueft, ob noch andere Zaehler/Zeiger beim
Reset mit beruecksichtigt werden muessen. Ergebnis:
- `MQTT_index` darf NICHT mit zurueckgesetzt werden - das bestehende Reset-Muster im Code
  (`fp.md_page=MEASUREPAGE; delete_data();`, siehe mqtt.c vor einer Firmware-Programmierung)
  laesst `MQTT_index` bewusst unangetastet, da es ein monoton steigender Cloud-Sendezaehler
  zur Deduplizierung ist, kein Ringpuffer-Zeiger. Der 5.96-Fix hatte ihn faelschlich auf 0
  gesetzt - jetzt entfernt, stattdessen `delete_data()` direkt aufgerufen (gleiches, bereits
  etabliertes Reset-Muster wie im Rest des Codes).
- Physische Flash-Seite wird jetzt zusaetzlich explizit geleert (`flash_erase(fp.md_page,1)`)
  direkt im Fix - `InitParameter()` liest unmittelbar danach ungefragt den Seiteninhalt nach
  `vbuf` (Zeile ~464); ohne expliziten Erase haette dort sonst alter Seiteninhalt (von der
  vorherigen Nutzung dieser Seitennummer) geladen werden koennen. Der bestehende Boot-Erase in
  main.c (Zeile ~121) deckt den Normalfall zwar meistens ab, wird aber bei SLEEP_RES/FIRM_UP_RES
  uebersprungen - der Fix ist jetzt eigenstaendig korrekt, unabhaengig vom Reset-Grund.

**Root-Cause-Hypothese (NEU, noch nicht verifiziert):** `flash_wbuf1()` (flash.c) schreibt den
kompletten `fp`-Parameterblock beim Notfall-Speichern (Power-Loss-ISR, `EINT0_IRQHandler`) NICHT
atomar, sondern seitenweise in einer Schleife (`maxbyte`=528 Byte je Seite, `sizeof(fp)` ist
deutlich groesser -> mehrere Erase+Programm-Zyklen von je mehreren ms). Verliert das Geraet
waehrend dieser laufenden Mehrfach-Schreibsequenz tatsaechlich die Spannung (das Notfall-Save
laeuft ja bereits als Reaktion auf einen erkannten Spannungsausfall - ein Wettlauf gegen die
Restenergie), kann das genau die Seite treffen, in der `md_start_page`/`md_page`/`md_adr` liegen -
mit undefiniertem Ergebnis (bei einem unterbrochenen Flash-Erase/Programm-Zyklus sind die
betroffenen Zellen typischerweise weder zuverlaessig alt noch neu, sondern effektiv zufaellig -
passt zu einem Wert wie `30913`, der weder ein sinnvoller alter noch neuer Zeigerstand ist).
Selbe Fehlerklasse wie der vario245-Incident (Zustand haengt davon ab, WIE das Geraet abgeschaltet
wird), aber ein anderer konkreter Mechanismus (Torn Write waehrend Notfall-Save, nicht die
GPREG-Fallback-Divergenz).

**Analyseplan fuer diese Hypothese:** siehe `Doku/Analyseplan_Messdatenzeiger-Korruption.md`.

**Geaenderte Dateien:** flash.c, sprachen/sictxt.c (-> 5.97).

## Update 5.98: FIX Diagnose-Zeile (5.95) stoerte den echten Ymodem-Export - entfernt

**Verifikation am Geraet (Board 269990, 5.97):** Die 5.96/5.97-Zeigerkorrektur wurde live bestaetigt
- nach Boot erschien `F16003 ... 30913` im Protokoll, und `Anzahl Messwerte`/`MD_start` zeigten
danach sauber `0`. Ein anschliessender ECHTER Exportversuch mit sinnvollen Werten
(`md_start_page=0 md_page=23 md_adr=380 anzmw=1234`, Ymodem-Header korrekt `VTF17460` =
`1024+2048+2048+10*1234`) zeigte aber ein NEUES Problem: Viagraph (das echte Produktionswerkzeug,
per RS232/COM3) blieb beim Datenexport dauerhaft bei "0 kB" haengen - keinerlei Fortschritt,
obwohl dieselbe Aktion frueher zuverlaessig funktioniert hat.

**Ursache gefunden (Anwender-Beobachtung):** Die in 5.95 eingebaute Diagnose-Zeile
(`md_start_page=... md_page=... md_adr=... anzmw=...`) wurde bisher IMMER unmittelbar VOR dem
Start des echten Ymodem-Transfers auf die Schnittstelle geschrieben - also genau an der Stelle,
an der ein strenger Ymodem-Client (wie Viagraph) das erste Byte bereits als `SOH` (Blockstart)
erwartet. Die eingestreute Klartextzeile hat den Protokollparser vermutlich verwirrt/blockiert -
ein einfaches Terminal oder das tolerante Python-Testtool haben das ueberlebt bzw. teilweise
kompensiert, ein strikter Produktionsclient offenbar nicht. Damit war die 5.95-Diagnosehilfe
selbst die Ursache des in dieser Sitzung neu beobachteten Viagraph-Haengers - kein weiterer
Firmware-Bug im eigentlichen Exportpfad.

**Fix (sicom.c):** Diagnose-Zeile aus dem `c=='C'`-Zweig in `messdaten()` wieder entfernt.
`send_vtf_file()` startet jetzt wieder unmittelbar, ohne vorgeschalteten Klartext.

**Geaenderte Dateien:** sicom.c, sprachen/sictxt.c (-> 5.98).

**Am Geraet zu verifizieren:** Viagraph-Download auf Board 269990 erneut versuchen - sollte jetzt
wieder normal Fortschritt zeigen statt bei 0 kB zu haengen.

## Update 5.99: FIX zwei weitere ungeschuetzte Feldzugriffe - Korruption ist NICHT auf md_page begrenzt

**Neuer Befund (Board 269990):** Hauptmenue -> 4 (Einstellungen) fuehrte zu endloser Garbage-
Ausgabe (Flut von `ÿ`/0xFF-Zeichen ohne Ende). Ursache: die Menueanzeige selbst liest
`T_brsel[fp.hoff][0]` ([sicom.c:131](sicom.c)) OHNE jede Bereichspruefung - ein korrupter,
zu grosser `fp.hoff`-Wert (Array hat nur 3 Eintraege) liest weit ausserhalb des Arrays und
gibt den dort gefundenen Speicherinhalt so lange aus, bis zufaellig eine Null-Byte gefunden
wird (kann sehr lange dauern -> "endlose" Ausgabe).

**Damit ist bewiesen:** die Korruption auf diesem Board betrifft NICHT nur `md_page`/
`md_start_page`/`md_adr` - mindestens auch `fp.hoff` (Anzeigeoptimierung) und vermutlich
`fp.sprache` (siehe vorheriger Verdacht, noch nicht mit dem defekten Board direkt bestaetigt,
da der unklammerte Lesezugriff selbst schon dieses Menue unbenutzbar machte). Alle drei Felder
liegen im selben Bereich des `FlashSavedParameter`-Structs, nahe beieinander (`md_start_page`/
`md_page`/`md_adr` bei Byte-Offset ~kurz vor `sprache`, `hoff` etwas weiter dahinter) - staerkt
die Hypothese einer REGIONALEN Korruption (torn write ODER Pufferueberlauf aus den davor
liegenden Schaltergruppen-Arrays `swno`/`swexp`/`swport`/`nosw`, noch nicht abschliessend
untersucht) statt eines auf `md_page` beschraenkten Einzelfalls.

**Praktisches Problem:** Der unklammerte `fp.hoff`-Zugriff blockierte den Zugang zum
"Parameter Xmodem up-/download" (`Parameter_transfer()`, erreichbar nur ueber genau dieses
Einstellungen-Menue) - ohne Fix war also nicht einmal mehr moeglich, den rohen Parameterblock
zwecks weiterer Analyse herunterzuladen.

**Fix (sicom.c, sio.c):** dieselbe Klammerung wie bereits in `sprachauswahl()` (sio.c) jetzt
auch an den beiden anderen bekannten ungeschuetzten Stellen ergaenzt:
- `sicom.c` Zeile ~131 (`parametermenue()`): `fp.hoff` auf `0` geklammert, wenn `>2`
  (T_brsel hat 3 Eintraege), bevor `T_brsel[fp.hoff]` gelesen wird.
- `sicom.c` Zeile ~259 (`werkeinstellung()`): `fp.sprache` auf `0` geklammert, wenn
  `>ANZSPRACHEN-1`, bevor `T_spritm[fp.sprache]` gelesen wird.
- `sio.c` `ja()`: dieselbe Klammerung fuer `fp.sprache` vor dem Vergleich mit
  `T_ja[fp.sprache]`/`T_nein[fp.sprache]` ergaenzt (erklaert das fruehere "j funktioniert
  nicht"-Symptom).

**Bewusst NICHT geaendert:** dies sind weiterhin gezielte Einzel-Patches an bekannt
unsicheren Lesestellen, kein systematischer Schutz. Es koennen noch weitere, bisher nicht
gefundene ungeschuetzte Zugriffe auf andere Felder in diesem Struct-Bereich existieren - siehe
Analyseplan (`Doku/Analyseplan_Messdatenzeiger-Korruption.md`) fuer die geplante umfassendere
Loesung (CRC/Bereichspruefung ueber den gesamten Parameterblock).

**Geaenderte Dateien:** sicom.c, sio.c, sprachen/sictxt.c (-> 5.99).

**Am Geraet zu verifizieren:** Hauptmenue -> 4 sollte jetzt ohne Garbage-Flut die
"Einstellungen:"-Liste zeigen; danach `D` druecken und einen Parameterblock-Download
per XMODEM-1K/CRC versuchen (siehe Analyseplan), um die Korruption erstmals direkt als
Hex-Dump zu untersuchen.

## Update (kein Versionssprung): Rohen Parameterblock analysiert - Korruption per Hex-Dump bewiesen

**Board 269990:** Nach dem 5.99-Fix war das Einstellungen-Menue wieder benutzbar. Ueber
`Parameter_transfer()` (Hauptmenue -> 4 -> `D`, XMODEM-1K/CRC-Empfang am PC) wurde der rohe
Parameterblock zweimal heruntergeladen: einmal VOR und einmal NACH einer vollstaendigen
Werksinitialisierung (Testmenue -> Ctrl-W -> 5 -> `y`, `InitParameter(1)`).

**Vorher (Hex-Dump, Byte-Offsets manuell aus `FlashSavedParameter` in `hard.h` berechnet):**
- `md_start_page`/`md_page`/`md_adr` (Offset ~710-715): `49/49/0` - zu diesem Zeitpunkt bereits
  saniert durch den 5.96/5.97-Bounds-Check, also nicht mehr korrupt.
- `dmode` (Offset ~720): `0x10` (16) - unplausibel, Feld ist dokumentiert als 0/1.
- **`fp.sprache` (Offset 721): `0x64` (100)** - eindeutig korrupt (gueltiger Bereich nur 0-2).
  Erster direkter Byte-Beweis, nicht nur aus Symptomen abgeleitet.
- Ab Offset ~1740 ein langer Lauf `0xFF` (unbeschriebener/geloeschter Flash-Zustand) genau im
  Bereich der E-Mail/APN/Server-Konfigurationsfelder.

**Nachher (nach `InitParameter(1)`/`werkparameter()`), an denselben Byte-Offsets:**
- `dmode` = `0x00` - passt exakt zu `fp.dmode=0;` in `werkparameter()`.
- `fp.sprache` = `0x00` - passt exakt zu `fp.sprache=Def_sprache;` (=0, Deutsch).
- `fp.hoff` (Offset ~1738, aus der Struct-Reihenfolge hergeleitet) = `0x01` - passt EXAKT zu
  `fp.hoff=1;` in `werkparameter()` - bestaetigt zugleich, dass die manuell berechnete
  Offset-Kette bis dorthin korrekt war.
- `hell[0..3]` = `100,100,100,100` (einheitlich, passt zu `Def_hell`), `farben`=2 (`Def_farben`).

**Schlussfolgerung:** Die volle Werksinitialisierung hat die Korruption in allen bisher
gefundenen Feldern (`md_page`-Familie, `dmode`, `sprache`, `hoff`) nachweislich beseitigt.
Das stuetzt (ohne es endgueltig zu beweisen, da ein Werksinit jede der bisherigen Hypothesen
gleichermassen "uebertuenchen" wuerde) die neue, in der Diskussion aufgekommene dritte
Hypothese: das `FlashSavedParameter`-Struct ist ueber viele Firmwareversionen gewachsen
(BT/GSM/MQTT/GPS/viaspeedcam-Felder kamen sukzessive dazu) - ein Parameterblock, der von
einer AELTEREN Firmware-Version mit kleinerem/anders sortiertem Struct zuletzt vollstaendig
initialisiert wurde und seither nur per Firmware-Update (nie per vollem Werksinit) weiter-
gepflegt wurde, wuerde genau so ein Bild ergeben: manche Felder korrekt, manche korrupt/
zufaellig, manche schlicht nie beschrieben (`0xFF`).

**Naechster sinnvoller Schritt (Konsens aus der Diskussion):** kein weiteres Einzelfeld-Patchen
mehr, sondern eine generelle Parameterblock-Integritaetspruefung (CRC-16 ueber den gesamten
`fp`-Block, gespeichert und bei jedem Laden verifiziert, Fehlerfall gleichrangig zum
bestehenden `Kennung`/`pKennung`-Mismatch behandelt -> loest automatisch denselben
`werkparameter()`/`default_parameter()`-Neuaufbau aus). Neuer Diagnose-Code vorgeschlagen:
`F16004 Parameterblock-Pruefsummenfehler` (breiter als das bestehende `F16003`, das nur den
Einzelfall "Messdatenzeiger ausserhalb des Bereichs" abdeckt). Noch NICHT umgesetzt - siehe
`Doku/Analyseplan_Messdatenzeiger-Korruption.md` (ueberarbeitet) fuer Umfang und geplantes
Vorgehen; bewusst als groesserer, sorgfaeltig zu planender Schritt zurueckgestellt, nicht als
schnelle Einzelaenderung.

## Update (kein Versionssprung): Speicherplatz-Pruefung fuer A/B-Doppelpufferung des Parameterblocks

**Frage:** Reicht der verfuegbare Flash-Speicherplatz fuer eine A/B-Doppelpufferung (Ping-Pong
mit Sequenznummer) des Parameterblocks, als robusteste Loesung gegen Torn Writes (siehe
Analyseplan, Abschnitt 3)? Ressourcen sind begrenzt, daher vor einer Design-Entscheidung
gegengeprueft.

**Ergebnis: Ja, ohne jede Einschraenkung der Messdaten-Kapazitaet.** Das bestehende Speicher-
layout (`hard.h`) reserviert bereits einen ungenutzten 5-kB-Puffer explizit fuer genau diesen
Zweck:

```c
#define PARAMBLOCKS   2   // Parameterblock = 2x1k = 2048 Byte (entspricht dem gezogenen Hex-Dump)
#define FREEBLOCKS    5   // "5k zwischen Protokoll und Parametern frei ... z. B. fuer Parameter Upload"
#define PROTBLOCKS    2   // Protokoll = 2x1k
```

Speicherlayout (von niedriger zu hoher Adresse): `[Messdaten: 0..PROTOCOLPAGE] [Protokoll: 2k]
[frei/reserviert: 5k] [Parameter: 2k] [Chip-Ende]`. Eine zweite Parameterblock-Kopie braucht nur
2 weitere 1k-Bloecke - passt bequem in die bereits reservierten 5k (3 Bloecke blieben noch frei),
OHNE `PROTOCOLPAGE` zu verschieben - die Messdaten-Ringpuffer-Kapazitaet ist davon vollstaendig
unberuehrt.

**Groessenordnung gegenueber der Gesamtkapazitaet:** selbst auf dem kleinsten unterstuetzten
Flash-Chip (512 kB, `maxpage=2047`) macht Protokoll+frei+Parameter zusammen nur ca. 9 kB aus
(<2 % der Gesamtkapazitaet) - auf dem in den aktuellen Boards verbauten 4-MB-Chip ist es
verschwindend gering. Eine Verdopplung des Parameterblocks ist auf JEDER unterstuetzten
Chip-Variante ohne spuerbaren Kapazitaetsverlust moeglich.

**Konsequenz fuer den Analyseplan:** die A/B-Doppelpufferung (bisher als "aufwendigste Option"
eingestuft) ist ressourcenseitig uneingeschraenkt machbar - der Aufwand liegt ausschliesslich
im Software-Design (Sequenznummer, atomarer "welcher Slot ist aktuell"-Marker, Anpassung aller
drei Schreibstellen), nicht im verfuegbaren Speicherplatz.

## Update 5.101 (Branch `connection-pin`): CONNECTION-Pin verdrahtet + Diagnose-Monitor erweitert

**⚠ WICHTIG - 5.101 ist HARDWARE-ABHAENGIG, kein normaler Mainline-Stand:** Diese Version (und
alle folgenden Versionen auf dem Branch `connection-pin`) setzen die in diesem Eintrag
beschriebene Umverdrahtung voraus (IF820 Pin 33 auf IC54/IC36-Pad IO5, GND-Bahn dafuer
aufgetrennt). Auf einem UNVERAENDERTEN Board (IO5 noch auf GND) liefert `bt_cyspp_monitor()`s
neue `CONNECTION bit5`-Zeile lediglich einen bedeutungslosen, konstanten Wert (Pin liegt weiter
fest auf GND) - kein Fehler, aber keine verwertbare Information. `communication_change()`/
`BT_LINK` sind in 5.101 noch unveraendert (siehe Stufe A/B unten), daher ist 5.101 auf einem
unveraenderten Board funktional identisch zu 5.99 - **nicht** verwechseln mit dem Hauptbranch
`LTE-Update`, der bei 5.99 bleibt, bis dieser Branch (falls erfolgreich) zurueckgemerged wird.

**Anlass:** Die automatisierten Connect/Disconnect-Tests (`ble_mainboard_test.py`) sind
gelegentlich fehlerhaft, ohne bekannten Grund. Verdacht: die Doppelrolle von IC54 Bit7
(CYSPP-Steuerausgang UND einzige Verbindungserkennung) macht die Erkennung angreifbar - siehe
`Doku/IF820_Pin_Referenz.md`, Abschnitt 2, und `HW_Massnahmen_Bewertung_2026-08.md`, Maßnahme 2.
Plan (bereits laenger dokumentiert, bisher zurueckgestellt): den bislang unverdrahteten
`CONNECTION`-Pin (IF820 Pin 33, P27/CONN_IND) als eigenen, dedizierten Statuseingang nutzen und
damit Steuerung (CYSPP) und Statuserkennung entkoppeln.

**Hardware (durch Anwender umgesetzt):** IF820 Pin 33 (`CONNECTION`) auf das bisher fest auf GND
liegende Pad `IO5` (Pad 10) des PCA9554-I2C-Expanders (`IC54`/`IC36`) verdrahtet - die GND-
Verbindung zu diesem Pad wurde dafuer aufgetrennt. Bit 5 des Expander-Eingaberegisters ist damit
frei fuer diesen neuen Zweck; im Code war das bereits vorab bestaetigt (`MQTT_LINK (1<<5)` ist ein
reines Software-Flag, wird nie aus dem echten IC54-Eingaberegister gelesen - kein Konflikt).

**Firmware (Stufe A - reine Diagnose, noch OHNE Aenderung an der Produktionslogik):**
`bt_cyspp_monitor()` (btio.c, Testmenue -> 8 -> ... CYSPP-Monitor) liest jetzt zusaetzlich Bit 5
und zeigt beide Signale unabhaengig voneinander live an, sobald sich eines aendert:
```
CYSPP bit7      = HIGH (idle / not connected) / LOW (connected / data mode)
CONNECTION bit5 = HIGH (idle / not ready)     / LOW (data pipe fully established)
```
`communication_change()`/`BT_LINK`-Erkennung selbst ist UNVERAENDERT - dieser Schritt liefert
nur Beobachtungsdaten, aendert nichts am tatsaechlichen Geraeteverhalten. Bewusste Entscheidung:
zuerst per Diagnose bestaetigen, dass `CONNECTION` sich wie im Datenblatt beschrieben verhaelt
(insb. ob es fuer Classic SPP genauso funktioniert wie fuer BLE - im Datenblatt nicht eindeutig
zugesagt, siehe Pin-Referenz), bevor die eigentliche Erkennungslogik angefasst wird.

**Geplanter naechster Schritt (Stufe B, noch NICHT umgesetzt):** sobald die Diagnose bestaetigt,
dass `CONNECTION` zuverlaessig sowohl bei BLE als auch bei Classic SPP anspringt, `BT_LINK` in
`communication_change()` auf Bit 5 umstellen (oder Bit 5 UND Bit 7 gemeinsam auswerten) und damit
die Doppelrolle von Bit 7 tatsaechlich aufloesen. Das ist die eingentliche Verbesserung fuer die
"manchmal fehlerhaften" Tests - wird aber bewusst erst nach Stufe A angegangen (gemeinsam
genutzter Erkennungscode, gleiche Vorsicht wie bei der 5.89-5.92-Lehre).

**Geaenderte Dateien:** btio.c, sprachen/sictxt.c (-> 5.101).

**Am Geraet zu verifizieren:** Testmenue -> 8 -> CYSPP-Monitor waehrend eines BLE- UND eines
Classic-Connect/Disconnect-Zyklus beobachten - zeigt `CONNECTION bit5` in beiden Faellen sauber
LOW waehrend der Datenkanal steht und HIGH sonst? Insbesondere interessant: Verhaelt es sich
identisch zu Bit 7, oder gibt es Faelle, in denen sie auseinanderlaufen (genau das waere die
Erklaerung fuer die "manchmal fehlerhaften" automatisierten Tests).

## Update 5.102 (Branch `connection-pin`): Stufe A ausgewertet (negativ fuer Split-Brain) + Stufe B umgesetzt (Lese-/Schreibrolle entkoppelt)

**Stufe A - Messergebnis (elektrisches Rauschen zuerst behoben):** Die neu verdrahtete
`CONNECTION`-Leitung brauchte zunaechst noch einen Pull-up (Pad war zuvor fest auf GND, jetzt
hochohmig) - ohne Pull-up floatete sie und loeste pro Sekunde hunderte `EINT1`-Interrupts aus
(`comchange_count`-Deltas von 800-1300 in wenigen Sekunden), was ueber `communication_change()`s
I2C-Read bei jedem Interrupt das gesamte Geraet spuerbar verlangsamte. Anwender hat einen 18 kOhm
Pull-up nach VDDIO ergaenzt (nicht die urspruenglich vorgeschlagenen 10 kOhm, elektrisch aber
unproblematisch) - danach durchgehend `Delta=0` im Ruhezustand, Rauschen vollstaendig behoben.

**Mit sauberen (rauschfreien) Daten wurde die eigentliche Kernfrage getestet:** verhaelt sich
`CONNECTION` (Bit5) beim unsauberen/nicht quittierten Trennen anders als `CYSPP` (Bit7)? Dreimal
reproduziert, immer dasselbe Ergebnis:
- Normaler Connect (Classic SPP, PC-HyperTerminal): beide Bits gemeinsam LOW, korrekt.
- Sauberes Trennen (HyperTerminal-Fenster regulaer geschlossen): beide Bits gemeinsam wieder HIGH,
  korrekt.
- **Unsauberes Trennen (Windows-seitiges COM-Port-"Trennen" in HyperTerminal, informiert die
  Bluetooth-Verbindung selbst nicht zuverlaessig - bereits laenger bekannter Effekt, siehe
  Abschnitt "Offene Punkte" in `CLAUDE.md`):** beide Bits bleiben gemeinsam auf LOW haengen,
  `comchange_count` bewegt sich danach gar nicht mehr (Modul bekommt vom Abbruch nichts mit).
  Reproduziert ueber die eigentliche Windows/HyperTerminal-Bluetooth-Verbindung selbst (nicht nur
  ueber RS232-Beobachtung) - **CONNECTION haengt exakt zusammen mit CYSPP fest, keine Divergenz.**

**Ergebnis/Schlussfolgerung:** `CONNECTION` ist **kein unabhaengigeres Signal** als `CYSPP` fuer
den Split-Brain-Fall - das IF820-Modul selbst merkt in diesem Fehlerfall nicht, dass der Link weg
ist, und haelt beide abgeleiteten Statusausgaenge gemeinsam aktiv. Eine Umstellung der
Erkennungslogik auf `CONNECTION` loest das urspruenglich vermutete Robustheitsproblem
("automatisierte Tests manchmal fehlerhaft ohne bekannten Grund") **nicht** - dafuer braeuchte es
einen host-seitigen Watchdog (periodisches `/PING` o.ae.), unabhaengig vom Modul-eigenen Status.
Divergenztest mit absichtlich verzoegerter BLE-GATT-Subscription (laut Datenblatt der einzige
dokumentierte Unterschied zwischen den beiden Pins) steht noch aus - bisher nur Classic SPP
getestet, wo beide Ereignisse ohnehin zeitgleich ausgeloest werden.

**Stufe B - trotzdem umgesetzt, aber mit anderer Begruendung:** Unabhaengig vom Split-Brain-
Ergebnis bleibt ein eigenstaendiger Vorteil: `CYSPP` (Bit7) ist beim IF820 gleichzeitig
Schreibleitung (`bt_cmdmode()`/`bt_release()` schalten sie zur Laufzeit auf Ausgang) UND wurde
bisher als Statusquelle gelesen (`communication_change()`) - diese Doppelrolle war die Grundursache
des urspruenglichen BLE-CYSPP-Bugs und traegt noch das im 5.93-Fix dokumentierte Race-Potenzial
(`bt_release()` vs. Aufrufer). `CONNECTION` (Bit5) wird vom Host nie getrieben, ist also als
alleinige Statusquelle strukturell race-frei. Umgesetzt in `get_com_status()` (i2cm.c):
```c
if (fp.btmodem==IF820)
 state = (state & ~BT_LINK) | (((state>>5)&1)<<7);
```
Nur fuer `fp.btmodem==IF820` (Laird/RN4678 unveraendert, kein CONNECTION-Pin/keine
Umverdrahtung bei diesen Modulen). `bt_cyspp_monitor()` selbst liest weiterhin per
`read_i2cdev()` direkt (unveraendert, umgeht `get_com_status()` bewusst) - liefert also immer die
rohen Hardware-Pegel, unabhaengig von dieser Umstellung.

**⚠ Wichtige Korrektur des 5.101-Hinweises:** Ab 5.102 ist dieser Branch NICHT mehr "auf einem
unveraenderten Board funktional identisch zur Hauptlinie" - `BT_LINK` haengt jetzt fuer den IF820
produktiv von der Umverdrahtung ab. Auf einem unveraenderten Board (Pad IO5 noch auf GND fest)
wuerde `get_com_status()` dauerhaft Bit5=0 lesen -> `BT_LINK` bliebe permanent "verbunden"
haengen, obwohl gar keine Verbindung besteht. **Dieser Branch darf ab 5.102 unter keinen
Umstaenden auf ein Board ohne die CONNECTION-Umverdrahtung geflasht werden** (CLAUDE.md
entsprechend aktualisiert).

**Am Geraet noch zu verifizieren:** BLE-Connect/Disconnect-Zyklen mit 5.102 (bisher nur Classic
SPP getestet), und der oben beschriebene Divergenztest (BLE-Connect ohne sofortige
GATT-Subscription).

**Geaenderte Dateien:** i2cm.c, sprachen/sictxt.c (-> 5.102).

## Update 5.103 (Branch `connection-pin`): Stufe B WIEDER ENTFERNT - reproduzierbare Haenger am Geraet

**Symptom (Live-Test 5.102, mehrfach reproduziert):** Normaler Ablauf (Boot, per BT verbunden,
per BT getrennt) - danach:
1. Erst RS232-Terminal in Zeitlupe (einzelne Zeichen, mehrere Sekunden Verzoegerung).
2. In einem weiteren Durchlauf: RS232-Terminal "beschmiert" (Datenmuell, weil zu viele/falsche
   Daten eingelaufen sind) - passt zur alten, eigentlich schon behobenen Bugklasse "Modul sendet
   noch rohen Event-/Protokolltext ueber UART1, der bei mainmenu() als Tastatureingabe ankommt"
   (siehe 5.82/5.89-Fixes).
3. In einem weiteren Durchlauf: Terminal komplett tot, auch nach Power-Cycle zunaechst nicht
   sicher wiederhergestellt ("nicht rettbar" - Anwenderaussage, Ausgang zum Zeitpunkt dieses
   Eintrags noch nicht abschliessend geklaert).
Ausserdem einmal reproduziert: der Menuepunkt "Bluetooth deinstallieren" (`sicom.c:378`, treibt
CYSPP kurz HIGH per `bt_cmdmode()`, sendet aber KEIN `/DIS`) hat das Geraet haengen lassen -
"Verbindung bleibt aktiv, aber es geht nichts mehr".

**Verdacht (nicht abschliessend bewiesen):** Die bestehenden Puffer-Flush-Fixes 5.82/5.89/5.93
(`bxi=rxi`/`bxi1=rxi1` in `bt_disconnect()`, `communication_change()`) sind exakt auf den
Uebergangszeitpunkt von CYSPP (Bit7) abgestimmt - der Moment, in dem das Modul typischerweise noch
letzte Event-/Protokolldaten ueber UART1 sendet. Wenn CONNECTION (Bit5) zu einem leicht anderen
Zeitpunkt umschaltet als Bit7 (frueher oder spaeter), feuert `communication_change()` (die jetzt
auf Bit5 wartet) moeglicherweise zu einem Zeitpunkt, an dem der Flush nicht mehr zum tatsaechlichen
Datenstrom passt - alte Bugklasse mit neuer Ursache. **Nicht verifiziert** - dafuer haette es einen
Logic-Analyzer-Mitschnitt beider Bits UND des UART1-Datenstroms gebraucht, den wir nicht gemacht
haben, bevor die Symptome auftraten.

**Entscheidung:** Stufe B sofort zurueckgebaut, ohne die genaue Ursache erst zu beweisen - die
Haeufung reproduzierbarer Haenger direkt nach der Umstellung ist Grund genug, nicht auf einer
Vermutung weiterzuarbeiten. `get_com_status()` liest jetzt wieder ausschliesslich das rohe
Register (reines Bit7-Verhalten, wie vor 5.102). Stufe A (`bt_cyspp_monitor()`, reine Diagnose-
Anzeige beider Bits) bleibt unveraendert bestehen - die dort gewonnenen Messergebnisse (Update
5.102, Split-Brain-Befund) bleiben gueltig, nur die Produktivumstellung ist zurueckgenommen.

**Lehre:** Bevor eine "eigentlich aequivalente" Statusquelle produktiv getauscht wird, muss nicht
nur der ENDZUSTAND uebereinstimmen (das hatten wir in Stufe A per Diagnose bestaetigt), sondern
auch das TIMING des Uebergangs - genau die Art Shared-State-Annahme, die vor dem Flashen am Code
zu pruefen gewesen waere, nicht erst am haengenden Geraet.

**Offen:** Ob/wie sich CONNECTION (Bit5) noch sinnvoll nutzen laesst (z. B. nur als zusaetzliche
PLAUSIBILITAETSPRUEFUNG neben Bit7, nicht als alleinige Quelle), ist nicht weiter verfolgt.
Naechster Schritt waere ein Logic-Analyzer-Mitschnitt (Bit7, Bit5, UART1-RX) genau beim Trennen,
um das vermutete Timing-Problem tatsaechlich zu belegen oder zu widerlegen, bevor ein neuer Versuch
unternommen wird.

**Geaenderte Dateien:** i2cm.c, sprachen/sictxt.c (-> 5.103).

## Update 5.104: FIX BT_LINK-Erkennung von Flanken- auf Pegelvergleich umgestellt (neues Board 12SC1234)

**Symptom (neues, unmodifiziertes Board 12SC1234, Firmware 5.99, PC/Viagraph mit bestehender
Windows-Kopplung):** Nach jedem Boot steht `CYSPP bit7` (CYSPP-Monitor) sofort auf `LOW`
("verbunden"), obwohl noch niemand bewusst verbunden hat - `comchange_count` bleibt dabei auf 0.
Viagraph zeigt "verbunden", aber es kommt nie ein PIN-Prompt; `bt_pininit`/`startmessage` werden
nie ausgeloest.

**Root Cause gefunden ([libtool.c:1013](sism555/libtool.c:1013), `communication_change()`):**
Die BT_LINK-Erkennung war ein reiner **Flankenvergleich** (`(comstate_neu^comstate)&BT_LINK`),
mit einer beim Boot einmalig eingelesenen Baseline ([main.c:133](sism555/main.c:133)). Windows
verbindet sich bei bestehender Kopplung so schnell automatisch wieder, dass die Verbindung oft
schon steht, BEVOR diese Baseline gelesen wird - die Baseline "sieht" die Verbindung dann von
Anfang an als gegeben, ein Vergleich kann folglich nie eine Aenderung feststellen, und der ganze
Connect-Ablauf (`Init_BT_ch()`, `startmessage`, `bt_pininit`) wird schlicht nie angestossen. Fuer
`RS232_LINK` existierte fuer genau dieses Problem bereits ein Bit-Invertierungstrick
([main.c:208](sism555/main.c:208)) - fuer `BT_LINK` fehlte das Gegenstueck.

**Erste Loesung (Flanken-Trick analog RS232, verworfen):** Baseline beim Boot gezielt invertieren,
wenn BT schon als verbunden erkannt wird. Funktioniert nur fuer den Boot-Fall, ist aber ein
Einmal-Hack ohne Selbstheilung bei jedem aehnlichen zukuenftigen Timing-Problem. Auf Anwenderwunsch
("gefaellt die Flankengeschichte nicht, geht das nicht robuster mit high und low?") verworfen.

**Umgesetzte, robustere Loesung:** BT_LINK-Erkennung von Flanken- auf **Pegelvergleich** umgestellt
- statt "hat sich das Bit seit dem letzten Aufruf geaendert?" wird jetzt direkt gefragt "stimmt der
aktuelle Hardware-Pegel mit dem ueberein, was die Software (`connect&BT_LINK`) gerade glaubt?":
```c
if ((interfaces&BT_LINK) && !bt_cyspp_out)   // BT registriert, Leitung nicht selbst getrieben
{
 if (((comstate_neu&BT_LINK)==0) && !(connect&BT_LINK))      // HW verbunden, SW weiss es noch nicht
 { ... unveraendert: Init_BT_ch(), startmessage, bt_pininit, connect|=BT_LINK ... }
 else if (((comstate_neu&BT_LINK)!=0) && (connect&BT_LINK))  // HW getrennt, SW denkt noch verbunden
 { ... unveraendert: connect&=~(UART1|BT_LINK), bt_pininit=0, bxi=rxi-Flush ... }
}
```
Selbstheilend bei JEDEM Aufruf (nicht nur beim Boot), unabhaengig davon, ob/wie eine Flanke verpasst
wurde. Die `!bt_cyspp_out`-Bedingung schuetzt bewusst das Zeitfenster, in dem `bt_cmdmode()`/
`bt_disconnect()` die Leitung selbst als Ausgang treiben (dort weicht der Pegel bewusst von der
Software-Wahrheit ab - kein Fehler, keine Aktion noetig) - sonst wuerde der Pegelvergleich
faelschlich mitten in einer bewussten Trennung eingreifen (dieselbe Race-Klasse wie der 5.93-Fix).

**⚠ Neuer, NOCH NICHT geklaerter Befund beim Live-Test (5.104 auf 12SC1234):** Nach dem Flashen
zeigte Viagraph den PIN-Prompt zwar jetzt - aber in einer **Endlosschleife**, "PIN = ******" flutet
das Terminal im Sekundenbruchteil-Takt (Screenshot Anwender). Arbeitshypothese: die BT_LINK-
Erkennung funktioniert jetzt zum ERSTEN MAL ueberhaupt auf diesem Board - falls `CYSPP` (Bit7) auf
diesem konkreten Board elektrisch unruhig ist (schnelles Bouncing HIGH/LOW, z. B. durch die in
`CLAUDE.md` seit laengerem dokumentierte fehlende Entkopplung `C128`/`C58`), wuerde JEDE erkannte
Verbindungsaenderung (alte Flankenlogik genauso wie die neue Pegellogik) `startmessage=1` und
`bt_pininit=1` erneut setzen -> Banner+PIN-Prompt wird bei jedem Bounce neu gesendet. **Nicht
verifiziert** - Anwender wurde gebeten, nach Power-Cycle sofort `comchange_count` im CYSPP-Monitor
zu beobachten (rasanter Eigenanstieg ohne Nutzeraktion wuerde die Bouncing-Theorie bestaetigen).
Bis zur Klaerung: Root-Cause-Fix (Flanke -> Pegel) bleibt wie er ist, da er unabhaengig von der
PIN-Schleife korrekt und sinnvoll ist; die PIN-Schleife selbst ist ein separat zu untersuchender
Befund.

**Geaenderte Dateien:** libtool.c, sprachen/sictxt.c (-> 5.104).

## Update 5.105: FIX PIN-Endlosschleife aufgeklaert - Contention-Test fehlte bt_cyspp_out-Schutz (KEIN Hardwaredefekt)

**Aufklaerung des 5.104-Befunds:** Die "PIN = ******"-Endlosschleife (beobachtet auf 12SC1234
UND, unabhaengig von jedem 5.104-Code, auf 26SC9983 mit unveraendertem 5.99) trat reproduzierbar
NUR auf, wenn vorher/waehrend Testmenue -> 8 (BT-Diagnose) genutzt wurde - speziell Option 2
(Contention-Test). Ohne dieses Diagnose-Menue zu betreten, verbindet sich BT normal und sauber
(vom Anwender bestaetigt). Die zuvor vermutete Hardwaredefekt-Erklaerung fuer 12SC1234 war damit
hoechstwahrscheinlich eine Fehldiagnose - beide Boards liefen vermutlich in dieselbe, rein
software-seitige Falle.

**Root Cause ([btio.c:748](sism555/btio.c:748), `bt_cyspp_contention_test()`):** Der Contention-
Test treibt IC54 Bit7 (CYSPP) bewusst 500 ms aktiv LOW, um am R78 eine Spannungsdifferenz zu
messen (Hardware-Diagnose aus der urspruenglichen CYSPP-Untersuchung, Messprotokoll Schritt 6).
Im Gegensatz zu `bt_cmdmode()` (die dieselbe Leitung als Ausgang treibt, aber VORHER
`bt_cyspp_out=1` setzt) fehlte dieser Schutz hier komplett. Ohne `bt_cyspp_out` haelt
`communication_change()` das testbedingte LOW fuer einen echten neuen Bluetooth-Connect und loest
`Init_BT_ch()`, `startmessage` und `bt_pininit` aus - eine komplett vom Test selbst erzeugte,
falsche Verbindungserkennung. Trifft das mit einer zeitgleich laufenden echten Verbindung
zusammen (wie im Testszenario: BT-Diagnose-Menue UND gleichzeitiger echter BT-Connect), kollidieren
beide Zustaende und erzeugen wiederholte Connect/Disconnect-Zyklen mit staendig neu eingespeisten
Zeichen - genau das beobachtete Bild.

**Fix:** `bt_cyspp_out=1` vor dem Treiben gesetzt (analog `bt_cmdmode()`), `bt_release()` am Ende
setzt es wie ueberall sonst ueblich wieder zurueck.

**Einordnung:** Dieser Bug existiert unabhaengig vom 5.104-Fix (Flanke->Pegel) bereits seit
Einfuehrung des Contention-Tests (Update 5.6x, temporaerer CYSPP-Diagnose-Code) und betrifft nur
diesen einen manuell aufgerufenen Diagnose-Menuepunkt - keine Auswirkung auf normalen Feldbetrieb
ohne Testmenue-Nutzung. Damit steht der 5.104-Fix (Pegelvergleich statt Flankenvergleich fuer
BT_LINK) nicht mehr unter Verdacht, selbst fehlerhaft zu sein.

**Weiterhin offen:** `bt_event_sniff()` (Testmenue 8->1) sollte auf denselben Fehlertyp geprueft
werden (manipuliert ebenfalls UART1/Puffer waehrend Verbindungsaufbau) - noch nicht untersucht.
Sobald die CYSPP-Diagnose insgesamt abgeschlossen ist, sollten Contention-Test, Event-Sniff und
Transfer-Test ohnehin wie in `CLAUDE.md` seit laengerem vorgesehen wieder entfernt werden.

**Geaenderte Dateien:** btio.c, sprachen/sictxt.c (-> 5.105).

## Update 5.106: Split-Brain live bestaetigt (Hardware treibt LOW, nicht wir) + neue Diagnose-/Testwerkzeuge

**Live-Test (5.105, Board 26SC9983):** Nach BT-Verbindungsaufbau via Viagraph/COM5 wieder ausgestiegen
(Dropout) - RS232 (COM3) blieb danach langsam. `bt_cyspp_monitor()` zeigte `bit7=LOW` UND
`bit5=LOW`, `comchange_count` unveraendert (Delta=0) ueber den gesamten Beobachtungszeitraum
(zwei parallele Terminal-Fenster, RS232 + BT, synchron mitgeloggt). Kein Interrupt-Sturm (widerlegt
die Vermutung "irgendein Interrupt feuert wild") - das Modul haelt die Leitung einfach konstant auf
LOW, ohne dass sich am I2C-Register ueberhaupt etwas aendert.

**Anwenderfrage: koennte UNSER Board/MCU das selbst auf LOW ziehen?** Um das direkt am Geraet
auszuschliessen, zeigt `bt_cyspp_monitor()` jetzt zusaetzlich bei jeder Bit7-Aenderung das IC54-
Richtungsregister (PCA9554 Register 0x03: Bit=1 -> Eingang, Bit=0 -> Ausgang) UND den Software-Merker
`bt_cyspp_out` mit an. Steht die Richtung auf "Eingang" und `bt_cyspp_out=0`, kann das beobachtete
LOW nachweislich nicht von unserer Seite kommen (der PCA9554 ist dann rein passiv, das Level kommt
extern vom Modul). `bt_release()` setzt zu Monitor-Beginn ohnehin auf Eingang - die Anzeige macht
das jetzt aber laufend sichtbar statt nur einmalig anzunehmen.

**Neues Testwerkzeug (Anwenderwunsch):** Testmenue -> 8 -> **5 = Force-Disconnect** ruft
`bt_disconnect()` (Command-Mode + `/DIS`) manuell auf und zeigt Bit7/Bit5/Richtung/`bt_cyspp_out`
jeweils VOR und NACH dem erzwungenen Trennen - damit laesst sich direkt pruefen, ob ein erzwungenes
`/DIS` den haengenden Split-Brain-Zustand aufloesen kann (Alternative zum Power-Cycle). Noch nicht
am Geraet getestet.

**Einordnung:** Damit ist die urspruengliche "vielleicht ziehen WIR das runter"-Sorge mit einem
direkten Messwerkzeug beantwortbar, nicht nur durch Code-Lesen. Der Split-Brain-Fall selbst bleibt
das schon lange bekannte, ungeloeste Problem (Modul erkennt einen bestimmten Trennungsweg nicht) -
siehe `CLAUDE.md`, Abschnitt "BT-Modul faellt gelegentlich komplett aus"/Split-Brain.

**Geaenderte Dateien:** btio.c, btio.h, sprachen/sictxt.c (-> 5.106).

## Update (kein Versionssprung): Neuer Testmodus `idle-latency` in ble_mainboard_test.py

**Anlass:** Anwenderbeobachtung "das Problem kommt auch, wenn man zu lange in einem Menue ist und
nichts macht" (unabhaengig vom Testmenue) - passt zum im Code gefundenen Minutentick (`measure.c`,
`bt_release()` bei jeder RTC-Minute, siehe Update 5.106-Kontext). Manuelles Stoppen mit der Uhr war
umstaendlich und stoerungsanfaellig (jede Pruefung erfordert eine Aktion, die selbst das Timing
beeinflusst).

**Neuer Modus (aufbauend auf der bestehenden `ClassicTransport`/Marker-Navigation-Infrastruktur,
wie vom Anwender gewuenscht):** `--mode idle-latency` - verbindet frisch (--transport classic),
erreicht ueber `authenticate_or_sync_main_menu()` das Hauptmenue, wartet dann **exakt** eine von
`--idle-times` vorgegebene Leerlaufzeit (Default `20,55,65,90,125`s - bewusst um die vermutete
60s-Grenze verteilt), und misst danach per einziger minimaler Navigation (Hauptmenue -> Testmenue
-> zurueck, ueber die bestehenden Marker `MARK_TESTMENU`/`MARK_HAUPTMENU`) die Reaktionszeit in ms.
Jede Leerlaufzeit bekommt eine frische Verbindung (wie `--mode cycle`) - vermeidet Ordnungseffekte
zwischen den Messungen. Schreibt JSON+Markdown-Report wie die anderen Modi.

**Erwartetes Ergebnis, falls der Minutentick-Verdacht stimmt:** Laeufe mit Idle-Zeit knapp UNTER
einer Minutengrenze (20s, 55s) sollten normal schnell reagieren, Laeufe knapp DARUEBER (65s, 90s,
125s) auffaellig langsamer oder mit Timeout - noch nicht am Geraet verifiziert.

**Aufruf:** `python ble_mainboard_test.py --transport classic --port COM5 --mode idle-latency`

**Geaenderte Dateien:** Doku/tools/ble_mainboard_test.py.

## Update (kein Versionssprung): Manueller Test - Minutentick-Theorie widerlegt, Modul vermutlich nur "angeschlagen"

**Manueller Test (Board 26SC9983, 5.105, ohne Testmenue 8):** Verbunden, im Kopf bis 20 gezaehlt
(keine Aktion), dann einen Menuepunkt angeklickt - **war da schon nicht mehr sauber/langsam.**
Das widerspricht der Minutentick-Theorie (`measure.c`, `bt_release()` bei jeder RTC-Minute) klar -
20s ist deutlich kuerzer als die vermutete 60s-Grenze.

**Neue Arbeitshypothese:** Nach dem sehr intensiven heutigen Testtag (viele Connect/Disconnect-
Zyklen, mehrere Reflashs 5.101-5.106, Factory-Resets, Contention-Tests) ist das Modul auf diesem
Board vermutlich schlicht in einem angeschlagenen/degradierten Zustand - nicht, dass ein neues,
kurzfristiges Zeitproblem existiert. "Leerlaufzeit" waere dann gar nicht die relevante Variable.

**Naechster Schritt (noch nicht durchgefuehrt):** Kompletter Power-Cycle (laenger stromlos), danach
**sofort** nach dem Verbinden (ohne jede Wartezeit) einen Menuepunkt anklicken. Klappt das schon
beim allerersten Versuch nicht sauber, bestaetigt das die "Modul angeschlagen"-Hypothese - dann
waere ein Factory-Reset (Testmenue->8->4) der naheliegende naechste Schritt, nicht die weitere
Suche nach einem Zeit-Trigger. Der neue `idle-latency`-Testmodus (siehe oben) bleibt fuer eine
spaetere, sauberere/automatisierte Wiederholung dieser Frage nuetzlich, sobald das Modul wieder in
einem bekannt guten Ausgangszustand ist.

**Pause vereinbart (2026-09-30):** Test an dieser Stelle fuer ca. 20 Minuten unterbrochen.

## Update (kein Versionssprung): Nach Pause - ISP-Bootloader-Haenger + neue Hypothese BT/LTE-Mux-Verdraengung

**Zwischenfall nach dem Power-Cycle:** Geraet liess sich danach gar nicht mehr per RS232
ansprechen (LED blinkte, Geraet lebte, aber kein Terminalzugriff) - vermutlich im LPC-ISP-
Bootloader haengengeblieben (Ursache nicht geklaert, evtl. Nebenwirkung der heutigen Loetarbeiten
am ISP-/Reset-Pin-Bereich). Behoben durch Neuflashen mit Flash Magic - danach normaler Start mit
5.106.

**Neue Hypothese (Anwenderfrage "liegt es an USB/LTE/GPS?"):** Board 26SC9983 hat laut
Info-Menue Bluetooth, USB, Modem/Email-LTE UND GPS gleichzeitig aktiv. `uart1_request()`/
`uart1_release()` (hard.c) zeigen eine MUX-Ressourcen-Verwaltung fuer UART1, bei der ein
GSM/LTE-Request BT zwangsweise verdraengt (`connect&=~UART1`, MUX umgeschaltet) und beim
Rueckweg wiederherstellt. Arbeitshypothese: Wenn das IF820-Modul waehrend einer solchen
Verdraengung (z. B. geplante Email/SMS/MQTT-Aufgabe) die BT-Verbindung nicht sauber
weiterverarbeiten kann, koennte das beim Rueckweg zu genau dem beobachteten CTS-Wartehaenger
fuehren (`putb()`, sio.c:63ff., wartet auf CTS, das nach einer gestoerten Session u. U. nie mehr
kommt).

**⚠ KORREKTUR (Anwender, Hardware-Architektur):** GPS haengt NICHT am selben UART1-Mux wie
BT/LTE - GPS hat eine **eigene, dedizierte RS232-Verbindung** (vermutlich UART2, siehe
`Init_UART2()` in hard.c) und ist an dieser Verdraengungs-Problematik unbeteiligt. Der im Code
sichtbare `MUX_GPS`-Fall in `uart1_request()`/`case MUX_GPS: MUX_GPS_Select` bezieht sich auf
etwas anderes (vermutlich eine aeltere/optionale Variante) und ist fuer die aktuelle Analyse
nicht relevant - **nur BT und LTE/GSM teilen sich den UART1-Mux.** Die Hypothese verengt sich
entsprechend auf BT-vs-LTE-Verdraengung, GPS scheidet als Erklaerung aus.

**Naechster Schritt (noch nicht durchgefuehrt):** LTE-Modem (Email/SMS/MQTT-Zeitplanung)
voruebergehend deaktivieren (Einstellungen->Funkmodems bzw. Werksmenue) und pruefen, ob das
Haengenbleiben dann auch bei laengerem BT-Leerlauf ausbleibt.

## Update 5.107: Neues Testwerkzeug - CYSPP manuell HIGH treiben oder freigeben (floatend)

**Anlass (Anwenderwunsch):** "Wie kann ich CYSPP von Hand auf HIGH setzen? Oder floaten lassen?" -
zum gezielten Testen, ob ein manuell erzwungener Zustand einen haengenden Split-Brain-Fall
aufloest. Der bestehende Force-Disconnect-Test (5.106) laeuft automatisch in <1s durch (HIGH ->
/DIS -> Eingang) und laesst sich nicht anhalten/manuell steuern.

**Neu:** Testmenue -> 8 -> **6 = CYSPP manuell HIGH/Freigeben**. Zeigt Bit7-Pegel, Richtung und
`bt_cyspp_out` an, dann Auswahl: `1` = HIGH treiben (bleibt aktiv HIGH stehen, bis der Anwender
`2` waehlt), `2` = Freigeben (Eingang/floatend), `9` = zurueck. Der Zustand bleibt jeweils
bestehen, bis der Anwender ihn aktiv aendert - kein automatisches Timeout. Sicherheitsnetz:
Verlassen mit `9` gibt die Leitung IMMER zuerst frei (`bt_release()`), falls sie gerade HIGH
getrieben wird - CYSPP bleibt dadurch nie versehentlich ueber das Testmenue hinaus HIGH haengen.

**Geaenderte Dateien:** btio.c, btio.h, sprachen/sictxt.c (-> 5.107).

## Update (kein Versionssprung): Vergleichstest 26SC9983 vs. 26SC9994 - Konfiguration ausgeschlossen, Board-Ursache bestaetigt

**Vergleichstest "20s-Huerde":** Board 26SC9994 (unveraendertes Referenzboard, 151 Betriebsstunden,
Firmware 5.99, heute NICHT angefasst) zeigt das ~20s-Haenge-Problem **nicht** - Verbindung bleibt
laut Anwendertest normal. Board 26SC9983 (heute x-fach neu geflasht/zurueckgesetzt,
Firmware 5.106) zeigt es weiterhin. Bestaetigt: **kein allgemeiner Firmware-Bug**, sondern etwas
board-/modulspezifisches.

**IF820-Parametervergleich (`Hauptmenue->5->Bluetooth->1 Information`, `send_bt_info()`):**
Vollstaendiger Parameter-Dump auf beiden Boards gezogen und Zeile fuer Zeile verglichen - `/QFV`,
`GTU`, `.CYSPPGP`, `GBTDC`, `GBTP` (inkl. des zuvor verdaechtigten `T=7D00`-Feldes), `GAP`, `GPEM`,
`.CYSPPGK`, `GSBP`, `/RLH` sind **byte-identisch** auf beiden Boards - einzige Unterschiede sind
die erwarteten geraeteindividuellen Werte (Seriennummer im Namen, MAC-Adresse `GBA`) und der
Sitzungs-Traffic-Zaehler (kein Konfigurationswert). **Die IF820-Konfiguration ist damit als
Ursache ausgeschlossen** - beide Module sind identisch eingestellt.

**Einordnung:** Da weder Firmware-Version (5.104-5.107 vs. 5.99) noch Modul-Konfiguration den
Unterschied erklaeren, bleibt als wahrscheinlichste Erklaerung entweder (a) der physische
Board-/Modulzustand (Verschleiss, Entkopplung - alte C128/C58-Vermutung) oder (b) ein durch den
heutigen intensiven Testtag (viele Factory-Resets/Reflashs/Reboots) angeschlagener Modulzustand.
Naechster Schritt zur Unterscheidung: Factory-Reset (Testmenue->8->4) + Power-Cycle auf 26SC9983,
danach erneuter 20s-Test (siehe vorheriger Eintrag) - noch nicht durchgefuehrt/Ergebnis ausstehend.

## Update 5.108: FIX Layout - Factory-Reset-Meldung lief auf derselben Zeile wie die Modul-Antwort

**Nebenbefund (Anwender):** Nach `/RFAC` im BT-Diagnose-Menue erschien die Bestaetigungsmeldung
direkt hinter der rohen Modul-Antwort auf derselben Zeile ("< @R,000B,/RFAC,0000 /RFAC
bestaetigt (@R,...,/RFAC,0000)."), statt wie sonst ueberall in eigener Zeile.

**Ursache:** `bt_command()` (btio.c) haengt nach der `"  < <Antwort>"`-Ausgabe nur dann ein
abschliessendes `newline()` an, wenn der RN4678-spezifische CRLF-Flag-Pause-Wert genutzt wird
(`|pause|>10000`) - beim normalen positiven Pause-Wert (wie in `bt_factory_reset()`,
`bt_command(T_rfac,T_rfacok,1000)`) fehlt das Newline. Jede direkt folgende eigene Ausgabe lief
dadurch auf derselben Zeile weiter.

**Fix:** `bt_factory_reset()` ruft jetzt vor der eigenen Meldung explizit `newline()` auf.
**Layout-Konvention festgehalten** (Gedaechtnis): bei jedem `bt_command(...)`-Aufruf mit
positivem Pause-Wert, dem direkt eigener Text folgt, zuerst pruefen, ob ein `newline()` noetig ist.

**Geaenderte Dateien:** btio.c, sprachen/sictxt.c (-> 5.108).

## Update (kein Versionssprung): Board 26SC9983 - vorlaeufiges Fazit "vermutlich Hardwaredefekt"

**Factory-Reset + Power-Cycle auf 26SC9983 durchgefuehrt (siehe vorheriger Eintrag) - Ergebnis:
Fehler (Verbindung haelt keine ~20s, siehe fruehere Eintraege) besteht unveraendert weiter.**

**Damit ergibt sich in der Summe der heutigen Tests ein eindeutiges Bild:**
- IF820-Konfiguration: byte-identisch zum unauffaelligen Referenzboard 26SC9994 (siehe voriger
  Eintrag) - Konfiguration als Ursache ausgeschlossen.
- Factory-Reset + Power-Cycle (voelliger Neuaufbau des Modul-Zustands): aendert nichts - "durch
  den heutigen Testtag angeschlagener Software-/Modulzustand" als Erklaerung damit ebenfalls
  ausgeschlossen.
- Referenzboard 26SC9994 (gleiche Firmware-Codebasis, andere Hardware-Einheit): zeigt das Problem
  nicht.
- Firmware-Versionen 5.99 bis 5.108 (edge- und pegelbasierte BT_LINK-Erkennung, mit und ohne die
  heutigen Fixes): Problem tritt in allen getesteten Versionen gleichermassen auf.

**Vorlaeufiges Fazit:** Alles, was sich per Software/Konfiguration/Reset beeinflussen liesse, wurde
ausgeschlossen. Es spricht viel fuer einen **echten, board-spezifischen Hardwaredefekt auf
26SC9983** - dasselbe Muster wie beim frueher bereits bestaetigten Fall Board 269996
(Firmware/Konfiguration unauffaellig, ein einzelnes Board reproduzierbar fehlerhaft, am Ende als
nicht-reparabler Hardwaredefekt identifiziert).

**Konkreter naechster Verdacht (physische Pruefung noetig, nicht per Software feststellbar):**
Die alte, nie abschliessend geklaerte Beobachtung aus `CLAUDE.md` - fehlende Entkopplungs-
kondensatoren `C128`/`C58` (100 nF an den IF820-Power-Pins, in beiden Bestueckungsvarianten als
nicht bestueckt eingetragen) - passt symptomatisch gut ("laeuft kurz, dann traege/instabil").
Empfehlung: pruefen, ob C128/C58 auf 26SC9983 bestueckt sind (Vergleich mit 26SC9994), sofern
Platinenzugriff besteht. Bis dahin: 26SC9983 fuer weitere BT-Stabilitaetstests als **vermutlich
hardwaredefekt** einstufen, nicht mehr als repraesentatives Testboard fuer Firmware-Aenderungen
verwenden.

## ✅ AUFGELOEST: Board 26SC9983 - Ursache gefunden, defekter Quarz (IF820)

**Anwenderbefund:** Der mit dem IF820-Modul verbundene Quarz auf Board 26SC9983 war defekt.
Behoben durch: neuer Quarz **+ 10 MOhm Widerstand parallel zum Quarz** (wie laut Anleitung/
Datenblatt fuer diese Oszillatorbeschaltung gefordert). Danach laeuft das Board einwandfrei -
die ~20s-Verbindungsinstabilitaet ist damit behoben. Bestaetigt auf 5.104, 5.108 (jeweils
sauberer Boot + Connect ohne Testmenue->8, kein Haengen mehr).

**Einordnung:** Bestaetigt die heutige Elimination in voller Reihenfolge: IF820-Konfiguration
(byte-identisch zu Referenzboard 26SC9994) und Software-/Modulzustand (Factory-Reset+Power-Cycle
ohne Wirkung) waren zu Recht ausgeschlossen - es war die ganze Zeit ein echter, physischer
Hardwaredefekt auf diesem einen Board, kein Firmware- oder Konfigurationsproblem. Passt zum
bereits bekannten Muster (Board 269996, frueher bestaetigt defekt). Der Verdacht "fehlende
Entkopplung C128/C58" hat sich damit NICHT bestaetigt - die tatsaechliche Ursache war der Quarz.

**Board-Inventar aktualisieren:** 26SC9983 Status von "vermutlich hardwaredefekt" auf "behoben
(Quarztausch), wieder normal nutzbar" setzen.

## Doku 2026-10-01: Recherche Modul-FW 1.4.12.12 vs. 1.4.18.18 + interner LPO vs. Quarz

**Kein Versionssprung** - reiner Doku-Eintrag. Volle Ausarbeitung mit Fundstelle je Aussage:
`Doku/HW_Massnahmen_Bewertung_2026-08.md`, Abschnitte **9.1** und **9.2**.

Kernpunkte:
- 1.4.18.18 behebt u. a. "lockup issue due in heavy UART loading" (PCN #2E-2026 S. 1 Abschn. 3).
- **Zwei Befunde fuer unseren Code auf 12.12:** `SBTP ... F=01` (btio.h:114, Sniff aus) und
  "CYSPP HIGH beendet SPP" sind laut PCN #2E-2026 S. 1 Abschn. 3 (New Features 3+4) erst in
  18.18 implementiert -> auf 12.12 vermutlich wirkungslos. Sniff-Zustand auf 12.12 noch nicht am
  Geraet geprueft.
- 18.18 gibt es als Quarz-Image (`int-ant`) und LPO-Image (`int-ant_int-lpo`); Herstellerregel:
  LPO-Image nur OHNE Quarz (GitHub-Release v1.4.18.18, "EZ-Serial binaries"). Datenblatt empfiehlt
  den Quarz ("if not, link issue may be occurred", DS S. 27 Fussn. 8/9). Keine ppm-Angabe fuer den
  LPO. -> Q3 bestueckt lassen, Quarz-Image verwenden.
- Neue Module ab Date Code 0926102 kommen mit 18.18, vermutlich LPO-Variante (Werksstandard seit
  16.16, PCN #7C-2024) - Folgerung, nicht belegt; beim ersten neuen Modul pruefen.

## Update 5.109 (Branch `connection-pin`): CONNECTION jetzt direkt an LPC-Pin P0.19 - Diagnose liest GPIO statt I2C

**Hardware (Anwender):** Die `CONNECTION`-Leitung (IF820 Pin 33/P27/CONN_IND) wurde direkt an den
Mikrocontroller **P0[19]** gefuehrt - nicht mehr ueber IC54/Pad IO5. Folge fuer den Code: der Pegel
kommt per einfachem GPIO-Read (`FIO0PIN & CONN_PIN`), ohne I2C-Zugriff und ohne gemeinsamen
IC54-Interrupt.

**Pin-Pruefung vorab (keine Kollision):** P0.19 ist in `hard.h` unbelegt (`USB_PPWR` hat zwar auch
Bit 19, ist aber Port 1). `PINSEL1[7:6]` bleibt 00 = GPIO (Init_Ports setzt dort nur AD02/AD03/
CAP30/CAP31), `FIO0DIR` enthaelt Bit 19 nicht -> Eingang, `PINMODE1[7:6]` bleibt 00 = **interner
Pull-up aktiv** (`PULLUP=0`). Der I2C1-Treiber (dessen SDA1-Alternativpin P0.19 waere) ist im
Projekt abgeschaltet (`RTE_I2C1 0`), SDA-Pin dort ohnehin P0.0. Kein weiterer Init-Code noetig.

**Aenderungen:**
- `hard.h`: `#define CONN_PIN (1<<19)` (Port 0, low aktiv, nur lesen).
- `btio.c` `bt_cyspp_monitor()`: CONNECTION wird direkt von P0.19 gelesen. **Vergleichsanzeige
  CYSPP vs. CONNECTION:** bei jeder Aenderung eines der beiden Pegel eine Zeile mit beiden Werten
  plus Bewertung (`bt_pair_verdict()`: beide LOW = verbunden/konsistent, beide HIGH = idle/
  konsistent, CYSPP LOW + CONNECTION HIGH = Datenmodus ohne vollstaendige Pipe, CYSPP HIGH +
  CONNECTION LOW = Abweichung). Darunter wie bisher Bit7-Richtung und `bt_cyspp_out`.
  Vorher kamen zwei getrennte Zeilen mit je eigenem Aenderungstrigger - ein direkter Vergleich war
  nur durch Zeilen-Zuordnung im Kopf moeglich.
- `btio.c` Force-Disconnect (8->5) VOR/NACH und manuelle Steuerung (8->6): zeigen
  `CONNECTION(P0.19)` statt des alten IC54-Bit5.

**Bewusst NICHT geaendert:** Die produktive `BT_LINK`-Erkennung (`get_com_status()`/
`communication_change()`) liest weiterhin CYSPP (IC54 Bit7). Der Umstieg der Statusquelle auf
CONNECTION (frueher "Stufe B", in 5.103 zurueckgebaut) ist ein eigener, groesserer Schritt - jetzt
mit GPIO statt I2C und mit den inzwischen gefixten Bugs (5.104/5.105) neu zu bewerten, aber erst
nach Auswertung der neuen Vergleichsanzeige am Geraet.

**Am Geraet zu pruefen:** Testmenue 7 (Monitor) bei Verbinden/Trennen: bleiben CYSPP und CONNECTION
im Normalfall konsistent? Gibt es Abweichungsfaelle (v. a. BLE: CONNECTION erst nach CCCD-Write)?
Ohne angeschlossenes CONNECTION-Kabel liest P0.19 wegen des internen Pull-ups dauerhaft HIGH.

**Geaenderte Dateien:** hard.h, btio.c, sprachen/sictxt.c (-> 5.109), CLAUDE.md (Branch-Hinweis).

**Live-Test 5.109 (Geraet 99SC9923, RS232 = COM3, BT-Classic = COM11):** Verbinden/Trennen/Verbinden
funktioniert, die Vergleichsanzeige zeigt idle = beide HIGH, verbunden = beide LOW (konsistent).
**Fehler:** Bei parallel offenem RS232 kamen nach dem Trennen "komische Zeichen", die das RS232-Menue
weiterfuehrten (im Log: "Ihre Auswahl 1...9?0", danach Hauptmenue -> "1" -> Datenausgabe-Abfragen).
Ausserdem beendete jeder Verbinden/Trennen-Moment (comchange) den Monitor sofort (Delta=2) - der
Uebergang selbst war damit nie zu sehen.

## Update 5.110 (Branch `connection-pin`): Datenbruecke am echten CONNECTION-Pegel + Monitor bricht bei comchange nicht mehr ab

**Ursache der Zeichen:** `UART1_IRQHandler` (hard.c) entscheidet per `connect&BT_LINK` (Software-
Zustand), ob ein Byte Benutzereingabe (`rbuf`) oder Modul-/Event-Text (`rbuf1`) ist. Dieser Zustand
wird erst nachgefuehrt, wenn EINT1 -> `comchange` -> Messschleife -> I2C-Read -> `communication_change()`
durchgelaufen sind. Das Modul sendet das `@E,...,BTDIS,...,R=0000`-Event aber SOFORT beim Trennen: die
Bytes landen in dieser Luecke in `rbuf`, `mainmenu()` liest sie unmittelbar als Tastendruck (Ziffern
`0`/`1` aus `...R=0000`/`...0012`). Der Flush `bxi=rxi` in `communication_change()` (5.82) kommt
dann zu spaet - die Bytes sind schon verbraucht. (Selbe Bugklasse wie 5.82/5.89, nur mit dem
Software-Zustand als Schwachstelle.)

**Fix (der eigentliche Nutzen von CONNECTION direkt am GPIO):** Die Datenbruecke gilt im ISR jetzt nur,
wenn `connect&BT_LINK` UND `!bt_cyspp_out` UND der echte Hardware-Pegel `CONNECTION (P0.19) == LOW`
(`BT_CONN_ACTIVE`, btio.h). Sobald das Modul die Datenpipe schliesst, geht CONNECTION HIGH und alle
weiteren Bytes laufen sofort nach `rbuf1` - ohne Software-Verzoegerung, ohne I2C. Per `BT_CONN_GPIO`
(btio.h, 1/0) abschaltbar; auf einem Board OHNE P0.19-Verdrahtung muss er auf 0, sonst liest der Pin
durch den Pull-up dauerhaft HIGH und BT-Eingaben wuerden nach `rbuf1` umgeleitet.

**Shared-State-Pruefung:** Betroffen ist nur der Fall "Software sagt verbunden, CONNECTION HIGH".
Beim Verbinden ist `BT_LINK` ohnehin noch nicht gesetzt (Bytes gehen schon bisher nach `rbuf1`), danach
liegt CONNECTION LOW (im Monitor bestaetigt). `rbuf1` wird laufend durch `bt_sniff_poll()` geleert
(`bxi1` zieht nach, measure.c) und per `rbuf1_full`-Wiederfreigabe (measure.c:368) abgesichert -
kein Deadlock; im ungünstigen Fall werden Bytes verworfen statt falsch als Taste gelesen.

**Offen/zu pruefen:** (a) Sendet das Modul das BTDIS-Event erst NACH dem Loeschen der Datenpipe
(CONNECTION HIGH)? Wenn es das Event davor sendet, bleibt ein Rest der Luecke. (b) BLE: CONNECTION
kommt laut Datenblatt erst nach dem CCCD-Write - Eingaben davor wuerden verworfen (Nutzdaten kommen
ohnehin erst nach dem Subscribe).

**Monitor:** `bt_cyspp_monitor()` beendet sich nur noch bei einer Taste (`getkey()==1`), nicht mehr bei
`comchange` - sonst endete er genau im interessanten Verbinden/Trennen-Moment. Bei `comchange` kurzer
`osDelay(50)`, weil `getkey()` dann sofort zurueckkehrt (kein Spin).

**Geaenderte Dateien:** hard.c, btio.h, btio.c, sprachen/sictxt.c (-> 5.110).

## Update 5.111: Ringpuffer-Review - Vollpruefung korrigiert, UART0-Ueberlaufschutz

**Anlass:** Nach 5.110 (Pufferproblem "Zeichen nach dem Trennen") Anwenderwunsch, alle Ringpuffer zu
reviewen. Bestand: `rbuf` (UART0/UART1), `rbuf1` (UART1 Command-Mode), `pbuf` (UART0 Plus / UART1
MQTT), `gbuf` (UART2 GPS) - alle 256 Byte mit `uchar`-Indizes (natuerlicher Wrap), Verbraucher-Index
`bxi`/`bxi1`/`bpi`/`bx2`, Erzeuger-Index nur im ISR.

**Befund 1 - Vollpruefung greift an genau einer Position nicht (alle vier Ringe):** `bxi!=(rxi+1)`
vergleicht `uchar` mit `int`: bei `rxi==255` ist `rxi+1 == 256` und kann nie gleich `bxi` sein. Steht
`bxi` dann auf 0, gilt der Puffer faelschlich als "nicht voll", `rxi` springt auf 0 und gleicht `bxi`
-> alle 255 ungelesenen Bytes wirken wie "leer", ohne Ueberlaufmeldung/Interrupt-Abschaltung. Nur bei
echtem Ueberlauf relevant (1 von 256 Positionen). **Fix:** `(uchar)(rxi+1)` an allen fuenf Stellen
(hard.c: MQTT-`pbuf`, `rbuf1`, `rbuf`, `gbuf`; plus die neuen UART0-Pruefungen).

**Befund 2 - UART0-ISR ohne Ueberlaufschutz** (`rbuf` und Plus-`pbuf`): bei Verbraucher >255 Byte im
Rueckstand (ca. 22 ms bei 115200 Baud; `mainmenu` verarbeitet max. 16 Byte je Hauptschleife) wurden
ungelesene Bytes ueberschrieben bzw. der Puffer wirkte wieder leer. **Fix:** ist der Puffer voll, wird
das neue Byte per Dummy-Read verworfen und `u0_ovf` hochgezaehlt (wie bei `gbuf`). Bewusst KEIN
Interrupt-Abschalten wie bei UART1, weil UART0 keine Hardware-Flusskontrolle hat (RX-FIFO liefe sonst
in Overrun). Die aeltesten Bytes bleiben dadurch unversehrt erhalten. `u0_ovf` wird am Ende des
CYSPP-Monitors (Testmenue 7) angezeigt.

**Befund 3 - Ausreisser `gsmio.c:410` `rxi=bxi;`:** schrieb den Erzeuger-Index aus einem Thread (alle
anderen Flush-Stellen machen `bxi=rxi`). Wirkung dieselbe (Puffer leer), aber Kollisionsrisiko mit dem
ISR. **Angeglichen** auf `bxi=rxi;`.

**Weitere Beobachtungen (nicht geaendert):** (a) Flushes zu festen Zeitpunkten (5.82/5.83/5.88/5.93)
koennen strukturell nicht greifen, weil das Menue die Bytes live liest - wirksam waren nur die Routing-
Fixes (5.89, 5.110). (b) Modul-Events in `rbuf1` setzen `bt_time` zurueck (`hard.c`, rbuf1-Zweig): ein
geschwaetziges Modul haelt den Sitzungs-Timeout am Leben. (c) `rbuf1` ist ueber `bt_sniff_poll()`
(measure.c) immer geleert, die Wiederfreigabe `measure.c:368` haengt am selben Index `bxi1` - kein
Deadlock. (d) Der `rbuf_full`-/`rbuf1_full`-Interrupt-Abschaltweg bleibt fuer UART1 unveraendert.

**Shared-State-Pruefung:** Nur ISR-Pruefausdruecke (ein `(uchar)`-Cast je Stelle) und der neue
UART0-Verwerfzweig wurden angefasst - keine Index-/Flag-Semantik der Verbraucher. Der UART0-Zweig
aendert das Verhalten nur im bisherigen Ueberlauffall (vorher: Datenverlust/Verwuerfelung).

**Nicht belegt:** Die Fehler wurden nicht am Geraet provoziert (Probe war angeboten, vom Anwender
verworfen: "bau den Fix einfach ein"). Am Geraet pruefbar: Testmenue 7 beenden und `u0_ovf` ansehen;
bei normaler Nutzung muss er 0 bleiben (>0 nur bei Bursts, z. B. grosse Texteingabe ins RS232-Terminal).

**Geaenderte Dateien:** hard.c, hard.h, gsmio.c, btio.c, sprachen/sictxt.c (-> 5.111).

## Update 5.112: SIM-Pruefung beim Hochfahren (+CPIN: READY), sonst Fehlerprotokoll

**Anlass (Anwender, 2026-10-02):** Es gibt Geraete, bei denen die SIM-Karte nicht erkannt wird, das fiel
bisher beim Hochfahren nicht auf. Wunsch: Ist LTE in den Parametern aktiviert, muss beim Hochfahren ein
`+CPIN: READY` kommen, sonst Eintrag ins Fehlerprotokoll.

**Bestand:** `atcpin()` prueft zwar per `AT+QSIMSTAT?` auf F12009 (5.50), laeuft aber nur bei der
geplanten Registrierung bzw. manuell (Menue) - nicht beim Boot. Beim Power-On wurde bisher nur
`test_gsm(1)` (AT/OK) gemacht, das Modem danach gleich wieder ausgeschaltet.

**Neu:** `gsm_sim_check()` (gsmio.c), aufgerufen in `main.c` im Power-On-Zweig direkt nach erfolgreichem
`test_gsm(1)` (Modem ist dann noch an, vor dem GPS-Test und vor `gsm_power(0)`):
- **Nur bei aktiviertem LTE:** der Aufruf liegt im Zweig `if (fp.gsm)` und nur nach erfolgreichem
  AT-Test; zusaetzlich bricht die Funktion bei `fp.gsm==0` sofort ab (Rueckgabe -1).
- Schaltet per `gsm_power(2)` UART1/MUX auf das Modem und fragt bis zu 8x `AT+CPIN?` ab (je ~0,5 s
  Wartezeit + 1 s Pause - die SIM-Initialisierung braucht nach dem Einschalten einige Sekunden und
  antwortet zunaechst "SIM busy").
- `+CPIN: READY` (und nicht "NOT READY") -> OK, kein Eintrag.
- `+CPIN: SIM PIN` -> SIM ist erkannt, PIN noch nicht eingegeben. **Bei konfigurierter PIN
  (`fp.simpin!=0`) ist das beim Boot der Normalfall** (`atcpin()` setzt die PIN erst bei der ersten
  Registrierung) und gilt als OK. Ohne konfigurierte PIN -> **F12002** (SIM-PIN-Problem).
- Alles andere (nie READY, "NOT READY", `+CME ERROR`, keine Antwort) -> **F12009** "SIM-Karte nicht
  erkannt" per `puterror(...,-1)` (Terminalausgabe + `protocol()` ins Flash-Fehlerprotokoll, wie bereits
  `F12001` beim Einschalten).
- Stellt danach den MUX-Zustand wie `test_gsm(1)` her (`FIO0CLR=CSAF`).

**Abweichung zur Formulierung "muss READY geben":** "SIM PIN" bei konfigurierter PIN zaehlt bewusst
NICHT als Fehler, sonst gaebe jedes Geraet mit PIN-geschuetzter SIM bei jedem Boot einen falschen
Fehlereintrag. Muss auch der PIN-geschuetzte Fall als Fehler gelten, ist das eine Zeile.

**Nicht geaendert:** Die bestehende `QSIMSTAT`-Pruefung in `atcpin()` (F12009 bei der Registrierung).
Der Boot-Test nutzt bewusst `CPIN` (Anwenderwunsch) - `+CPIN: SIM PUK` wird wie "nicht bereit" als
F12009 gemeldet (nicht als eigener Code).

**Nebenwirkungen/zu beachten:** (a) Ohne SIM verlaengert sich der Boot im Fehlerfall um bis zu etwa 12 s
(8 Versuche); mit SIM kommt READY normalerweise im ersten oder zweiten Versuch. (b) Bei jedem
Power-On ohne SIM entsteht ein Protokolleintrag (keine Entdoppelung - gewuenscht: "Eintrag ins
Fehlerprotokoll"). (c) Nicht am Geraet getestet - zu pruefen: mit SIM (READY, kein Eintrag), ohne SIM
(F12009 + Boot-Dauer), mit PIN-geschuetzter SIM und konfigurierter bzw. fehlender PIN.

**Geaenderte Dateien:** gsmio.c, gsmio.h, main.c, sprachen/sictxt.c (-> 5.112).

## Update 5.113: BT-Diagnose-Menue im Standardformat (eine Zeile je Punkt, normaler Prompt)

**Anlass (Anwender, Screenshot):** Die BT-Diagnose sah "hasslich" aus. In 5.108 war nur die verrutschte
Meldung nach `/RFAC` behoben worden - das Menue selbst nicht. Ausserdem erschien "Layout" dort versprochen.

**Befund (Ist-Zustand):** drei langgezogene Textzeilen mit Spalten ("1 = ...   2 = ...   3 = ..."),
dazu zwei `comchange_count`-Debugzeilen (5.69) vor und nach der Eingabe, **kein** normaler Prompt
(Eingabe-Echo stand allein auf einer Zeile) und kein Standardkopf. Die manuelle CYSPP-Steuerung (8->6)
hatte dasselbe Muster plus Meldungen direkt hinter dem Eingabe-Echo.

**Neu (Format wie Testmenue/Bluetooth-Menue):** Kopf `BT-Diagnose:`, jeder Punkt in eigener Zeile
ueber `put_menuitem()`, Abschluss `select('9',1)` -> "9. zurueck" und "Ihre Auswahl 1...9?". Das
Eingabe-Echo steht direkt hinter dem Prompt, Folgemeldungen beginnen in neuer Zeile. Die
`comchange_count`-Diagnose (TEMPORAER, 5.69) erscheint nur noch bei Auffaelligkeit (`Versuche>0` oder
`Delta>0`) als eine Zeile `[comchange_count=..., Delta=..., N Versuche]`; im Normalfall ist das Menue
frei davon (der CYSPP-Monitor zeigt die Zaehler weiterhin). Gleiches Format fuer 8->6.

**Bewusst unveraendert:** Menueziffern (1-6, 9) und der Kopftext `BT-Diagnose` - `ble_mainboard_test.py`
navigiert ueber den Marker "BT-Diagnose" und sendet `3` (Transfer-Test).

**Nicht am Geraet geprueft** (Kompilieren ohne Fehler/Warnungen; Sichtkontrolle am Terminal steht aus).

**Geaenderte Dateien:** btio.c, sprachen/sictxt.c (-> 5.113).

## Update 5.114: Einheitliche Einrueckung/Zeilenumbrueche in ALLEN BT-Diagnose-Ausgaben

**Anlass (Anwender):** "Mir geht es um die Einrueckungen und Zeilenumbrueche. Das soll konsistent
aussehen. Jeder Punkt bekommt eine neue Zeile." 5.113 hatte nur die Menueliste angeglichen; die Ausgaben
der Werkzeuge selbst waren uneinheitlich (Titel mal buendig, mal mit 1 Leerzeichen, Details mit 1 oder
3 Leerzeichen, mehrere Werte kommagetrennt in einer Zeile, Meldungen ohne Zeilenende).

**Festgelegtes Format (gilt fuer alle Diagnose-Werkzeuge in btio.c):**
- **Titel** buendig links, endet mit `:` (z. B. `Force-Disconnect:`, `Vorher:`, `Zustand:`).
- **Detailzeilen** genau **2 Leerzeichen** eingerueckt - dasselbe Mass wie `bt_command()` (`  > cmd` /
  `  < resp`), damit sich alles in einer Sitzung einheitlich liest.
- **Ein Wert je Zeile**, Werte-Spalte ausgerichtet (`  CYSPP bit7:         HIGH`).
- **Ergebnis-/Hinweiszeilen** als `  -> ...`.
- **Jede Meldung endet mit Zeilenumbruch**; Folgeausgaben beginnen in neuer Zeile.
Umgesetzt ueber kleine Hilfsfunktionen `bt_key()`, `bt_kv()`, `bt_kvn()`, `bt_lvl()`, `bt_dir7()` und
`bt_pin_state()` (btio.c, vor `bt_cyspp_monitor()`); Eingabeaufforderung und "9. zurueck" weiterhin
generisch ueber `select()` (`T_ausw`, sio.c) wie in allen Menues.

**Angepasst:** CYSPP/CONNECTION-Monitor (Kopf, Zustandsblock je Pegelwechsel mit je einem Wert pro
Zeile, Abschlussblock), Force-Disconnect (`Vorher:`/`Nachher:` je vier Zeilen), manuelle CYSPP-
Steuerung (`Status:`-Block), Contention-Test, Transfer-Test, Event-Sniff (Kopf und Ende), Factory-Reset
(inkl. `WICHTIG:`-Block), alle "nur IF820"-Hinweise, die `comchange_count`-Auffaelligkeitszeile.

**Bewusst nicht angefasst:** Die BT-Init-Meldungen im Boot-Log (` Step ...`, ` BT-Cfg: ...`, ` BT-Name: ...`,
1 Leerzeichen Einrueckung) - eigenes Format des Initialisierungslogs, nicht Teil der Diagnose-Menues.
Menueziffern und der Kopftext `BT-Diagnose` bleiben (`ble_mainboard_test.py` navigiert darueber).

**Nicht am Geraet geprueft** (Kompilieren ohne Fehler/Warnungen; Sichtkontrolle am Terminal steht aus).

**Geaenderte Dateien:** btio.c, sprachen/sictxt.c (-> 5.114).

## Update 5.115 (Branch `connection-pin`): CYSPP/CONNECTION-Monitor als Hintergrundtask - TEMPORAER

**Anlass (Anwender, Test von 5.114):** Befindet sich das Menue nicht im Hauptmenue (z. B. im Monitor),
wird bei einem BT-Connect keine PIN abgefragt, und es geht nicht weiter. Verbinden vor dem Monitor
(Hauptmenue, BT, PIN, dann Testmenue 7) zeigte korrekt **beide LOW, konsistent** - P0.19 reagiert also.

**Ursache (mein Fehler aus 5.110):** `bt_cyspp_monitor()` lief blockierend innerhalb von `mainmenu()`
und hielt damit die Hauptschleife an, in der `communication_change()` laeuft (`measure.c:307`). Ein BT-
Connect wurde waehrend des Monitors nicht verarbeitet (kein Banner, keine PIN-Abfrage). In 5.109 ging
es nur, weil der Monitor bei `comchange` abbrach; das hatte 5.110 entfernt. Zusaetzlich waeren die
Uebergaenge selbst (Verbinden, Trennen bei RS232 im Hauptmenue = Test des 5.110-Fixes) mit einem
blockierenden Monitor nicht beobachtbar.

**Fix:** Hintergrund-Monitor nach dem Muster von `bt_sniff_poll()`: `Testmenue 7` startet ihn und kehrt
sofort zurueck (nochmal `7` = beenden, sonst Selbstende nach 5 min); `bt_monitor_poll()` wird einmal je
Hauptschleifendurchlauf aus `measure.c` aufgerufen, fragt alle 100 ms IC54 Bit7 und P0.19 ab und gibt nur
bei Pegelaenderung einen `Zustand [+ms]:`-Block aus - **nur ans RS232-Terminal** (`connect&=~UART1`,
`BT_LINK` bleibt gesetzt, weil die UART1-ISR-Weiche es liest). Kein I2C-Zugriff bei aktivem GSM-/MQTT-
Thread (`osActiveThread`, wie `communication_change()`).

**⚠ TEMPORAER (Anwenderentscheidung 2026-10-14) - muss zurueckgebaut werden:** Nur fuer den CONNECTION-
Test (`Doku/Testplan_CONNECTION_P0-19.md`). **Rueckbau:** `bt_monitor_poll()` + `mon_*`-Variablen
(btio.c), Aufruf (measure.c), Deklaration (btio.h) und "(ein/aus)" im Testmenue-Text (sicom.c)
entfernen; `bt_cyspp_monitor()` auf die blockierende Fassung aus Commit `d6f8bb8` (5.114) zuruecksetzen
oder - mit dem uebrigen CYSPP-Diagnosecode - ganz entfernen. Vermerk steht im Code (btio.c, measure.c)
und in `CLAUDE.md` ("Aufraeumen"). Nicht vergessen: ein spaeter wieder eingefuehrter blockierender
Monitor darf nicht erneut den `comchange`-Abbruch weglassen (Ursache dieses Updates).

**Nicht am Geraet geprueft:** Das Verhalten des Hintergrundmonitors (Verbinden/Trennen waehrend der
Beobachtung) - Gegenstand von Testplan T1-T6.

**Geaenderte Dateien:** btio.c, btio.h, measure.c, sicom.c, sprachen/sictxt.c (-> 5.115),
Doku/Testplan_CONNECTION_P0-19.md (neu), CLAUDE.md.

**Testergebnisse CONNECTION an P0.19 (Board 99SC9923, Firmware 5.115, 2026-10-14; Details im Testplan):**
- **T1 Idle:** beide HIGH, kein Flackern, `comchange_count` stabil - kein externer Pull-up noetig.
- **T2/T3 Classic verbinden, PIN, Betrieb:** beide LOW gleichzeitig, PIN-Prompt einmal, PIN wird von der
  5.110-Weiche akzeptiert, Menues reagieren, keine weiteren Bloecke.
- **T4/T5 sauber trennen/neu verbinden (2 Laeufe + Zusatzzyklen):** beide HIGH gleichzeitig, **keine
  Fehlzeichen** am RS232 (5.110-Fix bestaetigt), PIN-Prompt je Verbindung einmal.
- **T6 hart trennen:** (a) Terminalfenster schliessen und (b) Bluetooth am PC aus: beide Pegel gehen jeweils
  gleichzeitig auf HIGH (ca. 1,2 s bzw. < 18 s), kein Split-Brain, kein Haengen. Zusaetzlich ein
  **echter Funkabriss** (nur Zufallstreffer, erster Connect nach BT-Reset am PC, COM11 blieb leer): beide
  Pegel blieben 19,8 s LOW (= Link-Supervision-Timeout `0x7D00` = 20 s) und gingen **gemeinsam** auf HIGH,
  das Geraet erholte sich selbst. **CONNECTION weicht in keinem der beobachteten Faelle von CYSPP ab.**
- **Einordnung:** Die "20 s"-Beobachtungen auf 26SC9983 (Quarz-Defekt) passen zu diesem Timeout - ein
  instabiler Funklink faellt nach 20 s auf - und haben mit Leerlauf nichts zu tun (plausibel, nicht bewiesen).
- **T7 (60 s Leerlauf):** noch offen - der erste Versuch war ungueltig (Monitor mit zweitem `7` wieder
  abgeschaltet, Leerlaufzeit nicht erkennbar). **T8 (BLE), T9, T10:** noch offen.

## Update 5.116: Testmenue-Zeile 7 zeigt den Monitor-Zustand (TEMPORAER)

**Anlass:** `7` schaltete den Hintergrund-Monitor mehrfach ungewollt wieder aus (statt mit `9` das Menue zu
verlassen), weil die Beschriftung "(ein/aus)" den Zustand nicht zeigte.
**Fix:** `bt_monitor_active()` (btio.c/.h); die Testmenue-Zeile lautet jetzt `7. CYSPP monitor (7 = starten)`
bzw. `7. CYSPP monitor (laeuft - 7 = stoppen)` (sicom.c). **TEMPORAER wie der Monitor selbst** - Rueckbau
zusammen mit ihm (Vermerke in btio.c und CLAUDE.md erweitert).
**Geaenderte Dateien:** btio.c, btio.h, sicom.c, sprachen/sictxt.c (-> 5.116), CLAUDE.md.

## Update (kein Versionssprung): CONNECTION-Test T7/T8 - BLE zeigt, was CONNECTION wirklich bedeutet

**T7 (Classic, 60 s Leerlauf):** bestanden - Antwort sofort, kein Pegelwechsel waehrend der Sitzung.

**T8 (BLE, `ble_mainboard_test.py --mode smoke --name VIASIS_99SC9923 --no-rs232`, Firmware 5.116):**
Script-Ergebnis `passed` (Subscribe nach 35 ms quittiert, Banner und `PIN = ` per BLE empfangen, PIN
akzeptiert, Hauptmenue erreicht, Verbindung hielt 8 s). Der Hintergrund-Monitor zeigte dabei die
**erste echte Abweichung** zwischen den beiden Signalen:
- `+110880 ms`: `CYSPP bit7: HIGH`, `CONNECTION P0.19: LOW` -> "ABWEICHUNG (unerwartet)"
- `+113851 ms` (ca. 3 s spaeter): beide LOW, danach Banner/PIN-Prompt (CYSPP geht mit dem Subscribe)
- `+127045 ms` (Trennen): beide gemeinsam HIGH.

**Deutung:** `CONNECTION` ist "Verbindung steht" und geht bereits beim Verbindungsaufbau auf LOW (BLE-Link),
nicht erst bei vollstaendiger Datenpipe (so nur sinngemaess im Datenblatt gelesen - gemessen ist: Link).
`CYSPP` ist "Datenpipe steht" und geht erst nach dem Subscribe (CCCD-Write) auf LOW. Bei Classic SPP fallen
beide zusammen (T2-T6: immer gleichzeitig). Die ~3 s Differenz entsteht beim Windows-BLE-Aufbau (GATT-
Discovery vor dem Subscribe), bei anderen Zentralen kann sie abweichen.

**Entscheidung/Folgerung:**
- **Stufe B ("`BT_LINK` aus CONNECTION") ist damit sachlich widerlegt:** die Verbindungsbehandlung
  (`Init_BT_ch`, `startmessage`, PIN-Prompt) wuerde bei BLE ca. 3 s VOR dem Subscribe laufen - das Banner
  ginge verloren (aehnlich dem urspruenglichen BLE-Fehler). `BT_LINK` bleibt bei CYSPP.
- **Die 5.110-Weiche ist bei BLE korrekt:** Bruecke gilt bei `BT_LINK` (CYSPP-basiert, erst nach Subscribe)
  UND CONNECTION LOW - ab dem Subscribe sind beide LOW, die PIN kam per BLE an.
- **Nutzen von CONNECTION bleibt:** als reiner "Link steht"-Indikator und fuer die Diagnose (Abweichung
  CYSPP/CONNECTION sichtbar). Fuer die Split-Brain-Erkennung gab es bei Classic keinen Unterschied.
- Noch nicht beobachtet: Fall "CYSPP LOW bei CONNECTION HIGH" (haengende Datenpipe ohne Link).

**Nebenbefund (Script):** Nach dem eigenen Trennen meldet `ble_mainboard_test.py` kurz "DISCONNECT (vom
Geraet ausgeloest)" und gleich danach "Sauber getrennt (durch uns)" - wirkt wie eine kosmetische Eigenheit
des Disconnect-Callbacks (Monitor zeigt einen sauberen Wechsel), nicht geprueft.

**T9/T10 (abgeschlossen):** Classic-Cycle-Test 10/10 bestanden, am RS232 pro Zyklus Banner/PIN/Hauptmenue ohne
Fehlzeichen; `UART0-RX verworfen: 0`; Protokoll ohne Fehlereintraege. **Testplan `Doku/Testplan_CONNECTION_P0-19.md`
damit komplett durchlaufen (T0-T10 ok).** Nebenbefund: Protokollzeitstempel bei ungestellter Uhr unplausibel
(`I32 ... 17:03:13` liegt nach der Geraetezeit 16:52:21).

**Noch zu entscheiden:** (1) Rueckbau des temporaeren Hintergrund-Monitors (siehe 5.115/5.116, Vermerke in
btio.c/CLAUDE.md). (2) Ob `BT_CONN_GPIO 1` (5.110-Weiche) produktiv bleibt - hardwareabhaengig, auf Boards ohne
P0.19-Verdrahtung muss er auf 0. (3) Welche Aenderungen vom Branch `connection-pin` nach `LTE-Update`
uebernommen werden: allgemein gueltig sind 5.104 (BT_LINK-Pegelvergleich), 5.105 (Contention-Test-Schutz),
5.111 (Ringpuffer), 5.112 (SIM-Pruefung), 5.113/5.114 (Menueformat); hardwareabhaengig sind 5.109/5.110
(P0.19, Weiche) und der temporaere Monitor 5.115/5.116.


## Update 5.117: Ymodem-Download scheiterte am 1. Datenblock - CTS-Timeout in putb() verwarf Bytes

**Symptom (Board 99SC9923, 5.116, 2026-10-14):** Nach dem Flash-Schreiben (419430 Messwerte) schlugen alle
Downloads (Classic und BLE) fehl: Ymodem-Header und ACK ok, der 1. Datenblock kam am PC mit ~1023-1025 statt
1029 Byte an, der PC sendete nach ~1,9 s NAK, das Gerät wiederholte den Block - ebenfalls zu kurz - bis zum
Abbruch (F13010 Kommunikations-Protokollfehler). Im Fast-Lauf (100 Messwerte) trat derselbe Fehler beim 1. Versuch
ebenfalls auf, dort half erst der Retry. Auch der 5.108-Lauf vom 2026-10-01 zeigte "Retries 3" - der Fehler ist
also nicht neu und nicht durch 5.109-5.116 entstanden.

**Beleg (Zaehler im Info-Menue nach dem fehlgeschlagenen Lauf):** `W11015 CTS Timeout` direkt nach dem ersten
`/PING`, `ctswait=30` (= 6 Versuche x 5 Bytes), `TXstuck=0`. RS232 (UART0-Spiegel) zeigte alle 6 Versuche
vollstaendig. Das Modul bremst am Ende des ersten Blocks laenger als 50 ms per CTS.

**Ursache:** `putb()` (sio.c) wartete je Byte hoechstens `CTS_WAIT_MS` = 50 ms auf CTS-LOW und verwarf das
Byte dann mit `return(-1)`. `sendblock()` (xmodem.c) wertet den Rueckgabewert nicht aus. Die verworfenen Bytes
fehlten im Block; der Retry traf dieselbe Bremse wieder. Die 50 ms waren als Totmodul-Erkennung gedacht (5.59
hatte schon den FIFO-Stau auf 1 s gesetzt, die CTS-Schleife aber nicht angepasst).

**Fix (5.117, sio.c):** Bei aktiver BT-Datenverbindung (`connect&BT_LINK`) wartet `putb()` bis zu
`CTS_WAIT_LINK_MS` = 1000 ms auf CTS-LOW. Laeuft das ab (Link tot), schaltet `cts_stalled` auf die kurzen 50 ms
zurueck, bis CTS wieder LOW ist - das begrenzt die Blockadezeit bei Funkabriss. GSM/Kommandomodus
(ohne BT_LINK) unveraendert 50 ms. Neuer Diagnosezaehler `bt_cts_drop` (verworfene Bytes) im Info-Menue als
`ctsDrop=` neben `ctsTO=`.

**Verifikation:** Build 0 Error(s), 0 Warning(s). **Am Geraet noch nicht getestet.** Test: `ble_mainboard_test.py
--mode receive --transport classic` (und BLE) mit 419430 Messwerten; erfolgreich, wenn der Download
durchlaeuft und `ctsDrop=0`.


## Update 5.118: Sitzungszaehler beim BT-Trennen als eine Zeile (TEMPORAER, nur Debug)

Beim Trennen einer BT-Verbindung gibt die Firmware eine Zeile `[BT-Sitzung beendet] TX=.. ctswait=.. ctsDrop=..
TXstuck=.. lost_ms=..` nur ans Terminal aus (`bt_session_summary()`, btio.c; Aufruf in libtool.c). Der
RS232-Sniffer des Testskripts schreibt sie in den Trace - die Zaehler muessen nicht mehr von Hand im Info-Menue
abgerufen werden. Reine Anzeige, kein Eingriff in die Uebertragung. **TEMPORAER:** nach Abschluss der
CTS-/Ymodem-Untersuchung (5.117) wieder entfernen, Hinweis in CLAUDE.md ("Aufraeumen").
Build 0 Error(s), 0 Warning(s); am Geraet nicht getestet.


## Verifikation 5.117/5.118 am Geraet (Board 99SC9923, 2026-10-14): Ymodem-Download laeuft durch

- **Fast-Suite (100 Messwerte)** `2026-10-14_16-32-36`: bestanden (104 s). In allen BT-Sitzungen `ctsDrop=0`,
  `TXstuck=0`; Classic-Download `ctswait=0`, BLE-Downloads `ctswait` 1-2. Kein Retry beim 1. Datenblock (mit 5.116
  war im Fast-Lauf ein NAK-Retry noetig).
- **Grosser Fall (419430 Messwerte, Classic)** `2026-10-14_16-35-44`: **bestanden** - 4.199.424 Byte in 4101
  Bloecken, 561,9 s, 7474 B/s, **Retries 0**. Sitzungszeile: `TX=4273086 ctswait=1270 ctsDrop=0 TXstuck=0
  lost_ms=14679`. Das Modul bremst also 1270 Mal per CTS (zusammen ~14,7 s von 562 s), es geht aber kein Byte
  mehr verloren. Mit 5.116 scheiterte derselbe Test am 1. Datenblock (F13010).
- **Noch offen:** gleicher grosser Test ueber BLE; Wiederholung zur Absicherung (Fehler trat vorher nicht bei jedem
  Lauf auf); Vergleich mit 5.99 (`sism555/fw_5.99/`, nicht committet) nur noch noetig, wenn der Fehler wieder
  auftritt; Rueckbau von `bt_session_summary()` (5.118, TEMPORAER) nach Abschluss.


## Dauertest 5.118 am Geraet (Board 99SC9923, 2026-10-15): zwei komplette Modul-Suiten bestanden

**Laeufe:** `Testreports/2026-10-15_08-16-38_VIASIS_99SC9923_module-suite` (08:16-09:56) und
`.../2026-10-15_10-00-52_...` (10:00-11:40), je ~99 min, Firmware 5.118 (enthaelt 5.117), RS232-Sniffer auf COM3 aktiv.
Beide Laeufe **passed**, alle 11 Phasen je Lauf: Classic Smoke, Classic 12 Zyklen (Haltezeiten 0-300 s), BLE Smoke,
BLE 12 Zyklen, Flash schreiben (419430 Messwerte, je 161,2 s), 3x Classic- und 3x BLE-Ymodem-Download.

| Messgroesse | Lauf 08:16 | Lauf 10:00 |
|---|---|---|
| Classic-Zyklen 12/12, PIN+Menue ok | ja (Connect 50-1751 ms) | ja (48-1477 ms) |
| BLE-Zyklen 12/12, PIN+Menue ok | ja (Connect 3,1-9,2 s) | ja (3,1-5,5 s) |
| Downloads je 4.199.424 Byte / 4101 Bloecke | 6/6, Retries 0 | 6/6, Retries 0 |
| Download Classic | 7303 B/s (575 s) | 7480 B/s (561 s) |
| Download BLE | 6559 B/s (640 s) | ca. 6,6 KB/s (625-640 s) |
| `ctsDrop` / `TXstuck` in allen 33 BT-Sitzungen | 0 / 0 | 0 / 0 |
| F-/W-Codes, Watchdog, Reset auf RS232 | keine | keine |

**Pruefungen / Querbezuege (alle stimmig):**
- `TX` je Download-Sitzung ist in **allen 12 Downloads identisch: 4.220.641 Byte** - ein einziger Retry (+1029) oder
  verworfenes Byte wuerde sich sofort zeigen. Das ist der staerkste Beleg dafuer, dass 5.117 den Ymodem-Fehler
  (Update 5.117) behoben hat.
- **CTS-Bremse nur bei Classic:** `ctswait` je 4,2-MB-Download Classic 1426-1598 (Zeitverlust 15-18 s von ~570 s,
  also ~3 %), BLE nur 2-9 (< 0,1 s). Das Modul bremst per CTS nur auf dem Classic-Pfad; dort greift die
  CTS-Wartezeit-Aenderung von 5.117 (vorher: 50-ms-Limit verwarf Bytes).
- Exportdateien durchnummeriert `_019`...`_024` (Lauf 1) und `_025`...`_030` (Lauf 2) - lueckenlos, es gab keine
  versteckten oder wiederholten Exporte.
- UART0-Spiegel: Sniffer zaehlte 25.384.820 bzw. 25.384.897 Byte (= 6 Downloads x ~4,22 MB) in beiden Laeufen -
  praktisch identisch.
- 5.116 scheiterte bei gleichem Test am 1. Datenblock (F13010); der Fast-Lauf desselben Tages brauchte dort einen
  NAK-Retry. Diese Retries sind mit 5.117/5.118 verschwunden (Retries 0 in 12/12 Downloads).

**Unstimmigkeiten im Testskript/Bericht (kein Firmware- oder Testergebnisfehler, `ble_mainboard_test.py`):**
1. **Berichte werden ueberschrieben:** `write_report()` schreibt je Art immer dieselbe Datei (`download.json`,
   `cycle.json`). `phase()` in `run_module_suite()` erkennt neue Berichte per Dateimengen-Differenz; nur der erste
   Lauf je Art wird gefunden. Folge: In `module-suite.json` und im HTML (Tabelle "Ymodem-Downloads", Zyklen) stehen nur
   Classic Download 1/3 und die Classic-Zyklen; fuer die anderen 5 Downloads und die BLE-Zyklen ist `report: null`,
   die Ordner-Dateien `download.json`/`cycle.json` enthalten nur den letzten Lauf (BLE). Das Ergebnis `passed`
   stimmt trotzdem (Rueckgabecode); die Einzelwerte sind im `trace.ndjson` und in den `BT-Sitzung`-Zeilen.
2. **`unexpected_disconnect: True` bei jedem erfolgreichen BLE-Smoke** (`disconnect_reason:
   hold_time_elapsed_still_connected`): der Disconnect-Callback setzt das Flag auch beim eigenen, gewollten Trennen
   (`ble_mainboard_test.py` ~Z. 813). Das Wort "vom Geraet ausgeloest" im Log ist dadurch irrefuehrend.
3. **Ymodem-Dateigroesse wird nicht geparst:** Log "Groesse=None", `filesize: null` - der Test kann die gemeldete
   Groesse (4.199.420) nicht gegen die empfangenen 4.199.424 Byte (Blockauffuellung) pruefen. Es gibt ausserdem keine
   Inhaltspruefung ueber die Block-CRC hinaus (Dateiinhalt der 12 Downloads wird nicht verglichen).
4. **Sitzungszeile eine Phase verschoben:** Die Zeile `[BT-Sitzung beendet]` (5.118) erscheint erst, wenn die
   Firmware das Trennen erkennt, und wird daher im Trace der **folgenden** Phase zugeordnet (z. B. steht der
   Flash-Schreiben-Sitzung `TX=52733` unter "Classic Download 1/3"). Beim Auswerten um eine Sitzung versetzt lesen
   (33 Zeilen fuer 33 Sitzungen, Reihenfolge stimmt).
5. **BLE-Smoke schreibt keine Verbindungs-Events in den Trace** (nur `marker_found`), die Smoke-Zeiten stehen nur in
   `smoke.json`.

**Weitere Auffaelligkeit (Firmware, bekannt):** Die Exportdateinamen tragen das Geraetedatum `141026`, am Testtag war
aber der 15.10.2026 - die Geraeteuhr ist nicht gestellt/driftet (siehe T10 im Testplan CONNECTION: Protokollzeiten
bei ungestellter Uhr unplausibel).

**Fazit:** 5.117/5.118 bestehen den kompletten Dauertest auf Classic und BLE zweimal hintereinander fehlerfrei.
Offen: Vergleichslauf mit 5.99 (`sism555/fw_5.99/`, nur noetig, falls das Problem wiederkehrt); Rueckbau von
`bt_session_summary()` (5.118) und des CYSPP/CONNECTION-Monitors (5.115/5.116); Entscheidung `BT_CONN_GPIO`; Uebernahme
der allgemeinen Aenderungen (5.104/5.105/5.111/5.112/5.113/5.114/5.117) nach `LTE-Update`; Behebung der
Skript-Unstimmigkeiten 1-3.

**Nachtrag 2026-10-15: Skript-Unstimmigkeiten 1-3 behoben** (`ble_mainboard_test.py`, offline mit Beispieldaten
getestet, noch nicht in einem echten Lauf):
1. `collect_phase_report()` ersetzt die Mengendifferenz: je Phase wird der neueste seit Phasenstart geaenderte Bericht
   gelesen und zusaetzlich als `phase_NN_<Phase>.json` gesichert - Gesamtbericht/HTML enthalten damit alle Downloads,
   Zyklen und BLE-Phasen.
2. Der Disconnect-Callback des BLE-Smoke ignoriert das eigene, gewollte Trennen (`unexpected_disconnect` bleibt bei
   erfolgreichem Test `False`).
3. Die Ymodem-Dateigroesse wird nach dem ersten Nullbyte des Header-Blocks gelesen (Beispiel `4199420`); am Ende wird
   `filesize <= bytes < filesize+1024` geprueft (`size_ok`), ein abgeschnittener Empfang schlaegt fehl.
Punkte 4 (Sitzungszeile eine Phase verschoben) und 5 (BLE-Smoke ohne Trace-Events) bleiben offen.


## Beobachtung 2026-10-19: BLE-Download nach 4 Tagen Laufzeit nur noch halb so schnell (Board 99SC9923, 5.118)

**Lauf:** `Testreports/2026-10-19_08-23-08_VIASIS_99SC9923_module-suite` (Gerät zuvor 4 Tage am Stück eingeschaltet,
5.118). Der Test lief nur teilweise: **Classic Smoke fehlgeschlagen** (Verbindung steht nach 0,5 s, aber kein
Banner/`PIN = ` innerhalb 8 s, obwohl die Firmware die 70 Byte Banner an UART1 gesendet hat), dadurch Classic-Phasen
übersprungen. BLE-Smoke, 12 BLE-Zyklen, Flash schreiben und 3 BLE-Downloads bestanden (Retries 0, `ctsDrop=0`,
Größenprüfung `4199420` ok).

| Messgröße | 2026-10-15 (frisch eingeschaltet) | 2026-10-19 (nach 4 Tagen) |
|---|---|---|
| BLE-Download Durchsatz | ca. 6,6 KB/s (625-640 s) | **3,12-3,15 KB/s (1335-1346 s)** |
| `ctswait` je 4,2-MB-BLE-Download | 2-9 | **13.300-13.400** |
| `lost_ms` (Zeit in der CTS-Wartschleife) | < 100 ms | **~457-459 s (ca. 34 % der Dauer)** |
| BLE-Connect je Zyklus | 3,1-5,5 s (einzeln bis 9,2 s) | 5,1-7,6 s |

**Befund:** Die Rate ist über die drei Downloads konstant (kein schleichender Abfall innerhalb des Laufs), aber
halbiert gegenüber dem Frischstart. Die Firmware verbringt etwa ein Drittel der Zeit damit, auf CTS-LOW des Moduls zu
warten: das **IF820 bremst bei BLE jetzt ~13.400-mal** (vorher kaum), sein Sendepuffer läuft über die Funkstrecke
nicht schnell genug leer. Kein Byte geht verloren (`ctsDrop=0`, einzelne Wartezeiten < 1 s; mit dem alten
50-ms-Limit vor 5.117 wäre das riskant gewesen). Gleichzeitig ist der BLE-Verbindungsaufbau langsamer und der
Classic-Datenpfad fiel beim ersten Connect aus. Das spricht für einen schlechteren BLE-/Funkzustand (Modulzustand nach
langer Laufzeit, Verbindungsparameter oder Umgebung); die Firmware-Seite (Flash-Lesen, `putb()`) ist nicht die
Bremse. Ursache **noch nicht geklärt**.

**Nächste Schritte (zur Trennung der Ursachen):** gleicher BLE-Download (a) nach PC-Bluetooth aus/an, (b) über Classic,
(c) nach Aus-/Einschalten des Geräts. Ist (c) wieder bei ~6,5 KB/s mit `ctswait` < 10, hängt es an der Laufzeit von
Gerät/Modul; sonst an Umgebung/PC.

**Testskript:** Beim Auswerten fiel auf, dass `collect_phase_report()` (Nachtrag 2026-10-15) mit 1 s Spielraum den
`cycle.json`-Bericht der Vorphase der Phase "Flash schreiben" zuordnete (doppelte Zyklenzeilen im HTML). Spielraum
entfernt. Die neue Dateigrößenprüfung und die Phasenberichte `phase_NN_*.json` haben im echten Lauf funktioniert.

**Nachtrag 2026-10-19: Langsam-Erkennung im Testskript** (`ble_mainboard_test.py`; offline mit simuliertem
Ymodem-Transport und gepatchtem Wiederholungslauf getestet, noch nicht in einem echten Lauf):
- Je Download wird die Rate gegen eine Schwelle geprueft (Standard BLE 4500 B/s, Classic 5500 B/s; `--min-bps`,
  `0` = aus). Liegt sie darunter, steht `slow: true` im Bericht, die HTML-Tabelle "Ymodem-Downloads" zeigt in der neuen
  Spalte "Link" `langsam`, und ein Trace-Eintrag `slow_link` (Warnung, mit RSSI) erscheint unter "Warnungen und Fehler".
  Das Testergebnis bleibt `passed`.
- Bei grossen Downloads (>= 300 KB) wird nach `--slow-check-s` (60 s) frueh abgebrochen, wenn der Schnitt unter der
  Schwelle liegt; nach `--slow-wait-s` (120 s) folgt ein neuer Versuch (`--slow-retries`, Standard 1). Der letzte
  Versuch laeuft ohne Fruehabbruch zu Ende und wird nur markiert. Nebenwirkung: Der Abbruch erzeugt am Geraet einen
  Protokolleintrag F13010 und verbraucht eine Dateinummer.
- Gilt fuer den Modus `receive` (Downloads der Suites); der Modus `download` (Schreiben + Export in einem Lauf)
  prueft nur die Markierung, bricht aber nicht frueh ab.


## Update 5.119: Modul-Events "C" und "DIS" immer als Zeile auf RS232 (TEMPORAER, nur Diagnose)

**Anlass:** BLE-Download 2/3 im Lauf `2026-10-19_10-04-59` brach bei ~96 % mit `Not connected` ab, danach fand der PC das
Geraet 30 s lang nicht (kein Advertising), und die Firmware merkte vom Abbruch erst 25 s spaeter (`F13010 ...
67290`, wartet danach am Prompt `Daten loeschen (j/n)?`). Warum die Verbindung endete, steht in keiner Datei: das
Modul meldet es als `@E,...,DIS,C=01,R=....` (R=0913 Gegenstelle beendet, 0916 lokal beendet, 0908 Supervision-
Timeout), diese Zeile wurde aber nur im manuellen 180-s-Event-Sniff angezeigt. Dasselbe fuer den Langsamlauf vom
2026-10-19: das `C`-Event nennt die Verbindungsparameter (`I=` Intervall, `L=` Latenz, `O=` Timeout; Beispiel
`@E,0035,C,C=01,A=...,T=00,I=0006,L=0000,O=0064,B=00`).

**Aenderung:** `bt_sniff_poll()` (btio.c) liest rbuf1 weiter ausschliesslich ueber `bxi1` (unveraendert einziger
Verbraucher, Momentaufnahme `end=rxi1`), setzt die Bytes aber zu Zeilen zusammen (`bt_event_line()`) und gibt
Events mit `,C,` oder `,DIS,` als `[BT-Event] @E,...` ans Terminal aus (nie ans Modul). Alles andere wird wie bisher
verworfen; bei laufendem Event-Sniff aendert sich nichts. Build 0 Error(s), 0 Warning(s). **Am Geraet nicht getestet.**

**Grenzen:** Das Event erreicht rbuf1 nur, wenn die Bruecke zum Zeitpunkt nicht aktiv ist (ISR-Routing nach
`BT_LINK`/`BT_CONN_ACTIVE`); ein `DIS` waehrend die Firmware noch `BT_LINK` haelt kann im Bruecken-Puffer landen und
fehlt dann. **TEMPORAER:** nach Abschluss der Untersuchung entfernen (Hinweis in CLAUDE.md "Aufraeumen").

**Nachtrag 2026-10-19: PC-Seite im Testskript mitprotokolliert** (`ble_mainboard_test.py`; auf diesem PC offline gegen die
echten Windows-Ereignisse der letzten 6 h getestet - es findet genau die drei Standby-Phasen des Tages und die
Stromquellenwechsel -, noch nicht in einem kompletten Testlauf):
- **Wachhalten:** `SetThreadExecutionState(ES_CONTINUOUS|ES_SYSTEM_REQUIRED)` waehrend des Laufs. Ob das den modernen
  Standby tatsaechlich verhindert, ist noch offen (die Anzeige darf ausgehen); im naechsten Lauf an den Kernel-Power-
  Ereignissen 506/507 pruefen.
- **Trace `pc_info`** zu Beginn: PC-Laufzeit, Stromquelle, Akku, Wachhalten ja/nein; Warnung bei < 15 min seit PC-Start.
- **Am Ende (vor dem Bericht)** werden die Windows-Systemereignisse des Testzeitraums (Kernel-Power, Bluetooth/USB, PnP) in
  `pc_events.json` im Report-Ordner abgelegt; Standby-Phasen (`pc_standby`), Ruhezustand, Stromquellenwechsel und
  Bluetooth-/USB-Fehler erscheinen als Trace-Warnungen und damit im HTML unter "Warnungen und Fehler".
- Hintergrund: Auf diesem PC sind keine Bluetooth-Betriebslogs aktiviert; die Systemereignisse sind die einzige verfuegbare
  PC-Quelle. Am 2026-10-19 ging der PC waehrend der Laeufe dreimal in den modernen Standby (08:36-08:44, 11:14-11:14,
  11:19-11:30) und wurde um 07:59 neu gestartet (Testlauf ab 08:23).

**Nachtrag 2026-10-19: neue Testmodi `interleave` und `soak`** (`ble_mainboard_test.py`; Ablauf offline mit simulierten
Zyklen/Downloads getestet - Reihenfolge, Haltezeit-Rotation, Fehlerzaehlung je Uebergang, Abbruch, CSV -, noch nicht am
Geraet). Mit dem vorhandenen Aufbau (PC, ein Geraet, RS232-Mitschnitt, Classic + BLE) sind die folgenden Tests moeglich:
- **Schneller Zyklentest (Verbinden/Trennen im Sekundentakt)** - gab es schon: `--mode cycle --count 500 --hold 1
  --cooldown 0 --transport ble` (bzw. `classic`).
- **`--mode interleave`:** strikter Wechsel Classic/BLE; je Runde ein Classic- und ein BLE-Zyklus mit rotierenden Haltezeiten
  (Standard 1/2/5/10/20 s, `--cycle-holds`), `--rounds` (20), `--max-failures` (10). Ausgabe: Erfolg je Uebergang
  ("ble nach classic" usw.) und je Schritt `interleave_step` im Trace. Ziel: Fehler wie "BLE ohne Daten nach der
  Classic-Phase" einem Transportwechsel zuordnen.
- **`--mode soak`:** schreibt einmal `--soak-records` (50000 = ~500 KB) Messwerte und laedt sie dann `--soak-hours` (8)
  lang im Wechsel BLE/Classic herunter (`--soak-pause-s` 60). Je Download eine Zeile in `soak.csv`: Rate, Retries,
  Langsam-Markierung, RSSI, PC-Laufzeit und die Firmware-Sitzungszaehler (`ctswait`, `lost_ms`, `ctsDrop`, `TXstuck`).
  Zeigt Verlangsamung ueber die Geraetelaufzeit und Pufferlecks; Gegenstueck zur Uptime-Reihe (Test 12/20) ohne
  Neustart des Geraets. Fuer eine Reihe ueber mehrere Tage das Geraet einfach laufen lassen und `--soak-skip-write`
  verwenden.

**Nachtrag 2026-10-19: Kontrollmessung mit zwei Geräten (`soak --devices`)** (`ble_mainboard_test.py`; Ablauf offline mit zwei
simulierten Geräten getestet, noch nicht am Gerät): `--mode soak --devices VIASIS_<sernoA>,VIASIS_<sernoB>
--rs232-port COM3 --rs232-port-b <USB-COM des zweiten Boards>` schreibt auf beiden Geräten Testdaten und lädt dann
abwechselnd A-BLE, A-Classic, B-BLE, B-Classic herunter, alles unter denselben PC-Bedingungen. Je Gerät wird der RS232-/USB-
Mitschnitt gelesen (Sitzungszählerzeile `ctswait`/`lost_ms`/`ctsDrop`); `soak.csv` hat die Spalte `geraet`; am Ende steht
eine Auswertung je Gerät/Transport (n, Fehler, Rate mittel/min/max). Lesart: wird nur ein Gerät langsam oder fehlerhaft,
liegt es an Gerät/Modul; werden beide gleichzeitig schlecht, an PC/Funk. Die Zieldaten (BLE-Adresse, Classic-Name und -Port)
werden je Gerät beim ersten Durchlauf gemerkt. Voraussetzung: beide Boards sind am PC gekoppelt (Classic-COM-Port), beide
laufen mit Firmware >= 5.118/5.119.

**Nachtrag 2026-10-19: automatische Port-Erkennung für das zweite Board** (`soak --devices`, `ble_mainboard_test.py`; Erkennung
auf diesem PC real geprüft, Zuordnungslogik mit simulierten Bannern, noch nicht mit zwei echten Boards):
- `--rs232-port-b auto` sucht den USB-Port des Mainboards über VID/PID `1FC9:80F7` (LPC1766-CDC; auf diesem PC genau ein
  Treffer: COM13 = Board 26SC9983 am USB). Die USB-Beschreibung enthält keine echte Seriennummer (Windows vergibt
  `7&...`-IDs je Port), der Port verrät also nur "ein Mainboard", nicht welches.
- Welches Board an welchem Port hängt, ermittelt `verify_device_ports()`: je Gerät kurz per BLE verbinden und abonnieren,
  die Firmware gibt dann das Banner (`Viasis 3003M ... PIN =`) auf RS232 bzw. USB aus; der Port mit dem Banner gehört zum
  Gerät. Bei vertauschter Reihenfolge wird die Geräteliste getauscht, bei Mehrdeutigkeit bleibt sie (mit Warnung).
  Abschaltbar mit `--no-verify-ports`.

**Erster Lauf `soak --devices` (2026-10-19 15:22, 99SC9923 + 26SC9983):** Ergebnis: Board A (99SC9923) lief, **Board B (26SC9983) ging
nicht**: BLE-Verbindung und Subscribe ok (`connect_succeeded`, `notify_subscribed`), aber kein Banner/`PIN = ` und kein
Hauptmenue (`buffered_bytes: 0`); sein USB-Mitschnitt (COM13) lieferte in der ganzen Zeit **0 Zeilen/0 Byte**. Die Reihe brach
beim Flash-Schreiben von B ab. Erstes Live-Ergebnis von **5.119 auf A**: `[BT-Event] @E,0035,C,C=01,A=...,T=00,I=0006,L=0000,
O=0064,B=00` (Verbindungsintervall 6 x 1,25 = **7,5 ms**, Latenz 0, Supervision-Timeout 0x64 x 10 ms = **1 s**) und beim Trennen
`@E,0010,DIS,C=01,R=0913` (Gegenstelle hat getrennt) sowie `[BT-Sitzung beendet] TX=8392 ctswait=1 ctsDrop=0`.
Skript danach angepasst: Portzuordnung wartet bis 10 s auf Banner **oder** Verbindungs-Event und loggt die Characteristic;
faellt ein Geraet beim Flash-Schreiben aus, laeuft die Reihe mit den uebrigen weiter (`ausgefallen` im Bericht).
Offen: warum B kein Banner sendet (Firmware-Version, USB-Terminal, Bluetooth-Einstellung) - noch ungeklaert.


## Update 5.120: BT-Eingabe-Weiche `BT_CONN_GPIO` aus - CONNECTION wird nicht mehr für die Funktion gebraucht

**Anlass (2026-10-19):** Auf Board 26SC9983 (ohne P0.19-Draht) liess sich die PIN per Bluetooth nicht tippen. Ursache im Code:
Seit 5.110 geht der UART1-Empfang nur dann in den Menüpuffer `rbuf`, wenn `BT_LINK` gesetzt ist **und** P0.19 (CONNECTION)
LOW ist (`hard.c`, `BT_CONN_ACTIVE`). Ohne Draht liest P0.19 durch den Pull-up dauerhaft HIGH: jede BT-Taste landete in
`rbuf1` und wurde verworfen. Die Aussage "auf einem unveränderten Board funktional identisch zur Hauptlinie" stimmte seit 5.110 nicht.

**Entscheidung (Anwender):** CONNECTION wird nicht mehr gebraucht. `BT_LINK` bleibt allein an `CYSPP` (Stufe B war widerlegt, siehe
Testplan CONNECTION), `CONNECTION` taugt nur noch als Diagnose.
**Änderung:** `BT_CONN_GPIO` von 1 auf 0 (`btio.h`), Version 5.120. Build 0 Error(s), 0 Warning(s). **Am Gerät nicht getestet.**

**Offene Prüfung:** Die Weiche war die Gegenmaßnahme für "Stray-Zeichen nach dem Trennen" (Event-Geschwätz des Moduls landete in der
Lücke zwischen Pegelwechsel und Softwareerkennung im Menüpuffer). Ob das ohne Weiche zurückkehrt, ist noch nicht gemessen. Prüfung am
verdrahteten Board 99SC9923 mit RS232-Mitschnitt: `--mode interleave` (oder `cycle`) laufen lassen und das Trace mit
`Doku/tools/trace_stray_check.py` prüfen (meldet Menütitel ohne Navigation und Steuerzeichen auf dem Terminal in Phasen, in denen
der Test nicht navigiert). **Vergleichswert mit Weiche (5.116-5.119):** die Zyklen-Phasen der Suite-Läufe `2026-10-15_10-00-52`,
`2026-10-19_08-23-08` und `2026-10-19_10-04-59` (zusammen 733.922 RS232-Zeilen) ergeben **0 Auffälligkeiten**. Kehren die Zeichen
zurück, braucht es eine Weiche ohne P0.19 (z. B. Verwerfen der Bytes in einem kurzen Fenster nach dem Trennen).
Werkzeug neu: `Doku/tools/trace_stray_check.py` (nur lesend).


## Update 5.121: USB-Ausgabe blockiert RS232/Bluetooth nicht mehr, wenn der Host den USB-Port nicht liest

**Symptom/Ursache:** Steckt ein USB-Kabel und liest der PC den USB-COM-Port nicht (kein Terminal offen), wartete `putb()` (sio.c) bei
**jedem** Byte bis zu `USB_WAIT_MS` = 50 ms auf Platz im CDC-Puffer. `putb()` sendet jedes Byte nacheinander an RS232, UART1 (Bluetooth)
und USB, die gesamte Ausgabe lief dadurch auf ~20 Byte/s (Menü ~1 Zeile/s, BLE-Banner 70 Byte >= 3,5 s, Ymodem praktisch unmöglich).
Zusätzlich hängt mit USB am Gerät die GSM/LTE-Aufgabenplanung (`measure.c:203`) und beim Anstecken wird MQTT geschlossen (`measure.c:289`)
- beides gewollt, nur dokumentiert.

**Fix (5.121, sio.c):** Nach dem ersten Timeout merkt sich `usb_stalled`, dass der Host nicht liest; dann gibt es je Byte nur noch **einen**
Versuch ohne Warten (Byte wird bei vollem Puffer verworfen). Gelingt `USBD_CDC_ACM_PutChar` wieder, ist der Stau aufgehoben. Wirkt nur auf
die USB-Ausgabe; RS232 und Bluetooth bleiben unberührt. Build 0 Error(s), 0 Warning(s). **Am Gerät nicht getestet** (Test: USB stecken,
kein Terminal öffnen, per BLE verbinden - Banner und PIN-Prompt müssen sofort erscheinen).


## Update 5.122: USB-Empfangsdienst pollt nicht mehr im Dauer-Yield

**Befund (Codeanalyse, nicht gemessen):** `USB_HostService()` (USB_tools.c) fragt solange VBUS anliegt in einer Schleife nach Daten und rief bei
leerem Puffer nur `osThreadYield()` auf - der Thread wird dadurch nie blockiert, sondern ist immer "ready". Mit Round-Robin (1 ms Zeitscheibe,
`OS_ROBIN`/`OS_ROBINTOUT` in `RTX_Conf_CM.c`) bekommt er in jeder Runde einen Kontextwechsel, solange USB steckt (kleine, aber dauernde
Rechenzeit-Abgabe, relevant vor allem bei langen BT-Downloads). Strom spart ein Wechsel auf `osDelay` **nicht**: der Idle-Thread
(`os_idle_demon`, RTX_Conf_CM.c) ist eine leere Schleife ohne `__WFI()`, die CPU schläft nie, auch ohne USB.
**Fix:** Bei leerem USB-Empfangspuffer `osDelay(1)` statt `osThreadYield()` (Empfangslatenz <= 1 ms; der Puffer-voll-Zweig ist unverändert).
Build 0 Error(s), 0 Warning(s). **Am Gerät nicht getestet** (zu prüfen: USB-Terminaleingabe fühlt sich unverändert an; BT-Download mit
gestecktem USB nicht langsamer).
**Offen / optional:** `__WFI()` im Idle-Thread würde das Gerät insgesamt sparsamer machen (Wecken über SysTick im 1-ms-Takt), ändert aber
das Zeitverhalten des ganzen Systems und gehört getrennt bewertet und getestet.

**Prüfung am Gerät 2026-10-20 (Anwender, 5.121/5.122):** (1) USB gesteckt ohne geöffnetes Terminal, Bluetooth-Verbindung: Banner und PIN-Aufforderung
erscheinen ohne Verzögerung - **bestanden**. (2) USB-Terminal: Eingabe fühlt sich unverändert an - **bestanden**. (3) BT-Download bei gestecktem USB
im Vergleich zu ohne USB: noch nicht geprüft (später).


## Update 5.123: USB ist in der Werkseinstellung aktiv

**Anlass:** Nach einer Werkinitialisierung war USB aus (`fp.usb=0` in `werkparameter()`), man musste in der Konfiguration jedes Mal "USB (J/N)?" mit `J`
beantworten, um per USB verbinden zu können.
**Änderung:** `werkparameter()` (flash.c) setzt `fp.usb=1`. Die Abfrage in der Konfiguration und das Abschalten (Menü, MQTT-Befehl 199) bleiben unverändert.
**Wo die Voreinstellungen liegen:** `werkparameter()` (flash.c:266) setzt den Werkszustand inkl. installierter Schnittstellen (BT/GSM/GPS/USB); sie läuft bei falscher
Parameterkennung (`!retry`, z. B. neuer Flash oder geänderter Parameterblock) oder über das Menü (`InitParameter(1)`, sicom.c:807). `default_parameter()`
(flash.c:335, "Reset auf Standardparameter", `InitParameter(2)` über `X` im Menü) setzt nur überschreibbare Parameter (Schaltschwellen, Zeitpläne usw.) und
lässt die Schnittstellen unberührt. Konstanten `Def_*` stehen in `hard.h`. **Gilt nur für neu initialisierte Geräte:** Bei bereits konfigurierten Geräten bleibt der
gespeicherte Wert von `fp.usb` bestehen (einmal in der Konfiguration auf `J` stellen). Build 0 Error(s), 0 Warning(s); am Gerät nicht getestet.


## Update 5.124: USB_LINK erst setzen, wenn der Host das Gerät eingerichtet hat (Ladegerät/Powerbank sperrt LTE nicht mehr)

**Befund (Codeanalyse, nicht am Gerät nachgestellt):** `USB_HostService()` (USB_tools.c) setzte `connect|=USB_LINK` unmittelbar nach `USBD_Connect()` und wartete dann
mit `while (USBD_Configured(0)==0) osDelay(10);` **ohne Ausstieg** auf die Konfiguration durch den Host. Wurde das Kabel vor Abschluss der Enumeration gezogen oder
war nur ein Ladegerät/eine Powerbank (VBUS ohne Datenhost) angeschlossen, blieb der Thread dort hängen und `USB_LINK` dauerhaft gesetzt: Die geplanten GSM/LTE-Aufgaben
(`measure.c:203` verlangt "keine Schnittstelle aktiv") starteten bis zum Neustart nicht mehr, MQTT war beim Anstecken bereits geschlossen worden (`measure.c:289`).
**Fix:** Die Wartezeit endet jetzt auch, wenn `VBUS` wegfällt, und `USB_LINK` wird erst gesetzt, wenn `USBD_Configured()` wahr ist (mit der Meldung `T_usbcf`);
ohne Host bleibt `USB_LINK` aus, der Dienst räumt nach `VBUS`-Verlust sauber auf (`USBD_Disconnect`/`Uninitialize`). `online=1` (speedcam) beim Trennen nur noch, wenn
USB wirklich verbunden war (`usb_linked`). Eine Zeitgrenze (z. B. 10 s) habe ich bewusst nicht eingebaut: Sie würde bei angeschlossenem Ladegerät den USB-Treiber
dauernd neu starten (Init/Connect/Timeout/Uninit im Takt), ohne dass jemand etwas davon hat; das Warten ohne Link kostet nichts.
Build 0 Error(s), 0 Warning(s). **Am Gerät nicht getestet.** Zu prüfen: (1) PC-USB-Verbindung funktioniert wie vorher (Terminal, Banner, Menü); (2) Ladegerät/Powerbank
ohne Daten anstecken - `USB` darf `connect` nicht setzen, LTE-Aufgaben laufen weiter; (3) Kabel während der Enumeration ziehen und neu stecken.


## Prüfrunde mit Firmware 5.124 (2026-10-20): beide Boards, Zwei-Geräte-Vergleich

**Schritt 1 - Board A (99SC9923), `--mode interleave --rounds 15`:** 30 Zyklen (15x Classic, 15x BLE im Wechsel) alle bestanden, Übergänge "BLE nach Classic" 15/15 und
"Classic nach BLE" 14/14; `trace_stray_check.py` auf 391 RS232-Zeilen: **0 Auffälligkeiten** (BT_CONN_GPIO ist seit 5.120 aus). Alle Sitzungszeilen `ctsDrop=0`.
Vorbehalt: nur 30 Trennvorgänge; mit abgeschalteter Weiche fehlen die `DIS`-Zeilen im Trace (die Event-Bytes landen beim Trennen im Brückenpuffer und werden von der
Firmware verworfen) - der Trenngrund ist dadurch nicht mehr sichtbar, das `C`-Event schon. In diesem Lauf wählte Windows bei 13 von 15 BLE-Verbindungen 7,5 ms Intervall
(Timeout 1 s), bei 2 von 15 52,5 ms (Timeout 9,6 s).
**Schritt 2 - Board B (26SC9983):** Der Fehler vom 19.10. (BLE-Verbindung steht, aber kein Banner) ist **weg**: BLE-Smoke bestanden (Banner, PIN akzeptiert, 8 s gehalten);
PIN von Hand per Classic-Terminal (Viagraph, COM8) getippt - Sternchen und Hauptmenü erscheinen, die Eingabe erreicht also die PIN-Abfrage. Ursache des früheren Fehlers
nicht sicher geklärt (unbekannte Vorversion auf B und/oder abgeschaltete Weiche).
**Schritt 3 - `soak --devices VIASIS_99SC9923,VIASIS_26SC9983 --rs232-port-b auto`, 9 Downloads, alle bestanden, USB-Mitschnitt von B (COM13) lieferte Zeilen:**

| Gerät | Transport | Rate | ctswait je ~500 KB | Verbindungsparameter (C-Event) |
|---|---|---|---|---|
| 99SC9923 | BLE | 6,6-6,7 KB/s | 0 | Intervall 7,5 ms, Timeout 1 s |
| 99SC9923 | Classic | 7,2-7,4 KB/s | 168-178 | - |
| 26SC9983 | **BLE** | **3,06-3,13 KB/s** (Langsam-Erkennung brach den 1. Versuch nach 60 s ab, 2. Versuch lief durch) | **1427-1445** (lost_ms ~48 s) | **Intervall 60 ms, Timeout 9,6 s** |
| 26SC9983 | Classic | 6,9-7,5 KB/s | 114-178 | - |

**Befund:** Gleicher PC, gleiche Zeit, im Wechsel gemessen: nur **B über BLE** ist halb so schnell. Classic ist auf B normal. Das BLE-Verbindungsintervall war bei B 60 ms
gegenüber 7,5 ms bei A (gemessen für die jeweils erste Verbindung; bei den späteren Sitzungen fehlten die `C`-Zeilen im Trace, Grund nicht geklärt). Das erklärt die
Kette: langes Intervall -> weniger Pakete je Sekunde -> das Modul-Sendepuffer läuft voll -> Modul bremst per CTS (1427x) -> halbe Rate. Die Firmware setzt keine bevorzugten
Verbindungsparameter (`/RLH,H=0007` liefert auf beiden Boards Nullen); das Intervall wählt der PC. **Vermutung (nicht geprüft):** Windows verwendet für B einen
zwischengespeicherten oder anders ausgehandelten Parameter (B ist das Board der PPCP-Versuche 5.6x). **Gegenprobe:** Gerät `VIASIS_26SC9983_BLE` in den Windows-
Bluetooth-Einstellungen entfernen, neu koppeln, B-BLE-Download wiederholen. **Hinweis zum Skript:** Die Spalte `rssi` in `soak.csv` ist nach der ersten Suche je Gerät
veraltet (beide Boards zeigen -57); die Langsam-Erkennung (5.-Update im Skript) hat im echten Lauf funktioniert.


## Testskript: Geräteidentifikation als erster Schritt jedes Tests (2026-10-20)

**Ziel:** Bei jedem Lauf stehen Firmware, Seriennummer und weitere Gerätedaten im Bericht, ohne dass man danach fragen muss; wichtig für Vergleiche zwischen Boards und
Firmware-Ständen (z. B. B lief am 19.10. mit unbekannter Version).
**Ablauf (`read_device_info()` in `ble_mainboard_test.py`):** `H` (Hauptmenü) -> warten auf `1...6?` -> `6` (Information und Zeit) -> warten auf `1...9?` -> Text sichern -> `9`
(zurück) -> warten auf `1...6?`. Die Menüs werden sprachunabhängig an den Auswahlbereichen `1...6?`/`1...9?` erkannt (die Anzeigetexte gibt es in mehreren Sprachen).
**Kanäle:** Alles, was einen Eingangsstrom (`.rx`) und `write()` hat: Bluetooth-Transporte (BLE/Classic, mit PIN über `authenticate_or_sync_main_menu`) und **RS232/USB**
über den ohnehin laufenden Mitschnitt-Thread (`Rs232Sniffer.attach/write/detach`, `SnifferChannel`), also ohne den Port ein zweites Mal zu öffnen.
**Auswertung (`parse_info_screen()`):** Modell, Firmware, Hardware-Revision, Seriennummer (`\d{2}[A-Z]{2}\d{4}`), Betriebsstunden, aktiver Parametersatz, Schnittstellen, Datum,
Uhrzeit, Zeitzone, Zeitquelle, "Automatische Zeit"; alles optional, der **Rohtext bleibt im Bericht** (`device_info`).
**Prüfungen/Warnungen (Trace + Log):** Firmware gegen `--expect-fw`; Seriennummer gegen den Zielnamen (`--name VIASIS_<serno>`); Geräteuhr weicht mehr als 10 min von der PC-Uhr
ab (Hinweis auf unzuverlässige Zeitstempel); Info-Seite nicht lesbar.
**Einbau:** `main()` ruft `preflight_identify()` vor jedem Modus auf (`--via auto|rs232|bt`; auto = RS232/USB, wenn der Mitschnitt-Port aktiv ist, sonst Bluetooth;
`--no-identify` schaltet es ab). Das Ergebnis steht in `DEVICE_INFO`, im Trace (`device_info`), in den JSON-Gesamtberichten (`device_info`) und in der Kopfzeile des HTML-Berichts
("Gerät A: Seriennr. ..., Firmware ..., Betriebsstunden, Geräteuhr ..."). Neuer Modus `--mode info` gibt die Seite aus und schreibt `device-info.json`.
**Zwei Geräte (`soak --devices`):** Board A wird über RS232, Board B über USB identifiziert; die Seriennummern ordnen Port und Gerätename **eindeutig und ohne Bluetooth** zu (Reihenfolge
wird bei Bedarf getauscht); nur wenn das nicht eindeutig ist, greift das alte Banner-Verfahren.
**Stand:** Parser und Ablauf mit nachgebildeten Info-Seiten (Deutsch/Englisch), stummem Gerät und simulierten Zwei-Geräte-Läufen getestet. **Der echte Text der Info-Seite ist noch nicht
mit dem Gerät abgeglichen** (Format aus dem Quelltext `infomenu()` abgeleitet): einmal `--mode info` laufen lassen und die Ausgabe prüfen/schicken, dann werden die Muster nachgezogen.

**Abgleich mit dem echten Gerät (2026-10-20, Board 99SC9923 über RS232 COM3, 5.124):** `--mode info` lief fehlerfrei (ca. 1 s). Die Info-Seite sieht so aus (Fixture:
`Doku/tools/testdata/info_screen_5.124_99SC9923.txt`): "Viasis 3003M - Version 5.124, **J2**" (Hardware-Revision hinter einem **Komma**, nicht Doppelpunkt - Muster angepasst), "Seriennummer: 99SC9923",
"Betriebsstunden: 108 h", "Aktiver Parametersatz: 1", "Schnittstellen: Bluetooth, USB", "3. Datum: 14.10.2026, Mittwoch", "4. Zeit: 17:35:25", "5. Zeitzone: 1", "Zeitquelle: ungestellt",
"8. Automatische Zeit: ein". Der Parser liefert damit alle Felder fehlerfrei. **Befund:** Die Uhr dieses Boards ist ungestellt (Zeitquelle "ungestellt", Anzeige 14.10.2026 17:35:25,
-136,5 h gegenüber dem PC) - die Warnung "Geräteuhr weicht ab" greift. Noch nicht am Gerät geprüft: Identifikation über USB (`--rs232-port COM13`) und über Bluetooth (`--via bt`).

**Nachtrag 2026-10-20: Schnittstellen/Bluetooth-Modul in der Geräteidentifikation** (`ble_mainboard_test.py`). Die Schnittstellenliste der Info-Seite (z. B. "Bluetooth, USB") war schon enthalten.
Neu: Ist Bluetooth installiert, liest die Identifikation über RS232/USB zusätzlich **Hauptmenü -> 5 Funkmodems -> 1 Bluetooth Modem -> 1 Information** (ca. 10 s, EZ-Serial-Befehle an das IF820)
und wertet sie aus (`parse_bt_info()`): Modul, **Modul-Firmware** (`/QFV E=01040C0C` -> 1.4.12.12), Stack (3.1.0.0), Protokoll, Hardware (F1), Bluetooth-Adresse, BLE-/Classic-Name, UART-Baudrate,
CYSPP-Modus, Classic-Supervision-Timeout (`GBTP T=7D00` = 20 s), Sniff-Modus. Ergebnis im Trace (`bt_module_info`), im JSON-Bericht (`device_info[...].bt_modul`, mit Rohtext) und in der HTML-Kopfzeile
("BT-Modul A: IF820 FW 1.4.12.12 ..."). Optionen: `--expect-module-fw 1.4.12.12` (Warnung bei Abweichung), `--no-bt-module-info` (überspringen). **Grenzen:** Nur über RS232/USB möglich, denn das Bluetooth-Menü ist
bei aktiver BT-Verbindung gesperrt (`sicom.c` Fall 0x0051, `T_noacc`) - über Bluetooth steht dann "nicht zugänglich". Das Mobilfunk-Modem hat im Gerät **kein** Informationsmenü (nur Zeitplan, PIN, Server,
APN/SMS/SMTP), seine Version ist daher nicht lesbar. Fixture: `Doku/tools/testdata/bt_info_5.124_26SC9983.txt` (echte Ausgabe von Board B). Parser und Menüführung mit dieser echten Ausgabe und einer
simulierten Menüführung getestet (inkl. gesperrtem BT-Menü); die Navigation selbst am Gerät noch nicht gelaufen.

**Lauf am Gerät (2026-10-20 10:15, Board 99SC9923, `--mode info`, 8 s):** Info-Seite und Bluetooth-Modul vollständig gelesen: **IF820, Modul-Firmware 1.4.12.12, Stack 3.1.0.0, Protokoll 1.4, Hardware F1, Adresse
CD:49:1B:93:00:5F** (stimmt mit der Windows-Adresse des Boards überein), Namen `VIASIS_99SC9923_BLE`/`VIASIS_99SC9923`, 460800 Baud, CYSPP-Modus 02, Classic-Supervision 20 s, Sniff aus. Die Geräteuhr
läuft (12:25 min Anzeige gegen 12:25 min Realzeit seit dem ersten Lauf), ist aber ungestellt ("Zeitquelle: ungestellt", Datum 14.10.2026).
**Ziel-Abgleich (neu):** `check_target_address()` vergleicht die Bluetooth-Adresse jedes BLE-/Classic-Verbindungsziels mit den Adressen der über RS232/USB identifizierten Module und warnt, wenn das Ziel zu keinem davon
gehört (Test und Mitschnitt würden sich dann auf verschiedene Boards beziehen, z. B. bei mehreren VIASIS-Geräten in Reichweite). Trace: `target_address_ok` / `target_address_unknown`.

**Nachtrag 2026-10-20: COM-Port-Zuordnung und PC-Bluetooth im Bericht** (`ble_mainboard_test.py`; auf diesem PC real geprüft):
- **COM-Port-Übersicht** (`build_com_overview()`, Log + Trace `com_ports` + JSON `com_ports` + HTML-Kopfzeile "COM-Ports"): Quelle sind pyserial (USB-Kennung, Bluetooth-Adresse im Hardware-Pfad der SPP-Ports) und die identifizierten
  Geräte (Terminal-Port, Modul-Adresse); Namen nicht identifizierter Bluetooth-Geräte kommen aus den Windows-Geräten (PowerShell, nur lesend). Beispiel dieses PCs: COM3 = USB-RS232-Adapter (Prolific) -> RS232-Terminal Board 99SC9923;
  COM13 = USB-Anschluss Mainboard (LPC1766, 1FC9:80F7) -> USB-Terminal Board 26SC9983; COM11 = Classic Board 99SC9923 (`CD491B93005F`); COM8 = Classic Board 26SC9983 (`FF4F7F9EEEBA`); COM6 = VIASIS_26SC9994; COM10 = VIASIS_12SC1234;
  COM5/7/9/12 = ausgehende Bluetooth-Ports, ungenutzt.
- **Auf welchem Bluetooth läuft der Test (PC-Seite):** `pc_bluetooth_adapter()` liest Adapter, Hersteller, Treiberversion/-datum, USB-Kennung, Windows-Stack und Dienststatus (Trace `pc_bluetooth`, JSON `pc_bluetooth`, HTML "PC-Bluetooth").
  Dieser PC: **Intel(R) Wireless Bluetooth(R), Intel Corporation, Treiber 24.50.0.4 vom 2026-08-05, USB 8087:0033, Windows-Stack 10.0.26100.9711, Dienst bthserv läuft**.

**Korrektur 2026-10-20 (Anwenderwunsch): Testbericht zeigt nur, welche Ports der TEST benutzt hat.** Die vollständige COM-Port-Übersicht des PCs und das PC-Bluetooth sind "nice to know" und stehen nicht mehr im Testlog/-bericht
(das PC-Bluetooth nur noch als Trace-Ereignis `pc_bluetooth`, die Übersicht nur in `--mode info`). Neu: `register_port()` merkt sich beim Benutzen eines Ports, wofür er diente - **RS232-/USB-Terminal** (Mitschnitt der
Firmware-Ausgabe, nach der Identifikation mit Seriennummer und Firmware: "COM3: ... Board 99SC9923 (Firmware 5.124, Gerät A)"), **Bluetooth-Classic-Verbindung** (COM-Port und Zielgerät), **Bluetooth-LE-Verbindung** (Adresse und Name).
Ausgabe: Log am Laufende ("Vom Test benutzte Ports"), Trace `ports_used`, JSON-Gesamtbericht `ports_used`, HTML-Kopfzeile "Verwendete Ports".
**Kleines Hilfsprogramm `Doku/tools/comports.bat`** (Doppelklick, nur lesend, ohne Python): listet alle COM-Ports mit Art und Verbindung (Bluetooth-Ports mit Gerätename und Adresse, USB-Mainboard, RS232-Adapter,
ungenutzte ausgehende Ports).

**Rückschritt 2026-10-20 10:30 (Zwei-Geräte-Lauf `soak`):** Direkt nach der Geräteidentifikation inkl. **Bluetooth-Modul-Abfrage** (`Funkmodems -> Bluetooth -> Information`, 5.124 auf beiden Boards) kam bei **beiden** Boards über BLE
kein Banner mehr (Verbindung und Subscribe ok, `buffered_bytes: 0`), das Flash-Schreiben schlug auf beiden fehl (Phase 1 A -> aus der Reihe genommen, Phase 2 B -> Abbruch). Identifikation, Seriennummern, Port-Zuordnung (COM3/COM13) und
Ziel-Abgleich (`target_address_ok`) liefen dabei fehlerfrei. **Ursache nicht gefunden:** `send_bt_info()` (btio.c) lässt CYSPP laut Code unberührt (`bt_command` ruft `bt_cmdmode()` nicht auf, `bt_cyspp_out` bleibt 0) und gibt UART1
am Ende frei; trotzdem ist das der einzige Unterschied zu den erfolgreichen Läufen davor. **Maßnahme:** Die Modul-Abfrage ist in Tests jetzt **aus** (`--bt-module-info` schaltet sie ein; im Modus `info` bleibt sie an,
`--no-bt-module-info` schaltet sie dort ab). **Zu klären (A/B-Test):** (1) `soak --devices ...` ohne Modul-Abfrage -> läuft BLE wieder? (2) `--mode info` (mit Modul-Abfrage), danach `--mode smoke --no-identify` -> fehlt das Banner?

**Lauf 2026-10-20 10:58 (`soak --devices ...`, Modul-Abfrage aus):** Gleiches Fehlerbild auf **beiden** Boards (BLE verbunden und abonniert, kein Banner, A: "kein PIN-Prompt", B: "Not connected"); auch die `[BT-Event] C`-Zeilen fehlen,
die Firmware hat die Verbindung also gar nicht erkannt. Identifikation (Info-Seite über RS232/USB, Seriennummern, Port-Zuordnung) lief wieder fehlerfrei. **Damit ist die Modul-Abfrage im Lauf selbst nicht der Auslöser - aber die Boards waren
seit den Abfragen (A: 10:15 und 10:30, B: 10:30) nicht neu gestartet:** ein dauerhaft hängender Zustand nach `send_bt_info()` bleibt möglich. **Zu prüfen (Boards vorher aus-/einschalten):** (1) `--mode smoke --no-identify`: läuft BLE?
(2) `--mode smoke` mit Identifikation (nur Info-Seite): läuft BLE? (3) `--mode info` (mit Modul-Abfrage), danach `--mode smoke --no-identify`: fehlt das Banner?

**Lauf 2026-10-20 12:42 (`--mode smoke --name VIASIS_99SC9923`, mit Identifikation, Board A nach Aus-/Einschalten; die Uhr stand danach auf 14.10.2026 16:23:39, war also neu gestartet):** BLE verbindet (RSSI -54 dBm), Subscribe
ok, **kein Banner, nach 5,5 s trennt das Gerät** ("DISCONNECT vom Gerät ausgelöst", Ergebnis unstable). Das ist **nach einem Neustart** und nur mit der Info-Seite (ohne Modul-Abfrage) passiert - die Kontrolle ohne Identifikation (`--no-identify`)
fehlt noch (der erste Versuch war ein Tippfehler im Befehl). **Skript:** Die RS232-Vorprüfung meldete "COM3 ist offen, aber keine Daten", weil eine ruhige Firmware nichts von selbst sendet; sie sendet jetzt nach 2 s Stille
einmal `H` (Hauptmenü, harmlos) und wartet auf die Antwort. Das "offen" in der Meldung heißt "geöffnet", nicht "belegt"; der Prozess wartete lediglich auf die Eingabe [R]etry/[S]/[W]/[A]bbrechen und hielt den Port dabei.

**Läufe 2026-10-20 12:45 und 12:46 (Board A, beide `--mode smoke --no-identify`, also ohne jede Identifikation):** 12:45:46 **bestanden** (`[BT-Event] C ... I=0006`, Banner, PIN, Hauptmenü, 8 s gehalten), 12:46:54
(nur 1 Minute später, gleicher Befehl) **unstable**: verbunden, Subscribe ok, kein Banner, kein `C`-Event, nach 5,5 s trennt das Gerät. Damit sind **Identifikation und Modul-Abfrage als Auslöser widerlegt**: gleicher Aufruf, einmal gut, einmal schlecht.
Chronik: bis 09:40 alles bestanden (Interleave 30/30, Zwei-Geräte-Messreihe, B-Smoke); danach bei beiden Boards überwiegend kein Banner (10:29 A und B, 10:58 A und B, 12:42 A, 12:46 A), eine Ausnahme (12:45 A).
Offen: **intermittierend, beide Boards betroffen -> Verdacht PC-/Windows-Bluetooth-Zustand** (am 19.10. morgens ähnlich), nicht Firmware (unverändert 5.124) und nicht die Boards (Classic und BLE liefen zuvor stundenlang fehlerfrei).
Trennversuche: BLE auf B, Classic auf A, danach Bluetooth am PC aus/ein.

## Diskriminierungstest BLE-Intermittenz (2026-10-20, 12:51-12:56, 5.124, ohne Identifikation)

Ziel: klaeren, ob der intermittierende BLE-Fehler ("verbunden + Subscribe ok, kein Banner, Geraet trennt nach ca. 5,5 s") am PC, an den Boards oder an der Firmware liegt.

| Lauf | Board | Modus | Ergebnis |
|---|---|---|---|
| 12:51 | B 26SC9983 | BLE smoke | unstable (kein PIN-Prompt, Trennung nach ca. 5,5 s) |
| 12:52 | A 99SC9923 | Classic smoke | bestanden |
| 12:52-12:54 | A 99SC9923 | BLE cycle, 6 Zyklen (hold 3 s, cooldown 5 s) | 6/6 bestanden |
| 12:54 | A 99SC9923 | BLE smoke | unstable (kein PIN-Prompt, Trennung nach ca. 5,5 s) |
| 12:55 | A 99SC9923 | BLE smoke | bestanden (Banner, PIN, Hauptmenue) |

Befund: Classic stabil; BLE fehlerhaft nur im smoke-Modus, und zwar auf beiden Boards intermittierend (A: 1 von 2). Der cycle-Modus lief direkt dazwischen 6/6. Fehler haengt damit weder an einem Board noch an der Identifikation noch an der Firmware-Version. Verdacht: PC-BLE-Stack / Verbindungsaufbau im smoke-Modus (jeweils neuer 15-s-Scan und neuer BleakClient, gegenueber cycle mit wiederverwendeter Adresse). Offen: Bluetooth-Funk am PC aus/ein (Systemeinstellung, muss der Anwender machen); smoke mehrfach wiederholen und mit cycle vergleichen.

### Nachtrag: Bluetooth-Funk aus/ein und Smoke-Wiederholung (2026-10-20, 14:14-14:32)

- Bluetooth-Funk am PC aus/ein (durch den Anwender) behebt den Fehler nicht: danach smoke an Board A 1x unstable (Verbindungsaufbau 2261 ms), 2x bestanden (1179/1430 ms).
- `ble_mainboard_test.py --mode smoke` wiederholt jetzt einmal, wenn der Erstversuch ohne PIN-Prompt scheitert und der Verbindungsaufbau > 2 s dauerte (`SMOKE_SLOW_CONNECT_MS`, Meldung "Bekanntes PC-BLE-Verhalten"). Scheitert auch die Wiederholung, gilt es als echter Fehler.
- Kontrolllaeufe mit Wiederholung (4 Laeufe): Lauf 1 Erstversuch 3583 ms unstable, Wiederholung (1711 ms) ebenfalls unstable; Lauf 2 Erstversuch 2315 ms unstable, Wiederholung (4172 ms) bestanden; Lauf 3 und 4 sofort bestanden (2136/1591 ms).
- **Korrektur der Hypothese:** Der Zusammenhang "langsamer Aufbau = Fehlschlag" ist nur eine Tendenz, kein Beweis (Wiederholung scheiterte bei 1711 ms, ein Lauf mit 4172 ms bestand). Die Fehlerrate im smoke-Modus liegt bei ca. 40-50 %, im cycle-Modus bei 0/6. Ursache weiter offen; die Wiederholung ist ein Workaround im Test, keine Erklaerung. Naechster Schritt: Windows-Eintrag des Geraets entfernen und neu koppeln; ggf. smoke mit wiederverwendeter Adresse (`--address`) gegen smoke mit Scan vergleichen.

### Lauf 2026-10-21 (module-suite, 26SC9983): BLE Download 2/3 und 3/3 durch Standby/Dock gescheitert

- Classic: 12 Zyklen + 3 Downloads bestanden (7,0-7,3 KB/s); BLE: 12 Zyklen + Flash + Download 1/3 bestanden (6,7 KB/s), Retries 0.
- BLE Download 2/3 brach 10:52:30 ab: `rs232_error` (USB-RS232-Adapter an der Docking-Station verloren), 10:52:33-10:52:58 moderner Standby nach Win+L; Download 3/3 startete mitten im Standby (29 s, Timeout). Ursache Testumgebung (Dock-USB/Standby), kein Befund fuer Firmware oder Modul. Das bestehende Wachhalten (`ES_SYSTEM_REQUIRED`) verhinderte den modernen Standby nach dem Sperren nicht.
- Testskript: Bildschirm-Anforderung zusaetzlich (`ES_DISPLAY_REQUIRED`), Hintergrundwaechter fuer Zeitspruenge > 8 s (PC stand), verlorener RS232-/USB-Port meldet `env_disturbance`; Phasen, die waehrend einer Stoerung scheitern, erhalten den Status `environment` (orange, Gesamtergebnis `environment` statt `failed`, wenn nur solche Phasen fehlen).
- Anleitung fuer die PC-Einstellungen (Win11): `Doku/Win11_PC_Einstellungen_Dauertest.md`.
- Offen: Lauf wiederholen nach Umstellung; die smoke-Fehler vom 2026-10-20 (Tageszeit, PC aktiv) sind damit nicht erklaert.

### Lauf 2026-10-21 12:01-14:25 (module-suite, 26SC9983, Wachhalten aktiv): komplett bestanden, BLE langsam

- Gesamtergebnis passed (alle Phasen, 8685 s). `powercfg /requests` zeigte waehrend des Tests `python.exe` unter DISPLAY und SYSTEM (Wachhalten wirkt). Keine Standby-Phasen, kein verlorener Port, 0 Umgebungsstoerungen. (Der Lauf 11:29 ohne `--name` fand kein Classic-Geraet, weil mehrere VIASIS-Geraete gekoppelt sind: `--name` immer angeben.)
- Classic-Downloads 3x ohne Retries (ca. 550-560 s je 4,2 MB, ca. 7,5 KB/s).
- BLE-Downloads 3x bestanden, aber langsam: ca. 3,0-3,1 KB/s, je ~1550 s. Die Langsam-Erkennung brach jeweils nach 61 s ab und wiederholte (3100 B/s < Schwelle 4500).
- Ursache wie am 2026-10-20: In allen 14 `[BT-Event]` C-Ereignissen steht `I=48` (60 ms Verbindungsintervall), `L=0`, `O=960` (9,6 s). Windows waehlt fuer Board B immer 60 ms; Board A bekam 7,5 ms (6,6 KB/s). Das Modul bremst dann per CTS.
- Naechster Schritt: Windows-Eintrag `VIASIS_26SC9983_BLE` entfernen und neu koppeln (Gegenprobe); falls es bei 60 ms bleibt, Modul/Firmware sollte die Verbindungsparameter selbst anfordern (EZ-Serial-Guide: Befehl zum Aktualisieren der Verbindungsparameter pruefen).

### Gegenprobe Board B 2026-10-21 (14:37-14:40) und Loesung per /UCP (EZ-Serial-Guide)

- Classic-Kopplung von 26SC9983 entfernt und neu gekoppelt (BLE ist bei uns nie gekoppelt, im Geraete-Manager steht kein BLE-Eintrag). Danach BLE-smoke 2x bestanden, aber `--mode receive` ble weiterhin 3,1-3,2 KB/s (Langsam-Erkennung nach 61 s). Das lange Intervall (60 ms) liegt also nicht an der Windows-Kopplung von B.
- EZ-Serial-Guide (v2.2, Abschnitt BLE-Durchsatz, Beispiel 16): Als Peripheral bestimmt der Central das Anfangsintervall; der Peripheral kann nach dem Verbinden `/UCP,C=<handle>,I=6,L=0,O=64` (gap_update_conn_parameters) senden, der Central darf annehmen oder ablehnen; Erfolg zeigt das Event `CU` (`@E,...,CU,C=..,I=..`). Alternativ `SCP` (gap_set_conn_parameters) fuer Voreinstellung.
- Naechster Schritt (Firmware, nicht umgesetzt): nach dem `@E,...,C,C=01...`-Event ein `/UCP` mit 7,5-15 ms senden und das CU-Event auswerten. Vorher klaeren: UART1 steht dann im Command-Mode-Zeitfenster (vor dem CCCD-Subscribe), das UCP darf den CYSPP-Pin nicht treiben (nur Kommando ueber UART).

## Update 5.125 (2026-10-21): BLE-Verbindungsintervall per /UCP anfordern

**Symptom:** BLE-Durchsatz haengt am vom PC gewaehlten Verbindungsintervall: Board 26SC9983 immer 60 ms (3,1 KB/s, CTS-Bremse), Board 99SC9923 7,5 ms (6,6 KB/s). Neu-Koppeln aendert nichts (BLE ist nie gekoppelt).

**Aenderung:** `btio.c`/`btio.h`: Im `C`-Event (gap_connected, Command-Mode, vor dem CCCD-Subscribe) wertet `ucp_check()` das Intervall `I=` aus; ist es laenger als `BT_UCP_I` (6 = 7,5 ms), merkt sie `/UCP` vor, und `bt_sniff_poll()` sendet nach der Drain-Schleife einmal `/UCP,C=<handle>,I=6,L=0,O=190` (4 s Supervision-Timeout, nicht 1 s wie im Guide-Beispiel, wegen der frueheren 1-s-Abbrueche). Schutz: nicht senden, wenn `bt_cyspp_out` oder `BT_LINK` gesetzt (Bruecke aktiv, der Befehl kaeme sonst als PIN-Eingabe an). CYSPP-Pin wird nicht angefasst. Weiche `BT_UCP_ENABLE` in `btio.h`. Diagnose: `[BT-Event] /UCP gesendet` und das `CU`-Event (neues Intervall) erscheinen zusaetzlich auf RS232 (temporaer, gehoert zum 5.119-Diagnosecode).

**Pruefen (am Geraet, 26SC9983):** (1) RS232-Zeile `[BT-Event] @E,...,CU,C=..,I=0006` nach dem Verbinden = Windows hat angenommen; kommt kein `CU`, hat Windows abgelehnt. (2) `--mode receive --transport ble`: Durchsatz deutlich ueber 3,1 KB/s. (3) PIN-Eingabe ueber BLE unveraendert (kein `/UCP`-Text im Terminal). (4) Classic unveraendert. Build 0 Fehler, 0 Warnungen; noch nicht geflasht.

## Update 5.126 (2026-10-21): /UCP wieder abgeschaltet (Rollback der Funktion aus 5.125)

**Symptom:** Mit 5.125 auf Board 26SC9983 scheiterten alle 8 BLE-Versuche (14:50-15:02: smoke und cycle): Verbindung steht, kein PIN-Prompt, Geraet trennt nach ca. 5,5 s; im RS232-Mitschnitt keine Zeile `[BT-Event]` (kein C-Event, kein /UCP, kein CU). Classic-smoke bestanden (Modul und UART ok). Mit 5.124 liefen BLE-smoke (14:37/14:38) und module-suite (12:01-14:25) auf demselben Board. Board A war zur Pruefung nicht verfuegbar.

**Aenderung:** `BT_UCP_ENABLE` in `btio.h` auf 0 (der /UCP-Code ist damit ausgeblendet; zusaetzlich bleibt nur die Anzeige des `CU`-Events im 5.119-Diagnosecode). Version 5.126, Build 0 Fehler/0 Warnungen.

**Pruefen:** BLE-smoke/cycle auf B mit 5.126. Laeuft BLE: 5.125 war die Ursache (Code oder Timing durch /UCP) - dann gezielt weiter. Scheitert BLE weiter: Zustand von Board B (nach langem Ausschalten) oder PC, nicht 5.125.

### Vergleichslaeufe Board A (99SC9923), 2026-10-21 16:34-16:44: 5.118 und 5.126

- Firmware 5.118 (`fw_5.118/`, aus Commit 4b213f1 neu gebaut): BLE-smoke 4/4 bestanden (Verbindung 1,1-2,3 s).
- Firmware 5.126 (= 5.124-Verhalten, /UCP aus): BLE-smoke 3/3 bestanden (1,4-2,0 s). Im RS232-Mitschnitt jetzt sichtbar: `C`-Event mit `I=0006` (7,5 ms), kurz danach `CU` mit `I=000C` (15 ms, Windows aktualisiert selbst), Banner mit `Version 5.126`.
- Damit 7/7 auf Board A, waehrend derselbe smoke-Test mit 5.124 am Vormittag/Mittag etwa jeden zweiten Lauf scheiterte. Firmware ist als Ursache des intermittierenden BLE-Fehlers entlastet; geaendert hat sich dazwischen die PC-Seite (Energieeinstellungen, USB-Suspend, Bluetooth-Funk aus/ein, Classic-Neukopplung von 26SC9983; Anleitung `Doku/Win11_PC_Einstellungen_Dauertest.md`). Welche dieser Massnahmen es war, ist nicht getrennt geprueft.
- Board B (26SC9983) mit 5.125: 8/8 BLE-Versuche gescheitert, nie ein `C`-Event auf RS232 (Lauf 14:50-15:02) - mit 5.126 am 16:24 ebenfalls (Versionszeile im Mitschnitt fehlte, Version unbestaetigt). Ursache offen: Board-/Modulzustand oder Windows-Kopplung von B (Classic-Neukopplung 14:39); Gegenprobe Classic-Kopplung entfernen steht aus.
- Naechster Schritt: Board B mit 5.126 flashen, Versionszeile pruefen, smoke 3x; dann ggf. Classic-Kopplung von B entfernen und wiederholen.

### Lauf 2026-10-22 09:27-10:40 (module-suite, Board A 99SC9923, Firmware 5.126)

- Bestanden: Classic Smoke/12 Zyklen/3 Downloads (7,3-7,4 KB/s, Retries 0), BLE Smoke, 12 BLE-Zyklen, Flash schreiben.
- **BLE Download 1/3 gescheitert** nach 307 s: `Not connected` (BLE-Link brach etwa 5 min nach Beginn des Downloads, letzte Daten 10:39:30). Kein PC-Standby, kein verlorener Port, keine Umgebungsstoerung im Trace (`pc_events.json` leer). Trennungsgrund unbekannt (waehrend der Datenbruecke sieht die Firmware kein DIS-Event).
- **BLE Download 2/3 und 3/3:** `Device ... was not found` (je 30 s Verbindungs-Timeout): das Geraet war nicht auffindbar. Auf RS232 lief danach noch die Binaerausgabe der Ymodem-Sendung (rund 185000 Zeilen/14,7 MB im Mitschnitt) und endete 10:40:00 mit `F13010 Kommunikations-Protokollfehler`; erst danach wieder Hauptmenue. Die Firmware bricht die Ymodem-Ausgabe also nach Linkverlust nicht sofort ab und ist dann fuer BLE nicht auffindbar.
- Vergleich: Dauertest 5.118 auf demselben Board am 2026-10-15: 6/6 BLE-Downloads bestanden. Offen, ob 5.126 (5.119-5.124-Aenderungen) oder Zufall/Funk; Gegenprobe: 5.118 auf A flashen und dieselbe module-suite laufen lassen.
- Moegliche Verbesserung (nicht umgesetzt): Ymodem-Senden bei Linkverlust sofort abbrechen, damit das Geraet nicht noch minutenlang ins Leere sendet und BLE wieder auffindbar wird.

## Auswertung aller Testreports (2026-10-23): Belege zur BLE-Ursache

Alle 104 Testreports (01.09.-22.10., 5,7 GB) maschinell ausgewertet (`Doku/tools/trace_events_extract.py`, `Doku/tools/trace_ble_attempts.py`): 387 BLE-Verbindungsversuche mit Board, Firmware, Modus, Ergebnis und Modul-Events (`C`/`CU`/`DIS`, ab 5.119), dazu das Windows-Systemprotokoll seit 01.09. Details, Tabellen und angepasster Plan: `Doku/BLE_Ursachensuche_Plan.md`.

- **"Kein PIN-Prompt" trifft fast nur den ersten Versuch eines Testprozesses (nach dem 15-s-Scan):** Board A erster Versuch 16 von 46 gescheitert (35 %), Folgeversuche direkt auf die Adresse 3 von 190 (2 %, alle 14.10. mit 5.116). Board B 50 % gegen 20 %. Ursache liegt im PC-seitigen Ablauf (neuer Prozess, Scan, erster Connect), nicht an Board oder Firmware-Version (Fehler mit 5.118, 5.124 und 5.126).
- **Bei diesem Fehler meldet das IF820 keine Verbindung:** Board A, smoke ab 5.119: in 10/10 Erfolgen kommt das `C`-Event 0,4-5,4 s nach der Geraeteauswahl und vor dem PIN-Prompt; in 6 von 7 Fehlschlaegen kommt es gar nicht, einmal (20.10. 14:14) erst nach 16,2 s, 6 s nachdem das Skript aufgegeben hatte. Windows meldete jeweils trotzdem "verbunden" und "Subscribe ok". Firmware und Python-Logik nach dem Connect sind damit als Ursache ausgeschlossen; PC gegen Modul trennt nur ein BLE-Sniffer.
- **Download-Abbruch auch mit 5.118:** 19.10. 10:04 (5.118) BLE-Download 2/3 riss bei ca. 96 %, danach "nicht gefunden" und `F13010` - dasselbe Bild wie am 22.10. 09:27 (5.126); der PC war dort 11:19-11:30 im modernen Standby. Ausserdem lief 5.126 am 22.10. 07:51 3/3 BLE-Downloads fehlerfrei (oben nicht erwaehnt). Kein Rueckschritt durch 5.119-5.126. Die geplante Gegenprobe (eine module-suite mit 5.118) kann bei dieser Abbruchrate nichts entscheiden und ist zurueckgestellt.
- **PC-Adapter zeitweise gestoert:** `BTHUSB` Ereignis 3 ("Adapter hat nicht geantwortet") 975-mal, nur am 02.09., 21.-23.09., 14.10. und 22.10. (14-16 Uhr, 67-mal). Erklaert die Laeufe 22.10. 14:40/14:57 ("Geraet nicht gefunden"), nicht die smoke-Fehler vom 20./21.10. und nicht den Abbruch 22.10. 10:39.
- **Neuer Firmware-Befund (offen):** Nach der Phase "Flash schreiben" gibt die Firmware bis zum Neustart keine Modul-Events (`[BT-Event]`) mehr aus (19.10. 12:41-12:44, 20.10. 09:07, 22.10. 07:51-09:27; im Lauf 09:27 kein Event bei 30 erfolgreichen Verbindungen). Die Verbindungen selbst funktionieren. Verdacht: UART1-Command-Mode-Empfang (`uart1_owner`, Routing in `UART1_IRQHandler`, `rbuf1`) - dieselbe Stelle wie der 5.92-Fehler.
- **Testskript:** `smoke.json` meldet bei erfolgreicher Wiederholung `passed`, der gescheiterte Erstversuch steht nur im Trace ("7/7" vom 21.10. waren 7 von 9). Bei Board-B-Laeufen lief der Mitschnitt teils auf COM3 (Board A); `C`-Event-Aussagen gelten daher nur fuer A.
- **Naechste Schritte:** smoke mit `--address` gegen smoke mit Scan (je 20x); Handy (nRF Connect) 20x; BLE-Sniffer (nRF52840) beschaffen; Firmware-Befund nach "Flash schreiben" im Testmenue pruefen; 5.127 (Ymodem bei Linkverlust abbrechen, Trenngrund auch bei aktiver Bruecke erfassen).

## Testskript: automatischer BLE-Funk-Mitschnitt (--sniff), 2026-10-29
- **Neu in `ble_mainboard_test.py` (Option `--sniff`, ohne Option unveraendert):** startet den nRF52840-Sniffer (`nrfutil-ble-sniffer sniff --follow <Zieladresse>`, Port automatisch ueber `nrfutil device list`, hier COM15), schneidet je Einzeltest bzw. je BLE-Phase der Suiten mit und wertet mit `tshark` aus. Ergebnis im Report-Ordner: `sniffer_<label>.pcapng` (nur Zielgeraet) und `.json` (Verbindungsparameter, Parameter-Updates, CCCD-Writes mit Antwortzeit, Notifications, `LL_TERMINATE_IND` mit Sender und Grund, CRC-Fehler, RSSI); dazu Trace-Ereignis `sniffer_summary`, Eintrag `sniffer` im Phasenbericht, Befundzeile im Log. Optionen `--sniff-port`, `--sniff-follow`, `--sniff-keep-raw`. Beschreibung in `Doku/Plan_BLE_Sniffer_nRF52840.md`.
- **Erste Laeufe (smoke gegen Board A, 5.126, 10:12-10:21):** Der Fehler "Verbunden, Subscribe ok, kein PIN-Prompt, Geraet trennt nach ca. 5,5 s" trat bei allen vier Laeufen auf, auch in den Wiederholungen (jeweils 'unstable'); Hinweis: ohne `--name`/`--pin` lief der erste Lauf ohne PIN.
- **Befunde des Sniffers:** `CONNECT_IND` mit Intervall 7,5 ms, Latenz 0, Timeout 1000 ms (Initiator `9c:97:1b:e9:fa:3d`); PC sendet nach 0,18 s `LL_CONNECTION_PARAM_REQ` (7,5-15 ms, Timeout 9600 ms), Modul antwortet `LL_CONNECTION_PARAM_RSP`, danach `LL_CONNECTION_UPDATE_IND` auf 15 ms; Service-Discovery; erster CCCD-Write ist Handle 0x000b mit 0200 (Service Changed, Indicate), sofort beantwortet. Bei ca. 1,9 s sendet der PC erneut `LL_CONNECTION_PARAM_REQ` mit 7,5-7,5 ms und Timeout 1000 ms.
- **Grenzen:** Der Sniffer verliert nach 0,2 bis 2 s den Sync (nach Parameter-Update) und sieht das Trennen nach 5,5 s nicht; der Befund meldet das als "Sync verloren". Er muss mindestens 4 s vor dem Verbinden laufen (`SNIFF_WARMUP_S`), sonst fehlt das `CONNECT_IND` (zwei der ersten Laeufe).
- **Offen:** Sync-Verlust beheben (Dongle naeher/Position, Intervall-Update einzeln beobachten); den Fehler mit vollstaendigem Mitschnitt bis zum Trennen erfassen.

### Sniffer-Befund Board A, 2026-10-29 10:30-10:33 (noch ohne Firmware-Bezug)
- **Funkbild eines fehlgeschlagenen BLE-Laufs (Dauer-Mitschnitt, Verbindung 10:31:05):** Intervall 30 ms; PC fuehrt Service-Discovery durch und schreibt um 06,6 s auf das CCCD Handle 0x0012; das Modul sendet bis ca. 10:31:10,5 (4,9 s nach `CONNECT_IND`) noch leere Pakete, **danach antwortet es nicht mehr**. Der PC sendet weiter bis zum Supervision-Timeout (9,6 s, Ende 10:31:20). Also: Modul-Funk bricht ohne `LL_TERMINATE_IND` ab (Modul haengt/resettet/stoppt), nicht der PC.
- **Der Sniffer verliert in `--sniff`-Laeufen den Sync nicht wegen 2M-PHY** (Dauer-Mitschnitte ohne `--sniff` im Testskript lieferten ganze Verbindungen). Ursache des Sync-Verlusts im Skript-Lauf offen.
- **Wichtig:** In denselben Minuten ist **Board A auf RS232 (COM3, 115200) stumm** (kein Banner, keine Antwort auf 'H'), und **auch Classic (COM12) liefert kein Banner/PIN-Prompt**. Das Modul wirbt und verbindet, aber die Firmware dahinter meldet sich weder ueber BLE noch Classic noch RS232. Verdacht: Board-MCU laeuft nicht (Reset-Schleife/haengt/RS232 nicht angeschlossen). Die Smoke-Fehler von heute sind damit nicht aussagekraeftig, solange das nicht geklaert ist.
- Hinweis: Classic-Adresse von Board A = BLE-Adresse `CD:49:1B:93:00:5F`; `9C:97:1B:E9:FA:3D` ist der PC-Adapter (Plan-Zeile entsprechend zu korrigieren).

## Befund Board A, module-suite mit Sniffer, 2026-10-29 (Firmware 5.126)

**Ergebnis: module-suite komplett `passed`** (11:19 bis 13:00, ca. 100 min): Classic- und BLE-Smoke, Verbindungszyklen, 419430-Messwerte-Flash, je 3 Ymodem-Downloads (4,2 MB) per Classic und BLE, 0 Retries. BLE-Durchsatz 6602 B/s bei Intervall 7,5 ms. Sniffer je BLE-Phase: Verbindung bis Mitschnittende aktiv, keine Trennung durch das Modul.

**Korrekturen zu den Zwischenergebnissen vom selben Tag:**
- Die Serien "8/8 und 10/10 fehlgeschlagen" waren ein Messfehler: mit `--address` leitet das Skript keine PIN ab, `--pin` ist Pflicht (26SC9983 gibt 269983, 99SC9923 gibt 999923).
- Der Ausfall um 10:31 (Modul verstummt nach ca. 4,9 s ohne LL_TERMINATE_IND) trat im "komischen Zustand" des Moduls auf. Der Kippschalter (Power-Cycle) behob ihn. Auslöser weiter unbekannt.
- Adressen Board A: BLE und Classic CD:49:1B:93:00:5F; 9C:97:1B:E9:FA:3D ist der PC-Adapter (Zeile in `Plan_BLE_Sniffer_nRF52840.md` noch zu korrigieren).

**Schluss:** Mit gesundem Modul läuft 5.126 auf Board A durchgehend stabil. Der 22.10.-Abbruch (BLE-Download 1/3) ist nicht reproduziert; der Fehler hängt am Modulzustand, nicht an einer Firmware-Eigenschaft, die sich im normalen Ablauf zeigt. Nächster Schritt wäre, den Zustand zu provozieren (viele Zyklen nach Flash-Schreiben) oder Board B mit Sniffer zu prüfen.

## Befund Board B (26SC9983), 2026-10-29 13:23-14:40 (Firmware 5.126)

- BLE-Smoke mit `--pin 269983` und Sniffer: 5 Läufe (je 2 Versuche), 10 von 10 "unstable" (Gerät trennt nach ca. 5 s, kein PIN-Prompt). Das gilt auch nach Neuprogrammierung, Werksreset und Parameter-Neuprogrammierung durch den Anwender (danach meldet das Gerät HW `V2` mit Schnittstellen "Bluetooth, USB, Modem/Email-LTE, GPS" statt vorher `J2` "Bluetooth, USB").
- **Auf B kommt nie ein `[BT-Event]` (C/CU) auf RS232**, obwohl der PC verbunden ist und GATT auflöst. Auf Board A erscheinen die Events bei jeder Verbindung.
- **Classic-Smoke auf B scheitert ebenfalls** (kein PIN-Prompt). Der Fehler ist also nicht BLE- oder Windows-spezifisch: die Firmware empfängt nach dem Verbindungsaufbau nichts vom Modul.
- Modulkonfiguration (Kommandoabfragen) von B und A sind bis auf Name und Adresse identisch; Kommandos im Command-Mode funktionieren auf B.
- Offene Hypothesen: (1) UART1-Mux steht auf B auf LTE statt BT (HW V2 mit LTE/GPS), (2) Hardwarefehler im Pfad Modul-TX zu LPC-RX, (3) Modulzustand.

## Befund Board 26SC9994 (unveraendert, HW V2), Firmware-Bisektion, 2026-10-29 14:48-15:54

- Neues Werkzeug `Doku/tools/flash_xmodem.py`: flasht per RS232/USB (Hauptmenue, 3, Strg+U, XMODEM-1K, y); Strom-Zyklus mit `relay_power.py zyklus 10` (Relais COM7). Beide funktionieren; die Version wurde nach Flash und Stromzyklus kontrolliert (5.126 und 5.99).
- 26SC9994 scheitert **mit 5.126 und mit 5.99** (BLE und Classic: kein PIN-Prompt, Trennung nach ca. 5 s, kein `[BT-Event]`). Damit ist eine Firmware-Regression nach 5.99 ausgeschlossen. Stromzyklus (10 s) aendert nichts.
- Sniffer bei 5.99/26SC9994: PC schreibt Service-Changed-CCCD (Antwort ok) und danach den CYSPP-CCCD 0x0012 (0100): **das Modul antwortet auf diesen Write nicht** (Antwort FEHLT), danach keine Daten, Trennung. Auf Board A (umverdrahtet, IO5 vom GND getrennt) laeuft BLE mit 5.126 stabil.
- Offene Hypothesen: (1) Hardwareunterschied unverdrahtet/umverdrahtet (IO5 auf GND, CYSPP-Pegel), (2) veralteter Windows-Bond (noch nicht geprueft, Entfernen der Geraete in Windows steht aus). 26SC9994 laeuft nach dem Test auf 5.99.

## Update 5.127 (TEST, 2026-10-29): UART1 im Leerlauf nicht mehr abschalten - Board 26SC9994 laeuft wieder

**Symptom:** Boards B (26SC9983) und C (26SC9994) scheitern per BLE und Classic: kein PIN-Prompt, Trennung nach ca. 5 s, nie ein `[BT-Event]`; Sniffer: Modul beantwortet den CYSPP-CCCD-Write (0x0012) nicht. Die Firmware merkt die Verbindung gar nicht (bleibt im Hauptmenue), weil das Modul den Datenkanal nie oeffnet und CYSPP nie auf LOW zieht.

**Ursache (Code-Review, am Geraet bestaetigt):** Nach `init_bluetooth()` (und nach jeder GSM-Sitzung) rief `uart1_release()` (hard.c) ohne bestehende BT-Verbindung `Init_UART1(0)` auf: UART1 aus, RXD1/TXD1/RTS1/CTS1 wieder GPIO-Eingaenge mit Pull-up. Damit sah das IF820 (Flow Control `F=01`) seinen CTS dauerhaft HIGH = "Host nicht bereit" und durfte nichts senden (EZ-Serial-Guide 3.1.5.4). Beim Verbinden/CCCD-Write gibt das Modul aber Events aus ("alle GATT-Events bis der CYSPP-Kanal offen ist", Guide 3.2.1.1); die stauen sich. Das Modul (FW 1.4.12.12; "lockup in heavy UART loading" erst in 1.4.18.18 behoben, PCN #2E-2026) haengt dann offenbar und beantwortet den CCCD-Write nicht. Warum Board A trotzdem lief, ist offen (vermutlich elektrischer Unterschied an CTS/RTS1 bzw. MUX IC55/IC56, nicht gemessen). Erklaert vermutlich auch B6 (nach "Flash schreiben" keine Events mehr) und den "komischen Modulzustand" auf A.

**Fix:** `uart1_release()`: beim IF820 bleibt UART1 im Leerlauf auf BT aktiv (MUX BT, 460800, Auto-RTS LOW), Owner trotzdem `MUX_NONE`, `connect&UART1` geloescht. `UART1_IRQHandler`: die rbuf1-Weiche gilt jetzt auch fuer `MUX_NONE`, damit Leerlauf-Events nie im Menue-Puffer `rbuf` landen. Laird/RN4678 unveraendert (`Init_UART1(0)`). Der Minutentick (`bt_release()` bei `uart1_owner!=MUX_BT`) wirkt unveraendert, weil der Owner `MUX_NONE` bleibt.

**Test am Geraet (Board 26SC9994, COM3, Flash per `flash_xmodem.py`, Stromzyklus 10 s):**
- 5.127: BLE-Smoke 4/4 `passed` (jeder Lauf ein neuer Prozess, also Erstversuch), je Lauf `[BT-Event] C` und `CU` auf RS232 (vorher nie). Classic-Smoke 2/2 `passed` (Banner, PIN, Hauptmenue).
- Gegenprobe 5.126 (zurueckgeflasht, Stromzyklus): BLE-Smoke 2/2 `unstable`, also wieder das alte Fehlerbild.
- Danach 5.127 wieder geflasht: BLE-Smoke `passed`. **26SC9994 laeuft jetzt auf 5.127.**

**Test Board B (26SC9983, HW V2, Schnittstellen Bluetooth, USB, LTE, GPS; RS232 an COM3), 2026-10-29 16:27-16:33:**
- Ausgangslage 5.126: BLE-Smoke `unstable` (2 Versuche, altes Fehlerbild).
- 5.127 (Flash + Stromzyklus 10 s): BLE-Smoke 4/4 `passed`, jeder Lauf mit `[BT-Event] C` und `CU` auf RS232 (auf B bisher nie). Intervall vom PC beim Verbinden meist 7,5 ms (`I=0006`), einmal 60 ms (`I=0030`), jeweils per `CU` angepasst.
- Classic auf B nicht getestet: In Windows existiert kein Bluetooth-COM-Port mehr fuer B (FF:4F:7F:9E:EE:BA, frueher COM8), das Geraet muss neu gekoppelt werden. **26SC9983 laeuft jetzt auf 5.127.**

**Offen:** Board B und Board A mit 5.127 pruefen (A: keine Verschlechterung, module-suite inkl. Download); Wirkung bei LTE-Boards (GSM-Sitzung -> Rueckkehr in den aktiven Leerlauf); Doku `Doku/UART1_Owner_StateMachine.md` (Zustand NONE) nachgezogen. Status TEST: erst nach den Pruefungen als regulaere Version betrachten.

**Geaenderte Dateien:** hard.c, sprachen/sictxt.c (-> 5.127).

## Testlauf am Tisch 2026-11-02 (Board B 26SC9983, Firmware 5.127): zwei neue Fehler mit derselben Ursache

Neue automatische Tests (`Doku/tools/ble_mainboard_test.py`, Modi `nightly`, `reboot-check`, `power-sweep`, ...;
Gesamtablauf `Doku/tools/bt_testlauf.py`, Anleitung `Doku/tools/bt_testlauf_Anleitung.md`). Board B an RS232 (COM3),
Versorgung ueber Relais 2 (COM7), nur BLE (B ist in Windows nicht fuer Classic gekoppelt).

**Fehler 1 - BT tot nach dem naechtlichen Neustart um 3:15 (BEWIESEN):** `nightly` stellt die Uhr auf 03:13:30, die
Firmware startet um 03:15 neu (`BOOTTASK`, rtc.c, Protokolleintrag `I7 Reboot;..;03:15:00`). Danach 3 von 3 Mal BLE
tot: verbunden, kein PIN-Prompt, Trennung, **kein einziges `[BT-Event]`** (das Modul kann nichts an den LPC senden).
Gegenprobe nach Stromzyklus 3 von 3 bestanden. Ursache: Der Zweig `i_reset==BOOT_RES` in main.c ist leer; weder
`test_BT()` noch `init_bluetooth()` laufen, also auch kein `uart1_release()`, das seit 5.127 den BT-UART im
Leerlauf aktiv laesst. UART1 bleibt aus, das IF820 sieht CTS dauerhaft HIGH (wie vor 5.127 auf B und C).
**Folge im Feld: jedes Geraet verliert jede Nacht um 3:15 Bluetooth bis zum naechsten Stromzyklus** (LTE-Geraete
eventuell bis zur naechsten GSM-Sitzung, die UART1 wieder freigibt). Nach dem Reboot kommt auf RS232 kein Banner.

**Fehler 2 - BT tot nach 1 s Stromunterbrechung:** `power-sweep` (je 2 Mal): 0,05 / 0,1 / 0,2 / 0,5 s bestanden
(Geraet ueberbrueckt die Luecke, kein Neustart sichtbar), **1 s 0 von 2** (kein Banner, kein `[BT-Event]`),
2 / 5 / 10 / 30 s bestanden (sauberer Neustart mit Banner nach ca. 29 s). Bei 1 s startet der LPC neu (RS232
antwortet nach 20 s wieder), aber ohne Einschalt-Banner. Wahrscheinlich ein Brown-out-Reset: In `RSID` ist weder
POR noch WDTR gesetzt, main.c behandelt diesen Fall nicht -> wie Fehler 1 kein BT-Start. (Brown-out nicht direkt
nachgewiesen; das Geraeteprotokoll ist nicht eindeutig, weil die Uhr ohne Strom stehenbleibt.)

**Fehler 3 - Verbinden waehrend des Hochlaufs legt BT bis zum naechsten Stromzyklus lahm (BEWIESEN, kundenrelevant):**
`boot-race` (Stromzyklus 10 s, dann ein BLE-Versuch 1/2/3/5/8/12 s nach dem Einschalten, bei Fehlschlag Folgeversuch
10 s spaeter; je 2 Mal): Erstversuch 0 von 12 (erwartbar, das Banner kommt erst nach ca. 29 s), **Folgeversuch 7 von
12 gescheitert**. RS232-Mitschnitt (z. B. Schritt 5 s): Das IF820 wirbt sofort nach dem Einschalten, der PC verbindet,
das Modul geht in den Datenmodus. Der Hochlauf (`main.c`, POR-Zweig) ruft `test_BT()` -> `/PING` bleibt im Datenmodus
unbeantwortet -> `fp.btmodem=0; init_bluetooth()` -> Baud-Scan ohne Antwort ("no IF820 found") -> Fallback-Erkennung
Laird (`AT&F1`) und RN4678 (`$$$`), **diese Befehle gehen als Nutzdaten an die verbundene Gegenstelle** -> `I11016`,
`I11017`, **`F11010 BT Modul nicht konfiguriert`**. Danach meldet die Firmware keine Verbindung mehr (kein PIN-Prompt,
kein `[BT-Event]`). Erst der naechste normale Hochlauf erkennt das Modul wieder (`fp.btmodem==0` -> `init_bluetooth()`).
Folge im Feld: Wer die App sofort nach dem Einschalten verbindet (Techniker beim Aufbau), hat bis zum naechsten
Stromzyklus kein Bluetooth. Gelang der Folgeversuch, lag der Erstversuch offenbar nach `test_BT()`.
**Vorschlag:** Beim Hochlauf mit bekanntem IF820 (`fp.btmodem==IF820` aus dem Flash) bei aktiver Verbindung (CYSPP/
`BT_LINK` LOW, `comstate`) KEINE Neuerkennung, `fp.btmodem` behalten; Laird/RN4678-Fallback nie bei aktiver Verbindung.

**`gsm-mux` auf B nicht aussagekraeftig:** Das LTE-Modem antwortet nicht (`F18001 GSM-Fehler in libtool` nach 18 s),
das Modem-Terminal oeffnet sich nie. Ob Modem, Antenne oder SIM fehlen, ist offen. Der Test meldet den Fall jetzt
als "uebersprungen".

**Bestanden:** `reboot-check` mit 0,1 s Unterbrechung und 10 s Stromzyklus je 3 Mal, danach je 2 BLE-Smokes.
`bt-timeout` (BLE): Das Geraet trennt nach 415,8 s ohne Eingabe (erwartet 360-420 s). **Danach ist es bis zu 1 min
nicht auffindbar:** measure.c schaltet das Modul nach dem Zeitlimit ab (`PINMODE3` Pull-up) und erst beim naechsten
Minutentakt wieder ein. 35 s nach der Trennung "nicht gefunden", nach ca. 1,5 min wieder Smoke bestanden. Gewolltes
Verhalten, fuer Kunden aber spuerbar (App nach 6 min Leerlauf getrennt, Wiederverbinden erst nach bis zu 1 min).
Der Test wartet jetzt 90 s (`--timeout-recover`) vor der Pruefung.

**Vorschlag 5.128:** Am Ende des Hochlaufs in main.c fuer alle Reset-Arten bei `fp.btmodem==IF820` den BT-UART in den
Leerlauf-Zustand bringen (`uart1_release()` mit Owner `MUX_NONE` bzw. `test_BT()`). Behebt beide Fehler.

**Nebenbefund Testwerkzeug (behoben):** Nach der Protokollausgabe fragt die Firmware "Daten loeschen (j/n)?"; das
Skript antwortet jetzt ausdruecklich mit `n` (vorher nicht beantwortet, geloescht wurde nichts).

## Update 5.128 (TEST, 2026-11-02): BT nach jedem Reset starten, keine BT-Neuerkennung bei aktiver Verbindung

**Symptom:** Fehler 1 bis 3 aus "Testlauf am Tisch 2026-11-02" (BT tot nach 3:15-Reboot, nach 1 s Stromunterbrechung,
nach Verbinden waehrend des Hochlaufs).

**Fix 1+2 (main.c, Ende des Hochlaufs):** `if ((fp.btmodem==IF820) && (uart1_owner==MUX_NONE)) uart1_release(MUX_NONE);`
fuer jede Reset-Art. `uart1_release()` laesst seit 5.127 den BT-UART im Leerlauf aktiv (RTS LOW). Bisher erreichten
nur der POR-Zweig (`test_BT()`) und ein Watchdog-Reset mit GSM diesen Zustand; Reboot (`BOOTTASK`), Brown-out (in
main.c nur protokolliert) und Watchdog ohne GSM liessen UART1 aus. Greift nur, wenn UART1 niemandem gehoert (nach
Firmware-Update gehoert er BT, GSM wird nicht verdraengt).

**Fix 3 (btio.c, main.c):** Neu `bt_link_busy()` (CYSPP/IC54 Bit7 LOW und nicht selbst getrieben = Modul im
Datenmodus) und `bt_link_busy_wait(ms)`. Hochlauf (POR-Zweig): antwortet ein gespeichertes IF820 nicht auf `/PING`,
wird bis zu 3 s auf eine aktive Verbindung geprueft; ist sie da, bleibt `fp.btmodem=IF820`, keine Neuerkennung, die
Verbindung wird ueber `comchange` normal angenommen (PIN-Prompt). `init_bluetooth()` bricht bei aktiver Verbindung
sofort ab ("BT init skipped: connection active") - nie mehr Laird/RN4678-Befehle in eine laufende Verbindung.

**Test (Board B, `bt_testlauf.py --profil kurz`, 2026-11-02 07:51-08:04, nur BLE):** `nightly` 1/1 (vorher 0/3),
`reboot-check` dropout 1/1 und power 1/1, `power-sweep` 0,1 / 1 / 10 s je 1/1 (1 s vorher 0/2), `boot-race` 2 s und
8 s je Folgeversuch bestanden (vorher F11010). Der Erstversuch in den ersten ca. 30 s scheitert weiterhin (die
Firmware ist dann noch im Hochlauf); entscheidend ist, dass BT danach nicht mehr dauerhaft ausfaellt.
`gsm-mux` uebersprungen (Modem antwortet nicht). Bericht: `Doku/tools/Testreports/2026-11-02_07-51-21_26SC9983_testlauf/`.
**Bestaetigungsrunde (08:04-08:28, je 3 Wiederholungen, nur BLE):** `nightly` 3/3, `power-sweep` 0,1 / 1 / 10 s je
3/3, `boot-race` 2 s und 8 s je 3/3 (Folgeversuch; Erstversuch 0/6, Banner jeweils nach 30-32 s). Bericht:
`Doku/tools/Testreports/2026-11-02_08-04-58_26SC9983_testlauf/`. Offen: Classic, `bt-timeout` Classic und `bt-update`
auf einem gekoppelten Board (A oder C); Board ohne LTE (Watchdog-Weg ohne GSM).
**Nicht behoben, Beobachtung:** Das Geraet braucht nach dem Einschalten ca. 30 s bis zum Banner; das IF820 wirbt aber
sofort. Ein Kunde, der in dieser Zeit verbindet, bekommt keinen PIN-Prompt und muss neu verbinden.

**Voller Lauf mit Classic (B in Windows gekoppelt, COM16), `bt_testlauf.py`, 08:48-09:53, 5.128:**
`nightly` 2/2, `reboot-check` dropout 3/3 und power 3/3, `power-sweep` alle 9 Zeiten je 2/2, `boot-race` alle
6 Verzoegerungen je 2/2 (Folgeversuch), `bt-timeout` BLE 1/1, **`bt-timeout` Classic 0/1**, `bt-update` 1/1, `gsm-mux`
uebersprungen. Classic-Smokes je dritter Schritt bestanden. Bericht `Doku/tools/Testreports/2026-11-02_08-48-32_26SC9983_testlauf/`.
`bt-update`: Nach dem Update ueber Classic laeuft die Sitzung ueber dieselbe Verbindung weiter (Banner + Hauptmenue
ohne neue PIN, Sitzung war angemeldet); der Test erwartete zuerst einen PIN-Prompt (Testfehler, korrigiert).

**Fehler 4 - Schein-Verbindung nach dem BT-Zeitlimit, PIN-Endlosschleife (NEU, nicht behoben):** Nach 6 min ohne
Eingabe trennt die Firmware (`measure.c`, `bt_disconnect()`) und macht das Modul danach bis zum naechsten Minutentakt
stromlos (`PINMODE3` P1.16 Pull-up = Modul aus, Pull-down = ein; `hard.c`). Ein stromloses Modul zieht die CYSPP-
Leitung (IC54 Bit 7) offenbar auf LOW. `communication_change()` haelt das fuer eine neue Verbindung: 1 bis 4 s nach
der Trennung Banner und "PIN =" auf RS232, obwohl keine Gegenstelle da ist (gesehen im Classic- und im BLE-Lauf,
auch mit 5.127 um 07:34; kein Rueckschritt durch 5.128). Im Classic-Lauf folgte beim Wiedereinschalten des Moduls
(Minutentakt 09:49:02) eine **Endlosschleife: 10427 Zeilen "PIN = ******" in ca. 1,5 min**, vermutlich weil die
Firmware im vermeintlich verbundenen Zustand Text an das Modul schickt und dessen Antworten (Ziffern) als PIN-Eingabe
zaehlen. In dieser Zeit scheiterten BLE- und Classic-Smoke; ab ca. 09:50:40 von selbst wieder normal.
**Vorschlag:** In `communication_change()` (libtool.c) eine BT-Verbindung nur annehmen, wenn das Modul eingeschaltet
ist (`(PINMODE3&PULLDOWN)==PULLDOWN`); alternativ das IF820 beim Zeitlimit gar nicht abschalten (`/DIS` reicht).
Umsetzung zurueckgestellt: Die Firmware-Dateien sind gerade durch die Arbeit an der CYSPP-Zustandsmaschine
(Session "CYSPP-Zustandsmaschine", 5.129/5.130) unversioniert geaendert.

**Geaenderte Dateien:** main.c, btio.c, btio.h, sprachen/sictxt.c (-> 5.128).

## Update 5.129 (TEST, 2026-11-02): Phase 0 der CYSPP-Zustandsmaschine - Testmenuepunkt "Modulbefehl senden"

**Zweck:** Werkzeug fuer Phase 0 aus `Doku/Konzept_CYSPP_Zustandsmaschine.md` (Abschnitt 6: wirbt das Modul mit
`.CYSPPSP E=1` im RAM noch, wird der Kanal nach `.CYSPPSTART` transparent, welche Ereignisse kommen vorher, ...).
Keine Aenderung am normalen BT-Ablauf.

**Neu (TEMPORAER, nach Abschluss der Zustandsmaschine wieder entfernen):** Testmenue -> 8 (BT-Diagnose) -> 7
"Modulbefehl senden", `bt_module_cmd()` in btio.c. Eingabe ueber RS232: Zeile + Enter = EZ-Serial-Befehl (CR wird
angehaengt), `"text` = roh ohne CR (im transparenten Modus Nutzdaten an die Gegenstelle), `!` = Pinzustand, leere Zeile
= Ende. Angezeigt werden jede Modulzeile aus `rbuf1` als `  < [+ms] ...` (unvollstaendige Zeilen nach 200 ms mit
"(ohne LF)") und jeder Pegelwechsel des CYSPP-Pins als `  [CYSPP] LOW/HIGH [+ms]` (IC54 Bit7, alle 100 ms, nicht neben
einem GSM-Thread). Waehrend der Schleife bewusst kein `communication_change()`: BT_LINK bleibt aus, transparente
Daten vom PC landen in `rbuf1` und werden sichtbar (sonst als Menueeingabe in `rbuf`); `comchange` bleibt gesetzt und
wird nach dem Verlassen normal verarbeitet. Der CYSPP-Pin wird nie getrieben. Ende nach 10 min ohne Eingabe.

**Gegenstueck PC:** `Doku/tools/cyspp_phase0.py` arbeitet die Fragen 1-6 automatisch ab (RS232 COM3 fuer die
Befehle, BLE per Bleak und Classic per SPP-COM-Port vom PC). Alle Modul-Aenderungen nur im RAM (Set-Befehle aus den
Get-Antworten, nur das betroffene Feld geaendert), am Ende `/RBT` (Flash-Stand = Autostart) und ein BLE-Smoke mit PIN
als Gegenprobe. Bericht `phase0.md`/`phase0.json` im Report-Ordner unter `Doku/tools/Testreports/`.

Build 0 Fehler, 0 Warnungen.

**Geaenderte Dateien:** btio.c, btio.h, sprachen/sictxt.c (-> 5.129); neu `Doku/tools/cyspp_phase0.py`.

### Phase-0-Laeufe am Geraet (Board B 26SC9983, 5.129, 2026-11-02 09:58-10:20)

Laeufe: `cyspp_phase0.py --stromzyklus` (09:58), `--start ".CYSPPSTART"` / `"/A"` / `".CYSPPSTART;/SX"` mit und ohne
`SAP F=00` (10:02-10:18), dazu ein Erkundungslauf mit vier Befehlsfolgen (10:06). Berichte:
`Doku/tools/Testreports/2026-11-02_09-58-50_*`, `..._10-02-54_*`, `..._10-06-34_*explore`, `..._10-13-31_*`,
`..._10-16-23_*` (dort die vollstaendigen Antworten zu Frage 2, 3, 5, 6).

| Frage | Ergebnis |
|---|---|
| 1 `E=1` (+`SAP F=00`) nur im RAM | Das Modul wirbt **weiter**, erst `/AX` beendet das Werben sofort. Classic bleibt verbindbar und wird auch mit `E=1` transparent (beide Richtungen); vorher kommen `ENC` und `BTCON,...,T=01`, beim Trennen `BTDIS,R=0000`. |
| 2 Start des Werbens | **`.CYSPPSTART` startet mit `E=1` kein Werben, sondern einen Central-Scan** (`SSC,S=02`, rund 60-70 Scan-Ergebnisse `@E,...,S,...` pro Sekunde auf dem UART; CP_ROLE ist unbeschaltet, `G=00`). `/A` startet das Werben, aber **nur ohne `SAP F=00`** (mit `F=00` antwortet `/A` mit `0107` = ungueltiger Zustand). Mit `E=1`, Werben per `/A`: Verbinden, `C`, Service-Discovery (`DR`, `RPC`), `W` (CCCD), `CU` kommen im Command-Mode, Pin bleibt HIGH; nach dem Abo `W` + `.CYSPP`, Pin LOW, Kanal transparent in beide Richtungen. |
| 3 Nach dem Trennen | `DIS,R=0913` (Gegenstelle hat getrennt) kommt, danach `ASC` und `.CYSPP`: **das Modul wirbt mit `E=1` von selbst weiter** (`SAP F=01`). Nicht still. |
| 4 Classic zur Laufzeit | `SBTP C=0` (RAM): sofort nicht verbindbar (Windows: Semaphore-Timeout), `C=1`: wieder verbindbar und transparent, mit und ohne `.CYSPPSTART`. |
| 5 `/UCP` vor dem Abo | `/UCP,C=01,I=C,L=0,O=190` -> `@R,...,/UCP,0000`, `CU,I=000C` kommt **vor** dem Abo; danach transparent. Die 5.125-Idee funktioniert also, wenn der Befehl im Zustand VERBUNDEN gesendet wird. |
| 6 Sperren in BEREIT | `/AX` + `SBTP C=0`: BLE sofort unsichtbar, Classic nicht verbindbar. Eine laufende BLE-Verbindung (noch ohne Abo) **bleibt nach `/AX` bestehen**, das spaetere Abo macht den Kanal transparent. |
| Rueckweg | `/RBT` -> `BOOT`, `.CYSPPGP` wieder `E=02`; BLE-Smoke mit PIN danach jedes Mal bestanden. Einmal (10:18) kam `/RBT` nicht an (kein `BOOT`, `E=01` blieb im RAM, Smoke trotzdem bestanden); nach dem Stromzyklus `E=02`, `F=01`: **der Modul-Flash wurde nie veraendert**, die RAM-Umschaltung ist fail-safe. |

**Schluss:**
- **Phase 1 machbar:** Alle fuer Zustand/Transport/Trenngrund noetigen Ereignisse (`C`, `CU`, `BTCON`, `.CYSPP`,
  `DIS` mit Grund, `BTDIS` ohne Grund) kommen im Command-Mode vor dem Oeffnen des Datenkanals.
- **Phase 2 nur mit geaendertem Konzept:** `.CYSPPSTART` ist zum Werben unbrauchbar (Central-Scan, UART-Flut). Tragfaehig
  ist stattdessen: beim Start `/AX` (und `SBTP C=0`), wenn die Firmware bereit ist `/A` (und `SBTP C=1`); `SAP F=01`
  lassen, dann wirbt das Modul nach jedem Trennen selbst weiter (kein "unsichtbar nach Trennen"-Risiko). Ob dafuer
  `E=1` ueberhaupt noetig ist oder `E=2` mit `/AX`/`/A` reicht, ist offen (naechster Phase-0-Lauf).
- Werkzeug-Hinweis: In Git Bash `MSYS_NO_PATHCONV=1` setzen, sonst wird `--start "/A"` zu einem Windows-Pfad.

## Update 5.130 (TEST, 2026-11-02): Phase 1 der CYSPP-Zustandsmaschine (nur Beobachtung) + Fehler 4

**Phase 1 (btio.c, libtool.c, main.c, measure.c, xmodem.c):** Ereignis-Parser auf `rbuf1` (`bt_sm_event()`, aufgerufen
aus `bt_event_line()` fuer jede vollstaendige `@E`-Zeile). Zustand `bt_state` (AUS/BEREIT/VERBUNDEN/DATEN), Transport
`bt_transport` (BLE aus `C`, Classic aus `BTCON`), BLE-Intervall (`C`/`CU`), Trenngrund `bt_dis_reason` (`DIS` R=;
`BTDIS` meldet laut Guide immer 0). Quellen ausser den Events: `communication_change()` (Pin LOW -> DATEN, Pin HIGH ->
BEREIT), `main.c` Ende des Hochlaufs (BEREIT), `measure.c` BT_TIMEOUT-Abschaltung (AUS, zurueck mit `BOOT`). Jede
Aenderung als Zeile `[BT-Zustand] <Zustand> <Transport> I=<n> (<Ausloeser>, Grund <R>)` auf dem Terminal, die BT-Info
zeigt Zustand/Transport/Intervall/letzten Trenngrund. **Keine Verhaltensaenderung:** `E` bleibt 2, keine Befehle ans
Modul, der Ablauf haengt weiter am CYSPP-Pin.
- Im Datenmodus unterdrueckt das Modul alle Events (Guide 7.3.7.1). Beim Trennen steht das `DIS` deshalb oft noch in
  `rbuf` (BT_LINK war noch gesetzt); `bt_sm_scan_rbuf()` liest es dort, bevor `communication_change()` den Puffer wie
  bisher verwirft (nur lesen, `bxi` unveraendert).
- **Ymodem-Abbruch bei Linkverlust:** `sendblock()` fragt je Byte `bt_link_gone()`: BT_LINK gesetzt, `comchange`
  gesetzt (EINT1) und CYSPP-Pin HIGH (I2C hoechstens alle 100 ms, nicht neben einem GSM-Thread) -> Abbruch mit
  `XMODEM_ERROR_REMOTECANCEL`. Bisher sendete die Firmware nach einem BLE-Abbruch weiter, jedes Byte bis zum
  CTS-Limit (22.10.: Ausgabe bis F13010). Ein `DIS`-Event kann waehrend der Uebertragung nicht ankommen (Datenmodus),
  deshalb ist der Pin das Signal.

**Fehler 4 (Variante A, libtool.c):** `communication_change()` nimmt beim IF820 keine Verbindung an, solange das Modul
nach dem BT-Zeitlimit stromlos ist (`BT_MODULE_ON` = `(PINMODE3&PULLDOWN)==PULLDOWN`, btio.h); `comchange` wird dann
nur quittiert. Begruendung gegen Variante B (Modul beim Zeitlimit nicht abschalten): B aendert das bisherige
Zeitlimit-Verhalten (Modul aus bis zum Minutentakt, wirkt auch gegen ein haengendes Modul) und gehoert eher zur
spaeteren Zustandsmaschine (Phase 3, GESPERRT/STOERUNG); A beseitigt nur die falsche Annahme "Pin LOW = verbunden"
fuer genau den Zustand, in dem sie nachweislich falsch ist. Ein `DIS` nach der Abschaltung aendert den Zustand AUS
nicht (der Versorgungszustand wird direkt ueber `BT_MODULE_ON` abgefragt, kein Merker: das `BOOT` nach dem
Wiedereinschalten kam im Test einmal nicht an). Laird/RN4678 unveraendert.

Build 0 Fehler, 0 Warnungen.

**Test am Geraet (Board B 26SC9983, Classic COM16, finale Fassung 11:29-12:02):**
- `bt_testlauf.py --profil kurz`: nightly, reboot-check, power-sweep, boot-race, bt-update bestanden; gsm-mux
  uebersprungen (Modem antwortet nicht). Bericht `Doku/tools/Testreports/2026-11-02_11-29-47_26SC9983_testlauf/`.
- `bt_testlauf.py --nur bt-timeout` (BLE und Classic): Trennung nach 372,9 s bzw. 384,3 s, **danach kein Banner und
  kein "PIN =" mehr bis zur naechsten echten Verbindung** (Fehler 4 behoben), Smokes nach 90 s bestanden. Bericht
  `..._11-44-39_26SC9983_testlauf/`.
- Zustandszeilen wie erwartet, z. B. `AUS (Modul abgeschaltet)` -> `AUS (DIS nach Abschaltung)` -> `BEREIT (Modul
  gestartet, Grund 0913h)` -> `VERBUNDEN BLE I=6 (C)` -> `I=12 (CU)` -> `DATEN (Pin LOW)` -> `BEREIT (DIS, Grund
  0913h)`; Classic: `DATEN (Pin LOW)` -> `DATEN Classic (BTCON)` -> `BEREIT Classic (BTDIS, Grund 0000h)`.
- Zwei Zwischenfassungen (gleiche Versionsnummer, nicht committet) liefen ebenfalls komplett durch; korrigiert wurden
  danach nur Anzeigefehler (BTCON nach Pin LOW setzte DATEN zurueck, Transport der Vorsitzung, DIS nach Abschaltung).
- Nicht geprueft: Ymodem-Abbruch bei echtem Linkverlust waehrend eines Downloads (braucht einen provozierten Abbruch,
  z. B. BLE-Adapter am PC waehrend `--mode download` abschalten).

**Geaenderte Dateien:** btio.c, btio.h, libtool.c, main.c, measure.c, xmodem.c, sprachen/sictxt.c (-> 5.130).

## Update 5.131 (TEST, 2026-11-02): Phase 2 der CYSPP-Zustandsmaschine - unsichtbar, bis die Firmware bereit ist

**Vorpruefung (Phase 0, Frage 7, 5.130, 12:04, Bericht `Doku/tools/Testreports/2026-11-02_12-04-48_*`):** Mit dem
Flash-Stand wie heute (`.CYSPPSP E=2` Autostart, `SAP F=01`) machen `/AX` + `SBTP C=0` (RAM) das Geraet sofort
unsichtbar und nicht Classic-verbindbar, auch nach 30 s noch; `/A` + `SBTP C=1` -> sichtbar, BLE verbindbar und
transparent, nach dem Trennen wirbt das Modul von selbst weiter, Classic verbindbar und transparent. **`E=1` ist also
nicht noetig**, der Modul-Flash bleibt unveraendert.

**Symptom (bisher):** Das IF820 wirbt ab dem Einschalten, die Firmware braucht bis zum Banner ca. 30 s. Wer in dieser
Zeit verbindet, bekommt keinen PIN-Prompt (boot-race, Erstversuch 0 von 12 mit 5.128).

**Aenderung (btio.c/.h, main.c, measure.c), Schalter `BT_CYSPP_SM` (btio.h, 1 = an, 0 = alter Ablauf):**
- `bt_sm_hide()` in main.c direkt nach der I2C-Initialisierung (vor den Flash-Loeschungen, die mehrere Sekunden
  dauern): `/AX` und `SBTP ...,C=00,...` still ans Modul, nur im RAM. `/AX` wird bis ca. 4 s wiederholt, weil das
  Modul nach dem Einschalten selbst noch startet (BOOT nach ca. 2,5 s). Nicht bei Firmware-Update (`FIRM_UP_RES`, die
  BT-Verbindung ueberlebt den Neustart), nicht bei Deep-Sleep-Reset, nie bei aktiver Verbindung (`bt_link_busy()`,
  Befehle gingen sonst als Nutzdaten an die Gegenstelle), nie bei GSM-Besitz von UART1. Keine Antwort -> sichtbar
  lassen und Zeile `[BT-Zustand] ... nicht verborgen: ...` (Fehler in die harmlose Richtung).
- `bt_sm_boot_done()` am Ende des Hochlaufs: `SBTP C=01` (Werte wie `init_bluetooth()`, `T_sbtp_ns`) und `/A`
  (Antwort `0000` oder `0107` = wirbt schon, beides gut) -> `[BT-Zustand] BEREIT (Hochlauf fertig, sichtbar)`.
  Scheitert das (z. B. Verbindung oder GSM), wiederholt `bt_sm_minute()` im Minutentakt (measure.c).
- Fail-safe: jeder Modul-Neustart (Brown-out, BT_TIMEOUT-Abschaltung, `/RBT`, Reflash einer alten Firmware) stellt
  den Flash-Stand her = wirbt wie bisher. Kein Rueckweg-Problem auf aeltere Firmware.

**Test am Geraet (Board B 26SC9983, 12:08-12:35):**
- Erste Fassung (Verbergen erst nach `comstate`, ca. 16 s nach dem Einschalten): reboot-check BLE+Classic 3/3,
  boot-race 12/12 bestanden, aber Verbinden vor Sekunde 16 lief am Verbergen vorbei (Erstversuch 4 von 12).
- Zwischenfassung (frueh, ohne Wiederholung): `/AX` blieb unbeantwortet (Modul startete noch), nicht verborgen.
- Endfassung: `[BT-Zustand] AUS (unsichtbar bis Hochlauf fertig)` ca. **3,7 s** nach dem Einschalten,
  `BEREIT (Hochlauf fertig, sichtbar)` bei ca. 31,7 s, kurz vor dem Banner. boot-race 2 s und 8 s bestanden; bei 8 s
  bestand der **Erstversuch** (der PC wartet, bis das Geraet sichtbar ist, und bekommt den PIN-Prompt). Bei 2 s lief
  der Verbindungsversuch des Testskripts genau beim Sichtbarwerden ab (Folgeversuch bestanden).
- Kurzprofil (`bt_testlauf.py --profil kurz`, 12:36-12:51, Bericht `..._12-35-58_26SC9983_testlauf/`): nightly,
  reboot-check (BLE+Classic), power-sweep, boot-race, bt-update bestanden; gsm-mux uebersprungen (Modem antwortet
  nicht). boot-race 8 s wieder mit bestandenem Erstversuch. Nightly-Reboot: unsichtbar/sichtbar in derselben Sekunde
  (kurzer Reboot-Pfad). bt-update: kein Verbergen (`FIRM_UP_RES`), Verbindung ueberlebt den Neustart wie bisher.

**Verbleibend:** In den ersten ca. 3,7 s nach dem Einschalten wirbt das Modul noch (Autostart). Wer genau dann
verbindet, bekommt wie bisher keinen PIN-Prompt; die 5.128-Sicherung (keine Neuerkennung bei aktiver Verbindung)
greift weiter. Phase 3 (GESPERRT waehrend LTE/Update/Flash, `/UCP` vor dem Abo) ist nicht umgesetzt.

**Geaenderte Dateien:** btio.c, btio.h, main.c, measure.c, sprachen/sictxt.c (-> 5.131); `Doku/tools/cyspp_phase0.py`
(Frage 7, Option `--start`, `--ohne-sap`).

## Update 5.132 (TEST, 2026-11-02): Phase 3 der CYSPP-Zustandsmaschine - GESPERRT bei Update und GSM, /UCP wieder an

**Ziel:** Das Geraet ist unsichtbar, solange die Firmware einen BT-Kunden nicht bedienen kann (bisher: verbindbar, aber
taub), und fordert vor dem Oeffnen des BLE-Datenkanals ein kurzes Verbindungsintervall an.

**Aenderung:**
- **Firmware-Update ueber RS232/USB** (`firmware()`, sicom.c, Haupt-Thread): `bt_sm_lock()` vor `xmodem_receive()`
  (`/AX`, `SBTP C=0` per `bt_command()`), `bt_sm_unlock()` am Ende, falls kein Neustart folgt (Abbruch, Fehler, "n").
  Nach erfolgreichem Update startet nur der LPC neu, das Modul bleibt verborgen -> `bt_sm_boot_done()` macht es bei
  `FIRM_UP_RES` immer sichtbar (bei laufender BT-Verbindung, also Update ueber BT, spaeter per Minutentakt). Nicht
  gesperrt wird bei einem Update ueber BT (`BT_LINK`), die Verbindung bleibt wie bisher.
- **GSM/LTE haelt UART1** (`uart1_request(MUX_GSM)`, hard.c, auch aus dem GSM-/MQTT-Thread): `bt_sm_gsm_lock()` schreibt
  `/AX` und `SBTP C=0` direkt auf UART1 (`bt_raw()`, ohne `connect`/`putb()`/`bt_command()`, die nicht thread-sicher
  sind), solange der Owner noch `MUX_NONE` ist - die Antworten landen per ISR-Weiche in `rbuf1` und werden von
  `bt_sniff_poll()` geleert. `uart1_release()` ruft nach der Rueckkehr in den Leerlauf `bt_sm_gsm_unlock()` (`SBTP C=1`,
  `/A`). Nur aus dem Leerlauf: Ist BT verbunden, wird BT wie bisher verdraengt, nicht gesperrt. Die Zustandszeile kommt
  ueber `bt_sm_note` aus dem Haupt-Thread.
- **`/UCP` vor dem Abo** (5.125-Code): `BT_UCP_ENABLE` wieder 1. Das Scheitern von 5.125 auf Board B lag am 5.127-Fehler
  (BLE auf B damals auch ohne /UCP tot); Phase 0 Frage 5 zeigte, dass `/UCP` zwischen `C` und Abo wirkt. Neu:
  `bt_conn_update()` sendet nicht, wenn der CYSPP-Pin schon LOW ist (Kanal offen, `communication_change()` noch nicht
  gelaufen - sonst kaeme `/UCP` als Nutzdaten an) und nicht neben einem GSM-Thread.
- Nicht umgesetzt: Sperre waehrend langer Flash-Schreibvorgaenge (Werks-/Testfunktionen, selten).

**Test am Geraet (Board B 26SC9983, 13:05-13:07, gezielt):**
- Update ueber RS232 (`flash_xmodem.py`) mit BLE-Scan: vorher sichtbar, **waehrend der Uebertragung unsichtbar**,
  nach dem Neustart sichtbar.
- Modem-Terminal (Testmenue, Strg+W, 7, 1, 2; Modem antwortet nicht, F18001 nach ca. 18 s): `[BT-Zustand] AUS (gesperrt:
  GSM haelt UART1)`, BLE-Scan **unsichtbar**, danach `BEREIT (GSM beendet, sichtbar)`, Scan sichtbar.
- `/UCP`: am Testplatz nicht ausloesbar (Windows verbindet immer mit 7,5 ms, `I=0006`, dann waere /UCP unnoetig).
- Kurzprofil (13:07-13:23, Bericht `Doku/tools/Testreports/2026-11-02_13-07-26_26SC9983_testlauf/`): nightly,
  reboot-check, power-sweep, boot-race, bt-update bestanden, gsm-mux uebersprungen. boot-race: **beide Erstversuche
  (2 s und 8 s) bestanden** (mit 5.128: 0 von 12). bt-update ueber Classic: Verbindung ueberlebt den Neustart, danach
  BLE normal verbindbar.

**Geaenderte Dateien:** btio.c, btio.h, hard.c, sicom.c, sprachen/sictxt.c (-> 5.132).

### Ymodem-Abbruch bei Linkverlust am Geraet (5.132, Board B, 2026-11-02 13:26-13:30)

Neue Testoption `ble_mainboard_test.py --drop-after-blocks N` (download/receive): Der PC trennt nach N empfangenen
Ymodem-Bloecken hart (kein ACK, kein CAN), schneidet RS232 noch 25 s mit und prueft dann die BLE-Sichtbarkeit.
Aufruf: `--mode download --transport ble|classic --records 5000 --drop-after-blocks 5 --pin 269983`.

| Transport | Abbruch der Firmware nach dem Trennen | danach |
|---|---|---|
| BLE | 3,2 s: `F13010 Kommunikations-Protokollfehler`, Hauptmenue, `[BT-Zustand] BEREIT (Pin HIGH)` | nach 25 s wieder sichtbar |
| Classic | 0,3 s: dasselbe Bild | nach 25 s wieder sichtbar |

Am 22.10. (5.126) lief die Ymodem-Ausgabe nach einem BLE-Abbruch noch minutenlang weiter. **Einschraenkung:** In diesen
Laeufen griff der Abbruch beim Warten auf das ACK (`getbyte()` endet bei `comchange`), nicht der neue Pfad
`bt_link_gone()` in `sendblock()` (keine Zeile "Linkverlust"), weil der PC vor dem Trennen nicht mehr quittiert hatte.
`bt_link_gone()` wirkt, wenn die Verbindung waehrend des Sendens eines Blocks bei CTS-Rueckstau wegbricht (Funkverlust
ohne sauberes Trennen bis zum Supervision-Timeout); das ist am Tisch ohne Abschirmung nicht nachstellbar und bleibt
ungeprueft.

### Pruefung 5.132 auf Board C (26SC9994), 2026-11-02 13:40-13:53

Kurzprofil komplett bestanden (nightly, reboot-check, power-sweep, boot-race, bt-update; Classic ueber COM6). boot-race:
beide Erstversuche (2 s, 8 s) bestanden, Banner nach 17,97 s (C hat kein LTE). In allen Kaltstarts "[BT-Zustand] AUS
(unsichtbar bis Hochlauf fertig)", ca. 14 s spaeter "BEREIT (Hochlauf fertig, sichtbar)". C scheiterte am 29.10. noch
mit BLE und Classic. Bericht `Doku/tools/Testreports/2026-11-02_13-40-17_26SC9994_testlauf/`.

### Pruefung 5.132 auf Board A (99SC9923), 2026-11-02 15:27-15:41 - zwei Fehler gefunden

Kurzprofil formal bestanden, der Mitschnitt zeigt aber:
1. **Nach jedem Kaltstart nicht verborgen** ("nicht verborgen: Verbindung aktiv"), auch wenn der PC erst 8 s spaeter
   verbindet. Auf A liest CYSPP waehrend des Modulstarts nach dem Einschalten LOW (auf B/C HIGH); `bt_sm_hide()` gab
   beim ersten LOW sofort auf. Folge: boot-race 8 s scheiterte im Erstversuch (Windows brach den Connect ab, BT-Init
   lief parallel), der Folgeversuch ging. Nach dem naechtlichen Neustart (Modul bleibt versorgt) wurde verborgen.
2. **Firmware-Update ueber RS232 stoert XMODEM:** `bt_sm_lock()` stand in `firmware()` hinter der Aufforderung
   "Send file ...", seine Zeile "[BT-Zustand] AUS (gesperrt: Firmware-Update)" kam mitten in den XMODEM-Start;
   `flash_xmodem.py` nahm ein 'C' aus dem Text als Startzeichen und brach nach 10 Wiederholungen ab (zweimal,
   Antworten 'c', ' ', '(', 'U', 'p', 'd', 'a').

Bericht `Doku/tools/Testreports/2026-11-02_15-27-11_99SC9923_testlauf/`.

## Update 5.133 (TEST, 2026-11-02): Verbergen bei CYSPP LOW im Modulstart, Update-Sperre vor der XMODEM-Aufforderung

- `bt_sm_hide()` (btio.c): bricht bei Pin LOW nicht mehr ab, sondern wartet weiter (`bt_sm_cmd()` sendet bei LOW ohnehin
  nichts, dann 350 ms statt 50 ms Pause, damit das Fenster weiterhin ca. 4 s lang ist). Erst am Ende: Pin noch LOW ->
  "nicht verborgen: Verbindung aktiv", sonst "keine Antwort auf /AX".
- `firmware()` (sicom.c): `bt_sm_lock()` vor `putln(T_fsend)`.
- `Doku/tools/flash_xmodem.py`: startet nur bei einem 'C' als letztem Zeichen mit 0,3 s Ruhe danach (das periodische
  XMODEM-Poll), und schickt vorher CAN CAN + 'H' (ein abgebrochener Versuch liess das Geraet im Untermenue stehen).
  Damit liess sich 5.133 auch ueber das fehlerhafte 5.132 flashen.

**Pruefung auf Board A (15:46-16:12, `--nur boot-race,power-sweep`, je 2 Wiederholungen):**
- boot-race: 12 von 12 Erstversuchen bestanden, 12-mal "unsichtbar bis Hochlauf fertig" (mit 5.132: 0-mal nach
  Kaltstart). Bericht `Doku/tools/Testreports/2026-11-02_16-04-40_unbekannt_boot-race/`.
- power-sweep: 17 von 18 Kaltstarts verborgen. **Ein Fehlschlag bei 0,5 s stromlos (Fall 1 von 2):** das Modul
  antwortete im ganzen Fenster nicht auf `/AX` ("keine Antwort auf /AX", also sichtbar gelassen), es kam keine BT-Init-
  Zeile, und das Geraet war danach 30 s lang per BLE nicht auffindbar. Das Modul war nach der kurzen Unterbrechung
  stumm (halber Reset, vgl. offener Punkt `RST_L` haengt an nichts) - nicht durch das Verbergen verursacht. Fall 2 bei
  0,5 s bestanden. Bericht `Doku/tools/Testreports/2026-11-02_15-46-53_VIASIS_99SC9923_power-sweep/`.
- Update-Sperre am Geraet geprueft (16:13, 5.133 ueber 5.133): "[BT-Zustand] AUS ... (gesperrt: Firmware-Update)" steht
  jetzt vor "Send file with XModem(1K)", Flashen ohne Wiederholung.
- Kleinigkeit: die Sperrzeile zeigt den Transport der letzten Sitzung ("AUS Classic (gesperrt ...)").

**Geaenderte Dateien:** btio.c, sicom.c, sprachen/sictxt.c (-> 5.133), Doku/tools/flash_xmodem.py.

## Update 5.134 (TEST, 2026-11-02): keine BT-Sperre mehr waehrend GSM/LTE - UNGEPRUEFT

**Symptom (Code-Analyse, nicht am Geraet beobachtet):** 5.132/5.133 verbargen das IF820 (`bt_sm_gsm_lock()`), sobald GSM
UART1 anforderte. GSM haelt UART1 aber vom Einschalten bis zum Ausschalten des Modems, also die ganze Online-Zeit (MQTT-
Zeitfenster, im Speedcam-/MQTT-Debug-Betrieb dauerhaft). Damit war das Geraet online per BT nicht erreichbar.
**Bisheriges Design:** BT hat Vorrang - `communication_change()` (libtool.c) beendet bei einem BT-Connect eine laufende
MQTT-Verbindung (`MQTT_fast_disconnect(1)`) und schaltet auf BT; measure.c startet das Modem nur ohne BT-Verbindung.
**Fix:** `bt_sm_gsm_lock()`/`bt_sm_gsm_unlock()`, `bt_raw()`, `bt_sm_note` entfernt (btio.c/.h), Aufrufe in hard.c
entfernt. Sperren im Hochlauf und beim Firmware-Update ueber RS232/USB bleiben.
**Stand:** gebaut (0/0), auf Board A (99SC9923) geflasht. **Pruefung am 2026-11-03:** Geraet online (MQTT), per BT
verbinden -> MQTT wird beendet, Banner/PIN ueber BT, nach dem Trennen geht das Geraet wieder online.

**Geaenderte Dateien:** btio.c, btio.h, hard.c, sprachen/sictxt.c (-> 5.134).

### Pruefung 5.134 auf Board B (26SC9983), 2026-11-03 - volles Profil bestanden

`bt_testlauf.py --profil voll`, 07:23-08:28, Bericht `Doku/tools/Testreports/2026-11-03_07-23-43_26SC9983_testlauf/`:

| Teil | Ergebnis |
|---|---|
| nightly (2x, 3:15-Neustart) | bestanden |
| reboot-check (dropout, power je 3x) | bestanden |
| power-sweep (2x, 0,05-30 s stromlos) | bestanden, kein stummes Modul |
| boot-race (2x, Verbinden 1-12 s nach dem Einschalten) | bestanden; 4 Erstversuche "not found" (Geraet im Hochlauf verborgen, gewollt), Folgeversuch jeweils ok, Banner ca. 32 s |
| gsm-mux | uebersprungen - Modem antwortet nicht (kein BT-Fehler) |
| bt-timeout BLE / Classic | bestanden, Trennung nach 403 s / 391 s |
| bt-update (Ymodem ueber Classic) | bestanden, Hauptmenue nach dem Neustart ueber dieselbe Verbindung |

**Offen bleibt** der eigentliche 5.134-Punkt (BT-Connect, waehrend das Geraet online/MQTT ist): gsm-mux konnte ihn nicht
abdecken, weil das Modem am Testplatz nicht antwortete.

### Mobilfunk/MQTT-Einstellung als Skript (`Doku/tools/device_setup.py`), 2026-11-03

Board B (26SC9983) fuer LTE/MQTT eingerichtet (APN datamobile.ag, Roaming an, MQTT vt.gonicus.de:8883, TLS-Zertifikate
im Modem). Daraus `device_setup.py` + `device_setup.json` + Anleitung: liest die Werte, aendert nur Abweichungen,
optional `--online` (MQTT-Debug, Serververbindung) und `--persist` (Stromzyklus, Nachpruefung). Auf B bestanden:
Einstellen (Roaming aus -> ein), online nach 30 s (`State=6`, CSQ 10), Werte nach 5 s stromlos erhalten.
Erkenntnisse: Gesamtueberblick in `Doku/tools/device_setup_Anleitung.md`. Wichtig:
- "Change configuration" mit "Modem/Email j" setzt Servertyp/APN/Roaming zurueck; ein Servertyp-Wechsel setzt den
  MQTT-Server auf `cloud.viatraffic.com` zurueck.
- Die datamobile-SIM ist im Roaming: mit Roaming aus scheitert der APN-Test (F12005).
- SIM-/Netzabfrage (Debug-Menue 2) waehrend einer MQTT-Sitzung meldet faelschlich "NOT REGISTERED" und schickt
  AT-Kommandos in die laufende Sitzung.
- Der B-Testlauf vom Morgen hat gsm-mux uebersprungen, weil das Modem in der Geraetekonfiguration gar nicht
  eingetragen war.
- Offen (kosmetisch): ein TLS-Verbindungsfehler wird als "F12007 GSM SMS Senden fehlgeschlagen" gemeldet.

### Pruefung 5.134 online (MQTT) + BT auf Board B, 2026-11-03 - Classic ja, BLE NEIN

Neuer Testmodus `online-bt` (`ble_mainboard_test.py`, auch in `bt_testlauf.py` bei LTE-Boards): MQTT-Debug ueber RS232
an, auf `MQTT Server connected` warten, BT-Smoke, danach Strg+F-Bericht (MQTT beendet?) und warten bis wieder online.
Lauf 10:53-11:19, Bericht `Doku/tools/Testreports/2026-11-03_10-53-07_VIASIS_26SC9983_online-bt/`:

| Schritt | Ergebnis |
|---|---|
| Classic waehrend online (2x) | bestanden: Banner/PIN, MQTT sofort beendet (`/leave`, `State=0`, Modem aus), wieder online nach 160 s / 185 s |
| BLE waehrend online (2x) | **gescheitert**: PC verbindet, Subscribe ok, aber kein PIN-Prompt, keine `[BT-Zustand]`-Zeile, CYSPP bleibt HIGH, MQTT laeuft weiter (`State=6`) |

**Verdacht (nicht gemessen), gleicher Mechanismus wie 5.127:** solange GSM UART1 haelt, steht der MUX auf dem Modem;
das IF820 sieht seinen CTS dauerhaft "nicht bereit", kann die GATT-Events beim CCCD-Write nicht loswerden und oeffnet den
CYSPP-Kanal nicht. Classic braucht diesen Schritt nicht. Folge: online ist das Geraet per BLE (App) nicht erreichbar,
die Verbindung endet in einer Sackgasse. Erster Anlauf (10:46) scheiterte am Server: `MQTT Server connection refused -
Unknown error`, Firmware versucht es nach ca. 2,5 min erneut; Zeitlimit des Tests deshalb 10 min.

### Board 26SC9993 (5.134, CONNECTION-Draht auf P0.19), 2026-11-03 - IF820 startet bei jeder Verbindung neu

Quick-Check, ob der CONNECTION-Draht wie auf Board A (99SC9923) funktioniert. Ergebnis: keine Aussage moeglich, weil
keine Verbindung zustande kommt, weder BLE noch Classic, auch nach Hardware-Anpassung durch den Anwender und nach
Loeschen/Neukoppeln in Windows (Classic-Port jetzt COM17, vorher faelschlich COM18).

| Pruefung | Ergebnis |
|---|---|
| Modul-Einstellungen (Bluetooth-Menue 1) | normal, gleiche Werte wie Board B (`GTU F=01`, `.CYSPPGP E=02`, `GBTP C=01`) |
| Werben (PC-Scan) | sichtbar, -66 dBm |
| Empfang des Moduls (`/S` ueber Testmenue 8->7, 8 s) | 27 Geraete gehoert, staerkstes -78 dBm |
| Leerlauf 40 s (Testmenue 8->7) | 0 Neustarts |
| BLE-Verbindungsversuch (2x 30 s) | **Modul startet alle ca. 10 s neu** (`@E,...,BOOT`, 7x), PC: Timeout |
| Classic-Versuch COM17 (2x) | `@E,ENC,C=00,S=00` (Link + Verschluesselung stehen), **ca. 2,6 s spaeter `BOOT`**, PC: "Kein Prozess am anderen Ende der Pipe" |

Folgerung: Funk und Konfiguration sind in Ordnung, das IF820 setzt sich aber zurueck, sobald eine Verbindung aktiv wird.
Die Firmware ist dafuer nicht verantwortlich (P0.19 ist Eingang mit Pull-up, `BT_CONN_GPIO` 0, nichts wird getrieben).
Verdacht (nicht gemessen): Hardware des Boards, z. B. Versorgungseinbruch am Modul unter Verbindungslast (fehlende
Entkopplung C128/C58, siehe CLAUDE.md) oder ein Fehler an der Umverdrahtung. Passt zur frueheren Beobachtung, dass das
Modul nach dem Einschalten erst nach ca. 20 s auf `/PING` antwortete. Naechster Schritt am Board: 3P0V/VDDIO am Modul
beim Verbindungsversuch mit dem Oszi messen, Umverdrahtung pruefen. Werkzeuge im Scratchpad der Sitzung (`evcheck.py`,
`evclassic.py`, `idle.py`, `rxscan.py`).

**Nachtrag 2026-11-04 - Software-Pruefung der Modulanbindung, Vergleich mit Referenzboard A (99SC9923, gesund,
gleich umverdrahtet), beide 5.134, Testmenue 8->7 (Skripte `hwcheck.py`/`xtal.py` im Sitzungs-Scratchpad):**

| Pruefung | 26SC9993 | 99SC9923 (Referenz) |
|---|---|---|
| RX/TX: 50x `/PING` schnell | 50/50 korrekt | 50/50 korrekt |
| CTS/RTS: `GTU` | F=01 | F=01 |
| 60 Befehle am Stueck (360 Bytes) | 30 Antworten | 30 Antworten (also Grenze des Testmenues, kein Boardfehler) |
| 32-kHz-Takt, `/PING`-Laufzeit gegen LPC (57 s) | -191 ppm | +236 ppm |
| dito gegen PC | -2187 ppm | -1758 ppm (LPC-mstimer selbst ca. -2000 ppm gegen PC) |
| Sekundenzaehler springt gelegentlich um +-1..2 s | ja | ja (Eigenheit der Modulfirmware) |
| CYSPP im Leerlauf | HIGH, Eingang | HIGH, Eingang |
| Schlaf aus (`SSLP,L=00`, RAM), dann BLE | weiter Neustarts (6 in 60 s) | - |
| BLE-Verbindung vom PC | Neustart des Moduls | verbunden nach 2,9 s |

Folgerung: UART (RX/TX), Flusskontrolle, CYSPP und der 32-kHz-Takt verhalten sich auf 26SC9993 wie auf dem gesunden
Board; ein Quarzdefekt wie frueher auf 26SC9983 zeigt sich nicht (nicht ausgeschlossen, dass der Quarz unter Last
aussetzt). Der Schlafmodus ist nicht die Ursache. Uebrig bleibt ein Ausfall unter Funklast: Versorgung des Moduls
(Einbruch beim Senden im Verbindungsbetrieb) oder Bauteil/Verdrahtung am Modul. Das ist per Software nicht weiter
einzugrenzen; naechster Schritt ist die Messung von 3P0V/VDDIO am Modul waehrend eines Verbindungsversuchs.


## Umfassender Test Board C (26SC9994) mit 5.134 (2026-11-04)

Waehrend auf Hardware-Aenderungen gewartet wird: Board C auf 5.134 (neueste Version) gebracht und mit dem vollen
Profil von `Doku/tools/bt_testlauf.py` plus anschliessender `module-suite` geprueft. Berichte:
`Doku/tools/Testreports/2026-11-04_08-39-52_26SC9994_testlauf/` und `.../2026-11-04_09-36-57_VIASIS_26SC9994_module-suite/`.

| Test | Ergebnis |
|---|---|
| nightly (Neustart 3:15) | 2/2 |
| reboot-check Stromzyklus | 3/3 |
| reboot-check kurze Unterbrechung (dropout 0,1 s) | 2/3 (siehe unten) |
| power-sweep 0,05 bis 30 s stromlos | 18/18 |
| boot-race (Verbinden 1 bis 12 s nach dem Einschalten) | 12/12 |
| bt-timeout BLE / Classic (Trennung nach 6 min) | bestanden / bestanden |
| bt-update (Firmware-Update ueber Classic, Neustart) | bestanden |
| module-suite: Classic 12/12 Zyklen, BLE 12/12 Zyklen | bestanden |
| module-suite: 3x Download 4,2 MB Classic (ca. 7450 B/s), 3x BLE (ca. 6630 B/s), Retries 0 | bestanden |

Nicht geprueft: `gsm-mux` und Online-Betrieb (auf C kein Modem/SIM eingerichtet; Online-Test von 5.134 nur auf Board B).

**Einziger Fehlschlag (dropout #003, Classic):** Windows konnte COM6 nicht oeffnen (OSError 121, Zeitlimit der
Semaphore). Der Versuch kam ca. 3 s nach dem BLE-Smoke desselben Schritts; die Firmware meldete das Ende der
BLE-Sitzung (`[BT-Zustand] BEREIT BLE ... DIS, Grund 0913h`) erst, waehrend Windows schon Classic aufbaute.
Einordnung: Wechsel BLE->Classic ohne Pause, Windows-/Testablauf-seitig, nicht Firmware. Alle anderen
Classic-Verbindungen (power-sweep, boot-race, module-suite) liefen. Moegliche Abhilfe im Testskript: nach BLE
auf `BEREIT` auf RS232 warten, bevor Classic geoeffnet wird.

**Befund W11015 bei jedem echten Einschalten (5.131-5.134):** Im Hochlauf steht etwa 1 s vor
`[BT-Zustand] AUS (unsichtbar bis Hochlauf fertig)` die Warnung `W11015 CTS Timeout`. Ursache: `bt_sm_hide()`
(btio.c) wiederholt `/AX` bis zu 12x, die ersten Versuche fallen in den Modulstart, CTS ist noch HIGH, `putb()`
laeuft in den CTS-Timeout und `bt_command()` meldet `dtcerr(DTC_BT_CTS_TIMEOUT)`. Das Verbergen klappt danach
(boot-race 12/12). Folge: **jeder Einschaltvorgang schreibt W11015 ins Geraeteprotokoll** (`dctext` -> `protocol`)
und ueberdeckt damit echte CTS-Verdrahtungsfehler. Vorschlag: in `bt_sm_hide()` nur senden, wenn CTS LOW ist
(Modul bereit), sonst warten; oder `cts_timeout` in der Schleife ohne Meldung zuruecksetzen. Nicht umgesetzt.

Fazit Board C: Funktionen am Tisch (Verbindung, PIN, Menue, Downloads, Timeout, Update ueber BT, alle Neustart-
und Stromlos-Faelle) laufen mit 5.134. Offen: W11015 im Hochlauf, Online-/GSM-Betrieb auf C.

## Update 5.135 (TEST, 2026-11-04): kein W11015 mehr bei jedem Einschalten

**Symptom:** Seit 5.131 schrieb jeder echte Einschaltvorgang `W11015 CTS Timeout` ins Geraeteprotokoll (Test Board C,
Abschnitt oben). **Ursache:** `bt_sm_hide()` sendete `/AX` schon waehrend des Modulstarts, CTS war noch HIGH,
`putb()` lief in den CTS-Timeout. **Fix (btio.c, `bt_sm_hide()`):** vor jedem Versuch `Init_BT_ch()`; nur bei CTS LOW
wird `/AX` gesendet, sonst UART1 freigeben und warten. Statt 12 fester Versuche ein Zeitfenster von 4,5 s. Kommt CTS
nie auf LOW: neue Meldung `nicht verborgen: Modul nicht bereit (CTS HIGH)` (Modul bleibt sichtbar, harmlose Richtung).

**Test Board C (26SC9994):** reboot-check power 3/3 (BLE und Classic), boot-race 6/6 (1 bis 12 s), in allen
Hochlaeufen `[BT-Zustand] AUS (unsichtbar ...)` und am Ende `BEREIT (Hochlauf fertig, sichtbar)`, kein W11015.

### Nachtrag 2026-11-04: LTE auf Board C eingerichtet, gsm-mux, Testskript

- **Modem eingetragen** (Testmenue 3, Strg+W, 1 Change configuration, alle Werte behalten, Modem/Email j). Achtung:
  Enter ohne Eingabe bei "Serial number" LOESCHT die Seriennummer (`getline()==1`), sie muss neu eingegeben werden.
  **Erster Versuch: Modem nicht erkannt**, zweiter Versuch (Modem schon eingeschaltet): `EG91` erkannt.
  Vermutlich sendet `init_gsm()` (gsmio.c) das erste `AT` direkt nach `gsm_power(1)`, bevor das Modem hochgefahren
  ist. Nicht BT-relevant, nicht geaendert.
- **device_setup.py --persist:** Servertyp MQTT, `vt.gonicus.de:8883`, APN `datamobile.ag`, Roaming ein, Uhr; alles
  ueberlebt den Stromzyklus. SIM erkannt (`SIMPIN=1`), aber `CSQ=0` und `NOT REGISTERED` -> kein Empfang, LTE-Antenne
  pruefen. Online-/MQTT-Test deshalb noch offen.
- **gsm-mux 2/2 bestanden** (Modem-Terminal offen, BLE/Classic danach). "BLE waehrend GSM" zeigt erwartungsgemaess
  keinen PIN-Prompt, solange das Modem-Terminal UART1 haelt (nur Hinweis, zaehlt nicht als Fehler).
- **Testskript `ble_mainboard_test.py`, `bt_step_checks()`:** Der Classic-Fehler "COM6 Zeitlimit der Semaphore"
  (heute 2x, dropout #003 und gsm-mux #02) kommt immer direkt nach einem BLE-Versuch: das Modul meldet
  `[BT-Sitzung beendet]` erst ca. 3 s nach dem Trennen durch Windows und nimmt in der Zeit kein Classic an. Das Skript
  wartet jetzt vor Classic auf diese Zeile (max. 10 s) plus 1 s. Fuer Kunden ohne Bedeutung (kein Wechsel BLE->Classic
  in 3 s).

### Nachtrag 2026-11-04 nachmittags: Board 26SC9966 angeschlossen (zuerst irrtuemlich als "26SC9993" gefuehrt)

**Klarstellung des Anwenders (2026-11-05):** Das Board ist **26SC9966**, ein neues Board, das der Anwender erst seit
2026-11-04 hat. Die Bezeichnung "26SC9993" war ein Versehen; es ist kein umgebautes oder umnummeriertes 26SC9993.
Seriennummer 26SC9966 ist damit korrekt und bleibt.

- Nach dem Anschliessen keine Antwort auf RS232; nach Stromzyklus (Relais) Hochlauf mit **Firmware 5.55**,
  Information: **Seriennummer 26SC9966**, Betriebsstunden 3 h, Datum 01.01.2015, Schnittstellen nur **USB** (kein
  Bluetooth eingetragen). Sieht nach neuer/getauschter Hauptplatine bzw. zurueckgesetztem Parameterspeicher aus.
  Seriennummer NICHT geaendert (waere geraten), Rueckfrage an den Anwender.
- 5.135 per `flash_xmodem.py` geflasht (13:59, Neustart mit 5.135 bestaetigt).
- Danach Bluetooth eintragen (Testmenue 3, Strg+W, 1) nicht moeglich: um 14:01:44 Windows-Ereignis
  "Wechsel der Stromquelle" (Kernel-Power 105), gleichzeitig verschwanden alle externen USB-Hubs mit RS232-Adapter
  (COM3), Relais (COM7) und Sniffer (COM15) - Laptop vom Dock getrennt. BLE-Scan findet danach kein VIASIS-Geraet.
  Hardwaretest von 26SC9966 damit zunaechst offen.

### Nachtrag 2026-11-04 spaet: Board 26SC9966 (neues Board) - BESTANDEN

Nach dem Wiederanschluss des Docks: Werksreset (Testmenue 3, Strg+W, 5 Default parameter, j - auf Anwenderhinweis
nach dem Flashen), danach Bluetooth eingetragen (1 Change configuration, Bluetooth j): IF820 bei 460800 erkannt,
Name `VIASIS_26SC9966`, BLE-Adresse EA:6A:54:D4:8E:54, Classic COM19 (vom Anwender gekoppelt). Firmware 5.135.

Hinweis: Vor dem Werksreset nahm das Geraet RS232-Eingaben nur kurz nach dem Hochlauf an (spaeter keine Reaktion,
ohne Ausgabe); ab Werksreset nicht mehr beobachtet. F16003 (Messdatenzeiger ausserhalb Flash) beim Hochlauf vor dem
Werksreset.

| Test | Ergebnis |
|---|---|
| BLE-Smoke (frueher: Modulneustart bei jeder Verbindung) | bestanden, kein `BOOT`-Ereignis, Intervall 12 |
| BLE-Zyklen | 5/5 |
| reboot-check Stromzyklus / kurze Unterbrechung (BLE) | 3/3 / 3/3 |
| power-sweep 0,05 bis 30 s (BLE) | 9/9 |
| Classic-Smoke, Classic-Zyklen | bestanden, 5/5 |
| Download 1 MB (100000 Messwerte) BLE | 6737 B/s, 0 Retries |
| Download 1 MB Classic | 7597 B/s, 0 Retries |

Folgerung: 26SC9966 verhaelt sich wie die gesunden Boards. **Achtung:** Das sagt nichts ueber 26SC9993 aus (IF820
startet bei jeder Verbindung neu, Abschnitt 2026-11-03) - dieses Board wurde hier NICHT getestet, sein Fehler ist
weiter offen.
Seriennummer geklaert (26SC9966, siehe oben); langer Dauerlauf siehe naechster Nachtrag.

### Nachtrag 2026-11-05: Dauerlauf (module-suite) auf 26SC9966 mit 5.135 - BESTANDEN

`ble_mainboard_test.py --mode module-suite --name VIASIS_26SC9966 --pin 269966 --rs232-port COM3 --no-identify`,
06:43 bis 09:11 (ca. 2 h 27 min). Bericht: `Doku/tools/Testreports/2026-11-05_06-43-56_VIASIS_26SC9966_module-suite/`.

| Phase | Ergebnis |
|---|---|
| 419430 Messwerte schreiben, Classic-Smoke, BLE-Smoke | bestanden |
| Classic-Zyklen / BLE-Zyklen | 12/12 / 12/12 |
| Classic-Download 4,2 MB 3x | 7545 / 7648 / 7665 B/s, je 0 Retries |
| BLE-Download 4,2 MB 3x | 3166 / 2827 / 2999 B/s, je 0 Retries, alle vollstaendig |

Auffaellig: Jeder BLE-Download lief beim ersten Versuch unter der Schwelle von 4500 B/s (ca. 3,1 KB/s). Das Skript hat
nach 61 s abgebrochen (am Geraet je ein F13010-Protokolleintrag) und nach 120 s wiederholt, der zweite Versuch war genauso
langsam, lief aber fehlerfrei durch. Der 1-MB-Download am Vortag hatte noch 6737 B/s. Das Bild gleicht Board B
(2026-10-20): ca. 3,1 KB/s passt zu einem vom PC gewaehlten Verbindungsintervall von ca. 60 ms statt 7,5 ms. Im Trace
steht keine `@E,C`-Zeile mit dem Intervall, daher ist das nicht belegt. Kein Fehler des Boards oder der Firmware; die
Ursache liegt vermutlich bei der Windows-Seite (wie bei B weiter offen).
Folgerung: 26SC9966 ist auch im Dauerlauf stabil (keine Verbindungsfehler, keine Retries, kein BOOT).

### Nachtrag 2026-11-05 vormittags: Board A (99SC9923, CONNECTION-Draht) mit 5.135 - BESTANDEN

Board A stand noch auf 5.134 (Uhr ungestellt, 21.10.2026). 5.135 aus `fw_5.135/sism.bin` (identisch mit Commit 6fb3a04)
per `flash_xmodem.py` geflasht. Die 5.136 im Arbeitsordner stammt aus der Session zur CYSPP-Zustandsmaschine und wurde
hier nicht verwendet. PIN 999923. Berichte unter `Doku/tools/Testreports/2026-11-05_10-*`.

| Test | Ergebnis |
|---|---|
| BLE-Smoke | bestanden |
| boot-race 1/2/3/5/8/12 s nach Ein, je 3x | 18/18 im Erstversuch, kein W11015 |
| power-sweep 0,2/0,3/0,5/0,7/1 s stromlos, je 4x (BLE, dazu Classic jeden 3. Schritt) | 20/20 BLE, 6/6 Classic |
| BLE-Download 1 MB (100000 Messwerte) | 6632 B/s, 0 Retries, Intervall 15 ms |
| nightly (Neustart 3:15), 3 Durchlaeufe | 3/3 Reboot im Protokoll, BLE 2x + Classic je bestanden |

- Der Ausfall mit 5.133 (Modul stumm nach 0,5 s stromlos, 1 von 18) trat in 20 Versuchen um 0,2 bis 1 s nicht mehr auf.
- Die drei Fehler aus dem Tischtest vom 2026-11-02 sind damit auf A nachgeprueft: naechtlicher Neustart (nightly 3/3),
  1 s stromlos (4/4) und Verbinden in den ersten 30 s (boot-race 18/18).
- Im power-sweep 3x `[BT-Zustand] AUS (nicht verborgen: Verbindung aktiv)`: Der PC hatte sich im Hochlauf schon wieder
  verbunden, bevor `/AX` gesendet werden konnte. Gewolltes Verhalten (eine aktive Verbindung wird nicht verborgen),
  kein Fehler.
- **BLE-Verbindungsintervall:** Beim Smoke-Test verband Windows mit `I=0030` (60 ms). Nach unserem `/UCP` kam erst noch
  einmal 60 ms, dann `CU ... I=000C` (15 ms). Sonst verbindet Windows mit `I=0006` (7,5 ms) und wechselt auf 15 ms.
  Das stuetzt die Vermutung zum langsamen Dauerlauf auf 26SC9966 (ca. 3 KB/s = 60 ms). Dort enthielt der Trace aber
  gar keine `[BT-Event]`-Zeile, auch kein `/UCP gesendet` - ob `/UCP` dort gesendet wurde, bleibt offen.
- **Testskript:** Im nightly-Modus schlug das Zurueckstellen der Uhr direkt nach dem Ende der Classic-Sitzung 3x fehl
  (`'1...6?'` nie gesehen, das erste `H` auf RS232 wurde offenbar verschluckt). `rs232_set_time()` versucht es jetzt bis
  zu 3x mit 2 s Pause und ESC davor. Noch nicht am Geraet nachgeprueft. Uhr und Datum von Hand richtig gestellt.

### Nachtrag 2026-11-05 mittags: Dauerlauf Board A (99SC9923) mit 5.135 - auch Classic wird im langen Lauf langsam

module-suite ab 11:05 (`Testreports/2026-11-05_11-05-12_VIASIS_99SC9923_module-suite/`), um 13:05 abgebrochen
(Umbau auf das neue Board, Anwenderentscheidung), waehrend des dritten Classic-Downloads bei 97 %.

| Phase | Ergebnis |
|---|---|
| Classic-Zyklen / BLE-Zyklen | 11/12 (1x Windows: "COM12 nicht angeschlossen") / 12/12 |
| Classic-Download 4,2 MB 1/3, 2/3 | 2920 / 2635 B/s, je 0 Retries, vollstaendig |
| Classic-Download 3/3 | bis 97 % mit ca. 2650 B/s, abgebrochen |
| BLE-Downloads | nicht mehr gelaufen |

**Befund:** Diesmal waren die **Classic**-Downloads langsam (sonst ca. 7,5 KB/s), auf 26SC9966 die BLE-Downloads.
Das Langsamwerden haengt also nicht am BLE-Verbindungsintervall von Windows, sondern tritt im langen Lauf auf
(beide Male nach Schreiben von 419430 Messwerten). Moegliche Ursachen (nicht untersucht): Lesepfad aus dem Flash bei
grossem Datenbestand, CTS-Bremse durch das Modul, Windows-Seite. Jeder erste Versuch unter der Schwelle erzeugt einen
F13010 (Skript bricht nach 61 s ab und wiederholt). Naechster Schritt: in `trace.ndjson` ctswait/ctsDrop je Sitzung
(`[BT-Sitzung beendet]`) zwischen schnellen und langsamen Downloads vergleichen.

### Nachtrag 2026-11-05 nachmittags: neues Board 11SC1234 (BLE + LTE) - LTE ohne Netz, BLE haengt nach dem Verbinden

**Bestand vor Aenderung:** Firmware 5.55, Seriennummer **11SC1234** (sieht nach Platzhalter aus, unveraendert
uebernommen), 8 Betriebsstunden, keine Schnittstellen eingetragen, beim Hochlauf "Fehler Bluetooth" und "Fehler GSM/GPRS".
RS232 nahm vor dem Werksreset nur kurz nach dem Hochlauf Eingaben an (wie bei 26SC9966).

**Einrichtung:** 5.135 aus `fw_5.135/` geflasht, Werksreset (Strg+W, 5, j direkt nach Stromzyklus), Change
configuration mit Bluetooth j und Modem/Email j: IF820 bei 460800 erkannt (war schon mit F=01 vorkonfiguriert), EG91
erkannt (Revision EG91EXGAR08A16M1G). `device_setup.py --persist`: MQTT `vt.gonicus.de:8883`, APN `datamobile.ag`,
Roaming ein, Uhr - alles nach Stromzyklus erhalten. PIN fuer BT: 111234.

**LTE - kein Netz:** APN-Test F12005, MQTT-Testverbindung gescheitert, Registrierung NOT REGISTERED. Direkt am Modem
(Strg+W, 7, 460800, GSM): `+CPIN: READY`, IMSI 295057531226097, ICCID 89883030000079021678, `+CFUN: 1`,
nwscanmode 0 (auto). Aber `+CSQ: 99,99`, `+CEREG: 0,2` (sucht) und danach `0,0`, `+QNWINFO: No Service`,
`+QENG: "servingcell","SEARCH"` ueber mehrere Minuten, auch nach `AT+COPS=0` und `AT+CFUN=4/1`; `AT+COPS=?` ->
`+CME ERROR: 3`. Das Modem findet keine einzige Zelle -> Funkseite (Antenne, Antennenkabel/Stecker, Bestueckung) statt
SIM. Die Firmware-Statuszeile hatte kurz vorher `CSQ=15` gezeigt - Herkunft unklar (evtl. alter Wert).

**BLE - Verbindung haengt nach dem Connect (5 Versuche, auch nach Stromzyklen):** Das Board wird gefunden
(`VIASIS_11SC1234_BLE`, RSSI ca. -60 dBm). Beim Verbinden meldet das Modul `@E,...,C,...,I=0030` (60 ms),
`[BT-Zustand] VERBUNDEN BLE`, `/UCP` wird gesendet, danach kommt nichts mehr: die GATT-Abfrage des PCs bleibt
unbeantwortet (bleak `TimeoutError` nach 30-40 s), das Modul meldet kein `DIS` und kein `BOOT` (Event-Sniff: nur `C` und
`ASC,S=00`), wirbt danach nicht mehr (fuer den PC unsichtbar bis zum Stromzyklus).
- Modul-Firmware `/QFV`: `E=01040C0C` = 1.4.12.12, wie auf allen anderen Boards.
- Modul per `/RFAC` auf Werkszustand gesetzt (Meldung zunaechst W11015 CTS-Timeout, wirkte trotzdem: danach 115200,
  CTS HIGH) und ueber Change configuration komplett neu eingerichtet (Schritte 1-4, /RBT, `BT init done`). Danach
  unveraendert dasselbe Fehlerbild -> nicht die Modulkonfiguration.
- Hinweis: Der BLE-Name mit Zusatz `_BLE` wird von unserer Firmware selbst gesetzt (`SDN$,T=00,N=VIASIS_<serno>_BLE`),
  kein Fremdzustand.
- Offen: PC-Seite oder Board. Eine Stunde vorher verband derselbe PC problemlos mit 99SC9923; dazwischen wurde der
  module-suite-Lauf mitten im Classic-Download abgebrochen (Windows-BT-Stack evtl. in schlechtem Zustand). Gegenprobe:
  Bluetooth am PC aus/ein oder Neustart, dann erneut; oder 99SC9923 wieder anschliessen und vergleichen. Classic nicht
  getestet (Board in Windows nicht gekoppelt). gsm-mux/online-bt dadurch ebenfalls offen.
- Werkzeug-Hinweis: In Git-Bash werden Argumente wie `/PING` in Pfade umgewandelt - fuer `term.py`-Modulbefehle
  `MSYS_NO_PATHCONV=1` setzen.

**Nachtrag 15:10-15:20 (11SC1234):**
- Anwender sah in Windows einen gekoppelten Classic-Eintrag `VIASIS_12SC1234`, mit dem sich der PC verbunden hatte
  (Herkunft unklar), hat ihn geloescht und das Board als `VIASIS_11SC1234` neu gekoppelt (Adresse E2B316F2C74C, COM10).
- **Classic-Smoke bestanden** (Banner 5.135, PIN 111234, Hauptmenue erreichbar).
- **BLE weiter kaputt**, dreimal: Modul meldet `@E,...,C,...I=0006` (jetzt 7,5 ms) und `[BT-Zustand] VERBUNDEN BLE`,
  der PC bekommt aber keine GATT-Antwort (bleak TimeoutError nach 30/90 s, auch ohne Dienst-Cache). Danach wirbt das
  Modul bis zum Stromzyklus nicht mehr.
- **LTE als Ursache ausgeschlossen:** Mit abgeschaltetem Modem (Konfiguration Modem/Email = n, Schnittstellen nur
  Bluetooth, USB) und nach 5 s stromlos gleiches Bild. **Achtung: Modem ist auf 11SC1234 noch abgeschaltet**, fuer
  LTE-Tests wieder einschalten (Change configuration, Modem/Email = j) und `device_setup.py --check` pruefen.
- Offen: PC-Bluetooth (Gegenprobe mit 99SC9923 oder PC-BT-Neustart) oder Board-/Modulfehler.

## Update 5.136 (TEST, 2026-11-05): CONNECTION-Monitor auch waehrend LTE (temporaer, fuer den LTE-BLE-Test)

**Anlass:** Fuer "BLE verbinden waehrend LTE" soll CONNECTION (P0.19) als zusaetzlicher Ausloeser dienen. Vorher ist
zu pruefen, ob CONNECTION auch dann auf LOW geht, wenn GSM UART1 haelt und das IF820 deshalb CTS "nicht bereit" sieht.
Der Monitor (Testmenue 3 -> 7) brach bisher waehrend des GSM-/MQTT-Threads komplett ab (`if (osActiveThread) return;`),
weil CYSPP ueber I2C gelesen wird.

**Aenderung (`bt_monitor_poll()`, btio.c):** meldet jetzt jeden Wechsel des GSM-Threads (`GSM-Thread aktiv`/`beendet`)
und waehrend des Threads jede Aenderung von CONNECTION (P0.19, GPIO, kein I2C). CYSPP wird waehrend des Threads weiter
nicht gelesen; `connect` wird waehrend des Threads nicht angefasst (der GSM-Thread schreibt es in `uart1_request()`).
TEMPORAER, Rueckbau zusammen mit dem uebrigen Monitor-Code (siehe CLAUDE.md "Aufraeumen").

**Stand:** auf 26SC9966 geflasht (Version bestaetigt), Commit f79d050. Test noch offen: 26SC9966 hat noch kein Modem in
der Geraetekonfiguration (erster Versuch "Change configuration" mit Modem j: F12001, wie beim ersten Versuch auf Board C).

### Nachtrag 2026-11-09: Board 26SC9993 - Verdacht korrigiert, Anleitung fuer die Messung

Korrektur zur Folgerung vom 2026-11-04 ("Versorgung als naechstes messen"): Werben und Scannen (Funk aktiv) laufen auf
26SC9993 stabil, der Neustart kommt nur mit einer Verbindung. Mit der Verbindung zieht das Modul CONNECTION auf LOW;
wahrscheinlichster Verdacht ist daher der CONNECTION-Draht bzw. seine Gegenstelle (Modul treibt LOW gegen etwas hart
HIGH oder in einen Kurzschluss), danach Versorgung und Bauteile am Modul. Fuer die Messung beim Kollegen mit Oszi:
`Doku/Anleitung_26SC9993_Neustart_beim_Verbinden.md` (Terminalbefehle, Messpunkte, Gegenprobe "Draht abloeten") und
das Skript `Doku/tools/if820_boot_check.py` (Modulbefehl-Modus, BLE-/Classic-Versuche, zaehlt `@E,...,BOOT`).

### Board 26SC9966 (kurz als 29SC2929 eingerichtet, 2026-11-09) - Inbetriebnahme nach LTE-Reparatur mit 5.136: BLE und Classic ok, LTE ohne Netz

**Vorher:** Firmware 5.55, keine Seriennummer, Schnittstellen nur Modem/Email-LTE. Auf 5.136 geflasht
(`flash_xmodem.py`, `fw_5.136/sism.bin`), Werksreset, Seriennummer **29SC2929** (Anwender), Bluetooth + Modem
konfiguriert: IF820 bei 460800, FW 1.4.12.12, **Moduladresse EA6A54D48E54 = die von 26SC9966** (IF820 bzw. Board aus
der LTE-Reparatur von 26SC9966?); EG91 Revision EG91EXGAR08A18M1G. Danach 5 s stromlos.

| Pruefung | Ergebnis |
|---|---|
| BLE-Smoke (`VIASIS_29SC2929_BLE`, PIN 292929) | **bestanden**, verbunden nach 3,3 s, MTU 517 |
| Classic SPP (COM19, in Windows noch als `VIASIS_26SC9966` gekoppelt) | **bestanden** (Banner 5.136, PIN, Hauptmenue; direkt per `spp.py`, weil `classic-smoke` den Namen sucht) |
| `device_setup.py --persist --online` | APN/Roaming/MQTT gesetzt und nach Stromzyklus erhalten; **nicht online** (F12005/F12007) |
| `--check --net`, AT-Befehle | SIM ok, **CSQ 10** (Signal da), aber `CEREG: 0,2`, `QNWINFO: No Service`, `servingcell SEARCH` |

**Auffaellig:** IMSI **295057531226097** - dieselbe SIM, die auf 11SC1234 ebenfalls kein Netz fand. Dort war CSQ 99,
hier ist Signal vorhanden, trotzdem keine Registrierung. Verdacht damit eher **SIM/Vertrag/Netzfreigabe** als Antenne.
Gegenprobe: SIM in einem Board oder Handy pruefen, mit dem sie frueher lief, oder andere SIM einsetzen.
Nicht getestet: gsm-mux, online-bt (Robustheit spaeter).

**Nachtrag 08:05 - Board heisst wieder 26SC9966:** Auf Anwenderwunsch Seriennummer von 29SC2929 auf **26SC9966**
geaendert (Change configuration, BT + Modem j). Es ist also 26SC9966 aus der LTE-Reparatur (passt zur Moduladresse
EA6A54D48E54). APN/Roaming/MQTT danach unveraendert und nach Stromzyklus erhalten. BLE-Smoke und `classic-smoke`
(COM19, PIN 269966) bestanden. LTE weiterhin ohne Netz (SIM 295057531226097, siehe oben).

**Nachtrag 08:50 - LTE-Diagnose 26SC9966 per AT (ohne SIM-Ausbau):**
- SIM: `CPIN READY`, PIN-Abfrage aus (`CLCK SC` = 0), Versuche 3/10 - SIM in Ordnung.
- Modem: `nwscanmode` 0 (automatisch), `nwscanseq` LTE zuerst, `roamservice` 255 (automatisch), `CFUN 1`,
  LTE-Baender 0x80800c5 (B1/B3/B7/B8/B20/B28). Kontext 1 ohne APN (normal, APN setzt die Firmware spaeter).
- SIM-Sperrliste (FPLMN): nur **26223** (1&1). Telekom/Vodafone/O2 nicht gesperrt. LOCI: letzter Versuch
  26201 (Telekom), Status "not updated".
- Netzsuche `AT+COPS=?` (nach `COPS=2`): nur **Telekom LTE 26201**, Status unbekannt (nicht gesperrt).
  Vodafone/O2 werden gar nicht gehoert.
- Telekom fest gewaehlt (`COPS=1,2,"26201",7`): nach 12 s **`CME ERROR: 30` (No network service)**, kein
  Ablehnungsgrund vom Netz (`CEER` 6,259), `servingcell SEARCH`, CSQ schwankt zwischen 10 und 99.
- Danach `COPS=0`, `CEREG=0` zurueckgestellt.

**Folgerung (korrigiert gegenueber oben):** Das Netz lehnt die SIM **nicht** ab - das Modem kann sich auf keine Zelle
setzen, obwohl die Suche die Telekom kurz hoert. Das ist ein **Empfangsproblem**, kein SIM-Problem: Signal zu
schwach/sporadisch (nur ein Netz hoerbar, CSQ 10 <-> 99). Zu pruefen: Antenne am richtigen EG91-Anschluss (Haupt-
statt Diversity-/GNSS-Anschluss), Kabel/Stecker, Antennentyp; Gegenprobe mit Geraet am Fenster. Passt zu 11SC1234
(dort CSQ dauerhaft 99).

**Nachtrag 09:37 - LTE auf 26SC9966 laeuft:** Geraet naeher ans Fenster, Antenne vom Anwender **auf den anderen
EG91-Anschluss umgesteckt** (sass vorher am falschen). Sofort Zelle gefunden, kurz danach **registriert**:
`CEREG: 0,5` (Roaming, wie bei der datamobile-SIM erwartet), `COPS: Telekom Deutschland smartsim`, LTE FDD,
`CGATT: 1`, CSQ 21, RSRP ca. -100 dBm, RSRQ -14. Damit bestaetigt: Empfangsproblem durch Antennenanschluss, SIM ok.
MQTT/Online noch nicht getestet - Zertifikate sind noch nicht auf dem Geraet. Vermutlich gleiche Ursache auf
11SC1234 (CSQ 99) - dort Antennenanschluss pruefen.

**Nachtrag 10:05 - 26SC9966 Funktionspruefung (LTE- und GPS-Antenne dran):**
- **LTE:** weiter registriert (`CEREG 0,5`, Telekom, RSRP ca. -99 dBm). APN-Test ok (`APN gesetzt und im Modem
  aktiviert`), MQTT scheitert erwartungsgemaess (Zertifikate fehlen noch).
- **GPS:** in der Konfiguration eingetragen, Modul **LC76G** (LC76GABNR12A04S) erkannt, liefert NMEA. Nach
  **5,5 min kein einziger Satellit in Sicht** (alle GSV mit 00, GPS/GLONASS/Galileo/BeiDou) - kein Fix. Verdacht
  Antenne/Anschluss (aktive Antenne ohne Speisung, falscher Stecker, abgeschirmt).
- **gsm-mux:** Erster Lauf uebersprungen (F18001): das Skript oeffnete das Modem-Terminal mit **9600 Baud**, das
  EG91 antwortet nur mit 115200. Neue Option `--gsm-baud` (Vorgabe 115200) in `ble_mainboard_test.py`. Vermutlich
  war das auch die Ursache des F18001 auf 26SC9983 (2026-11-02). Zweiter Lauf: Terminal offen, BLE verbindet in allen
  Schritten (1-6 s), Ergebnis aber "unstable"; danach **Hauptmenue nicht gesehen und RS232 komplett stumm** (auch auf
  Strg+Z/Strg+C/H), BLE warb weiter. Erst ein Stromzyklus brachte RS232 zurueck. Offen: ob das Verlassen des
  Modem-Terminals bei 115200 haengt (Testskript) oder die Firmware danach festhaengt - noch nicht untersucht.
- Uebergabe an den Anwender zum Aufspielen der Zertifikate (Geraet im Hauptmenue, 5.136).

**Nachtrag 10:40 - 26SC9966 online (Zertifikate vom Anwender aufgespielt):**
- `device_setup.py --online`: **online nach 100 s** (MQTT Server connected, PUBACK), state 6, CSQ 23.
- `online-bt` (Bericht `Doku/tools/Testreports/2026-11-09_10-25-32_VIASIS_26SC9966_online-bt/`): **BLE und Classic
  waehrend online bestanden** (BLE verbunden nach 1,6 s, Classic Hauptmenue erreicht). Nach jeder BT-Sitzung MQTT
  beendet (`/leave` gesehen) und nach 213 s bzw. 190 s **von selbst wieder online**.
- Erster Lauf (10:09) scheiterte nur bei Classic an der PC-Suche: Windows lieferte `stLastSeen` in Ortszeit statt
  UTC (Alter -3595 s). `ble_mainboard_test.py` laesst jetzt auch das Alter gegen die Ortszeit gelten.
- Board danach an die CYSPP-Sitzung fuer die kombinierten LTE+BT-Tests (CONNECTION-Leitung) uebergeben.

**Nachtrag 11:00 - "RS232 stumm nach gsm-mux" geklaert (Auswertung Trace `Doku/tools/Testreports/2026-11-09_09-57-02_VIASIS_26SC9966_gsm-mux/`):**
Kein Haenger und kein Board-/Firmwaredefekt im eigentlichen Sinn, sondern eine Fehlnavigation des Testskripts:
1. Strg+Z beendet das Modem-Terminal, UART1 schaltet von GSM zurueck auf BT. Der dabei gesetzte `comchange` laesst
   `getc()` in `putmenu()` des Werksmenues sofort -1 liefern -> `werkmenue()` endet von selbst (`while (c>0 && ...)`),
   ohne Echo; das Testmenue wird ausgegeben.
2. Das Skript sendete danach blind `8` ("Werksmenue verlassen") - das landete im **Testmenue: 8 = BT-Diagnose**
   (Trace: `Ihre Auswahl 1...9?8`, dann `BT-Diagnose:`).
3. `bt_diag_menu()` (btio.c) wartet bis zu **20 x 30 s = 10 min** auf `1`-`7` oder `9` und verwirft alles andere
   **ohne Echo** (H, ESC, Strg+C, Strg+Z, AT). BT-Verbindungen werden dort zwar per `communication_change()` bemerkt,
   aber Banner/PIN kommen nicht, weil die Hauptschleife nicht laeuft. Daher: BLE/Classic ohne PIN-Prompt, RS232
   "stumm", BLE wirbt weiter. Der Stromzyklus nach ca. 5 min hat das beendet (von selbst nach spaetestens 10 min).
**Einordnung:** einmalig durch das Skript ausgeloest, im normalen Betrieb nicht erreichbar (nur versteckte Service-/
Testmenues). Fix im Skript: nach Strg+Z nur noch `H` senden (fuehrt aus Werks- und Testmenue ins Hauptmenue).
Firmware-Vorschlag (nicht umgesetzt, temporaerer Diagnosecode): `bt_diag_menu()` sollte `H`/ESC als Abbruch annehmen.
Bestaetigung am Board steht noch aus (Board gerade bei der CYSPP-Sitzung).

## LTE-BLE-Test auf 26SC9966 mit 5.136 (2026-11-09) - BLE waehrend LTE funktioniert, CONNECTION kommt auch waehrend LTE

**Frage:** Geht eine BLE-Verbindung, waehrend das Geraet online ist (GSM haelt UART1), und taugt die CONNECTION-Leitung
(P0.19) als frueher Ausloeser? Auf Board B (26SC9983, 5.134, 2026-11-03) war BLE waehrend MQTT online 2/2 gescheitert
(CYSPP blieb HIGH, MQTT lief weiter).

**Werkzeug:** `Doku/tools/lte_ble_thread.py` (Monitor 3->7 an, MQTT-Debug an, BLE-Verbindung genau beim Start des
GSM-Threads, CYSPP-Notify abonniert, wartet auf den PIN-Prompt) sowie `ble_mainboard_test.py --mode online-bt`.

| Fall | Ergebnis |
|---|---|
| BLE bei MQTT online, kein Thread (`State=6`, `Threads=0h`), online-bt 10:09 und 10:25 (Lauf des Parallel-Chats) | **2/2 bestanden**: CYSPP LOW ca. 2 s nach dem Verbinden, `/leave`, MQTT beendet, PIN, wieder online nach ca. 210 s. Classic 10:25 ebenfalls bestanden (10:09 nur an der PC-Suche gescheitert, kein Geraetefehler) |
| BLE in den **Einwahl-Thread** (Modem einschalten + PIN, `GSM_REGISTRATION`, dauerte je ca. 12 s) | **2/2 bestanden**: CONNECTION nach 0,2 s LOW (waehrend der Thread laeuft), CCCD-Abo sofort bestaetigt, Verbindung bleibt stehen; PIN-Prompt erst mit dem Thread-Ende, 12,1-12,2 s nach Verbindungsbeginn |
| BLE in den **MQTT-Verbindungsthread** (`MQTT_CONNECTION`, ca. 2,5 s) | 1/1 bestanden, PIN nach 3,6 s |
| BLE kurz nach dem Einwahl-Thread (Modem an, kein Thread) | bestanden, CONNECTION ca. 0,9 s vor CYSPP LOW, PIN nach 1,8 s |

**Befunde:**
- **CONNECTION geht auch waehrend LTE sofort auf LOW** (0,2 s nach Verbindungsbeginn) - also frueher als CYSPP und
  auch dann, wenn GSM UART1 haelt. Als frueher Ausloeser grundsaetzlich geeignet.
- **Auf 26SC9966 blockiert der GSM-MUX das Modul nicht:** das CCCD-Abo wird sofort bestaetigt, die Verbindung haelt,
  bis die Firmware nach dem Thread-Ende umschaltet (`thread_comchange`, `communication_change()`). Ein ATT-Timeout
  (30 s) droht daher nicht. Der fuer B vermutete CTS-Stau tritt hier nicht auf; warum B scheiterte, ist offen
  (boardspezifisch? B mit 5.136 nachpruefen, sobald frei).
- **Einzige spuerbare Folge des Threads: Wartezeit.** Faellt der Connect in die Einwahl, kommt der PIN-Prompt erst nach
  deren Ende (gemessen 12 s; der Thread ist durch die Zeitlimits in `atcpin()`/`modem_start()` begrenzt).
- **Datenmuell vor dem Banner:** In 3 von 5 BLE-Sitzungen bekam die App vor dem Banner Bytes, die die Firmware nicht
  gesendet hat - meist `0xFF` (bis ca. 18 Pakete, ca. 350 Bytes), einmal 6 Binaerbytes. Sie kommen, waehrend der MUX auf
  GSM steht; das Modul reicht Leitungsrauschen auf `BLT-RXD` transparent weiter (bekannter Punkt "Pull-up auf
  BLT-RXD fehlt", CLAUDE.md). Das Banner selbst kam immer vollstaendig.
- `IC54` Bit 6 (B waehrend MQTT LOW, 26SC9966 HIGH) ist `GSM_LINK` (Modem-Statusleitung), wird nur bei Servertyp SMTP
  ausgewertet - fuer BT ohne Bedeutung.
- Kosmetisch (nur Diagnose): die Monitorzeilen von 5.136 vermischen sich mit gleichzeitigen Ausgaben des GSM-Threads.

**Folgerung:** Auf 26SC9966 ist das Geraet waehrend LTE per BLE erreichbar, ohne CONNECTION-Ausloeser. CONNECTION
koennte noch zwei Dinge verbessern: (1) die Wartezeit bis ca. 12 s verkuerzen, indem ein laufender Einwahl-Thread bei
CONNECTION LOW abgebrochen wird (`osThreadTerminate`, wird in measure.c schon fuer haengende Registrierungen benutzt) -
Eingriff in den GSM-Ablauf, Nutzen klein; (2) den Datenmuell kann die Firmware nicht verhindern, solange GSM UART1 haelt -
Abhilfe Pull-up an `BLT-RXD` (Hardware) oder die App verwirft alles vor dem Banner. Offen: B (26SC9983) mit 5.136
gegenpruefen.

## Update 5.137 (TEST, 2026-11-09): CONNECTION als zusaetzlicher Ausloeser fuer BT waehrend LTE

**Anlass:** Auf Board B (26SC9983) scheiterte BLE waehrend MQTT online: das Modul schloss den Handshake (CCCD-Write)
bei MUX auf LTE nicht ab, CYSPP blieb HIGH, die Firmware erfuhr nichts. CONNECTION geht dagegen schon beim
Verbindungsaufbau auf LOW, auch waehrend LTE (26SC9966: 0,2 s, siehe "LTE-BLE-Test auf 26SC9966").

**Aenderung:** `bt_conn_trigger()` (btio.c), Aufruf in measure.c neben `communication_change()` (nur ohne aktiven
GSM-/MQTT-Thread). Bedingung: IF820, Servertyp MQTT, CONNECTION (P0.19) LOW, GSM haelt UART1 (`uart1_owner==MUX_GSM`),
keine BT-Sitzung. Dann derselbe geordnete Ablauf wie bei CYSPP LOW: `MQTT_fast_disconnect(1)` = `PUBLISH /leave`,
MQTT-DISCONNECT, 800 ms, Modem aus, `wait_min=3`; danach geht das Geraet von selbst wieder online (mit `/join`).
Ohne bestehende MQTT-Verbindung (Modem an, Einwahl fertig) nur Modem aus, kein `/leave`. Modem aus ->
`uart1_release(MUX_GSM)` -> MUX auf BT, UART1 aktiv -> das Modul darf den Handshake abschliessen, CYSPP LOW,
`communication_change()` wie bisher (Banner, PIN). Ein laufender Thread wird nicht abgebrochen. Je Verbindung
hoechstens einmal (wieder scharf nach CONNECTION HIGH). RS232-Zeile: `[BT-Zustand] CONNECTION LOW waehrend Mobilfunk -
MQTT wird geordnet beendet (/leave)`. Schalter `BT_CONN_TRIGGER` in btio.h (0 = Verhalten wie 5.136).
Ohne P0.19-Draht liest der Pin ueber den Pull-up HIGH -> nie ausgeloest (Anwendervorgabe: Zusatz, nie Bedingung).

**Bekannte Folge:** Jede BT-Verbindung waehrend LTE beendet MQTT, auch eine, die den Datenkanal nie oeffnet (z. B. eine
Scanner-App, die nur kurz verbindet). Das galt mit CYSPP schon seit 5.134 fuer echte Sitzungen ("BT hat Vorrang").

**Stand:** gebaut (0 Fehler, 0 Warnungen), am Geraet noch NICHT getestet. Test: 26SC9966 online, BLE verbinden ->
Zeile `[BT-Zustand] CONNECTION LOW ...`, `/leave`, PIN, spaeter wieder online mit `/join` (darf nichts verschlechtern);
der eigentliche Nachweis braucht ein Board, das wie B scheitert und den P0.19-Draht hat.
Schaltplanfragen zur CTS-Beschaltung bei MUX auf LTE: `Doku/Fragen_Schaltplan_CTS_MUX.md`.

### 26SC9966 Robustheitstests mit 5.136 (2026-11-09, nach der LTE+BLE-Pruefung der CYSPP-Sitzung)

| Test | Ergebnis |
|---|---|
| gsm-mux (Modem-Terminal 115200, 30 s) | **bestanden**: nach dem Terminal BLE 2/2, Classic ok, RS232 bleibt erreichbar (BLE *waehrend* GSM erwartungsgemaess ohne PIN-Prompt) |
| boot-race (1-12 s nach dem Einschalten, je 3x) | **18/18**, alle im Erstversuch, Banner nach ca. 30-35 s |
| power-sweep (0,05-30 s stromlos, je 3x) | **27/27** |
| cycle 12x | **BLE 12/12, Classic 12/12** |
| online-bt 3x (BT waehrend MQTT online) | BLE 3/3; Classic 1/3 - beide Fehler im Skript, siehe unten. Nach jeder BT-Sitzung `/leave` und nach 193-213 s von selbst wieder online |
| online-bt 1x nach Skript-Korrektur | **BLE 1/1, Classic 1/1** |

**Skript-Korrekturen (`ble_mainboard_test.py`):**
- gsm-mux, Fehlerpfad (F18001): sendete ebenfalls blind `8` und landete in BT-Diagnose - jetzt auch dort nur `H`.
- online-bt `rs232_report()`: das erste `H` nach einer Classic-Sitzung ging verloren, `Connect=` fehlte und das Skript
  meldete "MQTT NOCH VERBUNDEN (Connect=0h)" obwohl `/leave` kam. Jetzt bis zu 3 Versuche (ESC+H); im Pruefllauf griff
  der 2. Versuch.
- Einmaliges F18001 beim ersten gsm-mux-Versuch (Modem antwortete nicht im Terminal), zweiter Versuch sofort ok; dabei
  lief noch der CYSPP-Monitor (Testmenue 7, "laeuft") aus der vorherigen Sitzung, danach ausgeschaltet. Nicht weiter
  verfolgt.
**Fazit:** 26SC9966 besteht alle Kurz-Robustheitstests; keine Firmware-Auffaelligkeit. Offen: GPS ohne Satelliten
(Antenne), Dauerlauf/nightly nicht gemacht.

### Test 5.137 auf 26SC9966 (2026-11-09 12:44-12:58): bestanden

`online-bt` (je 1x BLE und Classic waehrend MQTT online), Bericht
`Doku/tools/Testreports/2026-11-09_12-44-57_VIASIS_26SC9966_online-bt/`:

| Schritt | Ablauf (RS232) | Ergebnis |
|---|---|---|
| BLE | `[BT-Zustand] CONNECTION LOW waehrend Mobilfunk - MQTT wird geordnet beendet (/leave)` -> 0,3 s spaeter `PUBLISH /leave` -> `DATEN (Pin LOW)` -> `PIN =` | bestanden, wieder online nach 206 s mit `PUBLISH /join` |
| Classic | kein CONNECTION-Ausloeser (CYSPP kam gleichzeitig, `communication_change()` war zuerst dran), `/leave`, PIN | bestanden, wieder online nach 187 s mit `/join` |

Der neue Ausloeser greift bei BLE vor dem CYSPP-Weg und laesst den gewohnten Ablauf (/leave, PIN, spaeter /join)
unveraendert. Auf 26SC9966 haette BLE auch ohne ihn funktioniert; der Nachweis fuer den Fehlerfall (Board wie B) steht
aus. Auch bei Classic kamen vor dem Banner Fremdbytes (`0xFF ...`) an.

**Schaltplan Mainboard-V2 (Antworten in `Doku/Fragen_Schaltplan_CTS_MUX.md`):** Modul-CTS (`BLT-RTS`, IF820 Pin 14)
hat R125 10 kOhm als **Pull-up** nach der geschalteten Modul-3V, in beiden Varianten bestueckt; `BLT-RXD/-TXD/-CTS`
ohne Pull-Widerstand. Bei MUX auf LTE sieht das Modul damit "nicht bereit" (passt zu B) und `BLT-RXD` schwebt (passt zu
den Fremdbytes). **Widerspruch:** 26SC9966 haengt trotzdem nicht - entweder sind die alten Boards anders beschaltet
oder die HW-Massnahme vom 04.11. hat etwas geaendert. Klaerung: CTS-Pin am IF820 online messen (B und 26SC9966).
Fuer die naechsten Muster: R125 als Pull-down (Strapping-Funktion von P10 im Datenblatt vorher pruefen) und Pull-up
(z. B. 100 kOhm) auf `BLT-RXD`; der CONNECTION-Ausloeser bleibt als Absicherung.


## Test 5.137 auf Board B (26SC9983, ohne CONNECTION-Draht) - 2026-11-09

B von 5.134 auf 5.137 geflasht, `online-bt` mit 3 Runden (Bericht `Doku/tools/Testreports/2026-11-09_15-14-00_VIASIS_26SC9983_online-bt`):

| Transport | Ergebnis |
|---|---|
| BLE waehrend MQTT online | **0/3** (je mit Wiederholung): Verbindung + CCCD-Quittung nach 21 ms, aber kein PIN-Prompt, kein `/leave`, MQTT bleibt verbunden; danach zweimal 8 min nicht wieder online |
| Classic waehrend MQTT online | 3/3: `/leave`, PIN, wieder online nach 144-160 s |

Kein `CONNECTION LOW`-Ausloeser im RS232-Mitschnitt - erwartet, B hat keinen Draht CONNECTION -> P0.19 (Anwender
bestaetigt), P0.19 liest dauerhaft HIGH, die Regel bleibt wie vorgesehen stumm. Bei Classic kommt `DATEN (Pin LOW)`
direkt nach `VERBUNDEN Classic` - das Modul zieht CYSPP ohne vorherige UART-Meldung, deshalb geht Classic. Bei BLE
kommt CYSPP erst nach dem CCCD-Handshake, den das Modul bei CTS HIGH (MUX auf LTE, R125-Pull-up) nicht abschliesst
(Vermutung, nicht gemessen). Naechster Schritt: CTS am IF820 online auf B messen, dann R125 als 10 kOhm Pull-down nach
GND umsetzen und `online-bt` wiederholen.

**Nachtrag 2026-11-10 - Widerspruch 26SC9966 aufgeloest:** Auf 26SC9966 ist **R125 nicht bestueckt** (Modul-CTS offen,
Anwenderbefund). Auf B ist R125 als Pull-up bestueckt. Damit passt alles zusammen: 26SC9966 (CTS offen) - BLE waehrend
LTE in allen Laeufen bestanden (MQTT idle, Registrierungs-Thread, MQTT-Connect-Thread, 5.137); B (CTS per R125 auf HIGH)
- BLE waehrend LTE 0/3, Classic 3/3. Sehr starkes Indiz fuer R125 als Ursache. Offen lassen funktioniert vermutlich, weil
die Leitung nach dem Umschalten den zuletzt vom LPC getriebenen LOW-Pegel haelt (TS5A23157 offen, kaum Leckstrom) -
fuer die Serie nicht verlaesslich, dort 10 kOhm nach GND. Naechster Schritt: R125 auf B ausloeten, `online-bt` wiederholen.

## Nachweis: R125 als Pull-down behebt BLE waehrend LTE (Board B, 5.137, 2026-11-10)

Anwender hat R125 auf B (26SC9983) umgebaut: Modul-CTS jetzt mit 10 kOhm nach **GND** statt nach 3V. Kein P0.19-Draht,
Firmware unveraendert 5.137. `online-bt` mit 3 Runden (Bericht `Doku/tools/Testreports/2026-11-10_07-54-36_VIASIS_26SC9983_online-bt`):

| Transport | vorher (R125 Pull-up, 09.11.) | jetzt (Pull-down) |
|---|---|---|
| BLE waehrend MQTT online | 0/3, kein PIN, kein `/leave` | **3/3**: PIN, `/leave`, wieder online mit `/join` nach 203/448/209 s |
| Classic waehrend MQTT online | 3/3 | 3/3, wieder online nach 204-213 s |

**Damit bewiesen:** Der Pull-up an R125 war die Ursache dafuer, dass BLE waehrend LTE haengt. Mit Pull-down geht BLE ueber
den normalen CYSPP-Weg (`communication_change()`), ohne CONNECTION-Draht und ohne Firmwareaenderung. Die eine laengere
Wiederverbindung (448 s, Runde 2) liegt nach der BT-Sitzung und betrifft nur den Mobilfunk-Neuaufbau.
**Empfehlung fuer Mainboard V2:** R125 nach GND (Wunschliste `Doku/Fragen_Schaltplan_CTS_MUX.md`, Prio 1). Alte Muster
mit bestuecktem Pull-up: R125 nach GND umsetzen oder entfernen.

### Gegenprobe mit alten Firmwarestaenden: Pull-down faengt auch die Fehler aus 5.127 und 5.128 ab (Board B, 2026-11-10)

Frage: Hilft der Pull-down an R125 nur bei BLE waehrend LTE, oder auch bei den frueheren Fehlern mit derselben Wirkung
(Modul-CTS HIGH, weil der LPC die Leitung nicht treibt)? Dazu auf B (R125 nach GND, sonst unveraendert) alte Versionen aus
der Git-Historie geflasht:

| Firmware | damaliger Fehler (mit Pull-up) | Test heute (Pull-down) | Ergebnis |
|---|---|---|---|
| 5.126 (vor dem Leerlauf-Fix 5.127) | B: BLE und Classic scheiterten bei jedem Versuch (UART1 im Leerlauf aus) | `interleave --rounds 3` | **BLE 3/3, Classic 3/3** |
| 5.127 (vor dem Reset-Fix 5.128) | B: BT nach dem Neustart um 3:15 tot (3/3) | `nightly --repeat 3` (Reboot im Protokoll bestaetigt) | **3/3**, je 2x BLE + 1x Classic |
| 5.137 (zurueck) | - | `interleave --rounds 2` | BLE 2/2, Classic 2/2 |

Berichte: `Doku/tools/Testreports/2026-11-10_08-33-11_VIASIS_26SC9983_interleave`, `..._08-35-29_..._nightly`,
`..._08-46-16_..._interleave`.

**Folgerung:** Der Pull-down beseitigt die ganze Fehlerklasse "Modul-CTS HIGH, solange der LPC die Leitung nicht treibt":
BLE waehrend LTE, UART1 im Leerlauf aus (5.127) und BT-UART nach Reset nicht gestartet (5.128). Die Firmwarefixes 5.127
und 5.128 bleiben trotzdem richtig (Boards mit Pull-up im Feld). Starkes Argument fuer R125 nach GND in V2.
B steht wieder auf 5.137. Naechster Schritt: Pull-up 47 kOhm auf BLT-RXD (Spezifikation in `Doku/Fragen_Schaltplan_CTS_MUX.md`).

### Nachtrag: Pull-up BLT-RXD zurueckgestellt

Der im letzten Absatz genannte naechste Schritt entfaellt vorerst: Anwenderentscheidung 2026-11-10, alle Boards
bekommen nur R125 nach GND (`Doku/Board-Inventar.md`, Umruestaktion).

## Robustheitstests Board B mit R125-Pull-down (5.137, 2026-11-10)

Drei Tests auf B (26SC9983, R125 nach GND, kein P0.19-Draht, Firmware 5.137):

**1. BLE waehrend GSM-/MQTT-Thread** (`lte_ble_thread.py`, `LTEBLE_NAME=VIASIS_26SC9983`): **3/3.** BLE mitten in der
Einwahl (Registrierungs-Thread, 3 s nach Start: PIN-Prompt nach 10,6 s; 8 s nach Start: nach 3,5 s) und waehrend des
MQTT-Connect-Threads (0,5 s nach Start: nach 3,3 s). Mit Pull-up war BLE waehrend LTE auf B 0/3.

**2. Stromzyklen** (`bt_testlauf.py --profil voll --nur reboot-check,power-sweep,boot-race --bin keins`): **alles
bestanden.** Unterbrechung 3/3, Stromzyklus 3/3, power-sweep 0,05-30 s **18/18**, boot-race 1-12 s **12/12**. Bericht
`Doku/tools/Testreports/2026-11-10_09-37-48_26SC9983_testlauf/testlauf.md`.

**3. module-suite** (`ble_mainboard_test.py --mode module-suite`, 10:14-11:39): **gescheitert, ein neuer Befund.**

| Phase | Ergebnis |
|---|---|
| Classic smoke, Classic cycle | bestanden, 12/12 |
| BLE smoke, BLE cycle | bestanden, 12/12 |
| Flash schreiben (419430 Messwerte) | bestanden |
| Classic Download 1/3 | Windows: `could not open port 'COM16'` (Semaphore-Timeout), PC-Seite |
| Classic Download 2/3, 3/3 | erster Versuch jeweils "langsamer Link" (< 5500 B/s) abgebrochen, Wiederholung **bestanden** (4890 bzw. 4201 B/s, 0 Retries, RSSI -63) |
| BLE Download 1/3 | lief mit 6,6 KB/s, bei 57 % (11:37:59) **Verbindung weg** (`Not connected`) |
| BLE Download 2/3, 3/3 | Geraet nicht gefunden (wirbt nicht mehr) |

Bericht: `Doku/tools/Testreports/2026-11-10_10-14-27_VIASIS_26SC9983_module-suite`.

**Was nach dem BLE-Abbruch passierte (RS232-Trace und Nachpruefung):**
- Firmware merkte den Abbruch nicht: kein `[BT-Sitzung beendet]`, letzter Zustand `[BT-Zustand] DATEN (Pin LOW)` von
  11:31:49. Ymodem lief bis zum Timeout weiter (`F13010` um 11:38:29). Danach RS232-Ausgabe sehr langsam (ca. 1 s pro
  Menuezeile), weil `putb()` weiter Richtung BT spiegelt - das bekannte "Split-Brain"-Bild.
- Monitor 3->7 um ca. 11:44: `CYSPP bit7 LOW`, Bit7 Eingang, `bt_cyspp_out 0`. Das **Modul** haelt CYSPP LOW.
- 11:45: `BT_TIMEOUT` (6 min ohne Empfang) -> "Bluetoothverbindung getrennt", `W11015 CTS Timeout`, Modul abgeschaltet.
  Beim naechsten Minutentakt wieder eingeschaltet (measure.c).
- 11:48-11:50: Modul wirbt weiter **nicht** (BLE-Scan 20 s), `/PING` und `/QS` ueber Testmenue 8->7 **ohne Antwort**,
  CYSPP weiter LOW. RS232 wieder schnell. Die kurze Abschaltung durch `BT_TIMEOUT` hat das Modul nicht zurueckgeholt.

Einordnung: Das passt zum offenen Punkt "BT-Modul faellt gelegentlich komplett aus, nur langer Stromzyklus hilft"
(CLAUDE.md) - hier unter Dauerlast (BLE-Ymodem, ca. 6 min, 2,4 MB). Ob R125 nach GND damit zusammenhaengt, ist offen:
Waehrend des Downloads steht der MUX auf BT und der LPC treibt den Modul-CTS selbst, R125 wirkt dort nicht. Moegliche
Ursache ist der "lockup under heavy UART loading", den die Modul-FW 1.4.18.18 behebt (Modul-FW von B nicht geprueft).
Classic-Downloads und alle Verbindungszyklen liefen fehlerfrei.

Offen: B mit langem Stromzyklus wiederbeleben, BLE-Downloads einzeln wiederholen; Modul-FW-Version von B auslesen.

## Abnahme 26SC9966 nach Umbau R125 offen -> GND (5.137, 2026-11-10)

26SC9966 hatte R125 unbestueckt (Modul-CTS offen), jetzt 10 kOhm nach GND. Hat den P0.19-Draht (CONNECTION). Kurzprogramm
(30 min):

| Test | Ergebnis |
|---|---|
| `online-bt --repeat 3` (BLE/Classic waehrend LTE online) | **nicht durchfuehrbar**: `F12009 SIM-Karte nicht erkannt`, Geraet geht nicht online (kein BT-Fehler; SIM nach dem Umbau pruefen) |
| `lte_ble_thread.py` 3 s / 8 s / 0,5 s nach Start des GSM-Threads | **3/3**: verbunden nach 1,0-2,8 s, PIN-Prompt nach 8,1 / 3,1 / 10,9 s. Beim 0,5-s-Lauf zeigte der Monitor CONNECTION LOW waehrend des aktiven GSM-Threads und "beide LOW -> Datenpipe steht" |
| `interleave --rounds 3` (ohne LTE) | **bestanden**, Classic 3/3, BLE 3/3 |
| `boot-race --race-delays 2,8,20` | bestanden wie vorgesehen: 2 s Erstversuch scheitert (Modul im Hochlauf verborgen, 5.131), Folgeversuch ok; 8 s und 20 s direkt ok; Banner 35,2-35,4 s |

Berichte: `Doku/tools/Testreports/2026-11-10_12-27-35_VIASIS_26SC9966_interleave` und die zugehoerigen boot-race/online-bt-
Ordner vom 2026-11-10 12:14-12:32.

**Folgerung:** Der Pull-down stoert auf einem Board mit CONNECTION-Draht nichts: Normalbetrieb, Hochlauf und BLE waehrend
GSM-Thread laufen wie mit offenem R125. Offen: BLE/Classic waehrend LTE **online** (MQTT verbunden), sobald die SIM
erkannt wird.

### Nachtrag 26SC9966: online-bt mit SIM (2026-11-10, 13:33-13:58, abgebrochen)

SIM neu gesteckt, danach `online-bt --repeat 3`. Vom Anwender vor dem letzten Durchgang abgebrochen:
**BLE waehrend LTE online 3/3, Classic 2/3 bestanden** (Classic 3/3 nicht mehr gelaufen). Jedes Mal MQTT geordnet
beendet (`/leave`), Wiedereinwahl nach 197-446 s. Bericht `Doku/tools/Testreports/2026-11-10_13-33-46_VIASIS_26SC9966_online-bt`.
Damit funktioniert BLE waehrend LTE mit R125 nach GND auch auf einem Board mit CONNECTION-Draht.
Noch offen: Classic-Durchgang 3/3 nachholen. Nach dem Abbruch kann am Geraet der MQTT-Debug-Modus noch an sein.
Nachgeholt 15:27-15:37 (`online-bt --repeat 1`): BLE 1/1, Classic 1/1 bestanden, MQTT jeweils mit `/leave` beendet und
nach 192-211 s wieder online. **Gesamt 26SC9966 mit R125 nach GND: BLE waehrend LTE online 4/4, Classic 3/3.** Bericht
`Doku/tools/Testreports/2026-11-10_15-26-55_VIASIS_26SC9966_online-bt`.

### Nachtrag Board B: BLE-Downloads wiederholt (2026-11-10, 15:46-16:19)

B lag nach dem Haenger stromlos (Umstecken). Danach Modul wieder ansprechbar: `/PING` ok, CYSPP HIGH, `/QFV` meldet
`E=01040C0C` = **Modul-FW 1.4.12.12**. Alle vorhandenen Module laufen auf 1.4.12.12 (Anwender), ein Vergleich mit 1.4.18.18
ist derzeit nicht moeglich. Die FW-Version erklaert den Haenger also nicht allein: A und B haben mit derselben FW frueher
BLE-Downloads fehlerfrei bestanden.

Drei BLE-Downloads einzeln (`--mode receive --transport ble`): **3/3 bestanden**, je 4199424 Byte, 6702 / 6661 / 6759 B/s,
0 Retries. Berichte `Doku/tools/Testreports/2026-11-10_15-46-18_unbekannt_receive`, `..._15-57-26_...`, `..._16-08-40_...`.

**Folgerung:** Der Haenger aus der module-suite (BLE-Download bei 57 %, Modul danach stumm) liess sich nicht reproduzieren,
vorerst Einzelfall. Er gehoert zum offenen Punkt "Modul faellt gelegentlich aus, nur langer Stromzyklus hilft". Dort fehlt
weiter die Moeglichkeit, das Modul per RST zurueckzusetzen (`BT_TIMEOUT` schaltet es nur ca. 1 min ab, das reichte nicht).

### 26SC9994 (C) nach Umbau R125 Pull-up -> Pull-down (2026-11-12): BLE friert das Modul ein, Classic ok

Ausgangszustand: 5.135, R125 laut Anwender vorher 10k Pull-up, jetzt 10k nach GND. Auf 5.137 geflasht
(`fw_5.137/sism.bin`, identisch mit Commit d05c510), kein Werksreset noetig.

| Pruefung | Ergebnis |
|---|---|
| BLE-smoke 5.137 (2x) | **scheitert**: `@E,...,C,...,I=0030,O=03C0` (60 ms), `[BT-Zustand] VERBUNDEN BLE`, `/UCP gesendet`, danach nichts mehr (kein `CU`, keine GATT-Antwort an den PC) |
| `/PING` danach (Testmenue 8->7) | **keine Antwort** - Modul komplett stumm; wirbt auch nicht mehr. Nur Stromzyklus hilft (Flashen hilft nicht, RST nicht angeschlossen) |
| `/PING` nach Stromzyklus, vor BLE | Antwort ok (`@R,...,/PING,0000`) |
| BLE-smoke mit **5.135** | gleiches Bild -> keine 5.136/5.137-Regression |
| BLE-smoke mit **5.137 ohne `/UCP`** (lokaler Testbuild `BT_UCP_ENABLE 0`, nicht committet) | gleiches Bild, diesmal nicht einmal das `C`-Ereignis -> `/UCP` ist nicht die Ursache |
| bleak-Connect ohne Dienst-Cache + Event-Sniff (8->1) | TimeoutError nach 90 s, auf RS232 **keine** Modulausgabe |
| Classic-smoke (COM6) | **bestanden** |
| Classic cycle 12x | **12/12** |
| `device_setup.py --check` | APN/MQTT/Roaming ok, SIM ok; **Uhr stand auf 28.07.3856**, neu gestellt |

**Einordnung:** Das IF820 friert beim BLE-Verbindungsaufbau vollstaendig ein (UART tot, kein Werben), Classic
laeuft. Firmware als Ursache ausgeschlossen (5.135/5.137/ohne `/UCP` gleich). Vor dem Umbau (5.134, 2026-11-04) lief
BLE auf C. Gleiches Fehlerbild wie auf 11SC1234 (2026-11-05, dort R125-Zustand unbekannt, noch nicht umgebaut).
Kandidaten:
1. **Umbau/Hardware**: R125 nach GND (Modul-CTS P10 dauerhaft LOW) oder Loetschaden am Modul beim Umbau. Gegen R125
   als Ursache spricht: B und 26SC9966 laufen mit derselben Aenderung.
2. **Windows-Kopplungszustand**: In der Geraeteliste haben genau die funktionierenden Boards einen Eintrag mit
   `_BLE`-Namen (99SC9923, 26SC9966, 26SC9983), die mit dem BLE-Haenger (26SC9994, 11SC1234) nur den Classic-Namen.
   Moeglich, dass Windows beim LE-Connect zu einem Classic-gekoppelten Geraet eine Verschluesselung versucht, an der
   die Modul-FW 1.4.12.12 haengt. Nicht geprueft (Kopplung entfernen braucht den Anwender).
Naechste Schritte: (a) in Windows `VIASIS_26SC9994` entfernen, BLE-smoke ohne Kopplung wiederholen, danach Classic neu
koppeln; (b) faellt (a) negativ aus: Umbaustelle R125 und 3P0V am Modul beim BLE-Connect messen.

**Nachtrag 09:47 (26SC9994):** Anwender hat `VIASIS_26SC9994` in Windows entfernt und um 9:44 **neu gekoppelt**
(waehrend des ersten Versuchs). BLE-smoke 09:44 (Kopplung im Gange) und 09:46 (frische Kopplung): beide scheitern
gleich - `C` (I=0030), `/UCP`, einmal auch `CU` vom Modul, danach keine GATT-Antwort, `/PING` tot. Ein **veralteter
Schluessel** als Ursache ist damit unwahrscheinlich. Nicht getestet: BLE **ganz ohne** Classic-Kopplung.

### 99SC9923 (A) nach Umbau R125 offen -> Pull-down (2026-11-12): Abnahme bestanden

5.135 -> 5.137 geflasht. BLE-smoke bestanden **mit denselben Windows-Parametern wie bei C** (`C` mit I=0030,
O=03C0, `/UCP`, `CU` auf I=000C, Datenkanal offen), Classic-smoke bestanden, `interleave` 40/40 (BLE 20/20,
Classic 20/20), boot-race 12/12 (1-12 s, je 2x). Kein Modem auf A, `online-bt` entfaellt.
**Folgerung fuer 26SC9994:** Gleicher PC, gleiche Verbindungsparameter, gleiches `/UCP` - auf A geht es, auf C friert
das Modul ein. PC/Windows und `/UCP` sind damit als Ursache fuer C ausgeschlossen, es bleibt die Hardware von C.

### 26SC9993 nach Umbau R125 offen -> Pull-down (2026-11-12): Abnahme abgebrochen

Nach dem Einschalten ueber das Relais nur ein einzelnes unlesbares Byte auf RS232, kein Startbanner, kein BLE-Werben.
Der Anwender hoert das Board **pfeifen** - Test abgebrochen. Verdacht: Fehler in der Versorgung (Schaltregler/
Kurzschluss), moeglicherweise aus der Reparatur oder dem Umbau. Nichts geflasht oder geaendert.

### 11SC1234 nach Umbau R125 Pull-up -> Pull-down (2026-11-12): BLE friert das Modul ein, Classic ok

5.135 -> 5.137. **Gleiches Fehlerbild wie 26SC9994:** BLE-smoke - `C` (I=0030, O=03C0), `/UCP`, danach keine
GATT-Antwort, Modul stumm bis zum Stromzyklus. Auf diesem Board trat das schon **vor** dem Umbau auf (2026-11-05),
der R125-Umbau ist also nicht die Ursache. Moduleinstellungen (Bluetooth-Menue 1: `/QFV E=01040C0C`, `GTU F=01`,
`.CYSPPGP E=02`, `GBTP`, `GAP`, `GPEM`, `.CYSPPGK`, `GSBP`) **identisch** mit den funktionierenden Boards.
Schlaf des Moduls im RAM aus (`SSLP,L=00`, `GSLP` bestaetigt L=00) aendert nichts. Classic-smoke bestanden, Classic
cycle 6/6.

**Stand der zwei BLE-Haenger-Boards (26SC9994, 11SC1234):** Firmware (5.135/5.137/ohne `/UCP`), Moduleinstellungen,
Modul-Schlaf, Windows-Kopplung und PC (99SC9923 geht am selben PC mit denselben Parametern) als Ursache ausgeschlossen.
Es bleibt Hardware am bzw. um das Modul. Kandidaten fuer die Messung: 32-kHz-Quarz (auf 26SC9983 war er schon einmal
defekt, Fix dort neuer Quarz + 10 MOhm parallel - pruefen, ob die 10 MOhm auf den anderen Boards fehlen), 3P0V/VDDIO
am Modul beim BLE-Verbindungsaufbau, fehlende Entkopplung C128/C58.

**Nachtrag 12:00 - 11SC1234 mit geloeteter Bruecke (Anwender, Stelle nicht dokumentiert):** BLE-smoke 2x nach
Stromzyklus: beide **scheitern** gleich - `C` mit I=0006, O=0064 (Windows waehlte direkt 7,5 ms, also kein `/UCP`),
danach keine GATT-Antwort, `/PING` tot. Classic-smoke weiter bestanden. Die Bruecke behebt den BLE-Haenger nicht.
Bemerkenswert: auch ganz ohne `/UCP` haengt das Modul.

**Nachtrag 12:47 - 26SC9994 erneut (nach Hardware-Pruefung durch den Anwender, Aenderung nicht beschrieben):**
BLE-smoke 2x nach Stromzyklus: beide **scheitern** unveraendert (`C` I=0030, `/UCP`, keine GATT-Antwort).

**Nachtrag 15:05 - 11SC1234 nach Bauteiltausch (Anwender, Bauteile nicht beschrieben):** Board laeuft hoch (5.137),
wirbt als `VIASIS_11SC1234_BLE`. BLE-smoke 2x (einmal nach 10 s stromlos): beide **scheitern** beim Verbinden, danach
wirbt das Modul nicht mehr - unveraendert eingefroren. Der Tausch hat den BLE-Haenger nicht behoben.

**Nachtrag 15:15 - 11SC1234 defekt:** Kurz nach dem Test pfeift das Board hoerbar (Anwender), wie zuvor 26SC9993.
Keine weiteren Tests. Die Hardware-Experten pruefen das Board am Montag 2026-11-16. Offen fuer die Pruefung: welche
Bauteile getauscht wurden, Versorgung des Moduls (3P0V/VDDIO), 32-kHz-Quarz mit 10 MOhm parallel.

## Dauerlauf 12 h auf Board B (26SC9983), Firmware 5.137 (2026-11-12 16:59 bis 2026-11-13 04:31)

Aufbau: Steuerskript (`dauerlauf.py`, nur im Scratchpad) wiederholt 19 Runden aus vier Bloecken: `online-bt` (BLE und
Classic je 2x waehrend MQTT online), `soak` (Ymodem-Downloads 505856 Byte), `interleave` (10 Runden BLE/Classic im
Wechsel), `boot-race` (Relais). Nach einem fehlgeschlagenen Block 10 s stromlos, dann weiter. Board: R125 nach GND,
kein P0.19-Draht, LTE mit SIM.

| Block | Ergebnis |
|---|---|
| Downloads (Ymodem) | **44/44 bestanden, 0 Retries.** Runde 1: 13 BLE (6,69-6,78 KB/s) + 13 Classic (7,32-7,80 KB/s) im Wechsel; danach je Runde 1 BLE-Download. Der BLE-Download-Abbruch mit stummem Modul vom 2026-11-10 trat **nicht** wieder auf. |
| `interleave` | 380 Verbindungszyklen, **2 Einzelfehler** (1x Classic nach BLE in Runde 4, 1x BLE nach Classic in Runde 15), jeweils im naechsten Zyklus wieder ok, Modul nicht haengend. |
| `boot-race` | 19/19 bestanden, alle im Erstversuch. |
| `online-bt` | Runden 1-3: BT waehrend online **12/12** (BLE 6, Classic 6). Ab Runde 4 (20:12) nicht mehr pruefbar, siehe unten. Runde 16: 1 BLE-Schritt waehrend online bestanden. Kein BT-Fehler beobachtet. |

**Testskript-Fehler (kein Geraetefehler):** Die 18 "fehlgeschlagenen" `soak`-Bloecke ab Runde 2 brachen jeweils nach
dem ersten, bestandenen Download mit `FileNotFoundError ... soak.csv` ab: mit `--soak-skip-write` schreibt
`run_soak()` die CSV in den Report-Ordner `..._unbekannt_soak`, der nicht angelegt wird. **Behoben 2026-11-13:**
Der Ordner wird beim ersten Geraetekontakt umbenannt (Inhalt wandert mit), `run_soak()` hielt aber den alten Pfad;
jetzt wird der CSV-Pfad vor jedem Schreiben neu bestimmt (`soak_csv()`). Am Geraet noch nicht erneut gelaufen.

**MQTT ab 20:12 instabil (offen, vermutlich serverseitig):** Bis 19:48 hielt jede Serververbindung. Ab 20:12 meldet die
Firmware nach jedem `MQTT Server connected` 1-8 s spaeter `MQTTS disconnect`, Neuversuch jede Minute, bis zum Ende
des Laufs (auch nach Stromzyklen). Funk gut (CSQ=21), `MQTT:Fail=0`. Das Testskript sieht das Geraet vor dem BT-Schritt
nicht online und wertet den Schritt als Fehler, ohne BT zu pruefen. Ursache nicht geklaert; da Stromzyklen nichts
aendern, liegt eher eine Server- oder Kontoaenderung nahe (zur selben Zeit arbeitete eine andere Sitzung an der
viacloud-Geraeteaktualisierung). Am Server bzw. mit einem zweiten Geraet pruefen.

**Fazit:** BT auf B ist mit 5.137 und R125 nach GND ueber 11,5 h stabil (Downloads, Wechsel, Kaltstarts). BT waehrend
LTE ist nur fuer die ersten ca. 3 h belegt (13/13), danach wegen des MQTT-Problems nicht pruefbar.

## Update 5.L1 (TEST, 2026-11-12): Integration Joachim 5.56-5.60 (Mainboard V2, Via-2-Radarempfaenger)

Branch `Integrate-Joachim-SW`, Worktree `C:\viaTraffic\GitHub\Projects\Joachim-Integration`. Quelle: Joachims Stand
`C:\viaTraffic\GitHub\Projects\sism560_V2\sism560_V2` (5.60), gemeinsame Basis `C:\viaTraffic\GitHub\Projects\sism555`
(5.55). Analyse und Entscheidungen: `Doku/Integration_Joachim_V2.md`.

**Ziel (Anwendervorgabe):** eine Firmware fuer alle Hardware-Staende. Wie LTE (`fp.gsm`), BT (`fp.btmodem`) und GPS
(`fp.gps`) wird jetzt auch der Radar-Empfaenger per Selbsttest erkannt und gespeichert; die Revisionsbuchstaben
(`J2`/`V2`) spielen fuer die Firmware keine Rolle.

**Umsetzung:**
- `fp.radar` (RADAR_UNBEKANNT/RADAR_TRX/RADAR_VIA2) ersetzt `fuellbyte1` im ersten 1k-Block - Layout und Groesse des
  Parameterblocks unveraendert.
- `radar_detect()` (i2cm.c) bei jedem `InitI2C_Devices()`: antwortet IC32 (Digitalpoti 0x5C, nur Via-2), ist es Via-2;
  sonst wird ueber IC37 nur P1.4 (Via-2: HF_DIS) als Ausgang LOW geschaltet und nochmal gefragt. Kein LPC-Pin mit
  wechselnder Bedeutung wird vor der Erkennung getrieben. Weicht das Ergebnis vom gespeicherten Typ ab: Info I17005.
- `Init_Radar_Ports()` (hard.c): Via-2 -> P1.20 (DA_SS) und P1.26 (FMin) Eingang, P1.21 DIS_MESS Ausgang HIGH,
  P4.29 DIS_IF Ausgang LOW. Bisheriger Transceiver -> EN_ANA und USB_RPWR Ausgang wie bisher. `Init_Ports()` schaltet
  EN_ANA/USB_RPWR nicht mehr pauschal als Ausgang; bei Update-/Sleep-Reset (ohne I2C-Init) gilt `fp.radar` aus dem RAM.
- Je nach Typ: `transceiver()` (Via-2: IC37 HF_DIS, Joachims Fassung; txrcon nur Bits 0-7), Power-down (`EINT0`) und
  `reboot()` (Via-2: IC37 P1=0x10 statt 0), `DPWR` 15/40 ms, `DTXFEN` nur beim bisherigen Transceiver, `t_amp_en`
  Via-2 25/15 ms, Sendefrequenz-Bereich Via-2 24150-24200 MHz, Messbeginn in `runcycle()` (Via-2: IC37 statt EN_ANA).
- Via-2 neu (Joachim): HF-Frequenzmessung `mess_hf()` (Timer 0, CAP0.0 an P1.26), `hf_measurement()` (Taste STRT im
  Hauptmenue), Transceiver-Menue mit Frequenzanzeige, "Module Frequency Characteristic" (`f_characteristic`), "Set Module
  Frequency" (`set_single_dpp`); Verstaerkerabgleich `set_dpp` mit zwei Messkanaelen ohne MUX IC39.
- Fuer alle Boards (Joachim): `fp.sprache` = (LANGUAGE<<4)|(OEM<<2)|Sprachindex, alle Leser maskieren `&0x03`, nach
  Firmware-Update werden Sprachpaket/OEM nachgetragen; GSM CTS-Wartezeit 250 statt 200 Versuche, PWRKEY-Puls 600 ms;
  Anzeige-Treiber bei POR/Brown-out frueh aus (Wartezeit 150+100 statt 250 ms); `Dis_CapCnt` setzt jetzt auch `T3CCR`
  zurueck (vorher `T2CCR=T2CCR=0`); Statuszeile `;COMchg`; `test_i2c_device()` schaltet den Transceiver danach aus.
- Bewusst **nicht** uebernommen: Joachims Entfernen des Ereignisses `REBOOT`/`T_reb[]` (bleibt), Entfernen von
  `MQTT_fast_disconnect` in `reboot()` (bleibt), BT-Versorgung per `DIS_BT` (P1.16 bleibt ungetrieben, Pull-down = BT
  ein; eigene BT-Abschaltung waere ein neues Thema, z. B. als Modul-Reset), Entfernen der `CSFLASH2`-Umschaltung in der
  GPS-Erkennung, kuerzere POR-Wartezeit 50 -> 30 ms.

**Annahmen, am Geraet zu pruefen:** auf dem bisherigen Board antwortet nichts auf I2C 0x5C; auf dem Via-2-Board ist
IC37 ohne EN_ANA erreichbar; Via-2-Empfaenger und neues Mainboard treten nur zusammen auf.

Build: 0 Fehler, 0 Warnungen. Nicht am Geraet getestet.


## Test 5.L1 am Geraet (Board B 26SC9983, 2026-11-13)

Board B (26SC9983, Infoseite "V2", LTE, R125 nach GND, kein P0.19-Draht) mit 5.L1 per `flash_xmodem.py` (COM3)
geflasht, danach 5 s stromlos ueber das Relais. Vorher lief 5.s1 (Lichtsensor).

- **Erkennung: Via-2.** Board B hat also den Via-2-Empfaenger. Transceiver-Menue (Werksmenue Strg+W -> 4) zeigt die
  Via-2-Fassung (5 Punkte, "Module Frequency Characteristic", "Set Module Frequency") und misst **24173 MHz**;
  Strg+T im Hauptmenue misst **24174 MHz** (Bereich 24150-24200 MHz).
- I2C-Scan: IC37 (0x42), IC58 (0x44), IC54 (0x46), IC35 (0x58), **IC32 (0x5C)** und 0x20 (VEML7700-Lichtsensor,
  von 5.s1 bekannt). "I2C Devices" -> 92 liest die Register von IC32.
- Hochlauf normal: BT `/PING` ok, `[BT-Zustand] BEREIT`, Banner "Version 5.L1". Protokoll nur I32 (Update) und
  I1 (Eingeschaltet), keine Fehler; kein I17005, wie erwartet (erste Erkennung aus "unbekannt").
- Online messen 20 s ohne Fehler (keine Fahrzeuge vor dem Radar, also keine Messwerte).
- `bt_testlauf.py --profil kurz --nur reboot-check` zweimal bestanden (dropout und power, je BLE und Classic).

**Werkzeug:** `bt_testlauf.py` und `ble_mainboard_test.py` erkannten Versionen mit Buchstaben (5.L1, 5.s1) nicht
("Firmware None", "Banner NICHT gesehen" auch nach Stromzyklus). Die Versions-Regexe lassen jetzt einen Buchstaben
nach dem Punkt zu; danach Banner nach Stromzyklus wieder erkannt. "Banner NICHT gesehen" beim kurzen Aussetzer und
"BT-Init nicht gesehen" gab es schon mit 5.137 (fruehere Berichte), kein neuer Befund.

**Befund im Code (Joachim 5.60 uebernommen, nicht behoben):** `test_i2c_device()` (sictst.c) benutzt `typ`
uninitialisiert, wenn das Geraet nicht antwortet (Fehlercode-Auswahl und `transceiver(aus)`). Nur Testmenue; mit der
naechsten Version `typ=0` vorbelegen.

**Offen:** Board mit dem bisherigen Transceiver (Erkennung RADAR_TRX, kein Zugriff auf 0x5C, EN_ANA-Pfad) und der
Wechsel des Empfaengers (I17005) sind noch nicht geprueft. Board B danach mit 5.L1 belassen.

## Update 5.L2 (TEST, 2026-11-13): `test_i2c_device()` ohne uninitialisierte Variable

**Symptom:** Werksmenue -> Component tests -> "I2C Devices" mit einer Adresse, unter der kein Baustein antwortet:
Auswahl der Fehlermeldung (DPP oder Expander) und `transceiver(aus)` hingen von einem zufaelligen Speicherwert ab.
**Ursache:** `typ` wurde nur gesetzt, wenn der Baustein antwortet (aus Joachim 5.60 uebernommen, Befund beim
Geraetetest 5.L1). **Fix:** `typ=0` vorbelegt (sictst.c); ohne Antwort kommt jetzt immer die Expander-Meldung, der
Transceiver wird nicht geschaltet. Nur Testmenue, Messbetrieb unveraendert.

Build: 0 Fehler, 0 Warnungen. Nicht am Geraet getestet (Board B laeuft mit 5.L1).

## Update 5.s1 (TEST, 2026-11-12, Branch `DevelopLightSensor`): Lichtsensor VEML7700 steuert die Anzeigehelligkeit

**Ziel:** Auf Mainboard V2 (Stand 10.11.2026) ist der I2C-Lichtsensor IC1 VEML7700 (Vishay) in beiden Varianten
bestueckt, an I2C0 (P0.27 SDA / P0.28 SCL, Pull-ups R144/R145 2,2 kOhm), feste 7-Bit-Adresse 0x10 (im Code 8-Bit
`0x20`), kein Interrupt-Pin. Er soll die Helligkeit der LED-Anzeige steuern. Die Firmware muss weiter auf V1 laufen. Versionen auf diesem Branch heissen 5.s1, 5.s2 ... (parallele Entwicklung auf
anderen Branches, Anwenderentscheidung 2026-11-12; `T_version[8]` reicht bis 5.s9999).
Der zweite Sensor IC38 TSL25721 ist nicht bestueckt und wird nicht unterstuetzt.

**Bisher:** `get_dimmung()` (libtool.c) liest je Messzyklus die Fotodiode SFH213 per A/D (`get_brightness()`, schaltet
dazu die LEDs kurz ab), rechnet per Polynom in `dimm` (3...200) um und glaettet (1/4 je Aufruf); `set_pwm()` setzt
daraus die Anzeige- und externe PWM.

**Umsetzung (neue Dateien `lightsens.c/.h`, im Keil-Projekt eingetragen):**
- `get_dimmung()` fragt zuerst `lightsens_dimm()`. Antwortet der VEML7700 beim ersten Aufruf nach einem Reset nicht
  (V1), kommt -1 zurueck und es bleibt bei der Fotodiode. Glaettung, `set_pwm()` und LED-Spot unveraendert.
- Gemessen wird nur bei dunkler Anzeige (`PINSEL4&PWM6` aus und `PWM_TRB` HIGH) und nur bei jedem 8. Aufruf
  (`LS_EVERY`, ca. 4...12 s), weil die LEDs durch die Aussparung in der Frontscheibe auf den Sensor leuchten.
- Die Messung blockiert 150 ms (`LS_WAIT`, Integrationszeit 100 ms). Nicht ueber zwei Aufrufe verteilt, weil die CPU
  ohne Verkehr nach jedem Messzyklus in den Deep Sleep geht und per Watchdog-Reset (`SLEEP_RES`) aufwacht.
  Messwert, Verstaerkung und Aufrufzaehler liegen deshalb im `__noinit`-RAM (Kennung `LS_MAGIC`).
- Verstaerkung automatisch x2/x1/x1/4/x1/8 (uebersteuert ab Rohwert 60000 -> unempfindlicher, unter 1500 ->
  empfindlicher). Aufloesung nach aktuellem Datenblatt (0,0336 lx/Zaehlwert bei x2/100 ms), keine
  Linearitaetskorrektur ueber 1000 lx.
- Kennlinie logarithmisch: bis 1 lx `dimm`=3 (wie die alte Kennlinie bei Dunkelheit), ab 10000 lx 200 (100 %).
  Endpunkte als `#define` in `lightsens.h` (`LS_LUX_MIN/MAX`, `LS_DIM_MIN/MAX`), noch keine Parameter.
- Bis zum ersten Messwert bleibt `dimm` unveraendert (Kaltstart 100).
- Testmenue "Lichtsensor" (`licht_test()`, sictst.c): mit VEML7700 je Messung eine Zeile mit Lux, Rohwert,
  Verstaerkung und berechnetem Dimmfaktor; ohne Sensor wie bisher der A/D-Wert.

**Status:** Build ohne Fehler/Warnungen. Offen: Kennlinie am Geraet abstimmen
(Endpunkte, ggf. als Parameter), pruefen, ob der Sensor bei dunkler Anzeige noch Restlicht von den LEDs sieht.

**Erster Geraetetest (2026-11-13 ca. 04:35, Board 26SC9983 / B, V2):** Flashen ueber COM3 und Neustart in Ordnung,
danach Stromzyklus 5 s ueber das Relais. Das Testmenue 3->6 erkennt "Lichtsensor = VEML7700". Im dunklen Raum
gemessen: 1,47...1,78 lx (Rohwert 44...53, Verstaerkung x2, Dimmfaktor 11...15). Die Umrechnung stimmt
(46 x 0,0336 = 1,55 lx; log. Kennlinie bei 1,54 lx = 12). Nach 2 min Leerlauf im Hauptmenue reagiert das Geraet,
die Werte sind unveraendert. **Nicht geprueft** (nur am Tisch mit Licht moeglich): Umschalten der Verstaerkung
bei hellem Licht und die sichtbare Wirkung auf die Anzeigehelligkeit im Normalbetrieb. Danach wurde das Board fuer
den 5.L1-Test der Joachim-Sitzung freigegeben, auf dem Board steht weiterhin 5.s1.

**Zweiter Geraetetest (2026-11-13 ca. 09:22, Board B, 5.s1 neu geflasht + Stromzyklus):** Raum auf der Nordseite,
Winter, "normal hell bis leicht dunkel" (Anwender). Gemessen 385...390 lx (Rohwert ~11590, Verstaerkung x2),
Dimmfaktor 130 von 200 (65 %). Werte sehr stabil (+/-0,1 %). Die Verstaerkung schaltet noch nicht um, weil der
Rohwert weit unter 60000 liegt (x2 reicht bis ca. 2000 lx).
Live-Test 60 s (Messung ca. alle 0,45 s): Handy-Licht -> bis 1131 lx (Rohwert 33663, Dimm 152), mit dem Finger
abgedeckt -> 2,8...4,4 lx (Dimm 25...35), danach wieder ca. 400 lx (Dimm 130). Der Sensor folgt sofort ohne
Haenger. Die Verstaerkung blieb auf x2, weil das Handy-Licht die Umschaltschwelle (~2000 lx) nicht erreicht hat.
Umschalten der Verstaerkung ist damit weiter ungeprueft, braucht Sonnenlicht oder eine helle Lampe direkt am Sensor.

## Update 5.138 (TEST, 2026-11-13): Zusammenfuehrung main + Joachim (5.L2) + Lichtsensor (5.s1)

Auf `main` (Ordner `Laird_BT_Vela-IF820-DevKit`) per Merge-Commit zusammengefuehrt, Reihenfolge: zuerst
`Integrate-Joachim-SW` (5.L2: Joachims 5.60, Mainboard V2, Via-2-Radarempfaenger), dann `DevelopLightSensor`
(5.s1: VEML7700 steuert die Anzeigehelligkeit). Beide Branches zweigten von 5.137 (`3e9cc1a`) ab.

**Konflikte:** nur `T_version` (neu "5.138", Kommentar beider Seiten erhalten), `project-status.md` (beide Seiten
haben nur angehaengt, alles behalten) und `sism.bin`/`sism.hex` (neu gebaut). `libtool.c` und `sictst.c` hat Git
automatisch zusammengefuehrt; inhaltlich geprueft: der Lichtsensor aendert `get_dimmung()` und `licht_test()`,
Joachim andere Funktionen (Transceiver, I2C-Digitalpotis, Testmenue); keine Ueberschneidung. I2C-Adressen getrennt
(VEML7700 0x10, IC32 0x5C). `sism.uvprojx` enthaelt `lightsens.c`.

**Build:** 0 Fehler, 0 Warnungen. `sism.bin` 175512 Byte, `sism.hex` stimmt mit `sism.bin` ueberein, Kopie in
`fw_5.138/`. Hinweis: `fromelf` konnte `sism.bin` beim ersten Lauf nicht schreiben (Datei im Konfliktzustand), nach
Loeschen neu erzeugt.

**Status:** Am Geraet noch nicht getestet. Nicht enthalten: ungespeicherte Aenderung an `project-status.md` im
Worktree `LightSensor` (nicht committet).

**Test 5.138 am Geraet (Board B 26SC9983, V2, 2026-11-13 ca. 09:30):** Mit `flash_xmodem.py` (COM3) geflasht, Neustart
meldet "Version 5.138", danach 10 s stromlos ueber das Relais.
- Infoseite: "Version 5.138, V2", Schnittstellen Bluetooth, USB, Modem/Email-LTE, GPS.
- BLE-smoke bestanden (Banner, PIN, Hauptmenue), Classic-smoke bestanden (Banner "Version 5.138", PIN).
- Lichtsensor (Testmenue 3->6): "Lichtsensor = VEML7700", 346,7-347,2 lx (Rohwert ~10320, Verstaerkung x2, Dimm 128),
  stabil.
- Via-2-Empfaenger: Strg+T im Hauptmenue misst 24175 MHz (5.L1: 24174 MHz).
- Nicht geprueft: `online-bt` (MQTT-Server trennt seit 2026-11-12 20:12 sofort, siehe Dauerlauf), laengere Laeufe.
- Auffaellig, nicht untersucht: Die Geraeteuhr steht auf 13.03.2026 (am 2026-11-12 noch 21.10.2026, "ungestellt").
Board B bleibt mit 5.138.

## Werkzeug radar_v2_test.py und Testlauf 5.138 auf Board B (2026-11-13)

Neues Testskript `Doku/tools/radar_v2_test.py` (Anleitung `Doku/tools/radar_v2_test_Anleitung.md`, Testfaelle
`Doku/Testplan_Radar_V2.md`) fuer die Radar-Empfaenger-Erkennung und die Integration Joachim 5.60. Bedient das Geraet
ueber RS232, schaltet die Versorgung ueber das Relais, ruft `flash_xmodem.py` und `bt_testlauf.py` auf. Profil `kurz`
ca. 2 min (loescht nichts), `lang` ca. 25 min (flasht `--bin` neu). Bericht `bericht.md` + `ergebnis.json` unter
`Doku/tools/Testreports/<Zeit>_radar_<profil>/`.

**Laeufe auf 26SC9983 (B), 5.138:** `kurz` bestanden (10:07). `lang` (10:09, 31 min) bis auf vier Pruefungen
bestanden, die das Skript selbst falsch bewertet hat (siehe unten); nach der Korrektur `lang --ohne flash,bt
--zyklen 0` (10:32) komplett bestanden. Ergebnisse:
- Erkennung Via-2 in allen Laeufen, passend zum I2C-Scan (IC32 auf 0x5C). Kein I17005 im Protokoll.
- HF-Frequenz: Strg+T 24175 MHz in 40 von 40 Messungen, Transceiver-Menue 24173 MHz.
- Transceiver aus (IC37 P1.4 HF_DIS Ausgang und Pegel = 1) nach Hochlauf, Firmware-Update ohne Stromzyklus
  (`FIRM_UP_RES`), Strg+T, Online-Messen, I2C-Test, Kennlinie und Neustart 3:15.
- Kennlinie IC32: 257 Stufen, 24156 -> 24269 MHz, steigt ohne Ruecksprung > 2 MHz; Wiper danach wieder 140.
- 11 Kaltstarts (5 s), Stromlos 0,1/0,5/1/10 s: danach immer Via-2 und 24174-24175 MHz.
- Firmware-Update ueber RS232: Sprache German, Seriennummer, HW "V2" unveraendert.
- 5.L2: "I2C Devices" ohne Baustein liefert jedes Mal F20002.
- Lichtsensor VEML7700 281-313 lx, Dimm 123-126. Bluetooth `reboot-check` bestanden.

**Beobachtung Firmware (kein Fehler, aber gut zu wissen):** Nur der Kaltstart gibt den Banner aus. Nach 0,1-1 s
stromlos startet das Geraet neu (IF820 meldet `[BT-Zustand] AUS ... BEREIT`), aber ohne Banner und ohne Protokoll-
eintrag "Eingeschaltet"; einmal stand "I31 Watchdog reset" im Protokoll. Gleiches nach dem Neustart 3:15 ("I7
Reboot"). Das Skript erkennt den Hochlauf deshalb auch an der Zeile `BEREIT (Hochlauf fertig`.

**Nicht automatisch pruefbar:** Board mit bisherigem Transceiver und Typwechsel (I17005), Deep Sleep (mit
angeschlossenem RS232 ist `RS232_LINK` gesetzt, das Geraet schlaeft nicht), Messung mit Doppler-Signal,
Verstaerkerabgleich. Verdacht aus dem Code, offen: Strg+T waehrend der Online-Messung schaltet den Transceiver danach
aus (`mainmenu()` behandelt STRT vor der Abfrage `!online`).
## Update 5.s2 (TEST, 2026-11-13, Branch `DevelopLightSensor`): Mainboard V1/V2 erkennen und speichern

**Anforderung (Anwender):** Die Firmware erkennt selbst, ob sie auf Mainboard V1 oder V2 laeuft, wie bei BT, LTE und
GPS: einmal pruefen und speichern, beim Hochfahren nur kurz pruefen, bei Abweichung komplett neu erkennen.
Hardware: V1 hat die Fotodiode und immer den bisherigen Transceiver; V2 hat den VEML7700 und laeuft mit dem
bisherigen Transceiver oder mit Via-2. Merkmal fuer die Mainboard-Version ist deshalb der Lichtsensor, der
Radar-Empfaenger bleibt eine eigene Erkennung (`fp.radar`, 5.L1).

**Umsetzung:**
- Speicherort: Im Parameterblock ist kein Fuellbyte mehr frei. `fp.radar` ist jetzt das Hardware-Byte: Bit 1:0
  Radar-Empfaenger wie bisher (`RADAR_TYP`, `IS_VIA2`), Bit 3:2 Mainboard (`BOARD_TYP`: 0 unbekannt, `BOARD_V1`,
  `BOARD_V2`, `IS_BOARD_V2`; hard.h). Layout unveraendert; bestehende Geraete haben Bit 3:2 = 0 und machen beim ersten
  Start den vollen Test. Alle Leser von `fp.radar` (i2cm.c, hard.c) maskieren jetzt.
- `board_detect()` (lightsens.c) laeuft in `InitI2C_Devices()` direkt nach der Radar-Erkennung, also nur beim
  Hochfahren (nicht nach Deep-Sleep- oder Update-Reset, dort gilt der gespeicherte Stand):
  - gespeichert V2 und Sensor quittiert einen Schreibzugriff -> fertig (ein I2C-Zugriff);
  - gespeichert V1 und auf 0x10 antwortet nichts -> fertig;
  - sonst voller Test: ALS_CONF (Shutdown) schreiben und zuruecklesen, bis zu 3 Versuche (`LS_DETECT_TRY`); nur
    wenn genau der geschriebene Wert zurueckkommt, gilt V2.
  - Wechsel gegenueber einem bekannten Stand -> Info **I17006** (Wert 1 = V1, 2 = V2), Sensorzustand (Verstaerkung,
    letzter Messwert) neu beginnen.
- `lightsens_present()` greift nicht mehr auf den I2C-Bus zu, sondern liest nur noch `IS_BOARD_V2` (vorher wurde nach
  jedem Deep-Sleep-Reset neu geprobt).
- Testmenue 3->6 zeigt zusaetzlich die Zeile `Mainboard = V1/V2/unbekannt`.

**Sensor fehlt oder defekt (Anwenderwunsch, gleicher Stand 5.s2):**
- **V2, VEML7700 antwortet nicht -> W17007.** Beim Hochfahren: gespeichert V2, aber der volle Test findet keinen
  Sensor. Das Mainboard ist mit seinem Parameter-Flash dasselbe geblieben, also ist der Sensor defekt; das Board bleibt
  V2 (Wert 1). Im Betrieb: 5 Messversuche in Folge ohne Antwort (`LS_ERR_MAX`, ca. 1 min; Wert 2). Danach
  Ersatzregelung (siehe unten). Antwortet der Sensor wieder, endet der Zustand. Testmenue 3->6 zeigt
  `VEML7700 DEFEKT (W17007)`.
- **V1 und V2, kein Signal ueber 48 Betriebsstunden -> W17008** (einmal je Episode, Wert 1 = V1, 2 = V2, 3 = unbekannt; nie 0, weil `puterror_dtc()` Wert 0
  stillschweigend verwirft). Kein Signal
  heisst: V1 Fotodiode A/D-Wert dauernd <= 2 oder >= 1020 (vorlaeufige Schwellen `LS_ADC_SIG_LO/HI`, am Geraet
  festzulegen), V2 Rohwert dauernd < 3 (ca. 0,1 lx) oder Anschlag bei x1/8. Eine Halle mit gleichbleibendem
  Kunstlicht loest nichts aus (konstanter Wert, aber kein Anschlag). Fehlalarm nur bei dauerhaft voelliger
  Dunkelheit - dort ist die Mindesthelligkeit ohnehin richtig. Zeitbasis `fp.hcount`, Frist beginnt nach jedem
  Kaltstart neu. Testmenue 3->6 zeigt `Signal vor N h`. Danach Ersatzregelung, bis wieder ein Signal kommt.
- **Entscheidungsbaum (Anwendervorgabe; erst 100 % fest, verworfen: blendet nachts):**
  1. Sensor geht -> nach dem Sensor regeln.
  2. Sensor geht nicht (W17007 oder W17008), Uhr gestellt -> nach Uhrzeit: 7:00-18:59 80 %, sonst 40 %
     (`LS_DIM_TAG/NACHT`, `LS_TAG_VON/BIS`, Ortszeit der Geraeteuhr).
  3. Sensor geht nicht, Uhr nicht gestellt -> dauerhaft 50 % (`LS_DIM_NOCLK`), **W17009** einmal je Einschalten.
  "Uhr gestellt" heisst: seit dem Kaltstart von Backend, GPS, Netz oder manuell gestellt (`g_timesrc`). Weil
  `g_timesrc` bei jedem Deep-Sleep-Reset auf "ungestellt" zurueckfaellt, merkt sich lightsens.c das im
  `__noinit`-RAM (`ls_clk`). Nach einem Stromausfall gilt die Uhr bis zum naechsten Abgleich als ungestellt (50 %),
  auch wenn die RTC weiterlief. Testmenue 3->6 zeigt `Regelung = Sensor / Ersatz nach Uhrzeit / Ersatz fest 50 %`.
  Nebenbefund (nicht geaendert): `g_timesrc`/`g_timesync_h` (rtc.c) gehen bei jedem Deep-Sleep-Reset verloren, damit
  greift auch der Quellen-Rang in `clock_set()` nach dem Aufwachen nicht mehr.

**Grenze:** Ein V2-Board, dessen VEML7700 schon beim allerersten Start (Stand unbekannt) defekt ist, wird als V1
erkannt und meldet erst nach 48 h W17008 (Wert 1). Die Kombination V1 + Via-2 wird nicht als Fehler gemeldet.
Testmenue und Messzyklus koennen gleichzeitig auf den Sensor zugreifen (wie in 5.s1).

**Status:** Build ohne Fehler/Warnungen (sism.bin 176560 Byte).

**Geraetetest (2026-11-13 ca. 10:40, Board 26SC9983 / B, V2):** Flashen + Stromzyklus 5 s: erster Start mit
gespeichertem Stand "unbekannt" (5.138 hatte Bit 3:2 = 0) -> voller Test erkennt V2, keine Meldung im Hochlauf.
Testmenue 3->6: `Mainboard = V2  Signal vor 0 h`, `Regelung = Sensor`, 309 lx (Verst. x1, Dimm 125). Zweiter
Stromzyklus 3 s: weiterhin V2, keine Meldung (schneller Weg). Nach Korrektur der Meldungswerte (siehe unten) neu
gebaut, geflasht, Stromzyklus: unveraendert V2/Sensor/310 lx.
- **A/D-Wert des Fotodioden-Eingangs auf V2 (ohne SFH213): 1021...1023**, also oberer Anschlag. Die alte Kennlinie
  liest das als "stockdunkel" (Dimm 2-3). **Folge fuer die Vergangenheit: V2-Boards mit Firmware bis 5.137 liefen
  dauerhaft mit ca. 1 % Anzeigehelligkeit.** `LS_ADC_SIG_HI` = 1020 passt dazu (V1 ohne Diode vermutlich ebenso).
- **Gefunden und behoben:** `puterror_dtc()` (sio.c) gibt bei Wert 0 nichts aus und protokolliert nichts. W17007 beim
  Hochfahren (Wert 0) und W17008 bei unbekanntem Mainboard (Wert 0) waeren verloren gegangen. Werte jetzt W17007
  1 = Hochlauf, 2 = Betrieb; W17008 1 = V1, 2 = V2, 3 = unbekannt.
- **Nicht geprueft** (am V2-Board ohne Eingriff nicht ausloesbar): W17007/W17008/W17009 und die Ersatzregelung,
  V1-Erkennung (kein V1-Board am Relais), Wechsel V2 -> V1. `radar_v2_test.py` (F3) liest die erweiterte
  Testmenue-Zeile weiter (Regex endet bei `Dimm`).

## Update 5.s3 (TEST, 2026-11-13, Branch `DevelopLightSensor`): Lichtsensor-Fehlerfall fest 30 %, ohne Uhrzeit

Anwendervorgabe: Es gibt nur zwei Faelle - **Lichtsensor geht** (Regelung nach dem Sensor) oder **Fehlerfall**
(V2 VEML7700 antwortet nicht W17007, oder V1/V2 48 h ohne Signal W17008) -> feste Helligkeit **30 %**
(`LS_DIM_FEHLER` in lightsens.h, "kann spaeter leicht geaendert werden"). Der Entscheidungsbaum aus 5.s2 (Uhrzeit:
tags 80 %, nachts 40 %; Uhr nicht gestellt fest 50 % mit W17009) ist verworfen und ausgebaut (`ls_clk`, `ls_noclk`,
`LS_DIM_TAG/NACHT/NOCLK`, `LS_TAG_VON/BIS`, rtc.h). W17009 im Katalog als veraltet markiert (nur 5.s2, nie
ausgeliefert, Nummer bleibt gesperrt). Testmenue 3->6: `Regelung = Sensor` bzw. `Fehlerfall, feste Helligkeit`.
Der Nebenbefund zu `g_timesrc` (geht bei jedem Deep-Sleep-Reset verloren, Update 5.s2) bleibt offen.
Am Geraet nicht erneut getestet (Fehlerfall am V2-Board ohne Eingriff nicht ausloesbar).

## Update 5.139 (TEST, 2026-11-13): Flash-Parameter-Absicherung

Anlass: Review der Flash-Parameter-Aenderungen aus 5.L1/5.L2/5.s1/5.s2 (Joachim-Integration + Lichtsensor) im
Vergleich mit 5.55 (`C:\viaTraffic\GitHub\Projects\sism555`). Aufbau und Groesse von `fp` sind unveraendert
(`sizeof(flashparameter)` bleibt 2048 Byte = `PARA_LEN`), nur das alte Fuellbyte `fuellbyte1` ist seit 5.L1 als
`fp.radar` belegt - das war schon vorher so dokumentiert und bestaetigt sich. Zwei Nebenwirkungen gefunden und
behoben:

**1. `fp.sprache`: LANGUAGE/OEM-Bits entfernt.** 5.L1 (Joachim 5.60) hatte `fp.sprache` um Sprachpaket (`LANGUAGE`,
Bits 6:4) und OEM (Bits 3:2) erweitert, geschrieben in `werkparameter()` (flash.c) und nach jedem Firmware-Update
(main.c). Diese Bits wurden nirgends gelesen - reiner Schreibwert. Problem: Aeltere Firmware (5.55, auch noch
5.137) nutzt `fp.sprache` **ungemaskt** als Index in `T_spritm[]`/`T_ja[]`/`T_nein[]`
(`sicom.c`/`sio.c`). Ein Geraet, das mit 5.L1-5.138 lief und dann auf eine aeltere Version zurueckgeflasht wird,
haette dort einen Wert >2 stehen - Zugriff ausserhalb der Sprachtabellen (fehlerhafte Sprachauswahl, in `sio.c`
betrifft das auch die Ja/Nein-Abfrage). Fix: Die Bits nicht mehr schreiben, `fp.sprache` traegt wieder nur den
Sprachindex (0-2). Der bestehende Fix in main (`fp.sprache&0x03` in `sicom.c`/`sio.c`, 5.L1) bleibt als
Sicherheitsnetz, falls ein Geraet die alten Bits noch gesetzt hat. **Nicht reparierbar: Geraete, die zwischen
5.L1 und jetzt bereits auf eine Firmware vor diesem Fix zurueckgeflasht wurden** - das muesste am Geraet durch
einmalige Neuwahl der Sprache im Menue behoben werden.

**2. `fp.autotime_off`: nie initialisiert.** Das Feld (seit 5.16-5.29 Teil der Struktur, vorher Fuellbyte) wurde in
`werkparameter()` nie explizit gesetzt - neue UND bestehende Geraete behalten dort den Zufallswert, den das
RAM beim allerersten Werksstart zufaellig hatte (`fp` ist `__noinit`). `rtc.c:280` prueft nur `==1`, das
Risiko war klein (1/256), aber real: traf der Zufallswert zufaellig auf 1, lief die automatische Zeitumstellung
unbemerkt nicht. Fix: `werkparameter()` setzt `fp.autotime_off=0` (ein) explizit; zusaetzlich normalisiert der
Firmware-Update-Zweig in `main.c` (laeuft einmalig nach jedem Update, `fp` ist zu diesem Zeitpunkt schon aus dem
Flash geladen) einen etwaigen Altwert >1 auf 0 - trifft genau die Geraete, die das Feld noch nie gesetzt
bekommen haben.

**3. Compile-Zeit-Pruefung gegen unbemerktes Verschieben.** Die bestehende Laufzeitpruefung in `InitParameter()`
(flash.c: `sizeof(fp)>PARA_LEN`) erkennt nur ein Wachsen der Struktur. Wird sie durch ein entferntes/verkleinertes
Feld kleiner, verschieben sich alle Felder danach im Flash lautlos, ohne dass irgendeine Pruefung anschlaegt. Neu
in `hard.h` direkt nach der Struktur: `typedef char fp_layout_frozen_check[(sizeof(flashparameter)==2048) ? 1 :
-1];` - Baubruch, falls sich die Groesse aendert (gewollt; bei einer bewusst gewuenschten Groessenaenderung den
Wert 2048 mit anpassen). 2048 Byte mit dem aktuellen Build bestaetigt (`Listings/sism.map`, Symbol `fp`, Data 2048).

**Nicht angefasst:** Die freien Bits 7:4 in `fp.radar` (Bits 3:2 reserviert fuer den Mainboard-Typ aus 5.s2, noch
nicht in `main` gemergt) bleiben frei. Eine erneute Nutzung dieses Bytes fuer Diagnosezwecke (OEM/Sprachpaket o.ae.)
sollte, falls spaeter gebraucht, bewusst und mit eigenem Versionshinweis erfolgen, nicht durch stille
Wiederverwendung eines "freien" Bytes wie beim jetzt entfernten Fall.

**Build:** 0 Fehler, 0 Warnungen. `sism.bin` 175520 Byte. Noch nicht am Geraet getestet.

## Update 5.140 (TEST, 2026-11-13): fp.sprache-Rueckbau aus 5.139 rueckgaengig gemacht

**Anwenderentscheidung:** Punkt 1 aus Update 5.139 (Entfernen der LANGUAGE/OEM-Bits aus `fp.sprache`) wird
zurueckgenommen. Die Bits bleiben bewusst erhalten - sie zeigen, welche Sprachpaket-/OEM-Variante der
Update-Datei auf ein Geraet gehoert, und das ist wichtiger als die Abwaertskompatibilitaet beim
Zurueckflashen. `werkparameter()` (flash.c) und der Firmware-Update-Zweig in `main.c` schreiben wieder
`(LANGUAGE<<4)|(OEM<<2)|Sprachindex` wie vor 5.139.

**Bewusst akzeptierte Einschraenkung:** Ein Geraet, das mit 5.L1-5.138/5.140 lief und danach auf eine
Firmware vor 5.L1 (z. B. 5.55, 5.137) zurueckgeflasht wird, hat in `fp.sprache` einen Wert >2 stehen - diese
aelteren Firmwares lesen das Byte ungemaskt als Index (`T_spritm[]`/`T_ja[]`/`T_nein[]` in `sicom.c`/`sio.c`).
Abhilfe am Geraet: Sprache im Menue einmal neu waehlen, danach ist der Wert wieder gueltig (0-2). Nicht
geplant, dies per Firmware zu automatisieren, da gerade die Variantenkennung erhalten bleiben soll.

Die anderen beiden Punkte aus 5.139 (`fp.autotime_off`-Initialisierung, Compile-Zeit-Pruefung
`sizeof(flashparameter)==2048`) bleiben unveraendert bestehen.

**Build:** 0 Fehler, 0 Warnungen. Noch nicht am Geraet getestet.

## Update 5.141 (TEST, 2026-11-13): Zusammenfuehrung main 5.140 + DevelopLightSensor 5.s3

`main` (5.139/5.140: Flash-Parameter-Absicherung, `fp.sprache`, `fp.autotime_off`, Compile-Zeit-Pruefung
`sizeof(flashparameter)==2048`) in `DevelopLightSensor` gemergt, danach `main` per Fast-Forward nachgezogen.
Konflikte nur in `T_version` (neu 5.141, Kommentare beider Seiten erhalten), `project-status.md` (beide Seiten
angehaengt, alles behalten) und `sism.bin`/`sism.hex` (neu gebaut). Inhaltlich keine Ueberschneidung: 5.139/5.140
aendern `werkparameter()`, `main.c` (Firmware-Update-Zweig) und `hard.h` (Layout-Pruefung); 5.s2/5.s3 nutzen
`fp.radar` Bit 3:2 ohne Layout-Aenderung, die Layout-Pruefung (2048 Byte) besteht. Lichtsteuerung siehe
`Doku/lightcontrol.md`. Am Geraet noch nicht getestet.

## Kurztest 5.141 auf Board B (26SC9983, 2026-11-13 13:13)

5.141 per `flash_xmodem.py` geflasht, danach `radar_v2_test.py --profil kurz` (Bericht
`Doku/tools/Testreports/2026-11-13_13-13-44_radar_kurz/`). 14 von 15 Pruefungen bestanden: Via-2 erkannt, passend zum
I2C-Scan; Kaltstart; Transceiver nach jedem Ablauf aus; F20002 bei fehlendem Baustein; Lichtsensor 965 lx, Dimm 149;
kein I17005, keine unerwarteten F/W-Codes. Die neue Belegung von `fp.radar` (Bit 3:2 Mainboard-Version) stoert die
Typ-Erkennung nicht.

**B1 (Frequenz wiederholbar) nicht bestanden:** 9 x 24176 MHz, 1 x 24173 MHz, Streuung 3 MHz bei erlaubten 2 MHz.
Nachmessung 30 x Strg+T: 29 x 24176, 1 x 24174. Alle Werte im Band 24150-24200 MHz. Mit 5.138 am Vormittag waren es
40 x 24175 (Raum damals ca. 300 lx, jetzt 965 lx - Geraet vermutlich waermer). Einzelne Messungen 2-3 MHz zu tief;
Ursache offen (Einschwingen nach `transceiver(ein)`, `hf_measurement()` wartet nur 2 ms; Joachims Kennlinie verwirft
deshalb die ersten Messungen). Kein Hinweis auf einen Fehler aus der Zusammenfuehrung.
## Update 5.142 (TEST, 2026-11-13): Via-2 Frequenzkanal, Abgleich, Nachfuehrung, RE/-Zeit

**Anlass:** Mail des HW-Kollegen ("unabdingbar"): Transceiver-Abgleich auf die Centerfrequenz mit Frequenzmessung,
Nachfuehrung 2 min nach dem Einschalten und dann alle 15 min, RE/-Zeit (Uebersteuerungsreduzierung) 15 ms, Messzeit
pruefen. Anwenderentscheidung: verschiedene Mittenfrequenzen je Geraet gegen gegenseitige Stoerung, 10 Kanaele im
Abstand 5 MHz (24155...24200 MHz). Beschreibung: `Doku/HF_Kanal_Nachfuehrung.md`.

**Umsetzung:**
- Neues Modul `hftrack.c/.h`: Kanal (`fp.hfkanal`, 0 = letzte Ziffer der Seriennummer), Messpunkt = Median aus 7
  `mess_hf()`-Messungen, Werksabgleich per Bisektion ueber IC32 (non-volatile, `fp.TxF`, I17011), Nachfuehrung im
  Messzyklus (`hf_track_poll()` vor `measure(1)`, RTC-Faelligkeit, `__noinit`-Zustand), Totband +/-1,5 MHz, Steigung per
  Probeschritt gelernt, nie ausserhalb 24150...24200 MHz, W17010 bei Fehlern.
- RE/-Zeit: `transceiver_via2()` wartet `re_time()` (Standard 15 ms, bei `fp.vmm` < 5 km/h 25 ms, `fp.re_ms` einstellbar)
  statt DPWR+t_amp_en (30/40 ms). `t_mess_max` und die dynamische Messzeitueberwachung in `measure()` nutzen beide
  `t_on_delay()`. Bisheriger Transceiver: `t_amp_en` einheitlich 20 ms (Menue setzte bisher 10 ms bis zum Neustart).
- `set_measure_constants()`: bei Via-2 die zuletzt gemessene Frequenz statt `fp.TxF`.
- `mess_hf()`: Zeitlimit ueber `mstimer` statt `msdelay` (das benutzt auch gsmio.c im GSM-Thread).
- Via-2-Transceivermenue: Statuszeilen (Kanal, Frequenz, Stufe, RE/-Zeit, max. Messzeit), neue Punkte 5 Abgleich,
  6 Kanal, 7 RE/-Zeit, 8 Nachfuehrung sofort. `set_single_dpp()`: progressive Schritte 1...16 bei gehaltener Taste.
- `fp.fill2[6]` -> `hfkanal`, `re_ms`, `fill2[4]` (Layout 2048 unveraendert, mit Sitzung "Flash-Parameter Handling"
  abgestimmt). Neue Codes W17010, I17011 (dtc_codes.h, dtc_text.h, Diagnose-Codes.csv).

**Test auf Board B (26SC9983, V2, Via-2):**
- Kennlinie IC32 aufgenommen: steigend, nichtlinear (Stufe 0 = 24157, 128 = 24171, 192 = 24191, 256 = 24270 MHz).
- Erster Abgleich gescheitert (Stufe 63, -8,3 MHz): nach Potispruengen schwingt die Frequenz langsam ein, 5 ms Wartezeit
  reichten nicht. Behoben: messen bis zwei Messpunkte <= 0,3 MHz auseinander (2...8 Messpunkte). Danach Abgleich auf
  Kanal 4 (24170): Stufe 126, 24169,9 MHz, I17011.
- Nachfuehrung von Hand (Kanal 5 fest, -5,4 MHz): Probeschritt +8, Korrektur +12 Stufen, -0,3 MHz.
- Automatisch: Kanal automatisch, Stromzyklus (+3,9 MHz bei Stufe 146), 167 s Online-Messen -> Stufe 122, -1,5 MHz.
- Kanal-Parameter ueberlebt den Stromzyklus (Sicherung beim Abschalten).
- BLE-smoke und Classic-smoke bestanden.
- Board B steht auf 5.142, Kanal automatisch (4), Stufe 122.

**Offen:** RE/-Zeit am Oszilloskop und Messzeitverlaengerung mit Fahrzeugen pruefen (HW-Kollege); Annahme RE/ =
IC37 P0.7 (`AMP_BW`). Kennlinie/Einschwingzeit an weiteren Via-2-Modulen. Optionale Mail-Punkte (EN/-RS232,
CS-A-Funk auf P1[15], RS232-2) nicht umgesetzt. Hinweis: `dtc_text.h` fehlen die Texte zu 17006-17008 (nicht von 5.142).

## radar_v2_test.py fuer 5.142/5.143 und Kurztest 5.143 auf Board B (2026-11-13 14:13)

**Skript angepasst:** Via-2-Transceivermenue ab 5.142 (9 Punkte, Statuszeilen `Kanal n (...), Ziel x MHz` und
`Frequenz x MHz`); das Menue wird immer mit `R` verlassen (bei 5.142 war `5` "Abgleich auf Kanal"). B2 prueft
Menue-Frequenz = Ziel +/- 1,5 MHz (Totband), B1 den Median von Strg+T = Ziel +/- 2,5 MHz (Totband + Abschneiden auf
ganze MHz) und erlaubt einzelne Ausreisser bis 3 MHz (hoechstens 10 %). Aeltere Firmware ohne Kanal: nur Band.
Beim Lesen von 5.142 gefunden und in 5.143 von der IF820-Sitzung behoben: "9 zurueck" verliess das Via-2-Menue
nicht, `5` (Abgleich) dagegen schon.

**Kurztest 5.143** (`Testreports/2026-11-13_14-13-22_radar_kurz/`): 14 von 15 bestanden. Kanal 4 automatisch, Ziel
24170,0 MHz, Stufe 127; Menue 24169,2 / 24169,5 MHz (im Totband); Transceiver nach jedem Ablauf aus; kein I17005,
keine unerwarteten Codes; Lichtsensor ca. 1030 lx, Dimm 150.

**B1 nicht bestanden - Befund:** Strg+T misst 10 von 10 x 24173 MHz, also ca. 3,5 MHz ueber der Menue-Messung
(Median nach Einschwingen, `hf_info()`). Kein Ausreisser, sondern ein fester Abstand zwischen zwei Messwegen; schon
mit 5.138-5.141 Menue 24173 / Strg+T 24175. Ursache (geklaert mit 5.144, siehe unten): `hf_measurement()` misst 2 ms nach
`transceiver(ein)`, die Frequenz liegt da noch hoeher. Das Abschneiden auf ganze MHz war es nicht (wuerde nach
unten verschieben). An die IF820-Sitzung gemeldet
(Vorschlag: Strg+T ueber denselben Weg wie `hf_info()` messen). Kriterium bewusst nicht gelockert.
## Update 5.143 (TEST, 2026-11-13): Via-2-Transceivermenue "zurueck" korrigiert

**Symptom (gemeldet von der Joachim-Sitzung beim Anpassen von radar_v2_test.py):** In 5.142 verliess "9 zurueck" das
Via-2-Transceivermenue nicht (Menue kam nur erneut), "5" (Abgleich auf Kanal) verliess es nach dem Abgleich.
**Ursache:** Die Menueschleife in `transmenu()` (sicom.c) endete weiter bei `'5'` (altes Menue mit 4 Punkten), 5.142 hat
das Menue auf 8 Punkte erweitert, `putmenu(T_tmenu2,'9')`. **Fix:** Abbruch bei `'9'`.
**Test Board B:** 5.143 geflasht; "9" fuehrt zurueck ins Werksmenue, nach "5" (Abgleich Stufe 127, 24169,9 MHz) bleibt das
Geraet im Transceivermenue.

**Kurztest 5.144** (`Testreports/2026-11-13_14-17-55_radar_kurz/`): 15 von 15 bestanden. Strg+T misst jetzt ueber
`hf_measure_khz()` (eingeschwungen, Median, gerundet): 10 x 24169-24170 MHz, Median 24170 bei Ziel 24170,0; Menue
24169,5 / 24169,2 MHz. Der Abstand zwischen den Messwegen ist damit weg.
## Update 5.144 (TEST, 2026-11-13): Strg+T misst wie Menue und Nachfuehrung

**Symptom (Joachim-Sitzung, radar_v2_test kurz auf 5.143):** Strg+T zeigte reproduzierbar ca. 3,5 MHz mehr als das
Transceivermenue (24173 gegen 24169,5 MHz bei Ziel 24170), keine Einzelausreisser.
**Ursache:** `hf_measurement()` mass 2 ms nach dem Einschalten mit einer Einzelmessung. Direkt nach dem Einschalten
liegt die Frequenz hoeher; Fahrzeugmessung und Nachfuehrung messen erst nach DPWR bzw. der RE/-Zeit. (Abschneiden
in `HF_const/result` scheidet aus, es verschiebt nach unten.)
**Fix:** `hf_measurement()` nutzt `hf_measure_khz()` (DPWR, Leermessung, Median aus 7). Ausgabe weiter in ganzen MHz,
jetzt gerundet.
**Test Board B:** 5.143 Strg+T 10x: 24171-24173, Menue 24169,2 MHz. 5.144 Strg+T 10x: 24169-24170, Menue 24169,2 MHz.

## Update 5.145 (TEST, 2026-11-13): Review-Paket A (Datenverlust verhindern)

Umsetzung der Befunde 1.1, 1.2, 4.1, 4.2 aus `Doku/fable_review_2026-11-11.md`:
- **1.1 Thread-Stacks** (measure.c): USB_HostService und GSM_Registration 256 -> 512 Byte, MQTT_Connect 512 -> 768.
  GSM_Registration brauchte laut Aufrufgraph 248 von 256 Byte. Die Stacks liegen im festen RTX-Bereich `OS_PRIVSTKSIZE`
  (3072 Byte), belegt jetzt 1792: RAM-Aufteilung unveraendert, kein Werksreset noetig.
- **1.2 I2C-Puffer** (i2cm.c): `write_i2c_dev()`/`read_i2cdev()` mit lokalem 4-Byte-Puffer statt `flbuf`. `flbuf` traegt
  auch die Adressbytes der Flash-Kommandos; ein Threadwechsel zwischen `flash_adress()` und dem Senden konnte ein
  Flash-Kommando mit fremder Adresse ausloesen. Alle Aufrufer lesen hoechstens 3 Byte. Offen: gleichzeitiger Zugriff
  zweier Threads auf den I2C-Bus selbst.
- **4.2 Parameter ohne externes Flash** (flash.c `InitParameter()`): bisher blieb `fp` (`__noinit`) unbestimmt und wurde
  als Sicherungskopie in den LPC geschrieben. Jetzt: Kopie aus dem LPC laden, bei ungueltiger Kennung Werkparameter;
  eine unveraenderte Kopie wird nicht zurueckgeschrieben.
- **4.1 Datenmail** (gsmio.c `sendmail()`): Zustand 33 wurde auch beim Verbindungstest und ohne Empfaenger erreicht und
  loeschte die Messdaten. Jetzt `no_mail` (1 = Verbindungstest: nichts anfassen; 2 = kein Empfaenger: Auftraege
  erledigen, Daten behalten). Adresse gilt als gesetzt, wenn das erste Zeichen druckbar ist (bisher `isalpha()`).

**Test Board B (26SC9983):** Update 5.144 -> 5.145 ueber XMODEM. Infoseite, Einstellungen, Kanal/Poti und eine von
Hand gesetzte RE/-Zeit (20 ms) blieben erhalten (danach wieder automatisch). BLE-smoke, Classic-smoke bestanden,
`online-bt` BLE 1/1 und Classic 1/1 (online nach 48 s; MQTT haelt wieder). Nicht am Geraet pruefbar: 4.1 (kein
SMTP-Server eingerichtet) und 4.2 (Flash nicht abklemmbar), nur am Code geprueft. "Zeitquelle: ungestellt" nach dem
Update ist alt (`g_timesrc` wird bei jedem Neustart zurueckgesetzt), Uhr laeuft richtig.

## Update 5.146 (TEST, 2026-11-13): Review 2.4 - IF820 nach verpasster Erkennung im Minutentakt neu suchen

**Symptom (Review, passt zu "1x Modul stumm nach 0,5 s stromlos", Testlauf 2026-11-02):** Antwortete das IF820 beim
Einschalten nicht, setzte `main.c` `fp.btmodem=0`, `init_bluetooth()` probierte danach Laird/RN4678 (AT&F1, $$$, SF,1 an das
IF820), F11010, BT aus bis zum naechsten Stromzyklus; beim Sichern stand "kein BT-Modul" im Flash.
**Fix:**
- `init_bluetooth()`: war ein IF820 eingetragen und wird keins gefunden -> Eintrag behalten, `interfaces` ohne `BT_LINK`,
  kein Laird/RN4678-Rueckfall, W11020.
- `main.c`: `fp.btmodem` nicht mehr vorab loeschen; BT gilt nur bei erfolgreicher Erkennung als vorhanden.
- `bt_redetect_minute()` (btio.c, Minutentakt in measure.c, nur ohne aktiven Thread und ohne UART1-Belegung durch
  GSM/MQTT/BT): IF820 eingetragen, aber nicht in `interfaces` -> `test_BT()`; Erfolg -> `BT_LINK`, I11021 (Wert =
  Versuche). Zustand steht in `interfaces` (`__noinit`), uebersteht den Deep-Sleep-Reset.
- Neue Codes W11020, I11021; `dtc_text.h` jetzt mit `tools/gen_dtc.py` aus der CSV erzeugt (enthaelt damit auch
  17006-17009).
- Testschalter `BT_TEST_LATE` (btio.h, Auslieferung 0): laesst die erste Erkennung beim Hochlauf ausfallen.
**Test Board B:** Testbuild (`BT_TEST_LATE 1`) nach Stromzyklus: "detection skipped", "-> IF820 kept, retry every
minute", W11020, keine Laird/RN4678-Befehle; nach dem ersten Minutentakt I11021 (1 Versuch), danach BLE-smoke bestanden.
Auslieferungsbuild (`BT_TEST_LATE 0`) nach Stromzyklus: BLE-smoke und Classic-smoke bestanden.

## Update 5.147 (TEST, 2026-11-13): Review 2.2 - verschlucktes BT-Verbinden/-Trennen

**Symptom (Review):** `clear_comchange()` verwirft nach dem Ein-/Ausschalten von GSM/GPS die Stoerflanke am Schnittstellen-
Interrupt. Fiel ein echtes BT-Verbinden/-Trennen in dasselbe Fenster, war es weg: Trennen verloren -> `putb()` wartet auf
CTS, RS232 traege bis BT_TIMEOUT (6 min); Verbinden verloren -> kein Banner/PIN, kein Timeout raeumt auf.
**Fix:**
- `clear_comchange()` (libtool.c): weicht der gelesene CYSPP-Zustand vom Software-Zustand (`connect&BT_LINK`) ab oder hat
  sich RS232 geaendert, `thread_comchange=1` statt verwerfen. War es nur die Stoerflanke, findet `communication_change()`
  beim erneuten Lesen keinen Unterschied.
- Sicherheitsnetz im Minutentakt (measure.c): bei IF820, versorgtem Modul und ohne aktiven Thread CYSPP gegen
  `connect&BT_LINK` vergleichen, bei Abweichung `thread_comchange=1`.
**Test Board B:** BLE-smoke, Classic-smoke; `gsm-mux` 2/2 (BLE waehrend offenem Modem-Terminal wie seit 2026-11-04
erwartet ohne PIN-Prompt, danach BLE 2/2 und Classic; Schritt #02 einmal "Modem antwortet nicht", bekannt);
`online-bt` BLE 1/1, Classic 1/1 (online nach 118 s). Das Verlieren selbst ist nicht deterministisch provozierbar.

## Update 5.148 (TEST, 2026-11-13): IF820 ohne Antwort -> nach 10 min volle BT-Erkennung

**Anlass (Anwenderfrage zu 5.146):** Mit 5.146 bleibt ein eingetragenes IF820 erhalten und es gibt keine Laird/RN4678-Suche
mehr. Ein getauschtes, aelteres Modul wuerde so nicht selbststaendig erkannt (nur per Werksinitialisierung oder
"Bluetooth deinstallieren"). `fp.btmodem` liegt im geraetebezogenen Teil des Parameterblocks (nicht im Upload-Bereich) und
wird nur durch eine erfolgreiche Erkennung auf IF820 gesetzt; praktisch betrifft das nur einen Modultausch.
**Umsetzung (`bt_redetect_minute()`, btio.c):** Minute 1-9 `/PING` ans IF820 (I11021 bei Erfolg). Antwortet es nach
10 Minuten noch nicht, einmal `init_bluetooth()` mit `fp.btmodem=0` (IF820 auf allen Baudraten, dann Laird/RN4678).
Gefunden -> eintragen, `BT_LINK`, I11022 mit Modultyp. Nichts gefunden -> IF820 behalten, I11022 ohne Wert, danach
Abfrage alle 15 min. Zustand im `__noinit`-RAM mit Kennung (Deep-Sleep-Reset), beim Einschalten `bt_redetect_init()`
(main.c). Testschalter `BT_TEST_LATE` 2 = IF820 antwortet nie.
**Test Board B:** Testbuild (`BT_TEST_LATE 2`), Stromzyklus, 13 min Mitschnitt: W11020 beim Hochlauf, nach 10 min
"full detection", Laird/RN4678 nicht gefunden (I11016, I11017, F11010), I11022, IF820 bleibt eingetragen, RS232 antwortet.
Erster Lauf: I11022 fehlte (Wert 0 wird von `puterror_dtc()` verschluckt) -> Wert -1. Auslieferungsbuild nach
Stromzyklus: BLE-smoke und Classic-smoke bestanden. Nicht pruefbar ohne Board mit Laird/RN4678: der Fall "altes Modul
gefunden" (dieselbe Erkennung wie bei neuen Boards).

## Update 5.149 (TEST, 2026-11-13): Review 2.1 - laufende BT-Sitzung wird nicht mehr stumm

**Symptom (Review):** `uart1_release(MUX_BT)` loeschte bei IF820 immer `connect&UART1`. Diagnosefunktionen (Event-Sniff,
Modulbefehl, Transfertest) und BT-Menuefunktionen (Info, Name, PIN) geben am Ende so frei; lief dabei eine BT-Sitzung,
empfing sie weiter, sendete aber nichts mehr (eingefrorenes Menue bis zum Trennen).
**Fix:** `uart1_release()` (hard.c): IF820-Zweig kehrt bei `connect&BT_LINK` sofort zurueck (Owner MUX_BT und
UART1-Ausgabe bleiben). BT_TIMEOUT (measure.c) loescht `BT_LINK` jetzt vor der Freigabe. Alle anderen Stellen, die eine
Sitzung beenden, loeschen `BT_LINK` vorher bzw. geben gar nicht frei (geprueft).
**Test Board B:** Event-Sniff ueber RS232 gestartet, ueber Classic (COM16) verbunden, PIN, Sniff ablaufen lassen, dann "H"
ueber BT: 5.148 Sitzung **stumm**, 5.149 Sitzung **antwortet**. BLE-smoke, Classic-smoke, `bt-timeout` bestanden
(Trennung nach 382 s BLE bzw. 334 s Classic; 334 s liegt knapp unter dem Skriptfenster 360-420 s, vermutlich
angebrochene erste Minute des Minutentakts - beobachten).

## Langzeittest Wochenende 2026-11-13 bis 2026-11-16, Board B (26SC9983), Firmware 5.149

Steuerskript (Scratchpad `weekend.py`), 34 Runden zu ca. 2 h, je Runde: Frequenzstatus, `online-bt` (2x), 21 min
Online-Messen (HF-Nachfuehrung), Frequenzstatus, 45 min Downloads BLE/Classic, `interleave` 10, `power-sweep`
(0,1/0,5/1/2 s, Classic jede 2.), `gsm-mux`, jede 3. Runde `bt-timeout`.

| Test | Ergebnis |
|---|---|
| Downloads (Ymodem 505856 Byte) | 666 bestanden, 23 fehlgeschlagen - alle 23 in einem Block (Haenger, siehe unten) |
| `interleave` | 659/660 Zyklen (1x Windows konnte COM16 nicht oeffnen) |
| `power-sweep` | 594/594, W11020/I11021 nie noetig |
| `gsm-mux` | 68/68 (BLE bei offenem Modem-Terminal erwartungsgemaess ohne PIN) |
| HF Via-2 | 68 Messungen 24169,5-24170,6 MHz, Stufe immer 127, keine Nachregelung noetig (Labortemperatur) |
| `bt-timeout` | BLE immer im Fenster (360-417 s); Classic-Teil vom 20-min-Limit des Steuerskripts abgeschnitten (Skriptfehler) |
| `online-bt` | bis Sa 04:35 6/6 bestanden, danach nicht online |

**`online-bt` ab Samstag nicht online - keine Stoerung:** Zeitplanung des Modems Mo-Fr 08:00-18:00 (Cloud-
Konfiguration). Am Wochenende und heute vor 08:00 kein Verbindungsversuch, `device_setup.py --check --net` 07:43:
"NOT REGISTERED" bei korrekten Einstellungen. Um 08:03 online nach 69 s, `online-bt` BLE 1/1, Classic 1/1. Warum es
Freitag nach 18:00 und Samstag bis 04:35 trotzdem ging, ist nicht geklaert (MQTT-Debug und/oder Uhrzeit vor der
Netzzeit-Korrektur I17052 um 04:37).

**Protokoll:** 78x I31 Watchdog-Reset, alle in den `power-sweep`-Bloecken - erwartet (Spannungsausfall-ISR wartet in
einer Schleife, kehrt die Spannung nach 0,1-0,5 s zurueck, loest der Watchdog aus). 7x F18001 bei `gsm-mux`/`online-bt`.

**Befund (offen): Modul haengt nach BLE-Verbindungsverlust waehrend eines Downloads.** Fr 2026-11-13 18:00:39 verlor
der PC mitten im BLE-Download die Verbindung. Die Firmware merkte es nicht (CYSPP blieb LOW, keine `[BT-Zustand]`-Zeile),
Ymodem brach mit F13010 ab, nach 6 min BT_TIMEOUT (W11015, Modul "abgeschaltet"). Danach blieb das IF820 30 min
unsichtbar (BLE nicht gefunden, Classic-Port Timeout), erst der Stromzyklus des Steuerskripts half. Gleiches Bild wie
2026-11-10 auf B (11:37). Haeufigkeit ca. 1 in 690 Downloads. Vermutung (ungeprueft): das "Abschalten" bei BT_TIMEOUT
setzt nur den Pull an P1.16 um, seit 5.127 bleibt UART1 im Leerlauf aktiv - das Modul koennte ueber die Signalleitungen
versorgt bleiben und nie zuruecksetzen.

**Nachstelltest Fensterende (2026-11-16, Hinweis Anwender: 18:00 = Ende des Modemfensters):** Modem-Ausschaltzeit am
Geraet auf 08:37 gesetzt, MQTT-Debug an, Geraet online (PUBACK), BLE-Downloads 08:30-08:40. Beim BT-Verbinden sendet die
Firmware `/leave` und schaltet das Modem ab (BT-Vorrang, `MQTT_fast_disconnect(1)`); Download 5 lief ueber 08:37 und
bestand, das Fensterende bewirkte nichts (Modem war schon aus). Download 1 (direkt nach `/leave`) Timeout am Blockstart,
Download 4 ohne PIN-Prompt, weil die Firmware im Debugmodus gerade das Modem wieder einschaltete - beide ohne Haenger.
Danach BLE-smoke bestanden. **Ergebnis: Fensterende ist nicht der Ausloeser**, der Haenger trat nicht auf.
Vorfall beim Zuruecksetzen (Testskript): Tasten landeten bei offener BT-Sitzung im falschen Menue, Ausschaltzeit blieb
08:37 und Mittwoch wurde abgewaehlt - von Hand korrigiert und geprueft (Mo-Fr, 08:00-18:00, Debug aus).

## Update 5.150 (TEST, 2026-11-16): IF820 eingefroren - erkennen und mit echtem Stromzyklus zuruecksetzen

**Symptom (Langzeittest 2026-11-13 18:00, gleiches Bild 2026-11-10 11:37):** Mitten im BLE-Download riss die Verbindung ab,
die Firmware blieb auf DATEN (CYSPP LOW), Ymodem brach mit F13010 ab, nach 6 min BT_TIMEOUT (W11015). Danach kam das IF820
nie wieder (kein BOOT, 2026-11-10: CYSPP weiter LOW, kein `/PING`), erst ein echter Stromzyklus des Geraets half.
**Eingrenzung (2026-11-16):** Saubere Abbrueche (`--drop-after-blocks`, 3x) und echter Verbindungsverlust (PC-Bluetooth
aus, Anwender) loesen den Haenger nicht aus - die Firmware erkennt dann sofort "Linkverlust", CYSPP geht HIGH, Modul
bleibt sichtbar. Im Haengerfall war also das **Modul eingefroren** (vermutlich "lockup under heavy UART loading" der
Modul-FW 1.4.12.12, behoben in 1.4.18.18), nicht der PC weg. Das Fensterende des Modems (18:00) ist nicht der Ausloeser
(Nachstelltest, siehe Langzeittest-Kapitel). Im Normalfall bootet das Modul nach BT_TIMEOUT sauber (BOOT-Event), im
Haengerfall nicht - Verdacht: UART1 blieb waehrend T10 aus aktiv (TXD HIGH, seit 5.127) und hielt das eingefrorene Modul
ueber die Eingaenge halb versorgt.
**Fix:**
- `bt_power_cycle()` (btio.c): CYSPP Eingang, UART1 aus und MUX auf den unbenutzten Kanal (`Init_UART1(0)`, nur wenn GSM
  UART1 nicht haelt), T10 aus (P1.16 Pull-up), 10 s, ein, UART1 in den Leerlauf, `/PING` (bis 3x). Keine Antwort ->
  W11024 (1), zweiter Versuch 30 s, sonst W11024 (2) und `interfaces` ohne BT_LINK (Neuerkennung 5.146/5.148).
  BT_TIMEOUT (measure.c) nutzt das statt "P1.16 bis zum naechsten Minutentakt hochziehen".
- `bt_freeze_poll()` (btio.c, Hauptschleife): waehrend einer Sitzung (BT_LINK, Owner MUX_BT, Modul versorgt) CTS 10 s am
  Stueck HIGH -> eingefroren: Sitzung beenden wie BT_TIMEOUT (ohne `/DIS` an das tote Modul), W11023, `bt_power_cycle()`.
- Neue Codes W11023, W11024; Testschalter `BT_TEST_FREEZE` (btio.h, Auslieferung 0).
**Test Board B:** Testbuild (`BT_TEST_FREEZE 1`, Sitzung nach 30 s als eingefroren behandelt): W11023, Sitzung beendet,
Stromzyklus, danach BLE-smoke bestanden. Auslieferungsbuild: BLE/Classic-smoke; `bt-timeout` 3x, jeweils "Modul nach
Stromzyklus bereit" 13 s nach der Trennung, kein W11024; 20/20 BLE/Classic-Downloads ohne W11023. **Korrektur
2026-11-16 nachmittags:** diese 20 Downloads waren nur 5120 Byte gross (Messdatenspeicher nach dem Flashen fast leer) -
kein Nachweis unter Dauerlast. Der Langzeittest ab 14:53 schreibt vorher 50000 Messwerte (ca. 500 KB je Download).
**Offen:** Echtes Einfrieren nicht ausloesbar - Wirkung erst im naechsten Langzeittest belegbar. Eigentliche Ursache:
Modul-FW 1.4.18.18 (Flashzugang ueber DVK oder R124-Pad/RST noetig, Hardware-/Prozessfrage).

## Langzeittest 5.150 auf Board B (2026-11-16 14:53 bis 2026-11-17 07:00) - Einfrieren erkannt und selbst behoben

Steuerskript wie am Wochenende, Schwerpunkt Downloads (vorher 50000 Messwerte geschrieben, 505856 Byte je Download).
Erster Anlauf 12:41-14:52 verworfen: nur 5120-Byte-Downloads (Messdatenspeicher fast leer).

| Test | Ergebnis |
|---|---|
| Downloads BLE/Classic | 333 bestanden, 2 fehlgeschlagen (beide gehoeren zum Einfrieren unten) |
| `interleave` | 9/9 Bloecke |
| `power-sweep` | 4/4 |
| `gsm-mux` | 4/4 (BLE bei offenem Modem-Terminal erwartungsgemaess "unstable") |
| `online-bt` | 1/1 (nur einmal im Modemfenster) |
| `bt-timeout` | 2/2 |
| W11023 | genau einmal, echter Fall; kein Fehlalarm unter Last |

**Einfrieren um 20:39 - diesmal selbst aufgeloest:** 20:39:08 BLE-Download bricht bei 27 % ab ("Not connected"),
Modul eingefroren (CYSPP LOW). 20:39:32 F13010 (Ymodem-Abbruch). 20:40:21 **W11023**, Sitzung beendet, `bt_power_cycle()`.
20:40:34 "Modul nach Stromzyklus bereit" (13 s, kein W11024; Sitzungszaehler ctsDrop=553, lost_ms=28693 = das Einfrieren).
20:41:30 naechste BLE-Verbindung, Download bestanden, danach normal weiter. Am 2026-11-13 dauerte derselbe Fehler
30 min und brauchte einen Stromzyklus des Geraets. **Ergebnis:** 5.150 wirkt - das eingefrorene IF820 wird erkannt und
per Stromzyklus mit getrennten Leitungen zurueckgesetzt (Verdacht Rueckspeisung ueber UART1 damit bestaetigt).
Haeufigkeit diesmal 1 in ca. 335 Downloads. Ursache (Modul-FW 1.4.12.12) bleibt; Abhilfe Modul-FW 1.4.18.18.
Testskript-Schwaeche: Die Auffaelligkeiten-Suche liest nur die Testskript-Ausgabe, nicht den RS232-Mitschnitt (W11023
nur im Trace gefunden) - fuer den naechsten Lauf ergaenzen.

**Hardware-Vorschlag (2026-11-16, Anwender):** IF820-Reset statt Stromlos-Schalten auf Testboard 99SC9923 (A): R107 = 0 Ohm,
T10/R100/R108 raus, Draht PWR-EN/-BT (P1.16) -> RST (Pin 34), R124 10 kOhm Pull-up (im Schaltplan bestueckt, Doku sagte
"nicht bestueckt" - am Board pruefen). Optional LP_MODE (P12, Pin 30) an P2.4 (`V_TRB`, auf aktuellem Frontend NC) fuer
Sleep/Hibernate im Batteriebetrieb. Firmware 5.151: LOW-Puls auf P1.16 (Reset) vor dem bisherigen Ablauf - wirkt dann auf
umgebauten (Reset) und alten Boards (Stromlos) ohne Variantenerkennung. P1.16 und P2.4 als Open-Drain (Modul 3,0 V).

## Update 5.151 (2026-11-18) - IF820-Reset ueber RST (P1.16), getestet auf dem umgebauten Board 99SC9923

**Umbau A (99SC9923, Anwender):** T10 entfernt, Modul fest versorgt, PWR-EN/-BT (P1.16) direkt an IF820-RST (Pin 34),
R124 10 kOhm Pull-up. Mit 5.150 (P1.16 nur Pull-down/Pull-up, nie aktiv getrieben) laeuft das Board normal: BLE- und
Classic-smoke bestanden, boot-race 8/8. Der interne Pull-down des LPC zieht RST gegen R124 also nicht herunter. Einen
Reset loest 5.150 auf diesem Board aber nie aus (Pull-up statt Pull-down aendert nichts).

**5.151:** `bt_hw_reset()` (btio.c): CYSPP Eingang, P1.16 20 ms aktiv LOW, dann wieder Eingang (nie HIGH treiben, LPC 3,3 V
gegen Modul 3,0 V), bis 4 s auf das BOOT-Event warten (`bt_boot_seen`, gesetzt in `bt_sm_event()`), dann `/PING`.
Ohne BOOT -> FALSE: auf alten Boards (T10) haelt der LOW-Puls T10 nur ein, das Modul startet nicht neu -> keine
Bauarten-Erkennung noetig. Eingebunden:
- `bt_power_cycle()` (BT_TIMEOUT, W11023): zuerst Reset, bei Erfolg **I11025** (Wert = ms bis /PING), sonst wie 5.150
  Stromzyklus 10/30 s. Auf alten Boards kostet das 4 s Wartezeit mehr.
- `bt_redetect_minute()`: in der ersten Minute ohne Antwort einmal Reset.
- Testmenue 8->8 "IF820 Reset (RST, P1.16)" mit Zeitmessung (nur ohne BT-Verbindung).

**Test auf A (2026-11-18):**
| Test | Ergebnis |
|---|---|
| Einzelreset 8->8 | 21/21, BOOT nach 2515-2516 ms, /PING nach 2625-2655 ms |
| BLE-/Classic-smoke nach der Serie | bestanden |
| Prueflauf `BT_TEST_FREEZE` (Sitzung gilt nach 30 s als eingefroren) | W11023 -> BOOT -> I11025 nach **2624 ms** (5.150: 13 s per Stromzyklus); BLE-smoke danach bestanden |
| normale 5.151 danach | BLE- und Classic-smoke bestanden |

Beim ersten Freeze-Prueflauf fehlten die Zeilen nach W11023 im Mitschnitt von `ble_mainboard_test.py` (Geraet lief normal
weiter); im Wiederholungslauf mit eigenem RS232-Mitschnitt waren BOOT und I11025 da. Prueflauf-Firmware:
`fw_5.151_testfreeze/` (nicht ausliefern).

**Offen:** Gegenprobe auf einem nicht umgebauten Board (B: Reset ohne Wirkung, Rueckfall Stromzyklus); BT_TIMEOUT-Pfad
(6 min Leerlauf) auf A; RST-Pegel im Normalbetrieb am Oszilloskop (Pull-down gegen R124). Moegliche Erweiterung: Reset beim
Hochlauf nach LPC-Reset/Firmware-Update (Modul laeuft bisher einfach weiter), LP_MODE an P2.4.

**Gegenprobe 5.151 auf Board B (26SC9983, nicht umgebaut, T10) am 2026-11-18:** BLE- und Classic-smoke bestanden.
Testmenue 8->8 3x "Kein BOOT" (Puls ohne Wirkung, Modul lief weiter). Prueflauf `BT_TEST_FREEZE`: W11023 -> Reset ohne
BOOT -> Rueckfall Stromzyklus -> "Modul nach Stromzyklus bereit"; BLE-smoke danach bestanden. Normale 5.151 wieder
aufgespielt, BLE- und Classic-smoke bestanden. Damit ist belegt: dieselbe 5.151 laeuft auf beiden Bauarten.
Offen bleiben BT_TIMEOUT-Pfad auf A und RST-Pegel am Oszilloskop. Uhr von B stand nach dem Stromausfall auf 13.11.2026
("ungestellt"), wird ueber LTE im Modemfenster gestellt.

## Update 5.152 (TEST, 2026-11-24): Via-2 Mindestmesszeit nach RE/

**Anlass:** Mail HW-Kollege 2026-11-24 ("AW: Nachlaufzeit des Signals RE/ gegenueber EN/-MD-RF"). RE/ funktioniert, aber
die Messzeit (Zeit nach RE/ bis zum Ausschalten) betraegt ohne Fahrzeug nur ca. 15,6 ms. Gewuenscht: mindestens 8 Perioden
der kleinsten Messgeschwindigkeit, bei 5 km/h 36 ms. Die maximale Messzeit ist in Ordnung.

**Ursache:** Die dynamische Messzeitueberwachung in `measure()` (Anzahl Dopplerperioden gegen verstrichene Zeit) setzte
erst nach `t_on_delay()` ein - beim Via-2 die RE/-Zeit (15 ms). Weil `transceiver(2)` diese Zeit vor dem Messbeginn schon
abwartet, brach eine Messung ohne Detektion nach ca. 15 ms Messzeit ab.

**Fix:** Neue Funktion `mess_min_time()` (hftrack.c) ersetzt `t_on_delay()` in der Ueberwachung:
- fest eingestellt: `fp.mess_ms` 10-250 ms (neues Byte aus `fill2`, Struktur bleibt 2048 Byte, Werkinit setzt 0);
- automatisch (0 oder ungueltig): `MESS_MIN_PER` = 8 Perioden bei `fp.vmm` (5 km/h ca. 36 ms);
- bisheriger Transceiver: unveraendert `t_on_delay()`.
- Einstellbar im Via-2-Transceivermenue Punkt 7 ("RE/ Time, Min. Measuring Time"): zuerst RE/-Zeit, dann Mindestmesszeit,
  je 0 = automatisch. Die Statuszeile zeigt "min. Messzeit ... ms (fest/automatisch)".

**Offen:** am Geraet nicht geprueft. Messzeit am Oszilloskop durch den HW-Kollegen (EN/-MD-RF bzw. RE/ high bis
Transceiver aus). Die Fragen zu Vor-/Nachlaufzeit RE/ und EN-TX (Mail 2026-11-23) sind noch unbeantwortet und nicht umgesetzt.

**Geprueft auf Board B (26SC9983) am 2026-11-24:** 5.152 per XMODEM geflasht. Transceivermenue zeigt automatisch
"min. Messzeit 35 ms (automatisch)" (Kanal 4, 24170 MHz, kleinste Messgeschwindigkeit 5 km/h), Punkt 7 nimmt 30 ms an
-> "30 ms (fest)", B steht jetzt auf 30 ms. BLE- und Classic-smoke bestanden (Classic erst im dritten Lauf, die
Windows-Suche fand das Geraet zweimal nicht). Nach Stromzyklus ueber Relais 2 (Relais hing zuerst mit Write-Timeout, nach Ab-/Anstecken wieder ok):
Hochlauf sauber (BT BEREIT nach 30,8 s), Anzeige weiter "min. Messzeit 30 ms (fest)" - Wert bleibt im Flash.
Nicht geprueft: Messzeit am Oszilloskop.

## Update 5.153 (TEST, 2026-11-25): Via-2 RE/-Vorlauf und -Nachlauf (einstellbar)

**Anlass:** Mail HW-Kollege 2026-11-18: RE/ soll 1 ms vor EN/-MD-RF schalten (gemessen 5 ms) und 10 ms Nachlauf
gegenueber EN/-MD-RF haben (gemessen keiner). Anwenderwunsch 2026-11-25: als Parameter, im Menue einstellbar. Das
Zeitdiagramm (Rueckfrage 2026-11-23) steht noch aus; umgesetzt ist die woertliche Lesart der Mail:

- **Vorlauf** (Einschalten im Messbetrieb, `transceiver(2)`): zuerst RE/ LOW (AMP_BW 0), Verstaerkung minimal,
  Transceiver noch aus; nach dem Vorlauf EN/-MD-RF LOW (Transceiver ein); danach wie bisher RE/-Zeit, dann RE/ HIGH.
- **Nachlauf** (Ausschalten): zuerst EN/-MD-RF HIGH (Transceiver aus), RE/ bleibt HIGH; nach dem Nachlauf RE/ LOW
  (Ruhezustand). Nur wenn der Transceiver vorher eingeschaltet war (`via2_on`).
- Parameter `fp.re_vor` / `fp.re_nach` (zwei Fuellbytes, Struktur bleibt 2048 Byte): 0 = Standard (1 ms / 10 ms),
  1-50 ms fest, **99 = aus** (Verhalten bis 5.152). Werkinit setzt 0.
- Menue: Via-2-Transceivermenue Punkt 7 "RE/ Timing, Min. Measuring Time" fragt nacheinander RE/-Zeit, Vorlauf,
  Nachlauf, Mindestmesszeit ab. Statuszeile: "RE/-Vorlauf 1 ms, RE/-Nachlauf 10 ms, min. Messzeit ...".
- Der Messzyklus wird um Vorlauf + Nachlauf laenger (Standard 11 ms).

**Geprueft auf Board B (26SC9983):** geflasht, Menue und Statuszeile wie erwartet, Online messen 15 s ohne Haenger,
BLE-smoke bestanden. **Nicht geprueft:** Pegel und Zeiten am Oszilloskop (HW-Kollege); ob die Lesart "Nachlauf = RE/
bleibt nach dem Ausschalten HIGH" gemeint ist - sonst Ablauf anpassen.

## Update 5.154 (TEST, 2026-11-25): Transceivermenue - Enter behaelt den Wert

Anwenderwunsch: Im Via-2-Transceivermenue soll Enter ohne Eingabe den bisherigen Wert lassen und zur naechsten Abfrage
gehen. Bisher brach Punkt 7 (5.153) nach der ersten leeren Eingabe die weiteren Abfragen ab. Neu `get_keep()` (sicom.c):
zeigt den gespeicherten Wert in eckigen Klammern (`RE/ time ms (0 = auto 15/25) [0]=`), leere Eingabe oder Timeout
laesst ihn unveraendert. Gilt fuer Punkt 6 (Kanal) und alle vier Abfragen von Punkt 7.

Geprueft auf Board B: nur Enter -> alle Werte unveraendert; nur Nachlauf 12 -> Statuszeile "RE/-Nachlauf 12 ms", Rest
unveraendert; Nachlauf 0 -> wieder Standard 10 ms.

**Nachtrag 2026-11-25 (Anleitung fuer den HW-Kollegen):** Laut Code steht RE/ (AMP_BW, `fp.txrcon` Bit 7 = 0) zwischen
den Messungen schon auf LOW. Der Vorlauf ist an RE/ deshalb keine sichtbare Flanke, er verzoegert nur EN/-MD-RF um 1 ms
nach dem Einschaltbefehl. Offene Frage an ihn: soll RE/ in Ruhe HIGH sein, und ist der Nachlauf (RE/ bleibt nach dem
Ausschalten 10 ms HIGH) so gemeint. Anleitung mit Bedienung: `fw_5.154/Anleitung_RE_Timing.md` (nicht im Git).

## Update 5.155 (TEST, 2026-11-25, ZURUECKGEZOGEN): Schlafzaehler auf der Infoseite

Anlass: reparierte Platine 26SC9966 pruefen, "vor allem ob das Schlafen geht". Der Tiefschlaf (`DeepSleep()`, hard.c)
endet per Watchdog-Reset und ist ohne Strommessung von aussen nicht sichtbar. 5.155 zaehlt die Schlafphasen seit dem
Einschalten und zeigt sie auf der Infoseite (Hauptmenue 6): `Tiefschlaf seit Einschalten: N mal, zuletzt vor X s`
(bei `fp.pwm==0` nur normaler Schlaf, Text sagt das).

**Fehler:** Die drei Zaehler lagen als `__noinit`-Variablen in hard.c. Dort liegt auch `fp` (`__noinit`), und der
Linker hat `fp` dadurch von 0x2007C028 auf 0x2007C034 verschoben (ebenso `flashsize`, `pagepk` und weitere). Nach einem
Firmware-Update (`FIRM_UP_RES`) und nach dem Deep-Sleep-Reset benutzt die Firmware `fp` aus dem RAM weiter, ohne ihn
neu zu laden. Auf 26SC9966 nach dem BT-Update 5.154 -> 5.155: Menue italienisch, Betriebsstunden 83886301 h, keine
Seriennummer, Schnittstellen falsch; ein weiteres Update scheiterte (Flash-Geometrie verdreht). Gefaehrlich: beim
naechsten Abschalten schreibt `EINT0_IRQHandler()` (flash.c) `fp` ins externe Flash, beim Einschalten wird die
Parameterseite nach dem Laden geloescht (main.c) - die echten Werte stehen dann nur noch in der Sicherungskopie im
LPC-Flash (Sektor 7, `parameter_to_progmem()`, wird vom Firmware-Update nicht angefasst).

**Rettung 26SC9966:** Stromzyklus mit 5.155 -> Kennungen im externen Flash ungueltig -> Parameter aus der LPC-Kopie
(Seriennummer, Sprache, Betriebsstunden 11 h, Parametersatz stimmen). Mess-/Protokolldaten im externen Flash koennen
verloren sein. Danach 5.156 per RS232.

## Update 5.156 (TEST, 2026-11-25): Korrektur 5.155, Parameter-Pruefung nach Update/Sleep

- Schlafzaehler (`sleep_stat_reset()`, `sleep_stat_count()`, `sleep_stat()`) in **hftrack.c** statt hard.c.
  Geprueft per Map-Vergleich mit einem Build von 5.154 (Git-Stand 05faf92): alle `__noinit`-Adressen identisch,
  verschoben sind nur `rd_*` in btio.c (durch `rd_magic` abgesichert, starten frisch). Kommentar in hard.c: **keine
  neuen `__noinit`-Variablen in hard.c**.
- main.c: Nach `FIRM_UP_RES`/`SLEEP_RES` werden `fp.Kennung`/`fp.pKennung` geprueft. Ungueltig -> Hochlauf wie nach dem
  Einschalten (`reset_src=POR`, `i_reset=0`): Parameter aus externem Flash bzw. LPC-Kopie, Schnittstellen neu erkennen,
  Protokoll **F13001 Wert 2**. Dafuer `reset_src` (Kopie von RSID, normale Variable, nicht `__noinit`) statt RSID in
  main.c und `Init_Ports()`.
- Am Board: erste Fassung (Hochlauf wie Reboot) hat 5.155 -> 5.156 erkannt und die Parameter neu geladen, F13001 im
  Protokoll; die Schnittstellen kamen aber aus dem RAM ("nur Bluetooth"). Deshalb jetzt wie Einschalten. **Diese
  Endfassung ist am Board nicht mit ungueltigem fp ausgeloest worden** (nur normales Update + Stromzyklus: Parameter
  und Schnittstellen in Ordnung).

### Pruefung 26SC9966 (reparierte Platine, 2026-11-25)

- `bt_testlauf.py --profil kurz` (5.154): reboot-check, power-sweep, boot-race, gsm-mux bestanden. nightly: BT ok,
  aber kein Neustart um 3:15 - **Batteriespannung 11,40 V** (Testmenue 4) unter `LOWBATLIMIT` 11,5 V, dann laesst
  rtc.c den Neustart absichtlich aus. Gleiches Netzteil wie bei A/B/C (dort lief der Neustart). Spannung am Board noch
  mit Multimeter pruefen.
- online-bt mit SIM: online nach 95 s, BLE/Classic waehrend LTE 3/3 mit `/leave`; nach der 3. Sitzung in 18 min nicht
  wieder online (offen). bt-update: nicht aussagekraeftig (falscher Pfad bzw. 5.155) - mit 5.156 wiederholen.
- RTC ok, 4 MB Flash erkannt.
- Schlaf (RS232-Kabel ab, Zaehler ueber Classic gelesen): erst 0 - Mobilfunk-Zeitplan Mo-Fr 08-18 haelt MQTT online;
  Uhr auf 19:00 gestellt, weiter 0 - **GPS findet am Tisch keine Position** (`radiostatus`, Strg+F: GPS Pend=37), und
  `gps_pending` verhindert den Schlaf bis zum Abbruch nach 60 min (`GPS_MAX_LIM`).
- Danach schlaeft es: Zaehler 63 (12:34) -> 142 (12:37), etwa einmal je Messzyklus 1,5 s; um 15:07 5909. Wecken
  ueber BT Classic jedes Mal in 0,7-1,7 s, PIN und Menue ok. Strom nicht gemessen.
- **RS232 anstecken weckt das Geraet nicht:** IC54 meldet das Kabel (Bit 4, 5Fh statt 4Fh), die Firmware bleibt aber
  beim Schlafen und antwortet auf COM3 nicht. Ursache und Fix: Update 5.157.

## Update 5.157 (TEST, 2026-11-25): RS232 waehrend des Tiefschlafs anstecken weckt das Geraet

**Symptom (26SC9966, 5.156):** Kabel bei schlafendem Geraet angesteckt - COM3 stumm, Schlafzaehler steigt weiter
(5909). IC54 meldet das Terminal (Bit 4, 5Fh statt 4Fh), Strg+F ueber BT: `Connect` ohne UART0.

**Ursache:** Der Tiefschlaf endet mit dem Watchdog-Reset (`SLEEP_RES`). main.c liest dort `comstate=get_com_status()`
neu ein. Kam das Kabel waehrend des Schlafs, steht RS232_LINK schon in `comstate`; `communication_change()` erkennt
RS232 nur an der Aenderung `comstate_neu^comstate` und findet keine -> kein `connect|=UART0`, Geraet schlaeft weiter.
BT ist nicht betroffen (vergleicht CYSPP gegen `connect`). Wahrscheinlich seit jeher so, frueher nur nicht aufgefallen.

**Fix:** main.c nach dem Lesen: bei `SLEEP_RES`, IC54 gelesen, RS232_LINK gesetzt und `connect` ohne UART0 -> Bit in
`comstate` loeschen und `comchange=1`. Keine neuen `__noinit`-Variablen, noinit-Adressen wie 5.156.

**Am Board:** per `bt_testlauf.py --nur bt-update` (Classic) auf 26SC9966 eingespielt, bt-update bestanden, Version 5.157,
RS232 nach Einschalten ok. **Der Fix selbst ist am Geraet nicht nachgewiesen** (Kabel ab, schlafen lassen, Kabel an).
Uhr nach den Schlaftests wieder auf Ortszeit gestellt.

Nebenbefund: Im Tiefschlaf ueberbrueckt 26SC9966 5 s stromlos (Relais) ohne Neustart (Zaehler lief weiter); erst ein
laengerer Ausfall loeste den Einschalt-Reset aus. Fuer Stromzyklus-Tests bei schlafendem Geraet laenger abschalten.

## Update 5.u1 (TEST, 2026-11-25, Branch `usb-verbindung`): USB-Kabelanschluss robuster

Anlass: Viele Kunden haben Probleme mit dem USB-Kabelanschluss; mit aktivem Hub geht es, direkt am PC oder ueber einen
passiven Hub nicht zuverlaessig. Analyse von Schaltplan (24.11.2026), Datenblatt und Code: `Doku/USB_Analyse_2026-11.md`
(6 Hardware-, 7 Firmware-Befunde, Massnahmenliste, Pruefmatrix). Branch `usb-verbindung` (Worktree
`Projects/USB-Verbindung`, Basis 5.156), Versionen 5.u1, 5.u2 ...

Umgesetzt (Firmware-Punkte F1-F4 der Analyse):

- **F1 kein Tiefschlaf bei USB-Kabel** (measure.c): Ohne RS232, Anzeige und Messergebnis ging das Geraet ca. 250 ms nach
  dem Erkennen von VBUS in `DeepSleep()`. Das stoppt PLL0 und damit den 48-MHz-USB-Takt mitten in der Anmeldung; der
  Watchdog-Reset meldet das Geraet ab, danach von vorn. Ob es klappte, hing daran, wie schnell PC/Hub das Geraet
  einrichten. Am Pruefplatz nie aufgefallen, weil dort RS232 steckt (`connect` != 0). Jetzt kein Schlaf, solange
  `fp.usb` gesetzt ist und VBUS anliegt.
- **PCONP nach dem Aufwachen erhalten** (hard.c `DeepSleep()`): `SystemInit()` schrieb PCONP = 0x00C086CC, darin ist
  PCUSB aus; bei Aufwachen ohne Reset blieb USB tot. Jetzt wird PCONP vor dem Schlaf gemerkt und danach zurueckgeschrieben.
- **F2 VBUS entprellt** (USB_tools.c `usb_vbus_on()`): Sitzung endet erst nach 300 ms durchgehend LOW, nicht mehr beim
  ersten LOW-Abtastwert.
- **F3 neu anmelden**: Konfiguriert der PC nach 20 s nicht, `USBD_Disconnect`, 500 ms, `USBD_Connect` (Zaehler
  `usb_enum_retries`). 20 s, weil die erste Treibereinrichtung unter Windows einige Sekunden dauert.
- **F4 Deskriptor** (RTE/USB/USBD_Config_0.c, USB_tools.c `usb_serial_patch()`): Seriennummer eingeschaltet und gleich
  der Geraete-Seriennummer `fp.serno` (nur Buchstaben/Ziffern, sonst `_`; leer -> "0"). MDK-Middleware 6.2 kann die
  Seriennummer nicht zur Laufzeit setzen und legt die Strings konstant ins Flash; deshalb RAM-Kopie mit eingesetzter
  Nummer, `usbd0_desc.string_descriptor` zeigt darauf. Hersteller "viaTraffic", Produkt "VIASIS" (vorher
  "NXP"/"LPC USB VCom Port"), EP0 64 statt 16 Byte. VID/PID unveraendert (NXP 0x1FC9/0x80F7), eigene PID offen.

Build ohne Fehler/Warnungen. Map-Vergleich mit 5.156: alle 400 `non_init`-Symbole (u. a. `fp` 0x2007C028) gleich.
**Am Geraet noch nicht geprueft** (am Pruefplatz haengt kein Board per USB). Zu pruefen: Schnelltest aus der Analyse
(Geraet ohne RS232, Anzeige aus, direkt an den PC; vorher 5.156 als Gegenprobe), COM-Nummer bleibt an anderem Port
gleich, Firmware-Update ueber USB, USB-Stick (Host) unveraendert.

Hinweis: Mit gestecktem USB-Kabel schlaeft das Geraet jetzt nie (auch an einem reinen Ladegeraet ohne Datenhost).
Nicht umgesetzt (naechste Schritte): F5 DTR, F6 eigener USB-Zustand statt `USB_LINK` in `connect`, USB-Start
unabhaengig von der Hauptschleife; Hardware H1-H6 (Analyse Abschnitt 4).

## Update 5.u2 (TEST, 2026-11-25, Branch `usb-verbindung`): Neustart nach Firmware-Update ueber USB

**Symptom (Nachttest 26SC9966):** Nach einem Firmware-Update **ueber USB** startete das Geraet nicht neu: kein Banner
auf RS232, kein USB-Port, auch nach Minuten nicht. Nur ein Stromzyklus half (der erste Stromzyklus brachte teils einen
USB-Port nach 3 s, der sofort "funktioniert nicht" meldete; erst der zweite gab einen normalen Hochlauf). Aufgetreten
beim Update 5.157 -> 5.u1 und 5.u1 -> 5.u1, also schon vor 5.u1 vorhanden.

**Ursache:** `connect` ist `__noinit` und traegt `USB_LINK` ueber den Reset (FIRM_UP_RES, Watchdog-Reset) hinweg. Der
USB-Stack ist nach dem Reset aber neu und nicht initialisiert. Die erste Ausgabe im Hochlauf ging per `putb()` an
`USBD_CDC_ACM_PutChar()` des nicht initialisierten Stacks; das Geraet hing, der Watchdog startete es neu, `connect`
blieb erhalten (WDTR-Zweig setzt `connect` nicht), Schleife bis zum Stromzyklus. Ueber RS232 trat es nicht auf, weil
dann `USB_LINK` nicht gesetzt ist. Gleiches gilt fuer jeden Watchdog-Reset waehrend einer USB-Sitzung.

**Fix (main.c, ganz am Anfang):** `connect&=~USB_LINK; concpy&=~USB_LINK;` nach jedem Reset. `USB_LINK` setzt nur der
USB-Dienst, sobald der PC das Geraet konfiguriert hat.

**Geprueft:** Update 5.u1 -> 5.u2 ueber USB: 3 s nach "Reprogram" Banner 5.u2 auf RS232, USB-Port wieder da und
konfiguriert. Map: `non_init`-Symbole gleich wie 5.156. (Das Update wird noch von der alten Firmware ausgefuehrt; der
Fix wirkt, weil die NEUE Firmware im Hochlauf `USB_LINK` loescht - auch Kunden mit alter Firmware koennen also ueber
USB auf 5.u2 und spaeter updaten.)

Beobachtet, noch offen: Beim XMODEM-Empfang ueber USB lehnt das Geraet 10-24 von 179 Bloecken ab (NAK, Wiederholung
klappt), ueber RS232 nicht. Ein erster Update-Versuch 5.u1 -> 5.u2 brach ohne Log ab (Geraet blieb auf 5.u1).

## Update 5.u3 (TEST, 2026-11-25, Branch `usb-verbindung`): USB-Empfang ohne Datenfehler

**Symptom:** Beim XMODEM-Empfang ueber USB (Firmware-Update) lehnte das Geraet 10-28 von 179 Bloecken ab (NAK, CRC
falsch), ueber RS232 nie.

**Ursache (USB_tools.c, Empfangsschleife im USB-Thread):** `rbuf[++rxi] = USBD_CDC_ACM_GetChar(0)`. Der Compiler darf
`rxi` vor dem Speichern des Bytes erhoehen. Anders als die UART-ISRs laeuft der USB-Empfang als Thread und kann zwischen
beiden Schritten verdraengt werden (Round-Robin 1 ms); die Hauptschleife liest dann ein altes Byte. Ausserdem fehlte der
`(uchar)`-Cast bei der Voll-Pruefung (`bxi!=rxi+1` ist bei rxi==255 nie falsch; UART0-ISR hat den Cast seit 5.111).

**Fix:** Byte erst lesen und in `rbuf[(uchar)(rxi+1)]` schreiben, danach `rxi++`; die zwei Befehle mit gesperrtem
UART0-Interrupt (die ISR schreibt `rxi` ebenfalls).

**Geprueft (26SC9966, Update ueber USB):** mit dem alten Empfang 16-28 NAK je Update (4 Laeufe), mit dem neuen 0 NAK
(3 Laeufe), Update dauert 23 s statt 29-32 s. Alle Updates kamen nach 3 s mit USB zurueck (5.u2).

## Update 5.u18 (TEST, 2026-11-25/26, Branch `usb-verbindung`): HardFault im USB-Treiber beim Schliessen des Ports

**Symptom:** Im Nachttest liess sich der USB-COM-Port in 0,5-2 % der Oeffnungen nicht oeffnen ("Ein an das System
angeschlossenes Geraet funktioniert nicht", sofort oder nach 32 s). Das Geraeteprotokoll zeigte zu jedem dieser Faelle
**I31 Watchdog reset**. Gezielt ausgeloest durch Oeffnen, Taste senden, **sofort Schliessen** (Geraet gibt noch aus):
ca. 5 % je Schliessen. Mit 5.156 (ohne den Fix aus 5.u2) bleibt das Geraet danach tot (USB und RS232), bis zum
Stromzyklus - sehr wahrscheinlich ein grosser Teil der Kundenmeldungen "USB geht nicht".

**Eingrenzung (Diagnose-Builds 5.u11-5.u16, nicht committet):**
- 5.u11: Ringpuffer-Zaehler auf der Infoseite - Puffer laeuft nie voll, Ringpuffer ist nicht die Ursache.
- 5.u12: 1-ms-ISR gibt bei 28 s unbedientem Watchdog den PC ueber UART0 aus - keine Ausgabe, also lief keine ISR mehr.
- 5.u14: USB-IRQ unter Timer-Prioritaet - weiterhin keine Ausgabe, also kein USB-ISR-Sturm.
- 5.u15/5.u16: eigener HardFault-Handler mit Ausgabe ueber UART0:
  `[HARDFAULT] pc=0001BC0A psr=61000028 (IRQ 24 = USB) cfsr=00000400 (IMPRECISERR) r3=5000C000 (USB) r4=00000004
  r5=00000008 r6=00000000` -> in `USBD_ReadEP()` (Keil-Treiber `USBD_LPC17xx.c`, LPC1700_DFP 2.0.0), Endpunkt 0 OUT,
  8-Byte-Paket, Zielpuffer **NULL**.

**Ursache:** Der Treiber hat fuer EP0 OUT einen Transfer ohne Puffer aktiv (Status-Phase, Laenge 0). Kommt in dieser
Phase ein Datenpaket (Windows bricht beim Schliessen/Oeffnen Steuer-Transfers ab und beginnt neue), schreibt
`USBD_IRQ()` das ganze Paket ohne Laengenpruefung nach `transfer_info.data + transferred` = Adresse 0 -> Bus-Fehler ->
HardFault (Standard-Handler: Endlosschleife) -> Watchdog-Reset nach 32 s.

**Fix:** Lokale, gepatchte Kopie des Treibers `USB_Driver_Patch/USBD_LPC17xx.c` (+ `.h`) im Projekt; die RTE-Komponente
"CMSIS Driver:USB Device" ist dafuer abgewaehlt (`OTG_LPC17xx.c` mit `USB_IRQHandler` kommt weiter ueber "USB Host").
`USBD_IRQ()` liest jedes OUT-Paket in einen 64-Byte-Zwischenpuffer und kopiert hoechstens den freien Rest des Transfers,
bei NULL-Puffer nichts. Die Datei ist im Kopf als geaenderte Fassung gekennzeichnet (zlib-Lizenz von ARM verlangt das).
**Achtung beim Pack-Update** (LPC1700_DFP): Patch nachziehen oder pruefen, ob Keil den Fehler behoben hat.

**Ausserdem in 5.u18 (Ersatz fuer 5.u3):** USB-Empfang ohne UART0-Interruptsperre je Byte (5.u3 erhoehte die
Haenger-Rate, Vergleich je 300-1500 Oeffnungen), Byte vor `rxi` schreiben, voller Ringpuffer nach 100 ms verwerfen und
zaehlen (`usb_rx_ovf`) statt den USB-Empfang zu stauen (wie UART0 seit 5.111).

**Ergebnis 5.u17/5.u18 (26SC9966):** 300x Schliessen waehrend der Ausgabe: **0 HardFault, 0 Watchdog-Reset**
(vorher alle 3-20 Versuche). Es bleiben vereinzelt (ca. 0,7 %) sofortige Oeffnungsfehler auf Windows-Seite nach einem
Schliessen mit laufender Ausgabe; das naechste Oeffnen klappt, das Geraet laeuft durch.

## Update 5.u21 (TEST, 2026-11-26, Branch `usb-verbindung`): zweiter Treiberfehler - USB tot ohne Absturz

**Symptom:** Mit 5.u18 im Ausloese-Test (300x Schliessen waehrend der Ausgabe, Lauf 2) antwortete das Geraet ab
Versuch 145 nicht mehr auf USB: jedes Oeffnen ca. 3,5 min, dann "Zeitlimit fuer die Semaphore erreicht". Port bei
Windows weiter angemeldet, Geraet ueber RS232 voll bedienbar - genau das Kundenbild "USB geht nicht mehr, sonst laeuft
alles", nur Kabel ziehen oder Strom aus hilft.

**Ursache (Keil-Treiber `USBD_ReadSetupPacket()`):** setzt `usbd_sie_busy` und sperrt den USB-Interrupt, kehrt aber
bei "kein SETUP anstehend" mit Fehler zurueck, ohne beides freizugeben. Danach antwortet jede Treiberfunktion mit
BUSY, USB-Interrupts kommen nicht mehr - USB tot bis zum Reset.

**Fix:** in `USB_Driver_Patch/USBD_LPC17xx.c` Sperre und USB-IRQ auch in diesem Zweig freigeben.

**Geprueft:** A/B 5.u21/5.u18 (je 2x300 Ausloeser, abwechselnd geflasht): 5.u21 0 Abstuerze, kein USB-Totalausfall,
sofortige Oeffnungsfehler 5 bzw. 0 je 300; 5.u18 1 je 300 im ersten Lauf, im zweiten Lauf USB-Totalausfall ab Versuch
145. Die Rate der sofortigen Windows-Oeffnungsfehler schwankt stark zwischen Laeufen (0-8 je 300) und haengt nur am
schnellen Wiederoeffnen (mit 3 s Pause 0/300).

### Nachttest 26SC9966 (2026-11-26, 02:50-06:30, 5.u21)

Dauerlauf Phase A: 129/129 Runden ok (Stromzyklen 0,5-30 s, Menue/Info ueber USB vor und nach Leerlauf), 43/43
Ymodem-Downloads (0 Wiederholungen), 25/25 Firmware-Updates ueber USB (0 NAK, USB nach 3 s zurueck), Tiefschlaf 0.
Phase B (1 h ohne Stromzyklus, Menue alle 2 min): 30/30 ok. Vorher 600x Schliessen waehrend der Ausgabe: 1 sofortiger
Windows-Oeffnungsfehler, kein Absturz. Bericht: `Doku/USB_Nachttest_2026-11-25.md`.

## Update 5.u22 (TEST, Branch usb-verbindung) - USB-Strings

Anwendervorgabe 2026-11-26: Hersteller-String "via traffic", Produkt-String "viasis" (vorher "viaTraffic"/"VIASIS",
`RTE/USB/USBD_Config_0.c`). Sonst keine Aenderung, `non_init`-Layout wie 5.156 (97 Symbole). Ueber USB geflasht auf
26SC9966: Version 5.u22, Seriennummer 26SC9966, Windows meldet als Produkt (BusReportedDeviceDesc) "viasis". Den
Hersteller-String zeigt Windows im Geraete-Manager nicht an (dort steht der Treiberhersteller).

## Update 5.u23 (TEST, Branch usb-verbindung) - USB-Treiber aus LPC1700_DFP 2.7.2

Anwenderentscheidung 2026-11-26: statt unseres gepatchten Treibers V2.00 die USB-Treiber des letzten Keil-Packs
(LPC1700_DFP 2.7.2, von Keil nicht mehr gepflegt) als lokale Kopie in `USB_Driver_Patch/`: Geraet `USBD_LPC17xx.c`
V2.14, Host `USBH_LPC17xx.c` V2.6, gemeinsames Modul `OTG_LPC17xx.c` V1.3 (alle drei noetig, gemeinsame Variablen
`usb_role`/`usb_state`). Pack-Komponenten CMSIS Driver USB Device und USB Host abgewaehlt, kein Pack-Update auf den PCs
noetig. Keil hat F11 (V2.12, ReadEP mit NULL) und F12 (ReadSetupPacket) selbst behoben.

Eigene Anpassungen (im Code `viasis 5.u23`): Ersatz `__UNALIGNED_UINT32_READ/WRITE` (fehlt in CMSIS 4.2.0), Host-
Capabilities ohne zweites Feld (CMSIS 4.2.0), Schalter `RTE_Drivers_USBD0/USBH0` in den Dateien gesetzt, Lesen auf den
freien Pufferplatz begrenzt (wie 5.u18). **Fehler im Keil-Pack:** `USB_IRQHandler` ruft fuer LPC175x_6x mit Host+Geraet
`USBH0_IRQ`/`USBD0_IRQ` auf, die es nicht gibt (hat nie gebaut) -> `USBH_IRQ`/`USBD_IRQ`.

Build 0 Fehler/0 Warnungen, `non_init` wie 5.156. Pruefung auf 26SC9966:
- A/B-Schliess-Ausloeser je 2x300: 5.u23 0 Oeffnungsfehler, 0 Neustarts, 0 HardFault; 5.u21 1 Oeffnungsfehler.
- 5/5 Firmware-Updates ueber USB (0 NAK, USB nach 3,3 s zurueck), 3/3 Ymodem-Downloads (5000 Messwerte), 6/6
  Stromzyklen (0,5/2/10 s, Menue vor und nach Leerlauf).
- **Offen: USB-Stick (Host-Treiber ist ebenfalls neu).**

Info fuer Joachim: `Doku/Info_Joachim_USB.md`. Werkzeug-Umstieg (AC6/RTX5/Middleware 8): `Doku/Werkzeug_Umstieg_Aufwand.md`.

## Update 5.u24/5.u25 (TEST, Branch usb-verbindung) - USB-Download zehnmal schneller

Anwenderfrage 2026-11-26: warum ist der Download so langsam? Messung an 26SC9966 (5.u23): Ymodem ueber USB 8,6 KB/s.

1. **5.u24:** `putb()` schickte jeden Ymodem-Block zusaetzlich an alle anderen verbundenen Schnittstellen. Am
   Pruefplatz steckt das RS232-Terminal (115200 Bd = max. 11,5 KB/s) -> bremste USB und zeigte dort Binaerdaten.
   Neu: `rx_src` (Schnittstelle des letzten empfangenen Zeichens, gesetzt in UART0-/UART1-ISR und USB-Empfang) und
   `xfer_mask` (sio.c); `messdaten()` (sicom.c) setzt `xfer_mask=rx_src` um `send_vtf_file(...,1)`, `putb()` sendet
   dann nur dorthin. Bewusst nicht allgemein in `sendblock()`: Matrix-Upload und Zertifikat-Uploads bekommen ihre
   Antworten nicht ueber `rbuf`. Ergebnis 12,1 KB/s. Nicht einzeln committet (Zwischenschritt).
2. Diagnose (nicht committet): je 1-KB-Block 64 ms Senden (85 %), 4 ms Warten auf ACK, 7 ms Flash lesen.
   `USBD_CDC_ACM_PutChar()` je Byte kostet bei 24 MHz CPU-Takt ca. 60 us.
3. **5.u25:** `putbuf_usb()` (sio.c) uebergibt den Block am Stueck per `USBD_CDC_ACM_WriteData()`, wenn die Ausgabe
   gerade nur an USB geht (sonst byteweise wie bisher, Timeout/`usb_stalled` wie `putb()`); Aufruf in `sendblock()`.

Ergebnis 5.u25: Download 20000 Messwerte (206 KB) in 2,4 s = **84-87 KB/s** (vorher 8,6), 0 Wiederholungen; 3/3
Updates ueber USB ok; `non_init` wie 5.156. Jetzt bestimmen ACK-Wartezeit und Flash-Lesen den Rest. Ungeprueft:
Download ueber BT mit gestecktem RS232 (xfer_mask gilt dort auch, sollte ebenfalls schneller werden).

## Update 5.158 (TEST, 2026-11-27, `main`): Merge Branch `usb-verbindung` (5.u1-5.u25)

Anwenderentscheidung 2026-11-27: USB-Branch nach `main`, Bootloader/Security-Arbeit in einen eigenen Branch
`bootloader`. Inhalt aus `usb-verbindung` (Details in den Kapiteln 5.u1 bis 5.u25 oben):

- USB-Kabelanschluss robust: kein Tiefschlaf bei gestecktem Kabel (F1), `USB_LINK` nach Reset geloescht (F8),
  USB-Empfang ohne Datenfehler (F9), VBUS entprellt, Neuanmeldung nach 20 s, EP0 64 Byte.
- USB-Treiber als lokale Kopie aus LPC1700_DFP 2.7.2 (`USB_Driver_Patch/`: Geraet V2.14, Host V2.6, OTG V1.3),
  behebt HardFault beim Schliessen (F11) und Sperre im Treiber (F12). Pack-Komponenten USB Device/Host abgewaehlt.
- USB-Kennung: Hersteller "via traffic", Produkt "viasis", Seriennummer = Geraete-Seriennummer (feste COM-Nummer).
- Download ueber USB ca. 85 KB/s statt 8,6 KB/s (nur an die anfordernde Schnittstelle, Bloecke am Stueck).
- Pruefung 2026-11-26 an 26SC9966 mit Bedienteil/Kabelbaum: drei PC-Ports direkt und eine Kette mit 5 Hubs +
  Druckerkabel je ohne Fehler (`Doku/tools/usb_kombi.py`). Info fuer Joachim: `Doku/Info_Joachim_USB.md`.

Konflikte beim Merge nur in `sictxt.c` (Version), `project-status.md` und den Binaerdateien; main.c (5.157 RS232-Wecken
und 5.u2 `USB_LINK` loeschen) automatisch zusammengefuehrt, beide Stellen geprueft. Offen wie in 5.u25: USB-Stick
nach dem Treiberwechsel ungetestet, Hardware-Punkte H1-H6 (`Doku/USB_Analyse_2026-11.md`).

**Am Geraet (2026-11-30):** 5.158 per XMODEM auf 26SC9966, Version bestaetigt. `usb_kombi.py`, nur kurzes graues
Druckerkabel direkt am PC: Stromzyklen 2/2, Oeffnen 20/20, Schliessen waehrend Ausgabe 20/20, Downloads 4/4 (20000
Messwerte, 2,9-4,8 s). Ein erster Lauf scheiterte in einem Download an der Menuefuehrung des Testskripts (zweites 'n'
vor dem Ende der Abfrage "(j/n)?" gesendet, `ja()` leert vorher den Eingabepuffer) - Skript korrigiert
(`ble_mainboard_test.py`, Kontrolle nach der Datenloeschung wartet jetzt wie der erste Durchlauf auf "?" + 0,3 s).

**Weitere Tests 2026-11-30 (26SC9966, 5.158, Druckerkabel direkt am PC, RS232 gesteckt):**

| Test | Ergebnis |
|---|---|
| Firmware-Update ueber USB (`usb_update_loop.py`): 1x auf 5.u25, 3x auf 5.158 | 4/4, 0 NAK, USB-Port nach 3,0-3,4 s zurueck, je ca. 24 s |
| Grosser Download ueber USB: 419430 Messwerte, 4.199.424 Byte | bestanden, 55,8 s = ca. 75 KB/s, 0 Wiederholungen |
| Stromzyklen (`usb_test.py`, 10x, stromlos 0,5/2/10 s, je 30 s Leerlauf) | 10/10: Port kommt von selbst, Menue und Version ok, keine An-/Abmeldeschleife, kein Wegschlafen. Port da nach 0,5 s stromlos ca. 15 s, nach 2 s/10 s ca. 35-36 s (F10) |
| BT-Classic-Download (COM19) mit gestecktem RS232, 20000 Messwerte | bestanden, 11,3 KB/s, 0 Wiederholungen (fruehere Classic-Laeufe mit RS232: 7,3-7,8 KB/s) - bestaetigt 5.u24 (Daten nur an die anfordernde Schnittstelle) auch fuer BT |

**F1 (Tiefschlaf bei gestecktem USB) 2026-11-30:** RS232-Kabel vom Geraet abgezogen (COM3 stumm), nur USB:
`usb_test.py` 2 Stromzyklen (2 s), danach je 5 min Leerlauf bei geschlossenem Port -> 2/2: Schlafzaehler 0 vor und nach
dem Leerlauf, kein Portwechsel, Menue danach sofort da. Das Geraet bleibt also wach, solange USB steckt (ohne USB und
RS232 schlief 26SC9966 mit 5.156 etwa einmal je Messzyklus, siehe 5.156).

**USB-Kabel ab-/anstecken 2026-11-30** (`Doku/tools/usb_plug.py`, Anwender steckt von Hand, RS232 gesteckt zur
Neustart-Erkennung): 10/10 - Port kommt jedes Mal mit Seriennummer zurueck (4-7 s nach dem Abziehen, einmal 24 s weil
laenger abgezogen), Menue und Infoseite danach sofort, Schlafzaehler 0. Fuenf Durchgaenge mit laufender Ausgabe beim
Abziehen (Infoseite im Dauerlauf), kein Absturz. Kein Neustart: das einzige Startbanner auf RS232 kam beim Anstecken des
RS232-Kabels vor dem ersten Abziehen (Fehlalarm im Skript, korrigiert: Banner zaehlt erst ab dem ersten Abziehen).

Offen: USB-Stick, anderer PC, Ruhepegel D+ am Oszilloskop.
