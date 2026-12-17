<p align="center"><img src="build/icons/128x128.png" width="96" alt="ViddeArch"></p>

# ViddeArch

BIM drawing program for architects and builders – draw, edit and document buildings with IFC as the native file format.
Open models from other programs (ArchiCAD, Revit and others) and keep drawing on them.

**Status:** under development (version 1 complete, in testing). Linux first (.deb and AppImage).

Step 1 includes:
- Open and save IFC (IFC2X3, IFC4, IFC4X3) – the file you open is the file you edit
- New project with storeys and standard wall and slab types (layer sets)
- Walls with layers and automatic corner joins, slabs, doors and windows inserted into walls
- Floor plan (cut at 1.2 m) and 3D, select, move, delete, undo/redo
- Snap to wall ends and midpoints, 0°/90° lock (Shift: 45°), length typed in mm
- Properties: layers, dimensions, property sets
- Roofs (flat, shed, gable, hip) with pitch and overhang, and walls fitted to the roof
- Columns, beams, straight stairs (risers calculated from storey height), railings with balusters
- Rooms found automatically from the walls, with number, name and area
- Object library (furniture, kitchen, sanitary), copy and rotate
- Drawings from the model: floor plans with cut walls, door swings, rooms with areas and automatic dimension chains; elevations and sections with levels
- Dimension, text and section tools; sheets A4–A0 with title block and scale bar
- Revision clouds and a revision list above the title block on every sheet
- Export to PDF (all drawings in one file) and DXF (own writer); PDF and DXF as underlays to draw on (own reader)
- Schedules: doors and windows (edit marks, fire and acoustic ratings, U-values straight from the list), an issue list for the architect, and a room schedule
- Quantities net and gross, grouped by NS 3451, type or class, with BTA per storey; values in the IFC file are used first, our own calculations are marked
- Quantities and NS 3451 written into the IFC file for the MTN-reg estimate; Excel export; MS Project XML for the planner
- Electrical: points (sockets, switches, luminaires, smoke detectors, boards), circuits, cables and conduits with lengths, plan symbols and counts
- Reference models from other disciplines, shown see-through and included in the checks
- Clash detection (overlap with tolerance, or minimum clearance) between groups or against reference models, with the result coloured in 3D
- BCF 2.1 in and out, with camera, selected elements and snapshot
- IDS checking (buildingSMART Information Delivery Specification) with HTML report and BCF of the failures
- Revision comparison against an earlier IFC: new, changed and deleted elements
- HVAC and plumbing: supply and extract air, water, waste and heating systems; round and rectangular ducts and pipes with bends and ports, air terminals with airflow, air handlers; lengths per size and airflow per room; outlines in plans
- Energy basis from the model: areas and U-values per part and orientation, sum U·A, window share, simplified gbXML export (not an NS 3031 calculation)
- Photorealistic rendering with GPU path tracing: textured materials (parquet, tiles, fabric, timber, concrete, brick), lamps from the model, interior cameras at eye level per room, two-point perspective, focal length, white-model style, saved cameras and export up to 4K / A3 300 dpi
- Realtime 3D with PBR materials, soft sun shadows, ambient occlusion and sky
- Teamwork: several people edit the same model through a shared project folder, with automatic element reservations, send/fetch and element-level merging
- Interior: finishes per room (floor, wall, ceiling, skirting) with quantities (floor and ceiling m², net wall m², skirting lm minus doors), floor and ceiling coverings as their own elements, and interior elevations of every wall in a room
- Stairs: straight, L and U with landings, going set by the stair rule; plan symbol with treads, break line, walking arrow and riser/going label
- Openings in slabs and roofs, shown crossed in plans
- Door and window marks in plans with automatic numbering per storey (D101, V101 …)
- Renovation status (existing, demolish, new, temporary) with before/after plans
- Areas BTA, BRA and BYA per storey (simplified NS 3940)
- Accessibility zones (turning circle, turning rectangle, free space at WC, doors and passages) and a check that they are free of obstacles
- Wall tops linked to the storey above, eyedropper, select all of the same type
- Library browser with 75 objects in 11 categories and plan previews
- Floor plan on screen drawn with the same symbols as the printed plan; menu bar, right-click menu and keyboard shortcut list
- Composite layers in plans and sections with fills and hatches per material (insulation, timber, concrete, gypsum, membranes), automatically by scale like ArchiCAD (simplified at 1:100/1:200, full layers at 1:50 and finer)
- Norwegian practice: project information, building-application title blocks, north arrow, eaves/ridge levels and ground line on elevations, PDF set for the building application, storey names (01, K1 …), technical room numbers, MMI, drawing numbers by the common Norwegian pattern, revision schemes (01/A/Z) and a model check against common Norwegian BIM requirements
- Editing: box selection, grips to stretch walls, split, offset, reverse direction, change reference line, groups, select all
- Modules for identical apartments (update all copies from the original) and copy to storeys, with doors and windows
- Import furniture and equipment from IFC, OBJ and glTF/GLB, kept in a personal library
- Curved walls, ramps with slope check (1:12), ceilings at a set height, terrain from an outline and spot levels
- Layout book: sheets with several drawings at their own scales, drag to place, drawing titles with scale, PDF per sheet
- Associative labels (type and build-up, mark and size, room finishes, U-value, fire rating), angle and radius dimensions
- Building materials (like Archicad) with ID, category, intersection priority, λ, density, heat capacity and framing data (studs c/c + infill); quantities per layer written to IFC
- Beams and columns with real profile systems: C24, glulam GL30c, LVL, steel IPE/HEA/HEB/RHS/CHS, concrete – as IFC profile sets
- Ceiling systems (suspended plasterboard on steel channels, grid ceilings, battened panels) with layers and quantities
- Zone/room tool: inner edge, reference line, rectangle and polygon; 18 categories with colour and NS 3940 area type; room stamp contents; duplicate-room stop
- Levels as Norwegian practice: OK ferdig gulv, OK dekke, OK/UK himling, every layer in detail sections, c+ (NN2000), reference levels, free height and roof pitch in sections
- Title block builder with custom fields, rows, columns, spans and logo
- Guide panel: rule-based checks of the model (no AI) with one-click fixes (U-values, automatic rooms, marks, NS 3451)
- Clear messages with cause and fix in all languages; error report with screenshot to GitHub Issues
- Linux (.deb, AppImage) and Windows (installer)
- Norwegian, English, German and Polish

**Download:** [latest release](https://github.com/Doser86/ViddeArch/releases/latest)

Part of the Vidde apps (ViddeMail, ViddePDF, ViddePlanner, ViddeModel).

Built on [IfcOpenShell](https://ifcopenshell.org) and three.js.

Developed by Høve Automasjon & Design. GPL-3.0 License.
