"""Interfejs Flask do wyznaczania tras na grafie drogowym."""

from copy import copy
from functools import cache
from math import isfinite
from threading import Lock
from pathlib import Path
from datetime import datetime
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
import re
from gis_export import zapisz_trasy

from flask import Flask, jsonify, render_template, request, send_file, url_for

from astar import a_star
from config import DO_2180, KOLORY_TRAS, MAX_ODLEGLOSC, PLIK_DROG
from dijkstra import dijkstra
from graph_builder import Graph, Node, create_graph
from map_utils import IndeksDrog, geojson_linii, gps
from point_connector import connect_point

from alternative_route import alternative_route

app = Flask(__name__)
blokada_grafu = Lock()


@cache
def wczytaj_graf():
    if not PLIK_DROG.is_file():
        raise FileNotFoundError(f"Brak pliku dróg: {PLIK_DROG}")
    graf = create_graph(str(PLIK_DROG))
    if not graf.edges:
        raise ValueError("Graf nie zawiera dróg.")
    return graf, IndeksDrog(graf)


def dane_grafu():
    with blokada_grafu:
        return wczytaj_graf()


def kopiuj_graf(stary):
    """Kopia na potrzeby podziału krawędzi pod START i CEL."""
    nowy = Graph()
    for node in stary.nodes.values():
        nowy.nodes[node.id] = Node(node.id, node.x, node.y)
    for edge in stary.edges.values():
        kopia = copy(edge)
        kopia.start = nowy.nodes[edge.start.id]
        kopia.end = nowy.nodes[edge.end.id]
        nowy.edges[edge.id] = kopia
    for node in stary.nodes.values():
        nowy.nodes[node.id].edges = [
            (nowy.edges[edge.id], nowy.nodes[sasiad.id])
            for edge, sasiad in node.edges
        ]
    return nowy


def opisz_trase(graf, wynik):
    if wynik is None:
        return None
    krawedzie = [graf.edges[i] for i in wynik["edge_ids"]]
    return {
        "dystans_m": sum(edge.length_m for edge in krawedzie),
        "czas_s": sum(edge.time_s for edge in krawedzie),
        "geometria": geojson_linii(edge.geometry for edge in krawedzie),
        "wspolne": wynik.get("wspolne")
    }


def oblicz_trasy(graf, start, cel, algorytm="dijkstra"):
    kopia = kopiuj_graf(graf)
    start_id = connect_point(kopia, *start)["node_id"]
    cel_id = connect_point(kopia, *cel)["node_id"]

    znajdz_najkrotsza = a_star if algorytm == "astar" else dijkstra
    najkrotsza = znajdz_najkrotsza(kopia, start_id, cel_id, cost_type="length_m")
    najszybsza = dijkstra(kopia, start_id, cel_id, cost_type="time_s")
    alternatywna = alternative_route(
        kopia, start_id, cel_id, najszybsza
    )

    nazwa_folderu = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    folder_wynikow = (
        Path(__file__).resolve().parent
        / "wyniki"
        / nazwa_folderu
    )
    zapisz_trasy(
        kopia,
        {
            "Najkrotsza": najkrotsza,
            "Najszybsza": najszybsza,
            "Alternatywna": alternatywna,
        },
        folder_wynikow
    )

    return {
        "Najkrotsza": opisz_trase(kopia, najkrotsza),
        "Najszybsza": opisz_trase(kopia, najszybsza),
        "Alternatywna": opisz_trase(kopia, alternatywna),
        # Link prowadzi do plików zapisanych dla dokładnie tego obliczenia.
        "eksport_url": (
            url_for("api_eksport", identyfikator=nazwa_folderu)
            if any(folder_wynikow.glob("*.gpkg")) else None
        ),
    }


def wspolrzedne(punkt):
    if not isinstance(punkt, dict):
        raise ValueError("Brak współrzędnych punktu.")
    lat, lon = punkt.get("lat"), punkt.get("lon")
    for wartosc, granica in ((lat, 90), (lon, 180)):
        if type(wartosc) not in (int, float) or not -granica <= wartosc <= granica:
            raise ValueError("Nieprawidłowe współrzędne punktu.")
    x, y = DO_2180.transform(lon, lat)
    if not (isfinite(x) and isfinite(y)):
        raise ValueError("Nie udało się przeliczyć współrzędnych punktu.")
    return x, y


def sprawdz_odleglosc(indeks, xy):
    pozycja, odleglosc = indeks.przyciagnij(*xy)
    if odleglosc > MAX_ODLEGLOSC:
        raise ValueError(
            f"Punkt leży {odleglosc:.0f} m od drogi. Maksimum to {MAX_ODLEGLOSC} m."
        )
    return {"pozycja": pozycja, "odleglosc_m": odleglosc}


@cache
def informacje_o_grafie():
    graf, _ = dane_grafu()
    xs = [node.x for node in graf.nodes.values()]
    ys = [node.y for node in graf.nodes.values()]
    return {
        "zasieg": [gps(min(xs), min(ys)), gps(max(xs), max(ys))],
        "wezly": len(graf.nodes),
        "krawedzie": len(graf.edges),
    }


@cache
def linie_grafu():
    graf, _ = dane_grafu()
    return geojson_linii(
        edge.geometry.simplify(4, preserve_topology=False)
        for edge in graf.edges.values()
    )


@app.get("/")
def index():
    return render_template("mapa.html", kolory=KOLORY_TRAS)


@app.get("/api/graf")
def api_graf():
    return jsonify(informacje_o_grafie())


@app.get("/api/graf/linie")
def api_linie():
    return jsonify(linie_grafu())


@app.post("/api/punkt")
def api_punkt():
    _, indeks = dane_grafu()
    try:
        xy = wspolrzedne(request.get_json(silent=True))
        return jsonify(sprawdz_odleglosc(indeks, xy))
    except ValueError as blad:
        return jsonify(blad=str(blad)), 400


@app.post("/api/trasy")
def api_trasy():
    graf, indeks = dane_grafu()
    try:
        dane = request.get_json(silent=True)
        if not isinstance(dane, dict):
            raise ValueError("Wskaż START i CEL.")
        algorytm = dane.get("algorytm", "dijkstra")
        if algorytm not in ("dijkstra", "astar"):
            raise ValueError("Wybierz Dijkstrę lub A* dla najkrótszej trasy.")
        start = wspolrzedne(dane.get("start"))
        cel = wspolrzedne(dane.get("cel"))
        sprawdz_odleglosc(indeks, start)
        sprawdz_odleglosc(indeks, cel)
    except ValueError as blad:
        return jsonify(blad=str(blad)), 400
    return jsonify(oblicz_trasy(graf, start, cel, algorytm))


@app.get("/api/eksport/<identyfikator>")
def api_eksport(identyfikator):
    # Przyjmujemy tylko nazwę folderu utworzoną przez oblicz_trasy.
    if not re.fullmatch(r"[0-9]{8}_[0-9]{6}_[0-9]{6}", identyfikator):
        return jsonify(blad="Nieprawidłowy identyfikator eksportu."), 400
    folder = Path(__file__).resolve().parent / "wyniki" / identyfikator
    pliki = [folder / f"{nazwa}.gpkg" for nazwa in
             ("Najkrotsza", "Najszybsza", "Alternatywna")]
    pliki = [plik for plik in pliki if plik.is_file()]
    if not pliki:
        return jsonify(blad="Brak tras do eksportu. Wyznacz trasy ponownie."), 404

    # Pakujemy gotowe GPKG w pamięci, bez ponownego liczenia tras.
    paczka = BytesIO()
    with ZipFile(paczka, "w", ZIP_DEFLATED) as archiwum:
        for plik in pliki:
            archiwum.write(plik, arcname=plik.name)
    paczka.seek(0)
    return send_file(paczka, mimetype="application/zip", as_attachment=True,
                     download_name="trasy_gpkg.zip")


@app.errorhandler(FileNotFoundError)
@app.errorhandler(ValueError)
def blad_danych(blad):
    app.logger.error("Błąd danych drogowych: %s", blad)
    return jsonify(blad=str(blad)), 503
