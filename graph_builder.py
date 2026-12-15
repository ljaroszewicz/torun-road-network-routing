class Node:
    def __init__(self, node_id, x, y):
        self.id = node_id  # id
        self.x = x  # x-coordinate
        self.y = y  # y-coordinate
        self.edges = []  # incident edges, set later: list of (edge,vertex)

    def __repr__(self):
        eids = ",".join([str(e.id) for e, v in self.edges])
        return f"N({self.id},({self.x},{self.y}),[{eids}])"


class Edge:
    def __init__(self, edge_id, length_m, start, end, speed_km):
        self.id = edge_id  # id
        self.length_m = length_m  # cost of the edge
        self.start = start  # from Node
        self.end = end
        self.speed_km = speed_km
        self.time_s = length_m / (speed_km / 3.6)# to Node

    def __repr__(self):
        sid = self.start.id if self.start is not None else "None"
        eid = self.end.id if self.end is not None else "None"
        return f"E({self.id},{sid},{eid})"


class Graph:
    def __init__(self):
        self.edges = {}  # edge_id -> Edge
        self.nodes = {}  # node_id -> Node

    def __repr__(self):
        ns = ",".join([str(n) for n in self.nodes.values()])  # all nodes
        es = ",".join([str(e) for e in self.edges.values()])  # all edges
        return f"Graph:\n  Nodes: [{ns}]\n  Edges: [{es}]"


class GraphCreator:
    def __init__(self):
        self.graph = Graph()  # new graph
        self.new_id = 0  # to assign node ids
        self.index = {}  # index: (x, y) -> Node

    def getNewId(self):
        self.new_id = self.new_id + 1
        return self.new_id

    def newNode(self, p): #wierzchołek
        if p not in self.index:
            n = Node(self.getNewId(), p[0], p[1])  # create a node
            self.graph.nodes[n.id] = n  # add the node to collection
            self.index[p] = n  # add the node to the index
        return self.index[p]

    def newEdge(self, id, length, p1, p2, oneway, speed_km): #krawędź
        if oneway not in ("B", "F", "T"):
            raise ValueError("Nieznana kierunkowość trasy")
        # create nodes
        n1 = self.newNode(p1)
        n2 = self.newNode(p2)
        # create a new edge
        e = Edge(id, length, n1, n2, speed_km)
        self.graph.edges[id] = e
        # connect edges and nodes
        if oneway == "B":
            n1.edges.append((e, n2))
            n2.edges.append((e, n1))
        elif oneway == "F":
            n1.edges.append((e, n2))
        elif oneway == "T":
            n2.edges.append((e, n1))
        return e

from collections import Counter
import geopandas as gpd
import pandas as pd
from shapely.geometry import LineString

def get_speed(row):
    predkosci = {
        "motorway": 110,
        "trunk": 90,
        "primary": 50,
        "secondary": 50,
        "tertiary": 50,
        "motorway_link": 50,
        "trunk_link": 50,
        "primary_link": 40,
        "secondary_link": 40,
        "tertiary_link": 30,
        "unclassified": 40,
        "residential": 30,
        "living_street": 20,
        "service": 15,
        "track": 15,
    }
    try:
        speed = float(row["maxspeed"])
        if 0 < speed < float("inf"):
            return speed
    except (ValueError, TypeError):
        pass
    return predkosci[row["highway"]]


def create_graph(shp_path):
    gc = GraphCreator()

    roads = gpd.read_file(shp_path)
    roads = roads.to_crs(epsg=2180)

    lines = []
    point_counts = Counter()

    # Pierwszy przebieg: zbieramy linie i liczymy wspólne punkty.
    for source_id, row in roads.iterrows():
        if pd.isna(row["highway"]) or row["highway"] == "":
            continue
        geom = row.geometry

        if geom is None or geom.is_empty:
            continue

        if geom.geom_type == "LineString":
            parts = [geom]
        elif geom.geom_type == "MultiLineString":
            parts = list(geom.geoms)
        else:
            raise ValueError(f"Nieobsługiwana geometria: {geom.geom_type}")

        for part in parts:
            coords = [(p[0], p[1]) for p in part.coords]

            speed_kmh = get_speed(row)
            lines.append((source_id, row["oneway"], coords, speed_kmh, row["highway"]))
            point_counts.update(set(coords))

    edge_id = 0

    # Drugi przebieg: dzielimy linie w ich wspólnych punktach.
    for source_id, oneway, coords, speed_kmh, highway in lines:
        cuts = [0]

        for position in range(1, len(coords) - 1):
            if point_counts[coords[position]] > 1:
                cuts.append(position)

        cuts.append(len(coords) - 1)

        for start_position, end_position in zip(cuts, cuts[1:]):
            fragment = LineString(
                coords[start_position:end_position + 1]
            )

            if fragment.length == 0:
                continue

            edge_id += 1

            edge = gc.newEdge(
                edge_id,
                fragment.length,
                coords[start_position],
                coords[end_position],
                oneway,
                speed_kmh,
            )

            edge.geometry = fragment
            edge.source_id = source_id
            edge.highway = highway

    return gc.graph

