import math
import heapq

def heuristic(node_current, node_goal):
    return math.hypot(node_current.x - node_goal.x, node_current.y - node_goal.y)


def a_star(graph, start_id, end_id, cost_type="length_m"):
    if cost_type != "length_m":
        raise ValueError("A* na razie obsługuje tylko koszt length_m")

    if start_id not in graph.nodes or end_id not in graph.nodes:
        raise ValueError("Węzeł początkowy lub końcowy nie istnieje")

    start_node = graph.nodes[start_id]
    end_node = graph.nodes[end_id]

    S = set() # węzły, dla których ustalono już najkrótszy dojazd

    p = {}  # poprzednicy w ścieżce

    d = {node_id: float("inf") for node_id in graph.nodes}
    d[start_id] = 0

    # f to f(n) = g(n) + h(n)
    f = {node_id: float("inf") for node_id in graph.nodes}
    f[start_id] = heuristic(start_node, end_node)
    Q = [(f[start_id], start_id)]

    while True:
        if not Q:
            return None

        szacowany_koszt, v = heapq.heappop(Q)

        # pomijamy nieaktualne wpisy i już rozpatrzone węzły
        if szacowany_koszt > f[v] or v in S:
            continue

        if v == end_id:
            break

        current_node = graph.nodes[v]

        for edge, neighbor in current_node.edges:
            u = neighbor.id

            if u in S:
                continue

            # Odczytywanie wagi krawędzi tak samo jak w Dijkstra
            weight = getattr(edge, cost_type)
            new_cost = d[v] + weight  # to jest nasze nowe g(n) dla sąsiada

            # Jeśli nowa ścieżka do sąsiada jest tańsza
            if new_cost < d[u]:
                d[u] = new_cost
                p[u] = (v, edge.id)
                # Aktualizujemy szacowany koszt całkowity f(n) dla sąsiada
                f[u] = d[u] + heuristic(neighbor, end_node)

                heapq.heappush(Q, (f[u], u))

        S.add(v)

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