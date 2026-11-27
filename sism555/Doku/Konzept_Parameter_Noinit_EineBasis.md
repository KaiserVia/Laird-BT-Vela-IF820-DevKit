# Konzept: Parameter (fp) und non_init-RAM bei einer gemeinsamen Code-Basis

Stand 2026-11-27, Entwurf. Gehoert zu `Arbeitsplan_Bootloader.md` (Zusammenfuehrung aller Produktstraenge). Der
Anwender nennt Parameter und .map-Datei als das groesste Problem der Zusammenfuehrung.

## 1. Das Problem hat drei Teile

| Teil | Heute | Warum es bei einer Basis kracht |
|---|---|---|
| **A: RAM ueber ein Update** | Nach `FIRM_UP_RES` (und `SLEEP_RES`) uebernimmt die neue Firmware `fp` **und alle anderen `__noinit`-Variablen** ungeprueft aus dem RAM (main.c, Warmstart: kein `InitParameter`, kein `InitSPIFlash`, keine I2C-Erkennung). Die Adressen stehen nur in der .map. | Jede Aenderung an der non_init-Belegung verschiebt Variablen (5.155: drei neue Variablen in hard.c -> Parameter verdreht). Beim Wechsel vario 2.55 -> gemeinsame Basis liegt alles woanders. Seit 5.156 faengt nur die Kennungspruefung von `fp` einen Teil ab. |
| **B: Layout im Speicher** | `fp` steht im AT45DB (`PARAMETERPAGE`) und als Kopie in Sektor 7 (0x7000), jeweils **im Layout des Produkts** | Layout, Groesse und Lage sind je Produkt verschieden (Tabelle 2). |
| **C: Layout nach aussen** | MQTT `configIn/parameter` und die Parameterdatei (XMODEM/Stick) sind der **Binaerblock**, Laenge genau `sizeof(fp)` | Der Server kennt je Produkt ein Layout. Eine Layoutaenderung braucht eine Server-Aenderung. |

## 2. Messung (2026-11-27, aus hard.h und den .map-Dateien)

| Strang | `FLASHKENNUNG` | `sizeof(fp)` | `PARAMBLOCKS` | `fp` im RAM | Felder |
|---|---|---|---|---|---|
| viasis 5.47 (H6) | 0xA5 | 2048 | 2 | 0x2007C024 | 118 |
| viasis 5.55 (J2) | 0xA5 | 2048 | 2 | 0x2007C028 | ca. 120 |
| Laird 5.158 (V2) | 0xA5 | 2048 | 2 | 0x2007C028 | 125 |
| viasis_lite 1.72 | 0x51 | 2048 | 2 | 0x2007C020 | 120 |
| vario 2.55 | 0xA9 | **3072** | **3** | 0x2007C020 | 128 |
| variom 3.44 / varswm 4.14 | 0xA1 | 3072 | 3 | 0x2007C020 | 128 |

`PARAKENNUNG` ist ueberall 221. **`FLASHKENNUNG` ist schon heute eine Produktkennung**, das hilft beim Erkennen alter
Bloecke.

Feldnamen Laird 5.158 gegen vario 2.55:
- **Gemeinsam:** ca. 116 Namen.
- **Nur Laird:** `radar`, `hfkanal`, `re_ms`, `re_vor`, `re_nach`, `mess_ms`, `autotime_off`, `symbol`, `fill2`.
  Das sind Plattformfunktionen (Via-2, HF-Kanal, Zeit), die die anderen Produkte spaeter auch brauchen.
- **Nur vario:** `symbole`, `symseq`, `maxsymbol`, `numfont`, `sprachtext`, `vunit`, `blockid1..3`, `pKennung2`.
  Das sind Produktfelder (Matrix-Anzeige).
- **Gleicher Name, andere Groesse:** `serno` 17/24, `comment` 81/156, `hwVersion` 6/12, `pVersion` 8/10,
  `smsno`/`smssc` 17/24.
- **Reihenfolge** ab dem zweiten Feld voellig verschieden -> die Binaerlayouts sind nicht kompatibel, die Namen schon.

## 3. Loesung

### L1 - RAM: ueber einen Firmwarewechsel wird kein RAM uebernommen (loest Teil A und das .map-Problem)

- Am Anfang des AHB-RAM ein kleiner **Kopf an fester Adresse** (`__at 0x2007C000`, Scatter-Datei: non_init beginnt
  dahinter): Magic + **Build-Kennung** (z. B. CRC ueber das Abbild, vom Bootloader-Kopf oder beim Build erzeugt).
- Beim Start nach `FIRM_UP_RES`: Stimmt die Build-Kennung nicht mit der eigenen ueberein -> **alle** `__noinit`-Daten
  wie nach dem Einschalten neu aufbauen (Parameter aus dem Flash, Flash-Geometrie, I2C-Erkennung). Ausgenommen werden
  nur die sichtbaren Teile des Einschaltens ("188" auf der Anzeige, Wartezeiten), damit ein Update im Feld
  unauffaellig bleibt.
- Nach `SLEEP_RES` (gleiche Firmware, Kennung passt) bleibt der Warmstart wie heute.
- **Folge:** Die non_init-Belegung darf sich von Version zu Version beliebig aendern. Der Vergleich der .map gegen
  die Vorversion und die Regel "keine neuen `__noinit` in hard.c" entfallen. Das gilt fuer alle Produkte und auch fuer
  den Wechsel alter Strang -> gemeinsame Basis: die alte Firmware kennt den Kopf nicht, die neue sieht "keine
  Kennung" und baut neu auf.
- **Voraussetzung, im Probelauf zu pruefen:** Jeder Update-Weg (RS232/USB/BT, Stick, MQTT) muss `fp` vor dem Neustart
  ins externe Flash geschrieben haben, sonst gehen Aenderungen verloren, die nur im RAM standen. Ebenso muss geprueft
  werden, welche `__noinit`-Werte bewusst ueber ein Update getragen werden (z. B. Update-Ergebnis fuer MQTT) - die
  wandern in den festen Kopf.

### L2 - Layout im Speicher: in zwei Stufen

**Stufe 1 (Zusammenfuehrung): das Layout ist eine Eigenschaft des Produkts.**

- Jede Produkt-Bibliothek bringt ihre `fp`-Struktur **byte-gleich wie heute** mit (`produkt/<name>/fp_layout.h`):
  gleiche `FLASHKENNUNG`, Groesse, `PARAMBLOCKS`. Gemeinsamer Kern und Plattform greifen nur ueber Feldnamen zu.
- Ein Feld, das der Kern benutzt, muss in **allen** Produkt-Strukturen existieren. Fehlt es, meldet der Compiler das
  beim Bauen des Produkt-Ziels -> die Probe liefert so die vollstaendige Liste.
- ~~Neue Plattformfelder in die Reserve der anderen Produkte~~ - **geht nicht** (Probe 2026-11-27): der vario-Block hat
  je 1-KB-Block nur **1 Fuellbyte** (`fillbytes1[1]`, `fillbyte[1]`), gebraucht werden 8 Byte. Stattdessen:
- **Plattform-Erweiterungsblock `fpx`:** eigene kleine Struktur mit **einem** Layout fuer alle Produkte (eigene
  Kennung, Layoutversion, CRC, Reserve), gespeichert neben dem Produktblock: im AT45DB in der freien Luecke vor den
  Parameterseiten (`FREEPAGE`, heute 5 KB frei) und im LPC-Sektor 7 hinter der fp-Kopie (4 KB Bereich, viasis belegt
  2 KB, vario 3 KB). Darin alle Plattformparameter, die neu dazukommen: heute `radar`, `hfkanal`, `re_ms`, `re_vor`,
  `re_nach`, `mess_ms`, `autotime_off`, spaeter Bootloader-/Sicherheitswerte.
  - Fehlt `fpx` (erster Start nach dem Wechsel), fuellt die Produkt-Bibliothek ihn einmal: viasis kopiert die Werte
    aus seinem heutigen fp, die anderen nehmen Standardwerte.
  - Der Produktblock `fp` bleibt unberuehrt, der Server auch. `fpx` geht spaeter ueber das Text-Format (Z1) nach aussen.
  - Damit ist `fpx` der erste Teil des gemeinsamen Layouts aus Stufe 2 - ohne Umrechnung des Altbestands.
- Unterschiedliche Stringlaengen: der Kern benutzt `sizeof(fp.serno)` statt fester Zahlen (Fundstellen suchen).
- Je Produkt **Offsets einfrieren**: zu jedem Feld eine Compile-Pruefung wie heute `fp_layout_frozen_check`
  (Typedef-Trick mit `offsetof`, AC5 kennt kein `_Static_assert`). Erzeugen laesst sich die Liste einmal je Produkt aus
  dem heutigen Stand.
- **Ergebnis:** keine Umrechnung, Server unveraendert, ein Update vario 2.55 -> gemeinsame Basis behaelt die
  Parameter, weil der Block im Flash unveraendert passt.

**Stufe 2 (spaeter, zusammen mit Parameter-Handling Z1): ein gemeinsames Layout.**

- Neue `FLASHKENNUNG` fuer das gemeinsame Layout. Die alten Layouts bleiben als schreibgeschuetzte Header erhalten,
  ein Umrechner kopiert Feld fuer Feld nach Namen (einmal beim ersten Start).
- Der Umrechnungsschritt wird mit dem **Bootloader-Uebergang** zusammengelegt: ein riskanter Einschnitt statt zwei.
- Voraussetzung: Server/Parameterdatei arbeiten mit Text (`name=wert`, Z1). Dann ist das Binaerlayout ein internes
  Detail und darf sich aendern.

### L3 - nach aussen

Stufe 1: Binaerblock je Produkt bleibt wie heute. Stufe 2: Text ueber `configIn/set` und Parameterdatei, alter Blockweg
nur noch zum Lesen fuer Altbestand.

## 3a. Ergebnis der Probe (2026-11-27, Branch `WEGWERF/probe-eine-basis`)

- `fp`-Struktur samt Groessenkonstanten aus hard.h nach `produkt/viasis/fp_layout.h` verschoben, Auswahl ueber
  `produkt/produkt.h`: viasis-Abbild **bis auf den Build-Zeitstempel identisch**, non_init-Belegung identisch.
- Kern (Laird 5.158) gegen `produkt/vario/fp_layout.h` (vario 2.55, 3 KB) gebaut: **95 Fehler, alle aus 8 Feldern plus
  2 Texten**:

| Feld | Stellen | Zuordnung |
|---|---|---|
| `radar` | 44 (hftrack, lightsens, sictst, i2cm, hard, libtool, sicom ...) | Plattform -> `fpx` |
| `symbol` (viasis: Anzahl LED-Symbole) | 16 (sicom 12, flash, libtool, measure) | Produkt (Anzeige-Bibliothek; vario hat `symbole`) |
| `autotime_off` | 8 | Plattform -> `fpx` |
| `mess_ms`, `re_ms`, `hfkanal`, `re_vor`, `re_nach` | 25 (fast nur hftrack) | Plattform (Via-2) -> `fpx` |
| Texte `sictxt` | 2 | Schalterbezeichner laenger als `SWLEN` 28 bei vario -> Produkttexte |

- Alle anderen ca. 116 Felder passen ueber den Namen. Die Kopplung zwischen Kern und Produktlayout ist also klein.

## 4. Was die Probe-Zusammenfuehrung dazu pruefen soll

1. Kern gegen die vario-Struktur bauen: Liste fehlender Felder und Stellen mit festen Laengen.
2. Reserve in den vario-/lite-Bloecken fuer die neuen Plattformfelder.
3. L1 umsetzen (fester Kopf, Build-Kennung) und am Board testen: Update von alter auf neue Firmware desselben
   Produkts, Update Basis -> Basis mit geaenderter non_init-Belegung, Tiefschlaf.
4. Welche Update-Wege `fp` vor dem Neustart sichern.
