# Coordinate system and setting out

## Tying the project to the map
**Options → Project Preferences → Coordinate system and origin …** ties the project origin (0, 0, 0) to a point on the map:
- system: EUREF89 UTM zone 32, 33 or 35, or NTM zone 5–30
- north, east and height in NN2000
- rotation: the angle from the map's east axis to the project's x axis, counter-clockwise

**Suggest from latitude and longitude** calculates the point from the project information and includes the meridian convergence and the north angle. The coordinates are stored in the IFC file. The status bar shows N and E for the cursor, and the site plan gets an origin marker. Check against a known point before use in a project.

## Setting-out plan and setting-out data
When the coordinate system is set, the Project Map gets a **Setting-out plan** with the footprint corners, columns and grid intersections numbered and a table with N, E and H. **Project Preferences → Setting-out data (CSV) …** saves the point list for the surveyor.

## Grids
<!-- verktøy: akse, aksesystem -->
**Grid** and **Grid system** give the grid. Grid lines show in all plans, and their intersections are included in the setting out.
