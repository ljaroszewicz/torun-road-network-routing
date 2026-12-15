from pathlib import Path
import geopandas as gpd

def zapisz_trasy(graph, trasy, folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for nazwa, wynik in trasy.items():
        if wynik is None or not wynik["edge_ids"]:
            continue

        rekordy = []
        for kolejnosc, edge_id in enumerate(wynik["edge_ids"], start=1):
            edge = graph.edges[edge_id]
            rekordy.append({
                "kolejnosc": kolejnosc,
                "edge_id": edge_id,
                "length_m": edge.length_m,
                "time_s": edge.time_s,
                "geometry": edge.geometry,
            }
            )
        warstwa = gpd.GeoDataFrame(
            rekordy,
            geometry="geometry",
            crs="EPSG:2180",
        )
        sciezka = folder / f"{nazwa}.gpkg"
        warstwa.to_file(
            sciezka,
            layer=nazwa,
            driver="GPKG",
            index=False,
        )
        print(f"Zapisano: {sciezka}")