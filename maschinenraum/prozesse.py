"""Dienstverwaltung des Maschinenraums auf dem Dienstkern: die KI-Dienste aus dienste/, Befehle von Hand und von der
Leitstelle, Berichte im Format des Leitstellen-Protokolls.

Starten, Anhalten, Abhängigkeiten, begrenzte Neustarts, Sollzustand und Prozessmessung kommen aus dem Dienstkern
(gemeinsam mit dem Stellwerk). Hier steht nur, was dem Maschinenraum eigen ist: die Leitstelle darf nur anhalten, was
die Dienstdatei ihr erlaubt, und sieht Fähigkeiten und Speicherbedarf; weitere Instanzen eines Dienstes startet sie bei
Andrang.

Welche weiteren Instanzen laufen, steht an einem Ort: im Stand des Dienstkerns (`zustand.json`, je Instanz ein Eintrag
`<kennung>.<n>` mit Prozessgruppe) und an ihren Ports. Beim Start findet der Maschinenraum sie dort wieder: was läuft
(eigene Gruppe oder Port, wie bei der Grundinstanz), übernimmt er; was nicht mehr läuft, vergisst er (die Leitstelle
startet bei Bedarf neu); was über der Höchstzahl der Dienstdatei läuft und nachweislich von ihm stammt (eigene Gruppe),
beendet er. Erst danach gilt er als hochgefahren, und erst dann misst die Beobachtung (sonst hielte sie eigene Dienste,
die noch nicht übernommen sind, für fremd).
"""

from __future__ import annotations

import asyncio
import logging
import sys
from pathlib import Path

from dienstkern.dienst import Dienst
from dienstkern.messen import Prozesstabelle
from dienstkern.speicherwache import grenze_gb
from dienstkern.verwalter import Ergebnis, Neustartregeln
from dienstkern.verwalter import Verwalter as Kernverwalter
from dienstkern.zustand import DienstStand, Soll, Zustand

from dienstkern.vorlage import Ladefehler

from .konfig import HF_ORDNER, INSTANZ_PORT_ABSTAND, MODELLE_VARIABLE, PORT_VARIABLE, DienstVorlage, Einstellungen, Ordner, Speicherschutz
from .messen import grafik_arbeitsmenge_gb
from .modellwache import Modellwache
from .protokoll import (Befehl, BefehlErgebnis, Befehlsart, Dienstliste, Modellpruefung, Modellstand, ProzessBericht,
                        Prozesszustand, Selbstauskunft)

__all__ = ["Soll", "Verwalter", "bericht"]

log = logging.getLogger("maschinenraum")


def grund_und_stufe(kennung: str) -> tuple[str, int]:
    """'klangwerk-hoeren.2' -> ('klangwerk-hoeren', 2); ohne Stufe ist es die Grundinstanz (1)."""
    grund, _, stufe = kennung.rpartition(".")
    return (grund, int(stufe)) if grund and stufe.isdigit() else (kennung, 1)


def mit_port(v: DienstVorlage, stufe: int = 1) -> DienstVorlage:
    """Die Vorlage der Instanz `stufe`: eigener Port (auch in der Umgebung), eigene Kennung und eigener Name."""
    if v.port is None:
        return v
    port = v.port + INSTANZ_PORT_ABSTAND * (stufe - 1)
    aenderung: dict = {"umgebung": {**v.umgebung, PORT_VARIABLE: str(port)}}
    if stufe > 1:
        aenderung |= {"kennung": f"{v.kennung}.{stufe}", "name": f"{v.name} ({stufe})", "port": port,
                      "pruefadresse": v.pruefadresse.replace(f":{v.port}", f":{port}") if v.pruefadresse else None}
    return v.model_copy(update=aenderung)


def mit_ablage(v: DienstVorlage, modelle: Path) -> DienstVorlage:
    """Jeder Dienst findet die Modellablage des Rechners: $MASCHINENRAUM_MODELLE und darin den Zwischenspeicher von Hugging
    Face (nur die Modelle; Anmeldedaten bleiben im Benutzerordner). Einträge der Dienstdatei gehen vor und dürfen
    $MASCHINENRAUM_MODELLE nutzen."""
    ablage = {MODELLE_VARIABLE: str(modelle), "HF_HUB_CACHE": str(modelle / HF_ORDNER)}
    return v.model_copy(update={"umgebung": {**ablage, **v.umgebung}})


GRENZE_VARIABLE = "MASCHINENRAUM_SPEICHER_GRENZE_GB"   # Umgebung jedes Dienstes: seine harte Grenze in GiB
TORCH_HOCH = "PYTORCH_MPS_HIGH_WATERMARK_RATIO"
TORCH_NIEDRIG = "PYTORCH_MPS_LOW_WATERMARK_RATIO"


def mit_grenze(v: DienstVorlage, schutz: Speicherschutz, grafik_gb: float | None) -> DienstVorlage:
    """Die Grenze auch im Prozess: als Zahl für jeden Dienst (MLX-Dienste setzen damit ihr eigenes Speicherlimit) und als
    Marken für torch auf der Grafik, die torch auf seine empfohlene Arbeitsmenge bezieht (darüber scheitert die nächste
    Zuteilung mit einem Fehler, statt dass der Prozess weiterwächst; ohne Angabe räumt torch erst beim 1,4-Fachen auf und
    hört beim 1,7-Fachen auf). Einträge der Dienstdatei gehen vor."""
    if not schutz.grenze_im_prozess:
        return v
    g = grenze_gb(v, schutz)
    werte = {GRENZE_VARIABLE: f"{g:g}"}
    if grafik_gb:
        hoch = g / grafik_gb
        werte |= {TORCH_HOCH: f"{hoch:.4f}", TORCH_NIEDRIG: f"{hoch * schutz.aufraeumen_anteil:.4f}"}
    return v.model_copy(update={"umgebung": {**werte, **v.umgebung}})


def bericht(d: Dienst, schutz: Speicherschutz, modell: Modellpruefung | None = None) -> ProzessBericht:
    """Stand eines Dienstes im Format, das die Leitstelle erwartet. Fehlt sein Modell und läuft er nicht, sagt die Meldung
    das (statt eines älteren Startfehlers)."""
    b, v = d.bericht(), d.vorlage
    assert isinstance(v, DienstVorlage)
    grund, stufe = grund_und_stufe(b.kennung)
    modell = modell or Modellpruefung()
    meldung = b.meldung
    if modell.stand == Modellstand.FEHLT and b.zustand in (Zustand.AUS, Zustand.GESTOERT) and not b.sperre:
        meldung = f"Modell fehlt: {modell.grund}"
    return ProzessBericht(kennung=b.kennung, name=b.name, aufgabe=v.aufgabe, faehigkeiten=set(v.faehigkeiten), port=b.port, zustand=Prozesszustand(b.zustand.value),
                          fremd=b.fremd, gb_jetzt=b.gb_jetzt, bedarf_gb=b.bedarf_gb, aktiv=b.aktiv, anhalten_erlaubt=v.leitstelle_anhalten,
                          plaetze=v.plaetze, plaetze_je_anwendung=v.plaetze_je_anwendung, selbstauskunft=Selbstauskunft(zweck=v.beschreibung, eignung=list(v.eignung), sprachen=list(v.sprachen)),
                          instanz_von=grund if stufe > 1 else None, instanzen=v.instanzen,
                          grenze_gb=grenze_gb(v, schutz) if schutz.aktiv else None, sperre=b.sperre, meldung=meldung, modell=modell)


def _als_befehlergebnis(art: Befehlsart, e: Ergebnis) -> BefehlErgebnis:
    return BefehlErgebnis(befehl=art, ziel=e.ziel, erfolg=e.erfolg, meldung=e.meldung)


class Verwalter(Kernverwalter):
    """Alle KI-Dienste des Ordners. Läuft unabhängig von Oberfläche und Leitstelle."""

    def __init__(self, ordner: Ordner, einstellungen: Einstellungen) -> None:
        self.ordner = ordner
        self.einstellungen = einstellungen
        self.weitere: set[str] = set()       # laufende weitere Instanzen (<grund>.<n>); beim Start aus Stand und Ports wiedergefunden
        self.system = sys.platform
        self.hochgefahren = asyncio.Event()  # gesetzt, sobald der Start die laufenden Prozesse aller Dienste übernommen hat
        super().__init__(self._vorlagen, ordner.protokolle, ordner.zustand_datei, herkunft="vom Maschinenraum")
        self.modellwache = Modellwache(self, ordner.modelle, einstellungen.messung.takt_s)

    def _vorlagen(self) -> tuple[list[DienstVorlage], list[Ladefehler]]:
        """Die Dienstdateien und die weiteren Instanzen, abgeleitet aus der jeweils gültigen Datei (folgen ihr)."""
        vorlagen, fehler = self.ordner.dienste()
        vorlagen = [mit_grenze(mit_ablage(v, self.ordner.modelle), self.einstellungen.speicherschutz, grafik_arbeitsmenge_gb()) for v in vorlagen]
        gruende = {v.kennung: v for v in vorlagen}
        for k in list(self.weitere):
            grund, stufe = grund_und_stufe(k)
            if grund not in gruende or stufe > gruende[grund].instanzen:
                self.weitere.discard(k)          # Datei weg oder Höchstzahl gesenkt: die Instanz geht mit
        return [mit_port(v) for v in vorlagen] + [mit_port(gruende[grund_und_stufe(k)[0]], grund_und_stufe(k)[1]) for k in sorted(self.weitere)], fehler

    async def hochfahren(self) -> None:
        """Erst weitere Instanzen wiederfinden, dann wie der Dienstkern: Lage prüfen (übernimmt Laufendes über Gruppe oder
        Port) und starten, was laufen soll. Danach ist alles Laufende übernommen. Scheitert das Wiederfinden, laufen
        die Grundinstanzen trotzdem an (es steht im Protokoll). Die Dienstdateien gelten sofort (die Oberfläche zeigt sie,
        während noch gesucht wird)."""
        self._vorlagen_lesen()
        self._nebenbei(self.modellwache.schleife())
        try:
            await self._weitere_wiederfinden()
        except Exception:
            log.exception("Weitere Instanzen nicht wiedergefunden")
        await super().hochfahren()
        self.hochgefahren.set()
        if self.system == "darwin":
            for d in self._ohne_heimnetz():
                log.info("%s lief vor dem Maschinenraum und erreicht so das Heimnetz nicht mehr: starte neu", d.vorlage.name)
                self._nebenbei(self.neu_starten(d.kennung))

    def _ohne_heimnetz(self) -> list[Dienst]:
        """Übernommene Dienste, die selbst ins Heimnetz zugreifen. macOS rechnet die Freigabe "Lokales Netzwerk" dem Programm
        zu, das den Prozess gestartet hat; ist es beendet, scheitert jeder Zugriff mit "No route to host", während der
        Dienst selbst weiter als bereit gilt (KINO-238). Von außen gestartete bleiben unberührt."""
        return [d for d in self.dienste.values() if isinstance(d.vorlage, DienstVorlage) and d.vorlage.heimnetz
                and d.zustand == Zustand.LAEUFT and d.prozess is None and d.stand.gruppe]

    async def _weitere_wiederfinden(self) -> None:
        """Weitere Instanzen, die ein früherer Lauf gestartet hat. Geprüft wird jede erlaubte Stufe einer Dienstdatei und
        jede Stufe, die im Stand steht, mit derselben Prüfung wie bei der Grundinstanz (eigene Gruppe, sonst Port). Eine
        Stufe über der Höchstzahl wird nur beendet, wenn ihre Gruppe im Stand steht (nachweislich von hier); ein fremdes
        Programm, das zufällig auf ihrem Port lauscht, bleibt unberührt."""
        vorlagen, _ = self.ordner.dienste()
        tabelle = await asyncio.to_thread(Prozesstabelle)
        for v in (mit_ablage(x, self.ordner.modelle) for x in vorlagen):
            if v.port is None:
                continue
            im_stand = {grund_und_stufe(k)[1] for k in self.stand.dienste if grund_und_stufe(k)[0] == v.kennung}
            for stufe in sorted(set(range(2, v.instanzen + 1)) | {s for s in im_stand if s > 1}):
                kennung = f"{v.kennung}.{stufe}"
                stand = self.stand.dienste.get(kennung)
                erlaubt = stufe <= v.instanzen
                if not erlaubt and (stand is None or stand.gruppe is None):
                    self.stand.dienste.pop(kennung, None)
                    continue
                d = Dienst(mit_port(v, stufe), self.protokolle, stand or DienstStand(), self.herkunft)
                await asyncio.to_thread(d.pruefen, tabelle)
                if d.zustand == Zustand.LAEUFT and erlaubt:
                    self.weitere.add(kennung)
                    self.stand.dienste[kennung] = d.stand
                    log.info("%s läuft noch: übernommen (%s)", d.vorlage.name, "eigene Gruppe" if d.stand.gruppe else "über den Port")
                    continue
                if d.zustand == Zustand.LAEUFT:
                    _, meldung = await d.anhalten()
                    log.warning("%s läuft über der Höchstzahl von %d Instanzen: %s", d.vorlage.name, v.instanzen, meldung)
                self.stand.dienste.pop(kennung, None)
        self._vorlagen_lesen()

    async def startsperre(self, d: Dienst) -> str | None:
        """Fehlt das Modell (Modellprüfung der Dienstdatei, frisch, wenn sich die Ablage geändert hat), startet der Dienst
        nicht; das gilt für jeden Startweg, auch für die Leitstelle."""
        m = await self.modellwache.frisch(d)
        return f"Modell fehlt: {m.grund}" if m.stand == Modellstand.FEHLT else None

    @property
    def regeln(self) -> Neustartregeln:
        return self.einstellungen.neustart

    @property
    def takt_s(self) -> float:
        return self.einstellungen.messung.takt_s

    @property
    def speicherschutz(self) -> Speicherschutz:
        return self.einstellungen.speicherschutz

    async def befehl(self, b: Befehl, von_leitstelle: bool = False) -> BefehlErgebnis:
        """Starten oder anhalten. Die Leitstelle darf nur anhalten, was die Dienstdatei ihr erlaubt; von Hand geht immer."""
        d = self.dienste.get(b.ziel)
        if von_leitstelle and b.befehl == Befehlsart.DIENST_ANHALTEN and d is not None and not d.vorlage.leitstelle_anhalten:
            log.info("Leitstelle wollte %s anhalten; laut Dienstdatei nur von Hand", d.vorlage.name)
            return BefehlErgebnis(befehl=b.befehl, ziel=b.ziel, erfolg=False, meldung="Anhalten nur von Hand (Dienstdatei: leitstelle_anhalten = false)")
        grund, stufe = grund_und_stufe(b.ziel)
        if b.befehl == Befehlsart.DIENST_STARTEN:     # ein Start der Leitstelle ist kein Start von Hand (Abstürze bleiben)
            if stufe > 1 and b.ziel not in self.dienste:
                g = self.dienste.get(grund)
                if g is None or stufe > g.vorlage.instanzen:
                    return BefehlErgebnis(befehl=b.befehl, ziel=b.ziel, erfolg=False,
                                          meldung=f"keine Instanz {stufe}: die Dienstdatei erlaubt {g.vorlage.instanzen if g else 0}")
                self.weitere.add(b.ziel)
                self._vorlagen_lesen()
            return _als_befehlergebnis(b.befehl, await self.starten(b.ziel, von_hand=not von_leitstelle))
        ergebnis = _als_befehlergebnis(b.befehl, await self.anhalten(b.ziel))
        if stufe > 1 and ergebnis.erfolg:
            self.weitere.discard(b.ziel)             # angehalten heißt bei weiteren Instanzen: weg
            self._vorlagen_lesen()
        return ergebnis

    async def neu_starten_befehl(self, kennung: str) -> BefehlErgebnis:
        """Anhalten und wieder starten; nur aus der eigenen Oberfläche, nicht Teil des Leitstellen-Protokolls."""
        return _als_befehlergebnis(Befehlsart.DIENST_STARTEN, await self.neu_starten(kennung))

    def liste(self) -> Dienstliste:
        return Dienstliste(dienste=[bericht(d, self.speicherschutz, self.modellwache.stand(d)) for d in self.dienste.values()])
