"""Nutzlasten der Knoten-Agenten (PROTOKOLL.md Abschnitt 4.2).

Spiegel von `backend/leitstelle/protokoll/knoten.py` in der Leitstelle; der Maschinenraum spielt dort die Rolle des
Knoten-Agenten und hängt nicht von ihr ab. Ein Test in der Leitstelle
hält beide Seiten deckungsgleich.
Fehlende Messwerte bleiben None (weggelassen, nicht genullt).
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class Faehigkeit(str, Enum):
    TEXT = "text"
    EINBETTUNG = "einbettung"
    UEBERSETZEN = "uebersetzen"
    EINORDNEN = "einordnen"           # feste Möglichkeiten nach Wahrscheinlichkeit (LS-26); hier für das gemeinsame Protokoll
    HOEREN = "hoeren"
    BILD_BESCHREIBEN = "bild_beschreiben"
    BILD_ERZEUGEN = "bild_erzeugen"
    BILD_BEARBEITEN = "bild_bearbeiten"   # leitet die Leitstelle aus dem Bild-Steckbrief ab; hier für das gemeinsame Protokoll
    BILD_ERKENNEN = "bild_erkennen"   # Texte mit Rahmen und Gesichter finden (Apple Vision, LS-35)
    HANDSCHRIFT_ERKENNEN = "handschrift_erkennen"   # Handschrift aus Strichdaten lesen (Dienst handschrift-erkennen, MR-15)
    STIMME = "stimme"
    STIMME_KLONEN = "stimme_klonen"
    SPRECHER_ERKENNEN = "sprecher_erkennen"
    SPRECHER_TRENNEN = "sprecher_trennen"
    MUSIK = "musik"
    WERKZEUG = "werkzeug"
    TON = "ton"                       # Tonarbeit ohne Modell (wandeln, messen, mischen)
    VEKTORSUCHE = "vektorsuche"       # Vektorspeicher: nach Bedeutung suchen und ablegen (Fundus, HELF-521)
    NACHBEWERTEN = "nachbewerten"     # Reranker: Treffer einer Suche zur Frage neu ordnen (Fundus, HELF-542)
    MEDIEN = "medien"                 # ffmpeg für die Apps ohne Modell: umwandeln, schneiden, Standbilder (MR-19)


# Aufgabe je Fähigkeit: steht klein hinter dem Modellnamen ("Whisper Large V3 · Spracherkennung"). Einzige Stelle dafür;
# Oberfläche und Leitstelle bekommen das fertige Wort (ProzessBericht.aufgabe).
AUFGABE: dict[Faehigkeit, str] = {
    Faehigkeit.TEXT: "Textarbeit",
    Faehigkeit.EINBETTUNG: "Einbettung",
    Faehigkeit.UEBERSETZEN: "Übersetzung",
    Faehigkeit.HOEREN: "Spracherkennung",
    Faehigkeit.BILD_BESCHREIBEN: "Bildbeschreibung",
    Faehigkeit.BILD_ERZEUGEN: "Bilderzeugung",
    Faehigkeit.BILD_BEARBEITEN: "Bildbearbeitung",
    Faehigkeit.BILD_ERKENNEN: "Bilderkennung",
    Faehigkeit.HANDSCHRIFT_ERKENNEN: "Handschrifterkennung",
    Faehigkeit.STIMME: "Sprachausgabe",
    Faehigkeit.STIMME_KLONEN: "Sprachausgabe",
    Faehigkeit.SPRECHER_ERKENNEN: "Spracherkennung",
    Faehigkeit.SPRECHER_TRENNEN: "Spracherkennung",
    Faehigkeit.MUSIK: "Musikerzeugung",
    Faehigkeit.WERKZEUG: "Werkzeuge",
    Faehigkeit.TON: "Tonbearbeitung",
    Faehigkeit.VEKTORSUCHE: "Vektorsuche",
    Faehigkeit.NACHBEWERTEN: "Nachbewertung",
    Faehigkeit.MEDIEN: "Medienumwandlung",
}


def aufgabe(name: str, faehigkeiten: set[Faehigkeit]) -> str:
    """Die Aufgabe eines Dienstes aus seinen Fähigkeiten (gleiche Wörter einmal, in der Reihenfolge der Fähigkeiten).
    Leer, wenn der Name sie schon nennt: ein Dienst ohne Modell heißt nach seiner Aufgabe ("Tonbearbeitung")."""
    woerter = list(dict.fromkeys(AUFGABE[f] for f in Faehigkeit if f in faehigkeiten))
    text = ", ".join(woerter)
    return "" if text == name.strip() else text


class Eignung(str, Enum):
    """Wofür ein Modell oder Dienst besonders taugt, über seine Fähigkeiten hinaus (Selbstauskunft, PROTOKOLL 4.8 der Leitstelle)."""

    DENKEN = "denken"                 # schließt schrittweise; für schwierige Fragen, dauert länger
    PROGRAMMIEREN = "programmieren"
    LANGE_TEXTE = "lange_texte"       # großer Kontext (ab 100 000 Token)
    SCHNELL = "schnell"               # kurze Wartezeit, auch auf Kosten der Tiefe
    GRUENDLICH = "gruendlich"         # beste Ergebnisse, auch auf Kosten der Zeit


class KnotenAnmeldung(BaseModel):
    """`knoten.anmelden`: wer der Agent ist und was er messen kann."""

    name: str
    betriebssystem: str
    architektur: str
    speicher_gb: float
    agent_version: str
    messwege: list[str] = Field(default_factory=list)
    durchleitung_port: int | None = None    # Port, über den die Leitstelle Anfragen an die Dienste durchreicht
    durchleitung_tls: bool = False          # die Durchleitung spricht TLS (Zertifikat der Hausstelle, HELF-166)
    # Empfohlene Arbeitsmenge der Grafik in GiB (Metal recommendedMaxWorkingSetSize, LS-38): mehr sollen alle Modelle
    # zusammen nicht in den Grafikspeicher legen. None: nicht messbar (kein Metal) oder ältere Fassung
    grafik_arbeitsmenge_gb: float | None = None


class Akku(BaseModel):
    """Akku eines tragbaren Rechners (in `knoten.messwerte`); fehlt bei Rechnern ohne Akku. Fehlende Angaben sind None."""

    prozent: int                                  # Ladestand 0 bis 100
    netzteil: bool                                # hängt am Netzteil
    laedt: bool                                   # lädt gerade (am Netzteil ohne Laden: voll oder Akku-Schonung)
    rest_min: int | None = None                   # bis voll (lädt) oder bis leer (ohne Netzteil); None: unbekannt
    kapazitaet_prozent: float | None = None       # Zustand: heutige volle Kapazität in Prozent der ursprünglichen
    zyklen: int | None = None                     # Ladezyklen


class Speicherdruck(str, Enum):
    """Speicherdruck des Systems (auf dem Mac kern.memorystatus_vm_pressure_level), wie die Aktivitätsanzeige ihn zeigt."""

    NORMAL = "normal"
    WARNUNG = "warnung"               # das System komprimiert und lagert aus
    KRITISCH = "kritisch"             # das System beendet bald Programme


class Messwerte(BaseModel):
    """`knoten.messwerte`: im Takt des Agenten."""

    speicher_gesamt_gb: float
    speicher_belegt_gb: float
    swap_belegt_gb: float | None = None
    swap_gesamt_gb: float | None = None
    cpu_prozent: float | None = None
    last_1m: float | None = None
    platte_frei_gb: float | None = None
    platte_gesamt_gb: float | None = None
    grafik_prozent: float | None = None
    temperatur_c: float | None = None
    leistung_w: float | None = None
    akku: Akku | None = None                      # nur Rechner mit Akku
    grafik_belegt_gb: float | None = None         # vom Grafiktreiber belegter Speicher aller Programme (LS-38); None: nicht messbar
    speicherdruck: Speicherdruck | None = None    # None: nicht messbar


class Prozesszustand(str, Enum):
    AUS = "aus"
    STARTET = "startet"
    LAEUFT = "laeuft"
    STOPPT = "stoppt"
    GESTOERT = "gestoert"


class Selbstauskunft(BaseModel):
    """Was ein Dienst über sich oder sein Modell sagt (PROTOKOLL 4.8): wofür er gemacht ist. Leer heißt: sagt nichts."""

    zweck: str = ""                                          # ein Satz: wofür gemacht oder optimiert
    eignung: list[Eignung] = Field(default_factory=list)
    sprachen: list[str] = Field(default_factory=list)        # ISO 639-1; leer: nicht angegeben
    quantisierung: str | None = None                         # wie der Dienst sie nennt, etwa 4bit, FP8


class Modellstand(str, Enum):
    VORHANDEN = "vorhanden"      # die Modellprüfung der Dienstdatei fand alles
    FEHLT = "fehlt"              # sie fand es nicht (auch Links ins Leere): der Dienst startet nicht
    UNGEPRUEFT = "ungeprueft"    # keine Modellprüfung in der Dienstdatei, oder sie selbst scheiterte: wie früher


class Modellpruefung(BaseModel):
    """Ob das Modell eines Dienstes da ist, aus seiner Modellprüfung, ohne ihn zu starten (MR-7)."""

    stand: Modellstand = Modellstand.UNGEPRUEFT
    grund: str = ""


class ProzessBericht(BaseModel):
    """Ein Dienst, den der Agent verwaltet (eine Datei in seinem Ordner `dienste/`)."""

    kennung: str
    name: str                           # Modellname (Whisper Large V3); ohne Modell die Aufgabe (Tonbearbeitung)
    aufgabe: str = ""                   # wofür er da ist, aus den Fähigkeiten (Spracherkennung); leer, wenn der Name es sagt
    faehigkeiten: set[Faehigkeit]
    port: int | None = None
    zustand: Prozesszustand
    fremd: bool = False                 # läuft, aber nicht vom Agenten gestartet
    gb_jetzt: float | None = None       # gemessen, solange er läuft; sonst None
    bedarf_gb: float                    # was er bei der Arbeit braucht (80-%-Wert seiner Arbeitsspitzen, mindestens die Schätzung)
    aktiv: bool = False                 # arbeitet gerade (Prozessorlast über der Schwelle des Dienstes)
    anhalten_erlaubt: bool = True       # darf die Leitstelle ihn anhalten, um Speicher freizumachen
    plaetze: int = 1                    # so viele Anfragen nimmt er gleichzeitig an
    plaetze_je_anwendung: int | None = None   # davon höchstens so viele für eine Anwendung; None: ohne Grenze
    selbstauskunft: Selbstauskunft = Field(default_factory=Selbstauskunft)   # aus seiner Dienstdatei
    instanz_von: str | None = None      # weitere Instanz dieses Dienstes (Kennung <grund>.<n>); None: Grundinstanz
    instanzen: int = 1                  # so viele Instanzen darf die Leitstelle höchstens starten
    grenze_gb: float | None = None      # harte Grenze: darüber beendet der Agent ihn sofort; None: ohne Speicherwache
    sperre: str | None = None           # nach einem Speicherabbruch gesperrt (der Grund); startet erst wieder, wenn ein Mensch sie aufhebt
    meldung: str = ""
    modell: Modellpruefung = Field(default_factory=Modellpruefung)   # fehlt das Modell, startet er nicht (seit 0.25.0)


class Dienstliste(BaseModel):
    """`knoten.dienste`: vollständiger Stand aller verwalteten Dienste, bei jeder Änderung."""

    dienste: list[ProzessBericht] = Field(default_factory=list)


class Befehlsart(str, Enum):
    DIENST_STARTEN = "dienst_starten"
    DIENST_ANHALTEN = "dienst_anhalten"
    LAEUFER_PROZESS_BEENDEN = "laeufer_prozess_beenden"   # ziel: pid eines Arbeiters des Modell-Läufers; nie der Hauptprozess


class Befehl(BaseModel):
    """`knoten.befehl`: begrenzt auf die Dienstverwaltung und das Beenden eines Arbeiters des Modell-Läufers."""

    befehl: Befehlsart
    ziel: str


class BefehlErgebnis(BaseModel):
    """`knoten.befehl_ergebnis`, mit `bezug` auf den Befehl."""

    befehl: Befehlsart
    ziel: str
    erfolg: bool
    meldung: str = ""


class Schlafgrund(str, Enum):
    LEERLAUF = "leerlauf"             # nach der Leerlaufzeit des Rechners
    ANGEFORDERT = "angefordert"       # von Hand: Menü, Deckel, Ein-Taste, pmset sleepnow


class KnotenSchlaeft(BaseModel):
    """`knoten.schlaeft`: der Rechner schläft gleich ein. Die Leitstelle antwortet mit `knoten.schlaf_vermerkt` (mit `bezug`)
    und wartet, bis er wach ist; danach schließt der Agent die Verbindung mit dem Grund `schlaeft`."""

    grund: Schlafgrund
    meldung: str = ""


class Fremdart(str, Enum):
    LAEUFER = "laeufer"               # Verbindung zum Modell-Läufer dieses Rechners, die nicht vom Maschinenraum selbst kommt
    SPEICHER = "speicher"             # Programm mit viel Speicher, das weder Dienst noch Läufer ist (etwa ein Modell im eigenen Prozess)


class Fremdzugriff(BaseModel):
    """Ein Zugriff am Leitstand vorbei, so wie der Agent ihn sieht."""

    art: Fremdart
    wer: str                          # Programmname auf diesem Rechner oder Adresse im Netz
    pid: int | None = None            # nur auf diesem Rechner
    befehl: str = ""                  # Befehlszeile, gekürzt
    ordner: str = ""                  # Arbeitsordner des Programms (verrät meist das Projekt)
    verbindungen: int = 0             # bei laeufer: so viele offene Verbindungen
    gb: float | None = None           # bei speicher: gemessener Speicher
    vom_rechner_der_leitstelle: bool = False   # Adresse im Netz ist die des Rechners, auf dem die Leitstelle läuft


class Fremdzugriffe(BaseModel):
    """`knoten.fremde`: was am Leitstand vorbei auf Modelle dieses Rechners zugreift, im Takt der Messung; leer heißt
    nichts gefunden. `beobachtet` ist falsch, wenn der Rechner das nicht messen kann (dann ist die Liste ohne Aussage)."""

    beobachtet: bool = True
    zugriffe: list[Fremdzugriff] = Field(default_factory=list)


class Laeuferrolle(str, Enum):
    HAUPT = "haupt"                   # lauscht am Port des Läufers; wird nie beendet
    ARBEITER = "arbeiter"             # hat eine Modelldatei offen oder eine Bibliothek eines Rechenwerks geladen: eine geladene Instanz
    SONSTIG = "sonstig"               # alles andere im Baum des Läufers, etwa das Fenster


class Laeuferprozess(BaseModel):
    """Ein Prozess des Modell-Läufers (der Prozess am Läufer-Port samt Nachfahren)."""

    pid: int
    name: str                         # Programmname wie bei der Beobachtung
    rolle: Laeuferrolle
    modelldatei: str = ""             # bei arbeiter: die offene Modelldatei (Pfad, ~ für den Heimordner); sonst und bei einem Arbeiter ohne offene Modelldatei leer
    cpu_prozent: float | None = None  # Rechenzeit seit der letzten Messung je Wandzeit, in Prozent eines Kerns; leer beim ersten Mal und bei neuer pid
    gb: float | None = None           # Speicher wie bei den Diensten


class DockerContainer(BaseModel):
    """Ein laufender Container im Docker-Rechner."""

    name: str
    projekt: str = ""                 # Compose-Projekt (Label com.docker.compose.project); leer: ohne Compose gestartet
    cpu_prozent: float | None = None  # Prozent eines Kerns des Docker-Rechners, wie docker stats; leer, wenn Docker keinen Wert hat
    gb: float | None = None           # belegter Speicher


class DockerLast(BaseModel):
    """Last des Docker-Rechners (die virtuelle Maschine, in der die Container laufen; auf dem Rechner selbst erscheint sie
    als ein Prozess). `gemessen` ist falsch ohne Docker oder wenn es nicht antwortet; dann sagen die übrigen Felder
    nichts (statt "keine Container")."""

    gemessen: bool = True
    kerne: int | None = None          # Kerne des Docker-Rechners
    speicher_gb: float | None = None  # Speicher des Docker-Rechners
    container: list[DockerContainer] = Field(default_factory=list)


class AppTeil(BaseModel):
    """Ein laufender nativer Teil einer App des Stellwerks (kein KI-Dienst): seine Prozesse samt Nachfahren."""

    app: str                          # Kennung der App im Stellwerk
    app_name: str
    teil: str                         # Kennung des Teils in der App
    name: str                         # Name des Teils
    pids: list[int] = Field(default_factory=list)   # seine Prozesse samt Nachfahren; einer, den mehrere Teile nennen, steht nur beim ersten
    cpu_prozent: float | None = None  # Rechenzeit seiner Prozesse seit der letzten Messung je Wandzeit, in Prozent eines Kerns (ein neuer Prozess zählt ganz); leer beim ersten Mal
    gb: float | None = None           # Speicher seiner Prozesse zusammen


class AppsLast(BaseModel):
    """Last der Apps, die das Stellwerk dieses Rechners startet, je laufendem nativem Teil; Docker-Teile stehen beim
    Docker-Rechner. Ihre Prozesse zählen weder als fremder Speicher noch zur Fremdlast. `gemessen` ist falsch, wenn das
    Stellwerk nicht antwortet oder keine Prozessnummern meldet; dann sagt `teile` nichts und `meldung` sagt, warum."""

    gemessen: bool = True
    meldung: str = ""
    teile: list[AppTeil] = Field(default_factory=list)


class KnotenLast(BaseModel):
    """`knoten.last`: Last des Modell-Läufers je Prozess, die Fremdlast des Rechners, die Last der Apps des Stellwerks
    und die des Docker-Rechners, im Takt der Beobachtung. Zeitbasiert (Rechenzeit je Wandzeit), nicht mit `cpu_prozent`
    der Messwerte zu mischen. `gemessen` ist falsch ohne lsof oder ohne Läufer-Port; dann sagt `laeufer` nichts (statt
    "keine Prozesse")."""

    gemessen: bool = True
    kerne: int                        # logische Kerne des Rechners
    laeufer: list[Laeuferprozess] = Field(default_factory=list)
    fremd_prozent: float | None = None   # Last ohne Läufer, ohne Dienste des Maschinenraums und ohne Apps des Stellwerks, Anteil aller Kerne (0 bis 100); leer beim ersten Mal
    apps: AppsLast | None = None         # leer: kein Stellwerk eingetragen (nachbar.stellwerk) oder ältere Fassung des Maschinenraums
    docker: DockerLast | None = None     # leer: nicht gemessen (beobachtung.docker aus) oder ältere Fassung des Maschinenraums
