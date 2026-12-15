from pathlib import Path
from graph_builder import create_graph

def podstawowe_info():
    project_folder = Path(__file__).resolve().parent
    roads_path = project_folder / "kujawsko_pomorskie_m_Torun" / "L4_1_BDOT10k__OT_SKDR_L.shp"

    graph = create_graph(str(roads_path))
    print(f"Liczba węzłów: {len(graph.nodes)}")
    print(f"Liczba krawędzi: {len(graph.edges)}")

    if graph.edges:
        print("Przykładowa krawędź: ", next(iter(graph.edges.values())))

    unvisited = set(graph.nodes)
    component_sizes = []

    while unvisited:
        start_id = unvisited.pop()
        stack = [start_id]
        size = 0

        while stack:
            node_id = stack.pop()
            size += 1

            for edge, neighbor in graph.nodes[node_id].edges:
                if neighbor.id in unvisited:
                    unvisited.remove(neighbor.id)
                    stack.append(neighbor.id)

        component_sizes.append(size)

    component_sizes.sort(reverse=True)
    print(f"Liczba połączonych części sieci: {len(component_sizes)}")
    print(f"Rozmiary części w węzłach: {component_sizes}")

def spojnosc_grafu():
    project_folder = Path(__file__).resolve().parent
    roads_path = project_folder / "kujawsko_pomorskie_m_Torun" / "L4_1_BDOT10k__OT_SKDR_L.shp"

    graph = create_graph(str(roads_path))
    print(f"Liczba węzłów: {len(graph.nodes)}")
    print(f"Liczba krawędzi: {len(graph.edges)}")

    unvisited = set(graph.nodes)
    components = []

    while unvisited:
        start_id = unvisited.pop()
        stack = [start_id]
        component = [start_id]

        while stack:
            node_id = stack.pop()

            for edge, neighbor in graph.nodes[node_id].edges:
                if neighbor.id in unvisited:
                    unvisited.remove(neighbor.id)
                    stack.append(neighbor.id)
                    component.append(neighbor.id)

        components.append(component)

    components.sort(key=len, reverse=True)

    print("Liczba połączonych części:", len(components))
    print("Rozmiar największej części:", len(components[0]))

    for i, component in enumerate(components[1:], start=2):
        xs = [graph.nodes[node_id].x for node_id in component]
        ys = [graph.nodes[node_id].y for node_id in component]

        print(
            f"Część {i}: węzłów={len(component)}, "
            f"X={min(xs):.2f}–{max(xs):.2f}, "
            f"Y={min(ys):.2f}–{max(ys):.2f}"
        )

spojnosc_grafu()