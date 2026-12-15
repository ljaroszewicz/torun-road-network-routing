"""Konfiguracja, stałe oraz transformatory współrzędnych."""

from pathlib import Path
import sys
import pyproj
from pyproj import Transformer, datadir

# Konfiguracja PROJ  / jak bedziecie mieli z tym problem to zakomentujcie
# bo mi tylko z tym działa (SZ)
katalog_proj = Path(sys.prefix) / "Library" / "share" / "proj"
if not (katalog_proj / "proj.db").exists():
    katalog_proj = Path(pyproj.__file__).resolve().parent / "proj_dir" / "share" / "proj"
if (katalog_proj / "proj.db").exists():
    datadir.set_data_dir(str(katalog_proj))

FOLDER = Path(__file__).resolve().parent
PLIK_DROG = FOLDER / "OSM_podklad_updated" / "OSM_dane_Updated.shp"
#PLIK_DROG = FOLDER / "OSM_podklad" / "OSM_torunskie_ronda.shp"
MAX_ODLEGLOSC = 500

DO_GPS = Transformer.from_crs(2180, 4326, always_xy=True)
DO_2180 = Transformer.from_crs(4326, 2180, always_xy=True)

KOLORY_TRAS = {
    "Najkrotsza": "purple",
    "Najszybsza": "blue",
    "Alternatywna": "red",
}
