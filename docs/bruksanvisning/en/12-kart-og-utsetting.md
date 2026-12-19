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

## North
<!-- verktøy: nord -->
**Point out north** (under Annotation, and in the project settings) sets north with two clicks in the plan: click a point, then a point straight towards north – for example along the north arrow or grid on a map underlay, or along a boundary with a known direction. The angle is stored in the project, and the north arrow, the sun and shadow study and the coordinate system use it. **North is up** sets north straight up in the plan with one click. The Guide and IFC quality remind you until north is set.
