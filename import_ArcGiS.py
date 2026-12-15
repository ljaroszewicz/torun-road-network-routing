from pathlib import Path
import arcpy

def wczytaj_trasy():
    folder = (
            Path(__file__).resolve().parent
            / "wyniki"
            / "20261122_193123_423986"
    )
    projekt = arcpy.mp.ArcGISProject("CURRENT")
    mapa = projekt.activeMap
    widok = projekt.activeView

    ustawienia = [
        ("Najszybsza", [37, 99, 235, 100], 7),
        ("Najkrotsza", [147, 51, 234, 100], 5),
        ("Alternatywna", [234, 88, 12, 100], 3),
    ]

    zasiegi = []

    for nazwa, kolor, szerokosc in ustawienia:
        plik = folder / f"{nazwa}.gpkg" 
        arcpy.AddMessage(f"Sprawdzam: {plik} | istnieje: {plik.exists()}")
        # Alternatywa nie zawsze istnieje.
        if not plik.exists():
            arcpy.AddMessage(f"Brak pliku: {nazwa}.gpkg — pomijam.")
            continue

        sciezka = str(plik / f"main.{nazwa}")

        if not arcpy.Exists(sciezka):
            raise ValueError(f"Nie znaleziono warstwy: {sciezka}")

        warstwa = mapa.addDataFromPath(sciezka)
        warstwa.name = f"Trasa — {nazwa}"

        symbolika = warstwa.symbology
        symbolika.updateRenderer("SimpleRenderer")
        symbolika.renderer.symbol.color = {"RGB": kolor}
        symbolika.renderer.symbol.size = szerokosc
        warstwa.symbology = symbolika

        zasiegi.append(
            widok.getLayerExtent(warstwa, False, True)
        )

        arcpy.AddMessage(f"Dodano: {nazwa}")

    if not zasiegi:
        pliki = list(folder.glob("*.gpkg"))

        raise ValueError(
            f"Folder: {folder}; "
            f"folder istnieje: {folder.is_dir()}; "
            f"pliki GPKG: {[p.name for p in pliki]}; "
            f"ArcPy widzi pliki: {[arcpy.Exists(str(p)) for p in pliki]}"
        )

    zasieg = arcpy.Extent(
        min(z.XMin for z in zasiegi),
        min(z.YMin for z in zasiegi),
        max(z.XMax for z in zasiegi),
        max(z.YMax for z in zasiegi),
    )

    widok.camera.setExtent(zasieg)
    widok.camera.scale *= 1.1


if __name__ == "__main__":
    wczytaj_trasy()

