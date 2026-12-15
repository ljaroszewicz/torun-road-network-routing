# Road Network Routing in Toruń

A team project for the Geoinformation Application Programming 2 course at Warsaw University of Technology. The web app uses OpenStreetMap road data to calculate driving routes in Toruń and the surrounding county. Users select a start and destination on the map and compare the shortest route, the fastest estimated route, and an alternative when one is available.

## Screenshots

![Shortest, fastest, and alternative routes across the Toruń area](photo1.png)

*Regional view showing the route options and their estimated distance and travel time.*

![Route comparison in central Toruń](photo2.png)

*City view showing where the alternative route diverges from the main route.*

## Main technical challenges

- **Turning road geometry into a routable graph.** We split road lines at shared coordinate points, created nodes and edges, and kept the permitted direction of travel for each segment. This lets the router follow one-way and two-way roads.
- **Connecting map clicks to the road network.** A selected point can fall between junctions or away from a road. The app projects it onto the nearest road segment within 500 m and splits the graph edge when the point falls between existing nodes.
- **Comparing distance and travel time.** The shortest route uses segment lengths and can be calculated with Dijkstra or A*. The fastest route uses Dijkstra with estimated travel time as the edge cost. We derive that estimate from segment length and speed, using defaults for road categories when speed data is missing.
- **Finding a useful alternative.** The app reruns Dijkstra with penalties on edges from the fastest route. A candidate is accepted only if its estimated time is at most 30% higher and it shares at most 80% of the fastest route’s length.

## My contribution

I contributed to building the road network graph from OpenStreetMap data and worked on travel-time routing and alternative route generation.

## Run locally

Install the Python dependencies:

```bash
python -m pip install flask geopandas shapely pyproj pandas
```

Check the road shapefile path in `config.py`. The app expects the `.shp`, `.shx`, `.dbf`, and `.prj` files to be together. The default path is `OSM_podklad_updated/OSM_dane_Updated.shp`.

From the project directory, start Flask:

```bash
python -m flask --app gui run --port 5001
```

Open [the local app](http://127.0.0.1:5001). The interface is in Polish.

## Results and limitations

Routes are saved as GeoPackage files in separate folders under `wyniki/`. The `import_ArcGiS.py` script can load results into ArcGIS Pro after you set the output folder in that script.

Travel times are estimates. The app does not account for live traffic or all driving restrictions. An alternative route is shown only when the search finds a candidate that meets both thresholds.

## Credits and data

Team: Łukasz Jaroszewicz, Franciszek Gajny-Piotrowski, and Szymon Szałacha.

Road data: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL, downloaded from Geofabrik.

[Original team repository](https://github.com/ljaroszewicz/PAG_2_projekt1_gr1_GR1)
