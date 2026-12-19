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

## Structural analysis
<!-- verktøy: statikk -->
**Structural analysis** (under Structure, and in the Building services menu) calculates the load-bearing columns and beams as a 3D frame. The section and material come from the types (steel, structural timber, glulam, LVL and concrete), and the section properties are calculated from the profile dimensions. The loads are self-weight, dead load from the layers in slabs and roofs, imposed load by category (residential, office, assembly, shop, storage …), snow load and wind load, and own loads on the selected member. Under **Load basis for the site** you enter the municipality, height above sea level and the snow and wind values for the municipality; the program calculates the snow load for the altitude, the shape coefficient for the roof pitch and the peak velocity pressure for the terrain category and building height. The loads are combined for the ultimate and serviceability limit states, with consequence class. Each member gets a utilisation for cross-section, shear, buckling, lateral-torsional buckling (steel), bending with kmod and creep (timber) and bending and compression (concrete), and the deflection is compared with the limit. **Colour the model by utilisation** shows green, yellow and red. The calculation is guidance – the load take-down from slabs is simplified, and the designer is responsible.

## Signing
<!-- verktøy: signering -->
Calculations and checks must have a responsible person. Open **MEP → Signing …**. Structural analysis, fire, U-value and energy, acoustics and universal design each have their own row. Choose your role (for example structural or architect) and press **Sign**. Name and company come from the account you are signed in with. If a company is given, the company is responsible, and the person who signed is shown with it. When signing, a fingerprint of the result is stored. If the model changes so that the result differs, the row is marked **Changed after signing**, and the guide reports it until the responsible person has checked and pressed **Sign again**. The signatures are included in the IFC file, can be shown in the title block with the Signed field, and **Save report** makes an overview of all signatures.
