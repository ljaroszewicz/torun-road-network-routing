"""Konwersja współrzędnych oraz dane mapy Leaflet."""

from shapely.geometry import Point
from shapely.strtree import STRtree

from config import DO_GPS
from point_connector import find_nearest_edge


def gps(x, y):
    """Współrzędne EPSG:2180 jako [lat, lon] dla Leaflet."""
    lon, lat = DO_GPS.transform(x, y)
    return [lat, lon]


def geojson_linii(geometrie):
    """Linie w WGS84 w kolejności [lon, lat] wymaganej przez GeoJSON."""
    linie = []
    for geometria in geometrie:
        xs, ys = geometria.xy
        dlugosci, szerokosci = DO_GPS.transform(xs, ys)
        linie.append(list(zip(dlugosci, szerokosci)))
    return {"type": "MultiLineString", "coordinates": linie}


class IndeksDrog:
    def __init__(self, graf):
        self.graf = graf
        self.geometrie = [
            edge.geometry
            for edge in graf.edges.values()
            if edge.highway not in ("motorway", "motorway_link")
        ]
        if not self.geometrie:
            raise ValueError("Brak dróg umożliwiających podłączenie punktu.")
        self.indeks = STRtree(self.geometrie) if hasattr(STRtree, "query_nearest") else None

    def przyciagnij(self, x, y):
        if self.indeks is None:
            wynik = find_nearest_edge(self.graf, x, y)
            return gps(wynik["x"], wynik["y"]), wynik["distance_m"]

        punkt = Point(x, y)
        # Przy remisie zachowaj kolejność krawędzi z grafu.
        geometria = self.geometrie[min(self.indeks.query_nearest(punkt))]
        najblizszy = geometria.interpolate(geometria.project(punkt))
        return gps(najblizszy.x, najblizszy.y), punkt.distance(najblizszy)
