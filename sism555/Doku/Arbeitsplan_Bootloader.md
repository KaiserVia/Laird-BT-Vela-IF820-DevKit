# Arbeitsplan Branch `bootloader` - Zusammenfuehrung, Pflicht, Zusatz, Reihenfolge

Stand 2026-11-27, Entwurf zur Abstimmung. Grundlage: `CRA_EN18031_LPC1766.md`, `Konzept_Bootloader_Security.md`,
`Werkzeug_Umstieg_Aufwand.md`. Firmware-Versionen in diesem Branch: 5.b1, 5.b2 ...

**Ziel (Anwender 2026-11-27):** die Firmware aller Produktstraenge zu **einer** Code-Basis (hoechstens drei)
zusammenfuehren und darauf Bootloader, signierte Updates und CRA-Haertung **einmal** umsetzen.

**Termine:** CRA-Meldepflichten gelten **seit 11.9.2026** (auch fuer Geraete im Feld), die vollen Anforderungen ab
**11.12.2027** fuer Geraete, die ab dann in Verkehr gebracht werden. RED/EN 18031-1 gilt seit 1.8.2025.

## 0. Produktstraenge heute

Bestand im Monorepo `C:\viaTraffic\GitHub\Projects` (Version aus `T_version`). **Alle Keil-Projekte: LPC1766
(sism555: LPC1768 eingetragen), Arm Compiler 5.04u2, RTX4.**

| Strang | Produkt | alte Geraete x.4x (Mainboard sis3003 H6) | neue Geraete x.5x (sis3003 J2) | weitere |
|---|---|---|---|---|
| 1.xx | viasis_lite | ? | ? | `viasis_lite` 1.72 |
| 2.xx | vario | `vario245` 2.47, `vario246 - Fix` 2.46 | `vario255` 2.55 | |
| 3.xx | variom | `variom345` 3.44 | ? | |
| 4.xx | varswm | `varswm412` 4.13, `varswm4xx` 4.14 | ? | |
| 5.xx | viasis | `sis545` 5.47, `sis546 - Fix` 5.46 | `sism555` 5.55 | `sism560_V2` 5.60 (Joachim, Mainboard V2); **Laird-Repo `main` 5.158** = sism555 + IF820 + LTE/USB-Korrekturen + V2 |
| - | Falcon `flc320` | AVR - nicht betroffen | | |

### Wie weit liegen die Straenge auseinander? (gemessen 2026-11-27)

Geaenderte Zeilen (hinzu + weg, ohne Leerraum) ueber alle .c/.h; jeder Strang hat ca. 15-19 Tsd. Zeilen und
**dieselben 18 Kern-Dateien**.

| | sis545 | sism555 | Laird 5.158 | vario245 | vario255 | variom345 | varswm4xx | lite |
|---|---|---|---|---|---|---|---|---|
| sis545 (5.4x) | - | 1463 | 8997 | 5932 | 5257 | 5022 | 6289 | 3556 |
| sism555 (5.5x) | | - | 7791 | 7139 | 4044 | 5437 | 5696 | 3004 |
| Laird 5.158 | | | - | 14272 | 11381 | 12624 | 12863 | 10363 |
| vario255 (2.5x) | | | | 3370 | - | 3504 | 4063 | 6027 |
| variom345 | | | | | | - | 2074 | 6699 |

Befunde:

1. **Alt -> neu (x.4x -> x.5x) ist in allen Straengen dieselbe Aenderung** = Platinenwechsel sis3003 H6 -> J2: gpsio.c
   (GPS LC76G an eigenem UART2), btio.c (BT_ON, BT-PIN aus Seriennummer), flash/libtool/gsmio/sicom/hard je ca.
   60-110 Zeilen. In viasis 1463 Zeilen, in vario 3370 (dort zusaetzlich gsmio1.c weg). -> **Hardware-Generation ist
   kein eigener Strang, sondern eine Variante**, per Erkennung zur Laufzeit wie heute `fp.gps`/`radar_detect()`.
2. **Produktunterschiede** liegen in Menue/Texten (sicom, sictxt, sictst), libtool, measure, mqtt, hard.h und in der
   Anzeige: vario/variom/varswm haben eigene Anzeige-Dateien (matrix, bittxt, ledfont), lite hat fonts/setswitch.
3. **variom und varswm sind fast gleich** (2074), beide nah an vario255 (3504/4063) -> **eine vario-Familie**.
4. **lite liegt nah an viasis** (3004 zu sism555).
5. **Laird 5.158 ist am weitesten weg** (7791 zu sism555): Die gesamte Arbeit seit 5.55 (IF820, LTE/MQTT,
   USB-Korrekturen, Tiefschlaf, V2/Via-2, Diagnose-Codes) steckt nur hier. Das ist gleichzeitig der wertvollste Stand.
6. **fp-Layout ist je Strang verschieden** (z. B. 5.4x -> 5.5x: `fillbytes[6]` -> `[2]` + `btpin`). Parameter muessen
   beim Wechsel auf die gemeinsame Firmware erhalten bleiben -> Layout je Produkt einfrieren oder einmalig umrechnen.

## 1. Zusammenfuehrung - Vorschlag

**Eine Code-Basis, drei Produkt-Ziele** (damit gilt "1" und "3" zugleich):

```
eine Code-Basis (Ausgangspunkt: Laird 5.158)
  Plattform (gemeinsam): hard, sio, flash, gsmio, mqtt, gpsio, btio, USB, measure-Kern, Update/Bootloader-API, Parameter
  Hardware-Variante (zur Laufzeit erkannt): sis3003 H6 (alt), J2 (neu), Mainboard V2; GPS-/LTE-/BT-/Radar-Typ wie heute
  Produkt (Build-Ziel, Schalter PRODUKT_xxx):
     viasis       -> 5.xxx
     viasis_lite  -> 1.xxx   (fonts, setswitch, eigene Menues)
     vario-Familie-> 2.xxx / 3.xxx / 4.xxx (matrix, bittxt, ledfont; variom/varswm als Untervariante)
```

- Je Produkt **ein** Abbild fuer alle Platinengenerationen (Erkennung zur Laufzeit) -> weniger Release-Dateien, und der
  Bootloader prueft Produkt-Kennung fest, Hardware-Kennung als Liste der unterstuetzten Platinen.
- Die fuehrende Ziffer bleibt das Produkt (Kunden, Service, Server erkennen es weiter). Die Nachkommastellen
  **gemeinsam hochzaehlen**, damit derselbe Stand in allen Produkten dieselbe Nummer hat (z. B. 5.200 / 2.200 / 1.200).
- **Ausgangspunkt Laird 5.158**, weil dort die meiste neue Arbeit steckt; die anderen Straenge bringen nur ihre
  Produktteile mit. Umgekehrt (Laird-Arbeit in vier Straenge nachziehen) waere viel teurer.
- **Wo:** ein Repo/Ordner fuer die gemeinsame Basis; die alten Ordner bleiben eingefroren fuer Wartung bis zur Abloesung.

**Reihenfolge der Zusammenfuehrung** (vom kleinsten zum groessten Abstand):

| Schritt | Inhalt | Aufwand (Schaetzung) |
|---|---|---|
| Z-a | viasis alt (H6, 5.4x) in die Basis: Platinenerkennung H6/J2/V2, GPS/BT-Pfade fuer H6, fp-Layout 5.4x uebernehmen | ca. 1 Woche |
| Z-b | Produktschalter einfuehren, viasis_lite als zweites Ziel (fonts, setswitch, Menues, Texte, fp-Layout lite) | 1,5-2 Wochen |
| Z-c | vario-Familie als drittes Ziel (Anzeige matrix/bittxt/ledfont, Menues, measure, mqtt; variom/varswm als Untervariante) | 3-4 Wochen |
| Z-d | Je Produkt und Platine: Vergleich gegen die alte Release (Menues, Messung, Anzeige, MQTT, Update alt -> neu mit fp-Erhalt) | je Produkt ca. 1 Woche |

Zusammen ca. **8-10 Wochen**. Es wird auf dem **heutigen Compiler (AC5)** zusammengefuehrt: so laesst sich jedes Ziel
direkt gegen die alte Release vergleichen, und Compiler-Effekte vermischen sich nicht mit Zusammenfuehrungsfehlern.

### Eine oder drei Basen? Bewertung (E11)

**Messung Plattform- gegen Produktteil** (Plattform = hard, sio, flash, gsmio, mqtt, gpsio, btio, ramcode, i2cm,
USB_tools, main):

| Paar | Plattform | Produkt/Bedienung |
|---|---|---|
| sism555 - vario255 | 1398 | 1803 |
| sism555 - viasis_lite | 1329 | 1548 |
| vario255 - varswm4xx | 888 | 3077 |

Der Plattformunterschied viasis/vario ist ueberwiegend **Produktkennung**, nicht Technik: gpsio.c identisch, btio.c 56
Zeilen; in mqtt.c/hard.h sind es Geraetetyp (`typ_VIASIS`/`typ_VARIO`), Plus-Varianten und unterschiedliche fp-Felder
in den CRC-Bereichen. Das laesst sich ueber einen Produktschalter abbilden.

| Kriterium | spricht fuer 1 Basis | spricht fuer 3 Basen |
|---|---|---|
| Fehlerkorrekturen | einmal statt je Strang (H6->J2 wurde nachweislich zweimal gleich gebaut, die Laird-Arbeit steckt nur in 5.xx) | - |
| CRA (Update, Haertung, SBOM, Risikoanalyse) | einmal | je Basis |
| Testaufwand je Release | jede Aenderung trifft alle Produkte -> alle drei Ziele testen | nur das geaenderte Produkt |
| Lesbarkeit | wird schlecht bei vielen `#if PRODUKT` mitten im Code | jede Basis fuer sich einfach |
| Unabhaengige Weiterentwicklung (andere Entwickler, andere Release-Takte) | - | ja |
| fp-Layout je Produkt | muss je Produkt eingefroren bleiben | ergibt sich von selbst |

**Zwischenform:** drei Produkt-Basen, die einen gemeinsamen Plattform-Ordner (Bootloader-API, Update, Flash, BT, LTE,
GPS, USB) unveraendert einbinden. Bringt die Vorteile von 1 fuer die Technik, behaelt aber drei Stellen fuer Menue,
Anzeige und Messung.

**Entscheidung (Anwender 2026-11-27): eine Basis.** Begruendung: bisher mussten so gut wie immer alle drei Straenge
parallel nachgezogen werden. Damit die eine Basis nicht in `#if PRODUKT` erstickt, wird sie in **Bibliotheken mit festen
Schnittstellen** zerlegt; ein Produkt-Ziel waehlt nur aus, welche Bibliothek es dazubindet (z. B. eine andere Anzeige).

### Aufbau der einen Basis

```
App-Kern (fuer alle gleich): main, Hauptschleife/Threads, measure-Kern, Update/Bootloader-API, Parameter, Protokoll
  |
  +-- Plattform-Bibliotheken (fuer alle gleich, Hardware-Variante H6/J2/V2 intern erkannt)
  |     board (hard: Pins, MUX, Strom, Platinenerkennung), uart (sio), dflash (AT45DB), iflash (IAP),
  |     lte (gsmio + mqtt), gps (gpsio), bt (btio), usb, radar (i2cm/hftrack), rtc/sleep
  |
  +-- Produkt-Bibliotheken (je Ziel genau eine je Schnittstelle)
        anzeige:   anz_viasis (LED-Ziffern: show_led, LED_188, ledsymbol ...)
                   anz_matrix (vario-Familie: matrix, bittxt, ledfont)
                   anz_lite   (fonts, setswitch)
        produkt:   Geraetetyp fuer MQTT/Bus (typ_VIASIS/typ_VARIO ...), Plus-Varianten, fp-Layout-Beschreibung,
                   Texte/Menuepunkte (sictxt), produktspezifische Messlogik
```

Beispiel **Anzeige-Schnittstelle** `anzeige.h` (Namen vorlaeufig), abgeleitet aus dem, was viasis und vario heute
schon haben:

| Funktion | viasis heute | vario heute |
|---|---|---|
| `anz_init()` / `anz_ein()` / `anz_aus()` | LED-Init, `Ledaus` | `en_matrix`, `dis_matrix` |
| `anz_geschwindigkeit(wert, farbe)` | `show_led`, `display_mode_speed` | `matz_speed`, `show_matrix_number` |
| `anz_symbol(nr)` | `ledsymbol` | `show_symbol`, `display_mbuf` |
| `anz_test()` | `ledtest`, `LED_check`, `LED_188` | Matrix-Test |
| `anz_version()` | - | `add_version_to_buf` |

Der App-Kern ruft nur noch `anz_...` auf; welche Anzeige dahinter steckt, entscheidet das Build-Ziel (welche .c-Datei
gelinkt wird), nicht ein `#if` im Kern. Ebenso fuer Geraetetyp, fp-Layout und Texte.

Ziel-Regel: **`#if PRODUKT` nur in den Produkt-Bibliotheken und in einer zentralen Konfigurationsdatei je Ziel**, im
App-Kern und in den Plattform-Bibliotheken gar nicht.

**Nebeneffekt fuer den Bootloader:** die Plattform-Bibliotheken `dflash`, `iflash`, `board` und die Signaturpruefung
sind genau das, was auch der Bootloader braucht - einmal geschrieben, in beiden Projekten benutzt.

**Probe-Zusammenfuehrung (3-5 Tage, Wegwerf-Branch)**, jetzt als Pruefung des Schnitts statt als Entscheidung: Laird 5.158 + Schalter `PRODUKT`, vario255
als zweites Ziel hinein (Anzeige-Dateien, Menues, fp-Felder, Geraetetyp). Gemessen wird:
1. Zahl der `#if PRODUKT`-Stellen und wo sie liegen (verteilt im Code oder in wenigen Produktdateien gesammelt),
2. Flash-Bedarf des vario-Ziels (muss unter ca. 220 KB bleiben, wegen Bootloader),
3. ob das vario-Ziel auf einem vario-Board hochlaeuft (Anzeige, Menue, Messung, MQTT-Anmeldung),
4. Aufwand fuer die Stunden, hochgerechnet auf Z-c.
5. ob die Anzeige-Schnittstelle oben fuer viasis und vario reicht oder wo der Kern heute direkt in die Anzeige greift.
Ergebnis: endgueltige Schnittstellen und eine belastbare Schaetzung fuer Z-a bis Z-d.

## 2. Was wir machen muessen (Pflicht fuer CRA / EN 18031-1)

### Firmware

| Nr | Punkt | Warum Pflicht | Konzept |
|---|---|---|---|
| P1 | **Signierte Updates**: Bootloader prueft Signatur, Produkt-/Hardware-Kennung, Sicherheitszaehler (kein Rollback) vor dem Aktivieren, alle Update-Wege (ohne Stick vier: RS232, USB-Kabel, BT, LTE) | sichere Updates (Authentizitaet, Integritaet) | Konzept 3, 4 |
| P2 | **Update stromausfallsicher** (Slot A/B im Datenflash, Probestart, Rueckfall) | Robustheit; ein Update darf das Geraet nicht zerstoeren | Konzept 3 |
| P3 | **Bootloader im Feld austauschbar** (Stufe 0 + Bootloader A/B) | Schwachstelle oder Schluesseltausch im Bootloader muss im Feld korrigierbar sein | Konzept 3a |
| P4 | **CRP2 in der Serie** | Schutz von Firmware und Schluesseln gegen Auslesen/Ueberschreiben | Konzept 3 |
| P5 | **Gepflegte Komponenten**: Werkzeugumstieg (Compiler, RTX5, MDK-Middleware 7.8/8) | keine bekannten Schwachstellen; AC5/MW 6.2 ohne Pflege | Werkzeug-Doku |
| P6 | **PIN**: keine einheitliche Standard-PIN, Sperre gegen Durchprobieren | Authentisierung | Konzept 7, Review 2.7 |
| P7 | **BT**: Pairing mit Verschluesselung **oder** begruendete Ausnahme in der Risikoanalyse | sichere Kommunikation | Konzept 7 |
| P8 | **LTE/TLS**: Server-Zertifikatspruefung im Modem nachweisen | sichere Kommunikation | Konzept 7 |
| P9 | **Eingaben pruefen**: Menue, MQTT, XMODEM (USB-Stick entfaellt mit P14) | Robustheit | Konzept 7 |
| P10 | **Protokollierung**: Anmeldung, Sperre, Update angenommen/abgelehnt, Rueckfall, Parameter geaendert | Protokollierung | Konzept 7 |
| P11 | **Serien-Build ohne Test-/Diagnosecode** | minimale Angriffsflaeche | CLAUDE.md "Aufraeumen" |
| P12 | **Uebergangs-Abbild** je Produkt fuer Geraete im Feld (einmalig, fp und non_init bleiben) | sonst bekommen alte Geraete nie den Bootloader | Konzept 6 |
| P14 | **USB-Stick ausbauen** (Anwender 2026-11-30, im Plan, E16): USB-Host (`usbh_*`, OHCI-Treiber), Dateisystem (MDK-FS `fs_*`, FAT), Stick-Funktionen in USB_tools.c (`USB_HostService`, `find_and_open`, `flashdiskinfo`, Infodatei), USB-Host-Thread, VBUS-Versorgung, Stick-Menues und -Texte; Update-Weg "Stick" entfaellt. USB-**Geraet** (Kabel, CDC) bleibt. Ca. 30 KB Flash, ca. 2,7 KB RAM + Thread-Stack | FAT-Parser fremder Datentraeger = Angriffsflaeche (P9), ein Update-Weg weniger | E16 |
| P13 | **E-Mail- und SMS-Versand ausbauen** (Anwender 2026-11-27, E14): SMTP-Zustandsautomat und `sendmail()` in gsmio.c, SMS-Alarme, Mail-Zeitsteuerung (rtc.c), Menues (sicom.c), Texte in allen Sprachdateien, Standardkonto `T_deuser`/`T_dpass`; `servertyp` nur noch MQTT. Parameterfelder `ehost`..`emcopy`, `smsno`, `smssc`, `mailmode`, `mailalarm`, `smsalarm`, `temail`, `ewtag`, `emtag` entfallen in `fp v2` (ca. 280 Byte). Grob ca. 100 Fundstellen in 7 .c-Dateien + 7 Sprachdateien | Zugangsdaten und Messdaten im Klartext (sichere Kommunikation); weniger Angriffsflaeche | E14 |

### Prozess / Dokumentation

| Nr | Punkt |
|---|---|
| D1 | **Schwachstellen-Meldeweg** (ENISA, 24 h Fruehwarnung) und Kontaktstelle - **gilt schon jetzt, fuer alle Produkte** |
| D2 | Risikoanalyse und Gap-Analyse gegen EN 18031-1 und CRA Anhang I (je Produkt, gemeinsame Basis vereinfacht das) |
| D3 | Personenbezogene Daten? (dann zusaetzlich EN 18031-2) |
| D4 | Supportzeitraum je Produkt |
| D5 | SBOM je Version |
| D6 | Schluesselverwaltung beim Hersteller |
| D7 | Technische Dokumentation / Konformitaetserklaerung je Produkt |
| D8 | **Mail-Abschaltung organisatorisch** (E14): Konto `send@viaxmail.de` sofort serverseitig einschraenken (nur bekannte Empfaenger, Mengenlimit, Ueberwachung; Passwort erst zum Abschalttermin aendern), Kundenliste vom Vertrieb (ca. 40 Mails/Tag, geschaetzt ca. 40 Geraete), Angebot 1 Jahr Cloud kostenlos, Kundenanschreiben, Abschalttermin; Kunden mit eigenem Mailserver: Sicherheitshinweis. Pruefen: kann der Server Mails/Alarme aus MQTT-Daten versenden, und wie werden SMTP-Geraete im Feld umgestellt (Fernwartung oder Service) |

## 3. Was wir zusaetzlich machen

| Nr | Punkt | Nutzen |
|---|---|---|
| Z1 | **Parameter-Handling** (Tabelle, Einzelwerte, Textdatei, A/B-Speicherung) | Server ohne Binaerlayout; loest nebenbei die verschiedenen fp-Layouts der Produkte (Textformat ist layoutunabhaengig) |
| Z2 | Messdaten bleiben beim Update erhalten | heute loescht jedes Update die Messdaten |
| Z3 | Lizenzfreier Build (GCC + CMSIS-Toolbox) | 0 EUR, Build-Server, drei Produkt-Ziele per Kommandozeile |
| Z4 | Notbetrieb im Bootloader (XMODEM, nur signiert) | Reparatur im Feld, Voraussetzung fuer CRP3 |
| Z5 | Secure Boot bei jedem Start | staerkerer Nachweis, 0,2-1,5 s Hochlauf |
| Z6 | Versionsanzeige Bootloader/App/Sicherheitszaehler | Service |
| Z7 | MPU/Stackpruefung mit RTX5 | Stackueberlaeufe werden erkannt |
| Z8 | **Zusammenfuehrung der Straenge** (Abschnitt 1) | jede Korrektur nur einmal; Voraussetzung, damit der Rest nicht fuenfmal anfaellt |

## 4. Reihenfolge

| Phase | Inhalt | Voraussetzung | Aufwand |
|---|---|---|---|
| **0 Entscheiden + Vorbereiten** | Entscheidungen E1-E13; `rst-start` und offene Branches nach `main`; Meldeweg D1; Gap-Analyse D2 beginnen | - | 1-2 Tage (Firmware) |
| **1 Zusammenfuehren** (AC5) | **zuerst P13 + P14 (Mail/SMS und USB-Stick raus, in der Basis 5.158, ca. 4-5 Tage)** - jede entfernte Zeile muss nicht mehr zusammengefuehrt werden; dann Z-a bis Z-d aus Abschnitt 1; danach gibt es nur noch eine Basis | 0 | 8-10 Wochen |
| **2 Krypto + Bootloader** (parallel zu 1) | Krypto messen -> E1; Abbild-Format mit Produkt-/HW-Kennung, Signier-Skript, Entwicklungsschluessel; Stufe 0; Bootloader A/B; API. Eigenes Projekt, gleich mit den neuen Werkzeugen | E1, E2, E4, E10 | 2-2,5 Wochen |
| **3 Werkzeugumstieg** | einmal fuer die gemeinsame Basis, alle drei Ziele; non_init je Produkt byte-gleich | 1 | 2-3 Wochen |
| **4 App auf Bootloader** | Linker 0x9000, vier Update-Wege -> Slot, Messdatenbereich, IAP-Sperre, Bestaetigung, Versionsanzeige | 2 + 3 | ca. 1 Woche |
| **5 Uebergang + Tests** | Uebergangs-Abbild je Produkt; Stromunterbrechung per Relais; falsche/alte/fremde Abbilder (auch Produkt vertauscht); alle Wege; fp- und Messdaten-Erhalt; CRP2 | 4 | 2 Wochen |
| **6 Haertung** | P6-P11 | 3 (kann vorgezogen werden) | 1-2 Wochen |
| **7 Parameter-Handling** | Z1 | 3 | 1,5-2 Wochen + Server |
| **8 Abschluss** | SBOM, Risikoanalyse, Supportzeitraum, techn. Doku je Produkt; Release aller Produkte aus der Basis | alles | offen |

Summe Firmware grob **18-23 Wochen** (davon 8-10 Zusammenfuehrung). Ohne Zusammenfuehrung waeren Werkzeugumstieg,
App-Umbau, Uebergang und Haertung je Strang einzeln faellig - bei vier bis fuenf aktiven Straengen deutlich mehr.

**Warum diese Reihenfolge:**
- Erst zusammenfuehren, dann Werkzeuge und Bootloader: alles Spaetere faellt nur einmal an.
- Zusammenfuehren auf AC5: jedes Ziel ist direkt mit der alten Release vergleichbar.
- Bootloader ist ein eigenes Projekt und kann parallel entstehen; er braucht nur das Kennungsschema und das
  Speicherlayout aller Platinen (E10).
- Bis zum Ende von Phase 5 werden die alten Straenge nur noch gewartet (Fehlerkorrekturen), keine neuen Funktionen,
  sonst laeuft die Zusammenfuehrung hinterher.

## 5. Entscheidungen

| Nr | Frage | Gebraucht fuer | Vorschlag |
|---|---|---|---|
| E1 | Signaturverfahren: ECDSA P-256 oder Ed25519 | Phase 2 | nach Messung |
| E2 | Werkzeug: AC6 (Keil-Lizenz) oder GCC (lizenzfrei) | 2, 3 | GCC, wenn kein uVision-Debugger gebraucht wird |
| E3 | Secure Boot bei jedem Start oder nur beim Update | 2 | nur beim Update, sonst Hash |
| E4 | CRP2 oder CRP3; Erstprogrammierung neuer Platinen | 2, 5 | CRP2 |
| E5 | Bedingung fuer "Update bestaetigt" | 4 | Parameter ok + erster Messzyklus |
| E6 | Erst-PIN | 6 | offen |
| E7 | BT: Pairing oder begruendete Ausnahme | 6 | offen |
| E8 | Wer baut ausser uns (Joachim, Fertigung, Build-PC) | 3 | klaeren |
| E9 | Welche Produkte/Platinen werden nach dem 11.12.2027 noch verkauft, welche nur noch gewartet? | 0, 1 | alle noch verkauften Produkte in die Basis; H6-Unterstuetzung nur, wenn Geraete im Feld das Update bekommen sollen |
| E10 | Speicherlayout aller Platinen (externer Datenflash, Sektor 7, non_init) gleich? | 2 | im Code jedes Strangs pruefen |
| E11 | ~~Eine Basis oder drei?~~ **Entschieden 2026-11-27: eine Basis**, zerlegt in Plattform- und Produkt-Bibliotheken mit festen Schnittstellen | 1 | erledigt |
| E12 | Wo liegt die gemeinsame Basis (Laird-Repo, Monorepo `Projects`, neues Repo)? | 1 | neues Repo oder `Projects`, Ausgangsstand Laird 5.158 |
| E13 | Versionsnummern nach dem Zusammenfuehren (gemeinsame Nachkommastellen?) | 1 | Produktziffer bleibt, Rest gemeinsam |
| E16 | **USB-Stick abschaffen?** Im Plan entschieden (Anwender 2026-11-30), mit Vertrieb noch abzustimmen (Kunden nutzen den Stick heute fuer Datenabholung/Updates vor Ort -> kuenftig Kabel, BT oder Cloud). Folgen: P14, Update-Wege 4 statt 5, Hardware-Punkte H1-H6 aus `USB_Analyse_2026-11.md` (USB-Umschalter fuer die naechste Platine) mit dem HW-Kollegen neu bewerten - ohne Host-Betrieb reicht evtl. reiner Geraetebetrieb am Kabel. Ein Werkzeug weniger im SBOM (MDK File System) | 1, 4 | im Plan: ja |
| E15 | **Geraet nur noch Englisch** (Anwendervorschlag 2026-11-30), Mehrsprachigkeit in viaApp/Cloud? Heute je Produkt 7 Sprachpakete (`sprachen/sictxt_*.c`, je 3 Sprachen) -> je Produkt bis zu 7 Abbilder; danach **ein Abbild je Produkt** (3 statt ca. 20 Abbilder bauen, testen, signieren), ca. 5-6 KB Flash frei, `fp.sprache` und Sprachumschaltung entfallen. Voraussetzung: viaApp zeigt keine Menuetexte des Geraets an - **erfuellt (Anwender 2026-11-30: die App hat eine eigene Oberflaeche)**. Noch pruefen: ob die App Textausgaben des Geraets **auswertet** (z. B. Banner, PIN-Abfrage, Menueueberschriften als Erkennungsmerkmal) - die aendern sich mit Englisch; dafuer feste, sprachunabhaengige Kennungen vorsehen. Zu klaeren: Wer arbeitet am Terminal (Service, Kunde vor Ort ohne App)? Bedienungsanleitung bleibt in Landessprache | 1 | offen |
| E14 | E-Mail-Versand (SMTP) abschalten? Heute Klartext: `AT+QIOPEN` (TCP, kein TLS), Port 25, `AUTH LOGIN` (Benutzer/Passwort nur Base64), Messdaten im Klartext, Standardserver smtp.viaxmail.de - erfuellt die Anforderung "sichere Kommunikation" (EN 18031-1/CRA) nicht | 1, 6 | abschalten; wer Mails braucht, bekommt sie vom MQTT-Server (Geraet -> MQTT/TLS -> Server -> Mail). Vorher klaeren, ob Geraete im Feld noch SMTP nutzen. Alternative SMTP ueber TLS (Port 465, `AT+QSSLOPEN` wie MQTT) ca. 1 Woche inkl. Test. **Entschieden (Anwender 2026-11-27): abschalten, Kunden schliessen das MQTT-Abo ab.** Achtung Bestand: Standardkonto `send@viaxmail.de` mit Passwort als Text in jeder Firmware (`T_dpass`, sictxt.h, auch in jeder verteilten sism.bin lesbar) -> serverseitig sofort einschraenken, Abschalttermin festlegen |
