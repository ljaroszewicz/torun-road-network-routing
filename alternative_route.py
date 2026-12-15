from dijkstra import dijkstra

def wspolna_dlugosc(graph, najszybsza, kandydat):
    najszybsza_kraw = set(najszybsza["edge_ids"])

    kandydat_kraw = set(kandydat["edge_ids"])

    wspolne_kraw = najszybsza_kraw & kandydat_kraw

    # całkowita długość trasy najszybszej
    najszybsza_dl = sum(
        graph.edges[edge_id].length_m
        for edge_id in najszybsza["edge_ids"])

    # łączna długość odcinków wspólnych
    wspolna_dl = sum(
        graph.edges[edge_id].length_m
        for edge_id in wspolne_kraw
    )
    if najszybsza_dl == 0:
        return 1.0
    return wspolna_dl / najszybsza_dl

def alternative_route(graph, start_id, end_id, najszybsza):
    if najszybsza is None:
        return None

    najszybszy_czas = sum(
        graph.edges[edge_id].time_s
        for edge_id in najszybsza["edge_ids"]
    )

    if najszybszy_czas == 0:
        return None

    dodatkowy_koszt = set(najszybsza["edge_ids"])

    najlepsza = None
    najlepszy_czas = float("inf")

    for mnoznik in (1.5, 2.0, 3.0):
        kandydat = dijkstra(
            graph,
            start_id,
            end_id,
            cost_type="time_s",
            penalized_edges=dodatkowy_koszt,
            penalty_factor=mnoznik,
        )
        if kandydat is None:
            continue

        kandydat_czas = sum(
            graph.edges[edge_id].time_s
            for edge_id in kandydat["edge_ids"]
        )

        wspolne = wspolna_dlugosc(
            graph, najszybsza, kandydat
        )
        if kandydat_czas > najszybszy_czas * 1.3:
            continue
        if wspolne > 0.8:
            continue

        if kandydat_czas < najlepszy_czas:
            najlepszy_czas = kandydat_czas

            najlepsza = kandydat.copy()
            najlepsza["cost"] = kandydat_czas
            najlepsza["wspolne"] = wspolne

    return najlepsza




