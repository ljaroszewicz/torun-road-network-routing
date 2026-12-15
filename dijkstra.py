import heapq

def dijkstra(graph, start_id, end_id, cost_type="length_m", penalized_edges=None, penalty_factor=1.0):
    if penalized_edges is None:
        penalized_edges = set()

    if penalty_factor < 1:
        raise ValueError("Mnożnik musi wynosić conajmniej 1")

    if cost_type not in ("length_m", "time_s"):
        raise ValueError("Niepoprawny typ kosztu")

    if start_id not in graph.nodes or end_id not in graph.nodes:
        raise ValueError("Węzeł początkowy lub końcowy nie istnieje")

    S = set()          # wyznaczono ścieżke
    Q = [(0, start_id)]  # nie wyznaczono ścieżki

    p = {}             # poprzednicy w ścieżce
    d = {node_id: float("inf") for node_id in graph.nodes} # tymczasowa najkrótsza ścieżka
    d[start_id] = 0

    while True:
        if not Q:
            return None

        # wybierz z Q wierzchołek o najmniejszym koszcie
        koszt, v = heapq.heappop(Q)

        if koszt > d[v] or v in S:
            continue

        if v == end_id:
            break

        for edge, neighbor in graph.nodes[v].edges:
            u = neighbor.id

            if u in S:
                continue

            weight = getattr(edge, cost_type)
            if edge.id in penalized_edges:
                weight *= penalty_factor

            new_cost = d[v] + weight

            if new_cost < d[u]:
                d[u] = new_cost
                p[u] = (v, edge.id)

                heapq.heappush(Q, (new_cost, u))

        S.add(v)

    # odtwarzanie trasy
    nodes = [end_id]
    edge_ids = []
    current = end_id

    while current != start_id:
        previous_node, edge_id = p[current]
        nodes.append(previous_node)
        edge_ids.append(edge_id)
        current = previous_node

    return {
        "nodes": nodes[::-1],
        "edge_ids": edge_ids[::-1],
        "cost": d[end_id],
    }