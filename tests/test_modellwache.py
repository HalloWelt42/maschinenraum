"""Modellstand je Dienst (MR-7): die Modellprüfung der Dienstdatei entscheidet, ob er startet; die Liste folgt dem Ordner.
Das Modell spielt eine Datei in der Wegwerf-Ablage des Tests; die Prüfung ist ein kleiner Befehl, wie ihn Klangwerk und
Bildwerk mit `--pruefen` anbieten."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from dienstkern.zustand import Zustand

from maschinenraum.modellwache import fingerabdruck
from maschinenraum.protokoll import Befehl, Befehlsart, Modellstand, Prozesszustand

from test_dienste import freier_port, offen, ordner_mit_dienst, verwalter

PRUEFUNG = ("import os, sys; da = os.path.exists(os.path.join(os.environ['MASCHINENRAUM_MODELLE'], 'probe', 'gewichte.bin')); "
            "print('vorhanden: Probe' if da else 'fehlt: probe/gewichte.bin nicht in der Ablage'); sys.exit(0 if da else 1)")


def ordner(tmp: Path, port: int, pruefung: str | None = PRUEFUNG):
    mehr = {"modellpruefung": f'["{sys.executable}", "-c", "{pruefung}"]'} if pruefung else {}
    o = ordner_mit_dienst(tmp, port, **mehr)
    (o.modelle / "probe").mkdir(parents=True)
    return o


async def test_ohne_modell_startet_er_nicht_und_sagt_warum(tmp_path: Path):
    port = freier_port()
    v = verwalter(ordner(tmp_path, port))
    await v.runde()
    await v.modellwache.runde()
    b = v.liste().dienste[0]
    assert b.modell.stand == Modellstand.FEHLT and b.modell.grund == "probe/gewichte.bin nicht in der Ablage"
    assert b.zustand == Prozesszustand.AUS and b.meldung == "Modell fehlt: probe/gewichte.bin nicht in der Ablage"
    e = await v.befehl(Befehl(befehl=Befehlsart.DIENST_STARTEN, ziel="probe"), von_leitstelle=True)
    assert not e.erfolg and e.meldung == "Modell fehlt: probe/gewichte.bin nicht in der Ablage"
    assert not offen(port) and v.dienste["probe"].zustand == Zustand.AUS


async def test_modell_kommt_zurueck_ohne_eingriff(tmp_path: Path):
    port = freier_port()
    o = ordner(tmp_path, port)
    v = verwalter(o)
    await v.runde()
    await v.modellwache.runde()
    v.dienste["probe"].zustand, v.dienste["probe"].meldung = Zustand.GESTOERT, "meldet nach 1 s gestört: Gewichte fehlen"
    v.aenderung.clear()
    (o.modelle / "probe" / "gewichte.bin").write_bytes(b"x")
    await v.modellwache.runde()                                    # die Ablage hat sich geändert: neu geprüft
    b = v.liste().dienste[0]
    assert b.modell.stand == Modellstand.VORHANDEN and b.zustand == Prozesszustand.AUS and b.meldung == ""   # alter Grund weg
    assert v.aenderung.is_set()                                    # geht sofort an die Leitstelle
    e = await v.befehl(Befehl(befehl=Befehlsart.DIENST_STARTEN, ziel="probe"))
    assert e.erfolg and offen(port), e.meldung
    await v.befehl(Befehl(befehl=Befehlsart.DIENST_ANHALTEN, ziel="probe"))


async def test_vor_dem_start_ein_frischer_stand(tmp_path: Path):
    """Zwischen zwei Runden der Wache entnommen: der Start fragt neu und startet nicht."""
    port = freier_port()
    o = ordner(tmp_path, port)
    (o.modelle / "probe" / "gewichte.bin").write_bytes(b"x")
    v = verwalter(o)
    await v.runde()
    await v.modellwache.runde()
    assert v.liste().dienste[0].modell.stand == Modellstand.VORHANDEN
    (o.modelle / "probe" / "gewichte.bin").unlink()
    e = await v.befehl(Befehl(befehl=Befehlsart.DIENST_STARTEN, ziel="probe"))
    assert not e.erfolg and "Modell fehlt" in e.meldung and not offen(port)


async def test_ohne_modellpruefung_ungeprueft_wie_frueher(tmp_path: Path):
    port = freier_port()
    v = verwalter(ordner(tmp_path, port, pruefung=None))
    await v.runde()
    await v.modellwache.runde()
    assert v.liste().dienste[0].modell.stand == Modellstand.UNGEPRUEFT
    e = await v.befehl(Befehl(befehl=Befehlsart.DIENST_STARTEN, ziel="probe"))
    assert e.erfolg and offen(port), e.meldung
    await v.befehl(Befehl(befehl=Befehlsart.DIENST_ANHALTEN, ziel="probe"))


async def test_scheiternde_pruefung_haelt_den_start_nicht_auf(tmp_path: Path):
    port = freier_port()
    v = verwalter(ordner(tmp_path, port, pruefung="import sys; sys.exit(3)"))
    await v.runde()
    await v.modellwache.runde()
    m = v.liste().dienste[0].modell
    assert m.stand == Modellstand.UNGEPRUEFT and "endete mit 3" in m.grund
    e = await v.befehl(Befehl(befehl=Befehlsart.DIENST_STARTEN, ziel="probe"))
    assert e.erfolg, e.meldung
    await v.befehl(Befehl(befehl=Befehlsart.DIENST_ANHALTEN, ziel="probe"))


def test_fingerabdruck_folgt_ordnern_und_wurzeln_von_links(tmp_path: Path):
    ablage, lager = tmp_path / "modelle", tmp_path / "lager"
    (ablage / "a").mkdir(parents=True)
    lager.mkdir()
    (lager / "datei").write_bytes(b"x")
    os.symlink(lager / "datei", ablage / "a" / "datei")
    eins = fingerabdruck(ablage)
    assert fingerabdruck(ablage) == eins                           # nichts geändert
    lager.rename(tmp_path / "lager-weg")                          # wie ein ausgehängtes Hauptlager: in der Ablage ändert sich nichts
    zwei = fingerabdruck(ablage)
    assert zwei != eins
    (ablage / "a" / "neu").write_bytes(b"y")
    assert fingerabdruck(ablage) != zwei


def test_oberflaeche_zeigt_den_grund_in_der_meldung(tmp_path: Path):
    """Die laufende Anwendung prüft von selbst (Schleife der Wache); die Oberfläche zeigt den Grund in der Meldungszeile."""
    import time
    from fastapi.testclient import TestClient
    from maschinenraum.api import erstellen
    o = ordner(tmp_path, freier_port())
    with TestClient(erstellen(o), base_url="http://127.0.0.1:8540") as c:
        for _ in range(50):
            d = (c.get("/api/stand").json()["dienste"] or [{}])[0]
            if d.get("modell", {}).get("stand") == "fehlt":
                break
            time.sleep(0.1)
        assert d["modell"] == {"stand": "fehlt", "grund": "probe/gewichte.bin nicht in der Ablage"}
        assert d["zustand"] == "aus" and d["meldung"] == "Modell fehlt: probe/gewichte.bin nicht in der Ablage"
