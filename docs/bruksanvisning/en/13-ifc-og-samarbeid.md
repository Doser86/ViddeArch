# IFC, import and collaboration

## IFC
The project is saved as IFC. **File → Open IFC from another program and convert …** turns models from other programs into editable elements. **IFC check and repair** shows errors and fixes what can be fixed automatically. IDS requirements can be checked, and BCF issues are read and written.

## IFC quality – the road to a good IFC model
**IFC quality** (in the File menu and at the top of the Guide tab) is a checklist in seven steps: **Basics**, **Structure and storeys**, **Types and materials**, **Classification**, **Properties**, **Rooms and areas** and **Geometry and IFC file**. Each item says what is missing and why it matters to the other disciplines, with **View** for the elements concerned and **Fix automatically** where it can be fixed safely (for example exterior walls from the outer edge, and load-bearing columns and beams). The percentage rises as you go, and when everything is green it says **Ready for IFC**. The last step includes the findings from **IFC check and repair**. Under **The model will be used by** you choose the recipient – **All disciplines**, **Structural engineer**, **HVAC, plumbing and electrical**, **Contractor and estimating** or **Operation and maintenance** – and the list shows only what that recipient needs, with its own items such as the analytical model for the structural engineer, room heights for building services and product information for operations. **Save report …** saves the checklist as a page that can be printed or sent with the model. Where the program can suggest a fix, it says **See suggestions**: the list shows what will change, you tick what you accept, and **Apply selected** makes the change. This covers the project and building name and address from the project information, room category from the room name (Bad → bathroom, Stue → living room and so on) and load-bearing on columns, beams, exterior walls and slabs. You decide on the interior walls yourself. **Create IDS requirements …** creates an IDS file with the requirements from the recipient's list, so the recipient can check the model themselves. **Export IFC for recipient …** saves the IFC file, the IDS requirements and the report side by side, and warns first if any items are not green.

## DWG, DXF, PDF and point clouds
**File → Walls from floor plan (DWG/DXF) …** creates walls from a floor plan. DWG and DXF can be used as underlays and exported. PDF can be placed as an underlay. **File → Point cloud …** reads LAS, PLY and XYZ/PTS/TXT.

## Reference models
**File → Reference models and BCF** adds models from other disciplines for checks and clashes.

## Modules
**Edit → Modules (identical apartments) …** turns identical units into modules that update together.

## Collaboration in the same model
Several people can work in the same project through a shared folder. Elements are reserved automatically when you change them. You send and fetch changes, request elements that others have reserved, and see who has what in colour.

## Export
**File → Export …** (Ctrl+Shift+E) saves IFC, PDF, DXF, DWG, SVG and images. **Drawings for building application …** collects the drawings needed.
