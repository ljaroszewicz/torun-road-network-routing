from math import isclose
from statistics import median
from time import perf_counter
from collections import deque

from config import PLIK_DROG
from graph_builder import create_graph
from point_connector import connect_point
from dijkstra import dijkstra
from astar import a_star

def zmierz_alg(algorytm, graph, start_id, end_id):
    czasy = []
    wynik = None

    for _ in range(5):
        poczatek = perf_counter()
        wynik = algorytm(
            graph,
            start_id,
            end_id,
            cost_type="length_m",
        )

        koniec = perf_counter()
        czasy.append((koniec - poczatek) * 1000)

    return wynik, median(czasy)

def sprawdz_spojnosc(graph):
    # Przygotowujemy połączenia w obu kierunkach tylko do tej kontroli.
    sasiedzi = {node_id: set() for node_id in graph.nodes}

    for edge in graph.edges.values():
        start = edge.start.id
        koniec = edge.end.id

        sasiedzi[start].add(koniec)
        sasiedzi[koniec].add(start)

    odwiedzone = set()
    rozmiary = []

    for node_id in graph.nodes:
        if node_id in odwiedzone:
            continue

        # Każdy nieodwiedzony węzeł rozpoczyna nową część grafu.
        kolejka = deque([node_id])
        odwiedzone.add(node_id)
        rozmiar = 0

        while kolejka:
            obecny = kolejka.popleft()
            rozmiar += 1

            for sasiad in sasiedzi[obecny]:
                if sasiad not in odwiedzone:
                    odwiedzone.add(sasiad)
                    kolejka.append(sasiad)

        rozmiary.append(rozmiar)

    rozmiary.sort(reverse=True)

    liczba_wezlow = len(graph.nodes)
    najwieksza = rozmiary[0] if rozmiary else 0
    udzial = 100 * najwieksza / liczba_wezlow if liczba_wezlow else 0

    print("\n--- Kontrola spójności bez uwzględniania kierunków ---")
    print("Liczba węzłów:", liczba_wezlow)
    print("Liczba krawędzi:", len(graph.edges))
    print("Liczba oddzielnych części:", len(rozmiary))
    print("Węzły w największej części:", najwieksza)
    print(f"Udział największej części: {udzial:.2f}%")
    print("Węzły poza największą częścią:", liczba_wezlow - najwieksza)
    print("Rozmiary 10 największych części:", rozmiary[:10])

graph = create_graph(str(PLIK_DROG))
sprawdz_spojnosc(graph)

if __name__ == "__main__":
    print("Budowanie grafu...")
    graph = create_graph(str(PLIK_DROG))

    x_start = 464075.913674
    y_start = 577547.592280

    x_end = 495453.389295
    y_end = 563768.844803

    start = connect_point(
        graph, x_start, y_end, max_distance_m=500
    )
    cel = connect_point(
        graph, x_end, y_end, max_distance_m=500
    )

    start_id = start["node_id"]
    end_id = cel["node_id"]

    print("Start:", start_id)
    print("Cel:", end_id)

    wynik_d, czas_d = zmierz_alg(
        dijkstra, graph, start_id, end_id
    )
    wynik_a, czas_a = zmierz_alg(
        a_star, graph, start_id, end_id
    )
    if wynik_d is None or wynik_a is None:
        print("Dijkstra:", "brak trasy" if wynik_d is None else "znaleziono")
        print("A*:", "brak trasy" if wynik_a is None else "znaleziono")
    else:
        print(
            f"Dijkstra: {wynik_d['cost']:.3f} m "
            f"| mediana: {czas_d:.2f} ms"
        )
        print(
            f"A*:       {wynik_a['cost']:.3f} m "
            f"| mediana: {czas_a:.2f} ms"
        )

        roznica = abs(wynik_d["cost"] - wynik_a["cost"])

        zgodne = isclose(
            wynik_d["cost"],
            wynik_a["cost"],
            rel_tol=0,
            abs_tol=0.001,
        )

        print(f"Różnica kosztów: {roznica:.6f} m")
        print("Koszty zgodne:", "TAK" if zgodne else "NIE")

        graph = create_graph(str(PLIK_DROG))
        sprawdz_spojnosc(graph)


