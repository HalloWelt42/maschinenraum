"""Ob das Modell eines Dienstes da ist, ohne ihn zu starten (MR-7): die Liste folgt dem Ordner wie bei einem Modell-Läufer.

Was ein Dienst braucht, weiß er selbst: Seine Dienstdatei nennt eine Modellprüfung (`modellpruefung`), die ohne Laden und
ohne Netz prüft (Klangwerk und Bildwerk: `<dienst> --pruefen`). Rückgabe 0 heißt vorhanden, 1 heißt fehlt, die letzte
Zeile der Ausgabe ist der Grund (eine führende Marke `vorhanden:` oder `fehlt:` gehört zur Zeile, nicht zum Grund). Jede
andere Rückgabe, eine Zeitüberschreitung oder ein Befehl, der nicht startet, heißt ungeprüft: der Dienst startet wie
früher, das Protokoll nennt den Fehler.

Geprüft wird, wenn sich die Modellablage ändert, sonst in ruhigem Takt, und vor jedem Start mit einem frischen Stand. Den
Wechsel erkennt ein Fingerabdruck aus den Ordnern der Ablage und den Wurzeln der Ziele ihrer Links (etwa das eingehängte
Hauptlager): er liest keine Datei übers Netz. Die Prüfungen laufen in einer eigenen Schleife, ein hängendes Netzlaufwerk
hält die Dienstverwaltung nicht auf.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import os
import subprocess
import time
from pathlib import Path
from typing import TYPE_CHECKING

from dienstkern.dienst import Dienst
from dienstkern.vorlage import erweitern
from dienstkern.zustand import Zustand

from .protokoll import Modellpruefung, Modellstand

if TYPE_CHECKING:
    from .prozesse import Verwalter

log = logging.getLogger("maschinenraum")

RUHE_S = 600.0              # ohne Änderung der Ablage so selten neu prüfen
PRUEFUNG_HOECHSTENS_S = 60  # so lange darf eine Modellprüfung dauern
GRUND_HOECHSTENS = 300


def _wurzel(ziel: str) -> str:
    """Die Stelle, deren Dasein über ein Linkziel entscheidet: unter /Volumes der eingehängte Datenträger, sonst der Ordner."""
    teile = Path(ziel).parts
    return str(Path(*teile[:3])) if len(teile) >= 3 and teile[1] == "Volumes" else os.path.dirname(ziel)


def fingerabdruck(ablage: Path) -> str:
    """Ändert sich, wenn in der Ablage etwas dazukommt, verschwindet oder umbenannt wird (Zeitstempel der Ordner) und wenn
    eine Wurzel, auf die absolute Links zeigen, kommt oder geht. Folgt keinen Links und öffnet keine Datei."""
    h = hashlib.sha256()
    wurzeln: set[str] = set()
    for ordner, unterordner, dateien in os.walk(ablage):
        try:
            h.update(f"{ordner}\0{os.stat(ordner).st_mtime_ns}\0".encode())
        except OSError:
            continue
        for name in (*unterordner, *dateien):
            pfad = os.path.join(ordner, name)
            if os.path.islink(pfad) and os.path.isabs(ziel := os.readlink(pfad)):
                wurzeln.add(_wurzel(ziel))
    for w in sorted(wurzeln):
        h.update(f"{w}\0{os.path.isdir(w)}\0".encode())
    return h.hexdigest()


def pruefen(d: Dienst, befehl: list[str]) -> Modellpruefung:
    """Die Modellprüfung der Dienstdatei, im Ordner und mit der Umgebung des Dienstes."""
    env = d.umgebung()
    try:
        r = subprocess.run([erweitern(t, env) for t in befehl], cwd=d.vorlage.ordner, env=env, stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, timeout=PRUEFUNG_HOECHSTENS_S)
    except (OSError, subprocess.SubprocessError) as f:
        log.warning("%s: Modellprüfung scheiterte: %s", d.vorlage.name, f)
        return Modellpruefung(grund=f"Modellprüfung scheiterte: {f}"[:GRUND_HOECHSTENS])
    zeilen = [z.strip() for z in r.stdout.splitlines() if z.strip()]
    grund = zeilen[-1] if zeilen else ""
    for marke in ("vorhanden:", "fehlt:"):
        grund = grund.removeprefix(marke).strip()
    if r.returncode == 0:
        return Modellpruefung(stand=Modellstand.VORHANDEN, grund=grund[:GRUND_HOECHSTENS])
    if r.returncode == 1:
        return Modellpruefung(stand=Modellstand.FEHLT, grund=(grund or "die Modellprüfung nennt keinen Grund")[:GRUND_HOECHSTENS])
    fehler = (r.stderr.strip().splitlines() or [""])[-1]
    log.warning("%s: Modellprüfung endete mit %d: %s", d.vorlage.name, r.returncode, fehler)
    return Modellpruefung(grund=f"Modellprüfung endete mit {r.returncode}: {fehler}"[:GRUND_HOECHSTENS])


class Modellwache:
    """Stand des Modells je Dienst (weitere Instanzen teilen den ihrer Grundinstanz)."""

    def __init__(self, verwalter: Verwalter, ablage: Path, takt_s: float) -> None:
        self.verwalter = verwalter
        self.ablage = ablage
        self.takt_s = takt_s
        self.staende: dict[str, Modellpruefung] = {}
        self._geprueft: dict[str, tuple[str, float]] = {}    # je Dienst: Fingerabdruck und Zeit der letzten Prüfung
        self._sperren: dict[str, asyncio.Lock] = {}

    @staticmethod
    def _schluessel(d: Dienst) -> str:
        return d.kennung.split(".", 1)[0]

    def stand(self, d: Dienst) -> Modellpruefung:
        return self.staende.get(self._schluessel(d), Modellpruefung())

    async def frisch(self, d: Dienst) -> Modellpruefung:
        """Stand für einen Start: neu geprüft, wenn sich die Ablage seit der letzten Prüfung geändert hat."""
        await self._pruefen_wenn_noetig(d, await asyncio.to_thread(fingerabdruck, self.ablage), time.monotonic())
        return self.stand(d)

    async def runde(self) -> None:
        abdruck, jetzt = await asyncio.to_thread(fingerabdruck, self.ablage), time.monotonic()
        gesehen = set()
        for d in list(self.verwalter.dienste.values()):
            if (k := self._schluessel(d)) not in gesehen:
                gesehen.add(k)
                await self._pruefen_wenn_noetig(d, abdruck, jetzt)
        for k in set(self.staende) - gesehen:                 # Dienstdatei weg
            self.staende.pop(k, None)
            self._geprueft.pop(k, None)

    async def schleife(self) -> None:
        while True:
            try:
                await self.runde()
            except Exception:                                  # die Wache darf nie sterben
                log.exception("Fehler in der Modellwache")
            await asyncio.sleep(self.takt_s)

    async def _pruefen_wenn_noetig(self, d: Dienst, abdruck: str, jetzt: float) -> None:
        befehl = getattr(d.vorlage, "modellpruefung", [])
        k = self._schluessel(d)
        if not befehl:
            self.staende.pop(k, None)
            return
        async with self._sperren.setdefault(k, asyncio.Lock()):
            zuletzt = self._geprueft.get(k)
            if zuletzt and zuletzt[0] == abdruck and jetzt - zuletzt[1] < RUHE_S:
                return
            neu = await asyncio.to_thread(pruefen, d, befehl)
            self._geprueft[k] = (abdruck, time.monotonic())
            alt = self.staende.get(k)
            self.staende[k] = neu
            if alt is None or alt != neu:
                self._gewechselt(k, alt, neu)

    def _gewechselt(self, k: str, alt: Modellpruefung | None, neu: Modellpruefung) -> None:
        """Ein neuer Stand geht sofort an Oberfläche und Leitstelle. Kommt ein Modell zurück, verschwindet ein alter
        Startfehler: der Dienst ist wieder aus und startbar, nicht mehr gestört."""
        if neu.stand == Modellstand.FEHLT:
            log.warning("%s: Modell fehlt: %s", k, neu.grund)
        elif alt is not None and alt.stand == Modellstand.FEHLT:
            log.info("%s: Modell wieder da", k)
            for d in self.verwalter.dienste.values():
                if self._schluessel(d) == k and d.zustand == Zustand.GESTOERT and d.stand.gruppe is None and not d.sperrsatz:
                    d.zustand, d.meldung = Zustand.AUS, ""
        self.verwalter.aenderung.set()
