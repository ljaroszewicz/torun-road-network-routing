from copy import copy
from math import isfinite

from shapely.geometry import Point
from shapely.ops import substring

from graph_builder import Node


def find_nearest_edge(graph, x, y):
    """Znajdź punkt na najbliższej krawędzi. Współrzędne: EPSG:2180."""
    if not graph.edges:
        raise ValueError("Graf nie zawiera krawędzi.")
    if not isfinite(x) or not isfinite(y):
        raise ValueError("Współrzędne muszą być skończonymi liczbami.")

    punkt = Point(x, y)
    kandydaci = [
        edge
        for edge in graph.edges.values()
        if edge.highway not in ("motorway", "motorway_link")
    ]
    if not kandydaci:
        raise ValueError("Brak dróg umożliwiających podłączenie punktu.")
    edge = min(
        kandydaci,
        key=lambda e: e.geometry.distance(punkt)
    )

    position = edge.geometry.project(punkt)
    snapped = edge.geometry.interpolate(position)

    return {
        "edge_id": edge.id,
        "x": snapped.x,
        "y": snapped.y,
        "distance_m": punkt.distance(snapped),
        "position_m": position,
    }

def connect_point(graph, x, y, max_distance_m=500):
    result = find_nearest_edge(graph, x, y) # znajdujemy najbliższą drogę
    if result["distance_m"] > max_distance_m:
        raise ValueError("Punkt znajduje się za daleko od drogi.")

    edge = graph.edges[result["edge_id"]] # pobieramy znalezioną krawędź ze słownika grafu
    position = result["position_m"] # położenie punktu wzdłuż krawędzi
    length = edge.geometry.length # długość całej krawędzi
    tolerance = 0.001

    # jeśli punkt wypada na początku, wykorzystujemy istniejacy węzeł
    if position <= tolerance:
        node = edge.start
    # jeśli punkt wypada na końcu, wykorzystujemy istniejący węzeł
    elif length - position <= tolerance:
        node = edge.end
    else:
        # sprawdzamy czy krawędź pozwala jechać do przodu
        naprzod = any(e is edge and sasiad is edge.end for e, sasiad in edge.start.edges)
        # sprawdzamy czy krawędź pozwala jechać do tyłu
        wtyl = any(e is edge and sasiad is edge.start for e, sasiad in edge.end.edges)

        node_id = max(graph.nodes) + 1
        # tworzymy węzeł w miejscu podłączenia do drogi
        node = Node(node_id, result["x"], result["y"])
        # dodajemy węzeł do grafu
        graph.nodes[node_id] = node
        first_edge_id = max(graph.edges) + 1

        # wycinanie geometrii pierwszej części
        geometry_1 = substring(edge.geometry, 0, position)
        # wycinanie geometrii drugiej części
        geometry_2 = substring(edge.geometry, position, length)

        fragments = [
            (geometry_1, edge.start, node),
            (geometry_2, node, edge.end),
        ]

        # usunięcie starej krawędzi z listy sąsiadów obu końców
        for endpoint in (edge.start, edge.end):
            endpoint.edges[:] = [
                (e, sasiad)
                for e, sasiad in endpoint.edges
                if e is not edge
            ]
        # usunięcie ze słownika krawędzi
        del graph.edges[edge.id]

        # tworzenie dwóch nowych krawędzi
        for number, (geometry, start, end) in enumerate(fragments):
            fragment = copy(edge) # kopiowanie informacji ze starej krawędzi
            fragment.id = first_edge_id + number # nadanie nowego numeru fragmentowi
            fragment.start = start # ustawienie węzła początkowego
            fragment.end = end # ustawienie węzła końcowego
            fragment.geometry = geometry
            fragment.length_m = geometry.length
            fragment.time_s = (fragment.length_m / (fragment.speed_km / 3.6))
            graph.edges[fragment.id] = fragment # dodanie nowej krawędzi do grafu
            if naprzod:
                start.edges.append((fragment, end))
            if wtyl:
                end.edges.append((fragment, start))

    # dopisanie identyfikatora węzła
    result["node_id"] = node.id

    # zapisanie współrzędnych
    result["x"] = node.x
    result["y"] = node.y
    return result

