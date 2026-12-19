# Analysis and checks

## Checks and Norwegian requirements
**Document → Check against Norwegian requirements** and **Check** (F6) go through the model with our own rules: room height, daylight, door widths, thresholds, ramps, railings, escape windows and more. The rule set is chosen under **Options → Project Preferences → Rule set for checks**.

## Span check for beams
<!-- verktøy: bjelke -->
Select a beam. The properties panel shows load, span and whether the size works for timber (C24), glulam (GL30c), steel (S355, IPE/HEA/HEB) and concrete (B30 with reinforcement). If it is too small, a size that works is suggested, and **Apply** swaps it in.

## Reinforcement and bar schedule
Select a concrete beam, slab or wall and press **Add reinforcement**. Longitudinal bars, stirrups and meshes are added with cover, diameter and spacing. The bar schedule is shown per element and in **Schedules → Bar schedule**. The structural engineer designs the reinforcement.

## Clashes and IFC check
Check finds clashes between elements, also against reference models, and can save them as BCF. **File → IFC check and repair …** finds errors in IFC files and suggests what can be fixed automatically and what must be fixed by hand.

## Universal design
<!-- verktøy: snusirkel, snurektangel, uudor, uuterskel, uurampe, uusoner -->
Turning circles and rectangles are drawn in the plan, and the checks for clear door width, thresholds, ramp slope and the zones show what must be corrected.

## Energy and quantities
Schedules show U-values, energy and quantities per element and per NS 3451 code. The quantities can be used further in the cost estimating program.

## Openings for pipes and ducts
Where pipes and ducts pass through walls, and risers through slabs, the program proposes an opening with clearance around (default 50 mm on each side). **Schedules → Openings for services** shows the openings with number, size, centre height and bottom edge, and **Create missing openings** creates them as openings in the walls. Each storey with services gets an **Openings plan** in the Project Map: proposed openings in orange and created ones in green. 

## Acoustic check between units
Walls and slabs have the **Acoustic rating** field (R'w in dB) in the properties. **Schedules → Acoustics** shows all walls and slabs that separate two units, or a unit from common areas, and checks the rating against the requirement you set in the list (default 55 dB). The slab is checked against all units on the storey below. The check is indicative with our own rules – the acoustic consultant decides the requirements.

## Universal design
<!-- verktøy: snusirkel, uusoner, uuauto -->
Under **Universal design** you draw a **Turning circle** and other clear zones, and **Check zones** shows whether anything is in the way. **Place turning circles** finds bathrooms and WCs without a turning circle and adds a Ø1500 where it fits clear of walls and floor-standing fittings, and reports rooms where it does not fit. Each storey with zones, bathrooms or WCs gets an **Accessibility plan** in the Project Map: clear zones in green, zones with obstacles in red, the clear width written at each door and a summary. The check is guidance based on our own rules.
