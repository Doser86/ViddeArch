# Fire and escape

## Fire compartments
Select a room. Under **Fire compartment** in the properties you type the compartment (for example BC1) and choose the type (fire compartment, escape route, stairwell, technical room, dwelling) and fire resistance (EI 30, EI 60 …). Several rooms can share a compartment.

## Fire rating on elements
Walls, slabs, doors and windows have the **Fire rating** field (EI/REI for walls and slabs, EI2 xx-Sa/CSa for doors). The rating is stored as FireRating in IFC.

## Checking fire separations
**Schedules → Fire** shows the compartments and all walls and doors between two compartments: the wall should have at least the compartment's fire resistance, and the door in it a rating of its own. Exterior walls are not counted as separations. The check is indicative with our own rules – the fire consultant decides the compartments and ratings.

## Fire plan
When there are fire compartments, each storey gets a **Fire plan** in the Project Map: the compartments in colours, the separating walls with a red dashed line and rating, door ratings and a legend.

## Escape distance
**Schedules → Fire** shows the longest walking distance from each room to the nearest exit – a door in an exterior wall, or a room of type escape route or stairwell. The route goes around walls and through doors. The limit is set in the list (default 30 m). The **Escape plan** per storey shows the distance as a colour map from green to red. If there is no way out, the list says so.
