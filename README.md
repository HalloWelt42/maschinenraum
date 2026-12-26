# Maschinenraum

Ein Ort für alle KI-Dienste eines Rechners, die neben einem Modell-Läufer laufen: Sprachsynthese, Spracherkennung,
Bilderzeugung, Musik und was sonst ein Modell hält und eine Fähigkeit anbietet. Statt dass jedes Projekt seine Modelle
irgendwo im Hintergrund lädt, stehen sie hier in einer Liste: was läuft, wie viel Speicher es belegt, starten,
anhalten, neu starten, Protokoll lesen. Dazu der Speicher des ganzen Rechners nach Herkunft.

Der Maschinenraum nimmt nur KI-Dienste an: jede Dienstdatei braucht mindestens eine Fähigkeit. Eigene Webapps, ihre
Datenbanken und Docker verwaltet das [Stellwerk](https://github.com/HalloWelt42/stellwerk); sie nutzen KI nur über die
Leitstelle.

- **Oberfläche im Browser** unter `http://127.0.0.1:8540/`, nur auf diesem Rechner erreichbar.
- **Menüleistensymbol** auf dem Mac: zeigt die KI-Dienste mit Zustand und Speicher und öffnet die Weboberflächen von
  Maschinenraum, Stellwerk und Leitstelle. Geschaltet wird dort, nicht im Symbol: KI-Dienste in der Oberfläche des
  Maschinenraums (oder von der Leitstelle), die Apps allein im Stellwerk.
- **Übersteht Neustarts:** läuft als launchd- oder systemd-Dienst; was laufen soll, startet wieder.
- **Abstürze** werden mit Pausen neu gestartet; stürzt ein Dienst zu oft ab, bleibt er aus.
- **Optional mit Leitstelle:** eine Leitstelle im Netz kann die Dienste mit einplanen, starten und anhalten
  und sieht den echten Speicher dieses Rechners. Ohne sie arbeitet der Maschinenraum genauso.

## Zusammenspiel mit der Leitstelle

Maschinenraum und [Leitstelle](https://github.com/HalloWelt42/leitstelle) gehören zusammen. Die Leitstelle ist die
zentrale Steuerung und Überwachung: sie sorgt dafür, dass Ressourcen nicht überlaufen, verteilt die Arbeit und greift
ein, wo es nötig ist; sie muss dafür nicht jedes Bit durchschleifen. Den Modell-Läufer eines Rechners spricht sie
direkt an. Der Maschinenraum ist je Rechner die zweite Stelle daneben: Er bündelt alle übrigen KI-Modelle und Dienste,
die nicht im Modell-Läufer laufen, etwa die des [Klangwerks](https://github.com/HalloWelt42/klangwerk), meldet sie der
Leitstelle als alternative Anbindung und ist für sich allein bedienbar. Dazu misst er für die Leitstelle, was sie zum
Eingreifen braucht: echten Speicher, Zugriffe am Leitstand vorbei und die Last des Läufers und des Rechners.

```
Webapps (Stellwerk)  ->  Leitstelle  ->  Modell-Läufer      (Sprachmodelle)
                                     ->  Maschinenraum      (übrige KI-Dienste, je Rechner)
```

Starten, Anhalten, Abhängigkeiten, Neustarts, Sollzustand und Prozessmessung teilen sich Maschinenraum und Stellwerk
über den [Dienstkern](https://github.com/HalloWelt42/dienstkern).

Weil die Namen ähnlich klingen, steht neben jedem Namen ein Kurzzweck: Maschinenraum · KI-Dienste, Stellwerk ·
App-Steuerung, Leitstelle · KI-Vermittlung. Beim Maschinenraum stehen Name und Kurzzweck an einer Stelle,
`frontend/marke.ts`; Kopfzeile, Tab-Titel und Manifest der installierten Web-App lesen sie dort. Das Menüleistensymbol
beschriftet jeden Knopf zum Öffnen mit dem Namen, den die Oberfläche in ihrem Manifest (`site.webmanifest`) selbst
nennt, bis dahin mit dem bekannten Namen.

## Installieren

Python 3.11 oder neuer; für die Oberfläche Node, für das Menüleistensymbol die Befehlszeilenwerkzeuge von Xcode.

```bash
git clone https://github.com/HalloWelt42/maschinenraum.git && cd maschinenraum && ./installieren.sh
```

Das Skript legt den Ordner `~/Maschinenraum` an, installiert das Programm in ein eigenes venv und richtet es als
Dienst ein. Derselbe Befehl aktualisiert; Dienstdateien, Einstellungen und Sollzustand bleiben.

## Der Ordner

| Pfad | Inhalt |
|---|---|
| `einstellungen.toml` | Port der Oberfläche, Messtakt, Neustartregeln, Schlaf, optional die Leitstelle |
| `dienste/<kennung>.toml` | je KI-Dienst eine Datei; der Dateiname ist die Kennung |
| `protokolle/maschinenraum.log` | Ausgabe des Maschinenraums |
| `protokolle/<kennung>.log` | Ausgabe des Dienstes |
| `zustand.json` | Sollzustand je Dienst und gemessene Höchstwerte |
| `betrieb/<kennung>.toml` | Steuerprogramme des Rechners (etwa das Stellwerk), von deren Installation eingetragen |
| `betrieb.json` | Sollzustand der Steuerprogramme |
| `modelle/` | Modellablage des Rechners: die Modelldateien aller Dienste an einem Ort (siehe unten) |
| `schluessel` | Schlüssel für die Leitstelle, nur für den Benutzer lesbar; jeder Rechner braucht seinen eigenen (in der Leitstelle auf der Karte des Rechners ausgestellt). Einen Ordner mit Schlüssel auf einen zweiten Mac kopieren heißt: beide melden sich als derselbe Rechner und trennen sich gegenseitig |

Neue oder geänderte Dienstdateien liest der Maschinenraum im nächsten Takt; ein Neustart ist nicht nötig. Stand
ohne Oberfläche:

```bash
~/Maschinenraum/.venv/bin/maschinenraum --liste
```

## Modellablage

Alle Modelle außerhalb des Modell-Läufers liegen an einem Ort, `modelle/` im Ordner des Maschinenraums, nach Art
geordnet (`bild/`, `musik/`, `sprache/`) und mit `huggingface/` als Zwischenspeicher von Hugging Face. Jeder Dienst
bekommt dafür zwei Variablen in seine Umgebung:

| Variable | Wert |
|---|---|
| `MASCHINENRAUM_MODELLE` | der Ordner `modelle/`; in der Dienstdatei als `$MASCHINENRAUM_MODELLE` nutzbar |
| `HF_HUB_CACHE` | `modelle/huggingface`: Modelle von Hugging Face landen hier statt in `~/.cache/huggingface` (Anmeldedaten bleiben dort) |

Einträge unter `[umgebung]` in der Dienstdatei gehen vor. Programme, die nicht im Maschinenraum laufen, zeigen mit
einer eigenen Einstellung auf denselben Ordner, damit kein Modell zweimal auf der Platte liegt.

## Dienstdatei

Beispiel: [beispiele/bildwerkstatt.toml](beispiele/bildwerkstatt.toml). Unbekannte Felder und Dateien ohne Fähigkeit
werden mit einer lesbaren Meldung übergangen.

| Feld | Vorgabe | Bedeutung |
|---|---|---|
| `name` | Pflicht | der echte Modellname, etwa `Whisper Large V3`; ohne Modell die Aufgabe (`Tonbearbeitung`). Die Aufgabe (Spracherkennung, Sprachausgabe, Bilderzeugung ...) leitet der Maschinenraum aus den Fähigkeiten ab und zeigt sie klein dahinter: "Whisper Large V3 · Spracherkennung"; sie gehört nicht in den Namen |
| `ordner` | Pflicht | Arbeitsordner; `~` und `$VAR` werden aufgelöst |
| `befehl` | Pflicht | Programm und Argumente als Liste; ein relativer Programmpfad gilt ab `ordner`; `$NAME` kommt aus der Umgebung des Dienstes (auch aus `umgebung_datei`) |
| `vorher` | leer | Befehl, der vor jedem Start einmal läuft |
| `beschreibung` | leer | ein Satz: wofür der Dienst gemacht ist; steht in der Oberfläche und geht als Zweck der Selbstauskunft an die Leitstelle |
| `oberflaeche` | keine | Adresse einer eigenen Oberfläche des Dienstes; die Karte bekommt einen Knopf zum Öffnen |
| `port` | keiner | erreichbar heißt: der Port nimmt Verbindungen an (IPv4 oder IPv6) |
| `pruefadresse` | keine | strenger: eine Antwort unter 500 von dieser Adresse. Antwortet sie mit 500 oder mehr und JSON mit `zustand` `gestoert` oder `ohne_zugang` (so melden Klangwerk und Bildwerk etwa ein fehlendes Modell), endet der Start sofort mit ihrer `meldung` |
| `faehigkeiten` | Pflicht | mindestens eine: `stimme`, `stimme_klonen`, `hoeren`, `sprecher_erkennen`, `sprecher_trennen`, `bild_erzeugen`, `musik`, `vektorsuche` (ein Vektorspeicher, HELF-521), `nachbewerten` (ein Reranker, HELF-542), ... |
| `eignung` | leer | wofür er besonders taugt, Wörter aus `denken`, `programmieren`, `lange_texte`, `schnell`, `gruendlich` (Selbstauskunft) |
| `sprachen` | leer | Sprachen, die er kann, als Kürzel nach ISO 639-1 (`de`, `en`); leer heißt nicht angegeben (Selbstauskunft) |
| `plaetze` | 1 | so viele Anfragen nimmt er gleichzeitig an; die Leitstelle teilt danach zu |
| `plaetze_je_anwendung` | leer | davon höchstens so viele für eine Anwendung zugleich (etwa 2 von 4 beim ffmpeg-Dienst); leer: ohne Grenze |
| `instanzen` | 1 | so viele Prozesse darf die Leitstelle bei Andrang starten; Instanz n heißt `<kennung>.<n>`, läuft auf `port + 100 (n-1)` und bekommt ihren Port in `MASCHINENRAUM_PORT` (im `befehl` als `$MASCHINENRAUM_PORT`, Pflicht ab 2). Weitere Instanzen folgen der Datei; angehalten sind sie weg, nach einem Neustart des Maschinenraums werden laufende wiedergefunden (siehe unten) |
| `speicher_gb` | 1 | Anmeldung: was der Dienst bei der Arbeit braucht; Grundlage der Planung und der harten Grenze (ehrlich angeben, die Oberfläche zeigt die gemessene Spitze daneben) |
| `speicher_grenze_gb` | leer | eigene harte Grenze; leer: `speicher_gb` mal Faktor plus Zuschlag (Speicherschutz) |
| `sperre_s` | leer | so lange bleibt der Dienst nach einem Abbruch durch die Speicherwache gesperrt, danach darf er wieder starten; leer: bis die Sperre von Hand aufgehoben ist |
| `startzeit_s` | 120 | so lange darf der Start ohne Fortschritt dauern, bis er erreichbar ist. Fortschritt: der Dienst rechnet ab `aktiv_ab_prozent` oder sein Speicher wächst; ein Modell über Links aufs Hauptlager lädt fast ohne Rechenlast, sein Speicher wächst aber stetig |
| `startzeit_hoechstens_s` | dreimal `startzeit_s` | länger dauert kein Start, auch wenn er noch vorankommt; nie kleiner als `startzeit_s` |
| `anhaltezeit_s` | 20 | so lange darf das Beenden dauern, danach hart |
| `umgebung` | leer | zusätzliche Umgebungsvariablen |
| `umgebung_datei` | keine | Datei mit Zeilen `NAME=WERT`, zum Beispiel die `.env` eines Projekts |
| `pfad` | übliche Systempfade | Suchpfad für Programme |
| `neustart` | ja | nach einem Absturz neu starten, solange der Dienst laufen soll |
| `leitstelle_anhalten` | ja | die Leitstelle darf ihn anhalten, wenn ein Modell den Speicher braucht und er nicht arbeitet; nein: nur hier von Hand |
| `heimnetz` | nein | der Dienst greift selbst auf Adressen im Heimnetz zu (ffmpeg liest die Dateien der Apps). Unter macOS startet er nach einem Neustart des Maschinenraums frisch: ein verwaister Prozess verliert die Freigabe "Lokales Netzwerk" |
| `aktiv_ab_prozent` | 5 | ab dieser Prozessorlast (Prozent eines Kerns) gilt er als arbeitend; arbeitende Dienste hält die Leitstelle nicht an |
| `steuerung` | prozess | `prozess`: der Befehl ist der Dienst und läuft, bis er angehalten wird. `befehle`: der Befehl startet etwas und kehrt zurück |
| `pruefbefehl` | keiner | erreichbar heißt: dieser Befehl endet mit 0 |
| `anhaltebefehl` | keiner | hält den Dienst mit einem Befehl an statt per Signal; Pflicht bei `befehle` |
| `prozessmuster` | keines | regulärer Ausdruck auf die Befehlszeile der Prozesse, deren Speicher zählt (bei `befehle`) |
| `braucht` | leer | Kennungen von Diensten, die vorher laufen müssen; sie werden mitgestartet |
| `modellpruefung` | leer | Befehl, der ohne Laden und ohne Netz prüft, ob das Modell des Dienstes da ist (siehe Modellstand); leer: ungeprüft |


## Nur KI-Dienste

Jeder Dienst hat mindestens eine Fähigkeit: Die Leitstelle sieht ihn, kann ihn starten, anhalten und Anfragen über
die Durchleitung an ihn richten. Sie vermittelt nur Fähigkeiten; sie lädt selbst nie ein Modell. Programme ohne
Fähigkeit (Oberflächen und Backends eigener Webapps, ihre Datenbanken, Docker) gehören nicht hierher, sondern ins
Stellwerk; eine solche Datei übergeht der Maschinenraum mit einem Hinweis.

## Betrieb: Steuerprogramme

Neben den KI-Diensten startet, hält an und öffnet der Maschinenraum die Steuerprogramme des Rechners, zuerst das
[Stellwerk](https://github.com/HalloWelt42/stellwerk), das die eigenen Webapps startet. Ein Steuerprogramm trägt sich
bei seiner Installation unter `betrieb/` ein (Felder wie eine Dienstdatei, ohne Fähigkeiten; meist `steuerung =
"befehle"` mit dem Start- und Anhaltebefehl des Systemdienstes). Steuerprogramme sind keine KI: die Leitstelle sieht
sie nie. Im Menüleistensymbol hat jedes laufende Steuerprogramm mit Oberfläche einen Knopf zum Öffnen; geschaltet
werden Steuerprogramme in der Oberfläche des Maschinenraums, die Apps allein im Stellwerk.

| Aufruf | Wirkung |
|---|---|
| `POST /api/betrieb/<kennung>/starten`, `/anhalten`, `/neustarten` | Steuerprogramm schalten |
| `GET /api/betrieb/<kennung>/protokoll` | Ausgabe der Start- und Anhaltebefehle |

## Abgrenzung je Dienst

Jeder Dienst läuft in eigener Sitzung und Prozessgruppe, im eigenen Arbeitsordner, mit eigener Umgebung (nur
Suchpfad, Heimordner, Sprache und was die Datei nennt) und schreibt in eine eigene Protokolldatei. Anhalten
trifft genau seine Prozessgruppe: erst freundlich, nach `anhaltezeit_s` hart. Dienste, die die Grafik des Mac
nutzen, laufen nativ; Container haben dort keinen Zugriff auf die Grafik.

Läuft ein Dienst schon, ohne vom Maschinenraum gestartet zu sein (sein Port antwortet), übernimmt er ihn:
er misst ihn und kann ihn anhalten (den lauschenden Prozess und dessen Nachfahren), startet ihn aber nicht
doppelt. Der nächste Start geschieht dann durch den Maschinenraum.

Weitere Instanzen (`<kennung>.<n>`) startet die Leitstelle; welche laufen, steht im Sollzustand (`zustand.json`, mit
Prozessgruppe) und an ihren Ports. Beim Start findet der Maschinenraum sie dort wieder: was noch läuft, übernimmt er
(eigene Gruppe, sonst Port, wie bei der Grundinstanz) und meldet es der Leitstelle; was nicht mehr läuft, vergisst er,
ohne es neu zu starten (die Leitstelle startet bei Bedarf); was über der Höchstzahl der Dienstdatei läuft und
nachweislich von ihm stammt (eigene Gruppe), beendet er. Ein fremdes Programm auf dem Port einer solchen Stufe bleibt
unberührt. Erst wenn alles Laufende übernommen ist, beginnt die Beobachtung; vorher hielte sie eigene Dienste für fremd.


## Modellstand

Ob das Modell eines Dienstes da ist, sagt der Dienst selbst: seine Dienstdatei nennt unter `modellpruefung` einen
Befehl, der ohne Laden und ohne Netz prüft (Klangwerk und Bildwerk: `<dienst> --pruefen`). Er läuft im `ordner` mit der
Umgebung des Dienstes. Rückgabe 0 heißt vorhanden, 1 heißt fehlt; die letzte Zeile der Ausgabe ist der Grund (eine
führende Marke `vorhanden:` oder `fehlt:` gehört nicht dazu). Jede andere Rückgabe, eine Zeitüberschreitung (60 s)
oder ein Befehl, der nicht startet, heißt ungeprüft: der Dienst startet wie ohne Prüfung, das Protokoll nennt den
Fehler.

- **Wann:** Die Modellwache prüft neu, sobald sich die Modellablage ändert, sonst alle 10 Minuten. Den Wechsel erkennt
  sie im Messtakt an einem Fingerabdruck aus den Ordnern der Ablage und den Wurzeln der Ziele ihrer Links (etwa das
  eingehängte Hauptlager unter `/Volumes`); dafür liest sie keine Datei übers Netz. Vor jedem Start fragt sie einen
  frischen Stand ab.
- **Fehlt das Modell:** Der Dienst startet nicht, auf keinem Weg (von Hand, Leitstelle, Sollzustand, Neustart,
  Abhängigkeit); die Absage kommt sofort mit "Modell fehlt: Grund". Er bleibt aus, die Oberfläche zeigt den Grund in
  seiner Meldung. Links ins Leere (ausgelagert mit Links, Hauptlager nicht eingehängt) zählen als fehlend.
- **Kommt es zurück:** Der Dienst ist ohne Eingriff wieder startbar; ein älterer Startfehler verschwindet.
- **Leitstelle:** Der Bericht `knoten.dienste` nennt je Dienst `modell` mit `stand` (vorhanden, fehlt, ungeprueft) und
  `grund`; ein neuer Stand geht sofort hinaus. Die Leitstelle blendet Dienste ohne Modell in den Listen für Apps aus.

## Speicherbedarf

Je Dienst gibt es zwei Zahlen. **Jetzt** ist, was seine Prozesse gerade belegen. **Bedarf** ist, was er laufend
braucht: der Wert, mit dem 80 Prozent der jüngsten Arbeitsphasen auskamen, mindestens die Anmeldung `speicher_gb` der
Dienstdatei. Viele Dienste laden ihre Modelle erst beim ersten Auftrag; gleich nach dem Start belegen sie wenig. Eine
Leitstelle plant deshalb mit dem Bedarf und hält so Platz frei, rechnet aber nur den Ist-Wert als belegt. Die Oberfläche
zeigt neben der Anmeldung die höchste gemessene Spitze; liegt sie deutlich darüber, ist sie markiert.

## Speicherschutz

Die Anmeldung `speicher_gb` ist auch eine Zusage: jeder Dienst hat eine **harte Grenze**, `speicher_grenze_gb` der
Dienstdatei oder sonst `speicher_gb` mal `faktor` plus `zuschlag_gb` (Vorgabe 1,5 und 4 GB). Die Speicherwache misst
jede Sekunde den physischen Fußabdruck aller Prozesse eines Dienstes (auf dem Mac samt Grafikspeicher, für MLX wie für
torch). Liegt ein Dienst über seiner Grenze, oder wird der Rechner knapp (freier Anteil unter
`frei_mindestens_prozent`, kritischer Speicherdruck, aktives Auslagern schneller als `swap_zuwachs_gb_je_min` oder bei
Druck länger als `swap_geduldet_s` laufend mehr als `swap_dauer_gb_je_min`, belegte Auslagerung über
`swap_hoechstens_gb` nur bei Druck), beendet sie den Dienst, der am weitesten über seiner Anmeldung liegt, sofort und
hart, nachdem sie der Leitstelle die Sperre gemeldet hat. Gezählt wird, was gerade ausgelagert wird (Zähler des Systems,
wie vm_stat Swapouts), nicht der Bestand: macOS baut alte, ruhende Auslagerung nur langsam ab (HELF-149). Kurzes, wenig
Auslagern wird geduldet; wer im Rahmen seiner Anmeldung bleibt, wird nie beendet.

Danach ist der Dienst **gesperrt**, mit Grund und Zeit im Stand (übersteht Neustarts): kein Sollzustand, keine
Absturzregel, kein Befehl der Leitstelle und keine Abhängigkeit startet ihn. Ein Auftrag, der gerade lief, endet bei der
Leitstelle mit 507 `speicher`, neue mit 423 `dienst_gesperrt`. Die Sperre hebt nur ein Mensch in der Oberfläche auf
("Sperre aufheben"); gestartet wird damit noch nichts.

Zusätzlich bekommt jeder Dienst seine Grenze beim Start selbst (`grenze_im_prozess`): `MASCHINENRAUM_SPEICHER_GRENZE_GB`
(ein MLX-Dienst setzt damit sein eigenes Limit) und für torch auf der Grafik `PYTORCH_MPS_HIGH_WATERMARK_RATIO` als
Grenze je empfohlener Arbeitsmenge der Grafik, dazu `PYTORCH_MPS_LOW_WATERMARK_RATIO` (`aufraeumen_anteil` davon). torch
scheitert dann mit einem Fehler, statt weiterzuwachsen; ohne Angabe räumt es erst beim 1,4-Fachen auf. Einträge der
Dienstdatei gehen vor.

## Einstellungen

`einstellungen.toml` schreibt der Maschinenraum selbst, wenn die Oberfläche etwas ändert. Abschnitte und Vorgaben:

| Abschnitt | Feld | Vorgabe | Bedeutung |
|---|---|---|---|
| | `name` | Rechnername | Anzeigename |
| `oberflaeche` | `adresse`, `port` | 127.0.0.1, 8540 | wo die Oberfläche lauscht; nur 127.0.0.1 ist vor dem Netz geschützt |
| `messung` | `takt_s` | 5 | Abstand der Messungen und der Dienstprüfung |
| `messung` | `macmon` | ja | auf dem Mac Grafik, Temperatur und Leistung über macmon, wenn installiert |
| `neustart` | `pausen_s` | 5, 30, 120 | Pausen vor dem ersten, zweiten, dritten Neustart nach Absturz |
| `neustart` | `fenster_s`, `im_fenster` | 600, 3 | mehr Abstürze im Zeitraum: der Dienst bleibt aus |
| `leitstelle` | `adresse` | keine | Basisadresse einer Leitstelle; den Schlüssel trägt man in der Oberfläche ein |
| `durchleitung` | `adresse`, `port` | 0.0.0.0, 8541 | Weg der Leitstelle zu den Diensten und zum Läufer, nur mit Schlüssel; TLS, wenn `zertifikate/durchleitung.pem` und `durchleitung-schluessel.pem` da sind (tools/zertifikat.sh) |
| `nachbar` | `modell_laeufer` | http://127.0.0.1:1234 | Modell-Läufer auf diesem Rechner: angezeigt und beobachtet (Zugriffe am Leitstand vorbei, Last seiner Prozesse) |
| `nachbar` | `stellwerk` | http://127.0.0.1:8550 | Stellwerk auf diesem Rechner: im Takt der Beobachtung gelesen (nur lesend); Prozesse seiner Apps zählen weder als fremder Speicher noch als Fremdlast, ihre Last geht an die Leitstelle; leer: keins |
| `beobachtung` | `aktiv` | ja | der Leitstelle melden, was an ihr vorbei auf Modelle dieses Rechners zugreift und wie belastet Läufer und Rechner sind |
| `beobachtung` | `takt_s` | 15 | Abstand der Beobachtungen, eigener Takt neben den Messwerten (von Beginn zu Beginn); zugleich die Frist für die Messung des Docker-Rechners |
| `beobachtung` | `docker` | ja | mit der Last die des Docker-Rechners melden: Kerne, Speicher und je Container Prozessorlast und Speicher |
| `beobachtung` | `schwelle_gb` | 2 | ab so viel Speicher gilt ein Programm außerhalb von Diensten und Läufer als möglicher Modellträger |
| `beobachtung` | `ausnahmen` | Browser, virtuelle Maschinen | Teile der Befehlszeile, die nie als Speicherverbraucher gemeldet werden |
| `beobachtung` | `modelldateien` | .gguf, .safetensors | Endungen von Modelldateien: ein Prozess des Läufers, der eine davon offen hat, ist ein Arbeiter |
| `beobachtung` | `arbeiter_bibliotheken` | /extensions/backends/ | Ordnerteile im Pfad von Bibliotheken eines Rechenwerks: ein Prozess des Läufers, der eine Bibliothek daraus geladen hat, ist ein Arbeiter, auch ohne offene Modelldatei |
| `beobachtung` | `anhaltezeit_s` | 10 | so lange darf ein Arbeiter des Läufers nach der Bitte um Beenden aufräumen, dann wird er hart beendet |
| `speicherschutz` | `aktiv`, `takt_s` | ja, 1 | Speicherwache an, Abstand der Messungen |
| `speicherschutz` | `faktor`, `zuschlag_gb` | 1,5, 4 | Grenze ohne `speicher_grenze_gb`: `speicher_gb` mal Faktor plus Zuschlag |
| `speicherschutz` | `frei_mindestens_prozent`, `druck_kritisch` | 8, ja | darunter frei oder bei kritischem Druck gilt der Rechner als knapp |
| `speicherschutz` | `ueberschuss_mindestens_gb` | 1 | bei knappem Rechner nur ein Dienst, der so weit über seiner Anmeldung liegt |
| `speicherschutz` | `swap_hoechstens_gb` | 24 | mehr belegte Auslagerung gilt als knapp, nur bei Speicherdruck (0: aus) |
| `speicherschutz` | `swap_dauer_gb_je_min`, `swap_geduldet_s`, `swap_dauer_nur_bei_druck` | 0,5, 300, ja | laufendes Auslagern über so viel GB je Minute höchstens so lange am Stück (nur bei Speicherdruck; 0: aus) |
| `speicherschutz` | `swap_zuwachs_gb_je_min`, `swap_zuwachs_fenster_s` | 4, 60 | schnelleres Auslagern (GB je Minute) gilt sofort als knapp (0: aus) |
| `speicherschutz` | `grenze_im_prozess`, `aufraeumen_anteil` | ja, 0,8 | Grenze auch in der Umgebung des Dienstes (siehe Speicherschutz) |
| `schlaf` | `melden` | ja | auf dem Mac: beim Einschlafen der Leitstelle melden; Aufträge warten dann in den Apps, bis er wach ist |
| `schlaf` | `leerlauf_aufschieben` | ja | solange die Leitstelle über diesen Rechner rechnen lässt, kein Schlaf nach Leerlauf; Deckel, Menü und Ein-Taste wirken weiter |

## Schlaf des Rechners

Der Maschinenraum erkennt selbst, wann der Mac einschläft und aufwacht (Energieverwaltung von macOS, ohne die
Menüleiste). Vor dem Einschlafen meldet er der Leitstelle `knoten.schlaeft` und schließt die Verbindung; die Leitstelle
lässt Aufträge dann nicht scheitern, sondern sagt den Apps, dass sie warten sollen, bis er wach ist. Nach dem Aufwachen
verbindet er sich sofort neu (bei einem kurzen Erwachen ohne Bildschirm, Power Nap, nicht). Kommt keine Weckmeldung,
gilt er nach zwei Minuten Wachzeit als wach, aber erst, wenn er ganz wach ist (mit Bildschirm); im Halbschlaf bei
zugeklapptem Deckel fragt er alle zehn Sekunden neu. Aus dem Halbschlaf schläft macOS ohne Meldung wieder ein, eine dort
aufgebaute Verbindung risse unbemerkt ab. Schlaf nach Leerlauf schiebt er auf, solange eine Anfrage der Leitstelle
durch ihn läuft (Einstellung `schlaf.leerlauf_aufschieben`).

## Nur über die Leitstelle

Ist eine Leitstelle eingetragen, ist sie der einzige Weg zu den Diensten: Die Dienste lauschen nur auf diesem
Rechner (`127.0.0.1`), Anwendungen rufen die Leitstelle (`/v1/dienste/<kennung>/<pfad>`), und die Leitstelle reicht
über die **Durchleitung** des Maschinenraums durch (Port 8541, Abschnitt `durchleitung` der Einstellungen). Die
Durchleitung nimmt nur Anfragen mit dem Schlüssel dieses Maschinenraums an und nur an Dienste, die laufen; Anfrage
und Antwort gehen unverändert hindurch, auch Audio und Bilder. Bricht die Leitstelle einen Auftrag ab (die Anwendung
ist gegangen oder er wurde gestoppt), schließt die Durchleitung auch ihre Verbindung zum Dienst, selbst wenn er noch
rechnet und noch nichts geantwortet hat; ein Dienst, der darauf achtet (etwa das Bildwerk), hört dann sofort auf. Die Leitstelle startet einen Dienst dabei bei Bedarf,
plant seinen Speicher ein und hält ihn bei Speichernot wieder an, wenn seine Dienstdatei das erlaubt. Den
Modell-Läufer erreicht die Leitstelle ebenfalls nur hier, unter dem reservierten Namen `_laeufer` (Ziel aus
`nachbar.modell_laeufer`; ein Weg je Rechner, HELF-166); er lauscht dann nur auf diesem Rechner. Mit dem Zertifikat der
Hausstelle im Ordner `zertifikate` spricht die Durchleitung TLS und meldet das der Leitstelle (`durchleitung_tls`);
ausgestellt wird es am Mac mit der Hausstelle mit `tools/zertifikat.sh [benutzer@adresse]`.

## Am Leitstand vorbei

In eigenem Takt (`beobachtung.takt_s`) meldet der Maschinenraum der Leitstelle (`knoten.fremde`), was an ihr vorbei auf Modelle dieses
Rechners zugreift:

- Verbindungen zum Modell-Läufer, die nicht vom Maschinenraum kommen: ein Programm auf diesem Rechner mit Name,
  Prozess und Arbeitsordner oder eine Adresse im Netz. Ist es die Adresse des Rechners der Leitstelle, steht das dabei
  (meist ist es die Leitstelle selbst, die den Läufer direkt anspricht; das deutet sie selbst).
- Programme mit viel Speicher (ab `beobachtung.schwelle_gb`), die weder Dienst des Maschinenraums noch Teil des Läufers
  noch Prozess einer App des Stellwerks sind, etwa ein Bild- oder Sprachmodell im eigenen Prozess. Browser und
  virtuelle Maschinen stehen in den Ausnahmen. Spricht ein Prozess einer App den Läufer direkt an, bleibt das eine
  Umgehung wie jede andere.

Gemessen wird mit `lsof` und der Prozesstabelle; ohne `lsof` meldet er, dass er nicht beobachten kann.

## Last des Läufers, der Apps, des Rechners und des Docker-Rechners

Im selben Takt und aus derselben Aufnahme (Stand des Stellwerks, ein Aufruf von `ps`, einer von `lsof` am Läufer-Port)
meldet der Maschinenraum der Leitstelle die Last (`knoten.last`). Er misst nur; was daraus folgt, entscheidet die
Leitstelle.

- Je Prozess des Läufers (der Prozess am Läufer-Port samt Nachfahren): Name, Rolle, Modelldatei, Prozessorlast und
  Speicher. Rollen: `haupt` lauscht am Port, `arbeiter` ist eine geladene Instanz, `sonstig` ist alles andere, etwa das
  Fenster. Ein Arbeiter hat eine Modelldatei offen (Endungen aus `beobachtung.modelldateien`) oder eine Bibliothek
  eines Rechenwerks geladen (Ordnerteile aus `beobachtung.arbeiter_bibliotheken`, Spalte `txt` von `lsof`). Das zweite
  Merkmal braucht es für Rechenwerke, die das Modell ganz in den Speicher lesen und die Datei danach schließen; bei
  einem solchen Arbeiter bleibt die Modelldatei leer. Beides kommt aus einem Aufruf von `lsof` für alle Läufer-Prozesse.
- Die Apps des Stellwerks (`apps`, aus `nachbar.stellwerk`): je laufendem nativem Teil App, Teil, seine Prozesse samt
  Nachfahren, Prozessorlast in Prozent eines Kerns und Speicher. Welche Prozesse dazugehören, sagt das Stellwerk
  (`GET <stellwerk>/api/stand`, Feld `pids` je Teil, kurze Frist, nur lesend); ein Prozess, den mehrere Teile nennen,
  zählt beim ersten, und ein Teil, den ein anderer gestartet hat, behält seine Prozesse. Docker-Teile fehlen hier, sie
  stehen beim Docker-Rechner. Antwortet das Stellwerk nicht oder meldet es keine Prozessnummern (ältere Fassung), ist
  dort `gemessen` falsch und `meldung` sagt warum; dann wird nichts zugeordnet, und die Beobachtung arbeitet wie ohne
  Stellwerk. Den Wechsel nennt das Protokoll einmal ("Apps des Stellwerks nicht zugeordnet: ...").
- Die Fremdlast des Rechners: die Prozessorlast aller übrigen Prozesse, ohne Läufer, ohne Dienste, ohne Apps des
  Stellwerks und ohne den Maschinenraum selbst, als Anteil aller Kerne. Das ist die Last, die der Mensch und seine
  übrigen Programme erzeugen; drosselt die Leitstelle danach ihre Hintergrundarbeit, schaukelt sie sich nicht an der
  eigenen Last auf. Was die Apps rechnen, zählt nach derselben Regel (ein neuer Prozess ganz) und steht bei den Apps:
  nichts doppelt, nichts verloren.
- Der Docker-Rechner (`docker`, abschaltbar mit `beobachtung.docker`): seine Kerne und sein Speicher und je laufendem
  Container Name, Compose-Projekt (Label `com.docker.compose.project`), Prozessorlast in Prozent eines Kerns (wie
  `docker stats`) und belegter Speicher. Auf dem Mac laufen die Container in einer virtuellen Maschine, die dort als ein
  einziger Prozess erscheint; was darin welcher Container rechnet, weiß nur Docker. Gemessen wird darum mit
  `docker info`, `docker ps` und `docker stats --no-stream`, nur lesend und nur mit `--format` nach den nötigen Feldern
  (nie die Umgebung der Container). Die drei laufen nebeneinander in einem eigenen Faden neben der Aufnahme und dürfen
  zusammen höchstens einen Takt dauern; `docker stats` braucht ein bis zwei Sekunden, bei voll ausgelastetem
  Docker-Rechner auch vier bis sieben. Ohne Docker, wenn es nicht antwortet oder ein Aufruf scheitert, ist dort
  `gemessen` falsch und die übrigen Felder sagen nichts. Verwaltet wird Docker weiter vom Stellwerk.

Prozessorlast zählt zeitbasiert: verbrauchte Rechenzeit seit der letzten Messung je Wandzeit, beim Läufer in Prozent
eines Kerns. Die erste Messung nach dem Verbinden und neue Prozesse haben noch keinen Wert. Ohne `lsof` oder ohne
eingetragenen Läufer sagt die Liste der Läufer-Prozesse nichts (`gemessen` falsch); ohne `lsof` fehlt auch die
Fremdlast, denn dann ist der Läufer nicht herauszurechnen. Die Felder `docker` (seit 0.16.0) und `apps` (seit 0.17.0)
dürfen fehlen: eine Leitstelle, die sie noch nicht kennt, übergeht sie.

Auf Befehl der Leitstelle (`laeufer_prozess_beenden` mit der Prozessnummer) beendet der Maschinenraum einen Arbeiter
des Läufers, der ohne Auftrag rechnet. Vorher prüft er frisch, dass der Prozess gerade ein Arbeiter ist; den
Hauptprozess, fremde und verschwundene Prozesse lehnt er ab. Erst die Bitte (SIGTERM), nach
`beobachtung.anhaltezeit_s` hart (SIGKILL); das Ergebnis nennt Name, Modelldatei (wenn er eine offen hat) und Weg.
Der Läufer meldet die Instanz danach als entladen, und die Leitstelle lädt bei Bedarf neu.

## Schnittstelle

| Aufruf | Wirkung |
|---|---|
| `GET /api/stand` | alle Dienste, Messwerte, Leitstelle, Modell-Läufer |
| `GET /api/version` | Fassung des laufenden Programms; weicht sie von der eingebauten ab, lädt die Oberfläche von selbst neu |
| `POST /api/dienste/<kennung>/starten`, `/anhalten`, `/neustarten` | schalten; Antwort mit Erfolg und Meldung |
| `POST /api/dienste/<kennung>/entsperren` | Sperre nach einem Speicherabbruch aufheben (nur hier, nie von der Leitstelle); startet nichts |
| `GET /api/dienste/<kennung>/protokoll?zeilen=200` | Ende der Protokolldatei |
| `PUT /api/leitstelle` | Adresse und Schlüssel der Leitstelle setzen oder entfernen |

Schreibende Aufrufe brauchen den Kopf `X-Maschinenraum: 1`, und es gelten nur die Rechnernamen dieses Rechners.
So kann keine fremde Webseite im selben Browser Dienste schalten.

## Was gemessen wird

Speicher auf dem Mac: belegt = (anonyme Seiten - löschbare + fest verdrahtete + Kompressor) mal Seitengröße;
das entspricht den Systemanzeigen. Auf Linux: Gesamt minus verfügbar. Dazu Swap, Platte (frei und gesamt), Last; auf Linux
Prozessorlast und Temperatur, auf dem Mac mit macmon Prozessor, Grafik, Temperatur und Leistung. Auf einem Mac mit Akku
dazu der Akku (Ladestand, Netzteil, Laden, Restzeit, Zustand, Ladezyklen) aus `ioreg -rn AppleSmartBattery`, höchstens
alle 30 Sekunden gefragt. Je Dienst
der Speicher seiner Prozesse (Mac: physischer Fußabdruck, Linux: PSS).

Für die Ladeprüfung der Leitstelle (LS-38) meldet der Maschinenraum auf dem Mac zusätzlich, was der Rechner an
Grafikspeicher verträgt und was davon gerade belegt ist: in der Anmeldung (`knoten.anmelden`) die empfohlene
Arbeitsmenge der Grafik (`grafik_arbeitsmenge_gb`, Metal recommendedMaxWorkingSetSize), in jedem Messwert den vom
Grafiktreiber belegten Speicher aller Programme (`grafik_belegt_gb`, der größere Wert von "Alloc system memory" und "In
use system memory" aus `ioreg -c IOAccelerator`) und den Speicherdruck des Systems (`speicherdruck`: normal, warnung,
kritisch; dieselbe Messung wie der Speicherschutz). Wo das nicht messbar ist (Linux), fehlen die Felder; ältere
Leitstellen übergehen sie.

## Entwickeln

```bash
python3 -m venv .venv && .venv/bin/pip install -e ".[test]" && .venv/bin/python -m pytest
```

```bash
cd frontend && npm install && npm run pruefen && npm run build
```

Oberfläche mit Neuladen: `cd frontend && npm run dev` (Port 5540, Schnittstelle vom laufenden Maschinenraum).
Nach Änderungen an den Pydantic-Modellen `npm run typen`.

---

## Lizenz

**Nicht-kommerzielle Nutzung** - Siehe [LICENSE](LICENSE)

Erlaubt: Private Nutzung, Installation, persönliche Anpassungen, Teilen mit Quellenangabe

Verboten: Kommerzielle Nutzung, Verkauf, Einbindung in kommerzielle Produkte

---

## Unterstützen

Maschinenraum ist ein privates Hobby-Projekt. Kein Tracking, keine Werbung, keine Kompromisse.

Wenn dir das Projekt gefällt, kannst du ihm einen Stern geben - oder direkt hier:

[![Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/HalloWelt42)

**Crypto:**

| Coin | Adresse |
|------|---------|
| BTC | `bc1qnd599khdkv3v3npmj9ufxzf6h4fzanny2acwqr` |
| DOGE | `DL7tuiYCqm3xQjMDXChdxeQxqUGMACn1ZV` |
| ETH | `0x8A28fc47bFFFA03C8f685fa0836E2dBe1CA14F27` |

Copyright (c) 2026 HalloWelt42
