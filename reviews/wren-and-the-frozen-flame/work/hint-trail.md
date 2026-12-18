| # | View | Hint shown (first ask) | Action | Changed | Warning |
|---|---|---|---|---|---|
| 1 | den | _What's different in the den this morning?_ → The milk crock. Something about it is off. I should look at it. | MOVE nav_workshop |  |  |
| 2 | workshop | _What's different in the den this morning?_ → The milk crock. Something about it is off. I should look at it. | HAND jar_obj | yes |  |
| 3 | workshop | _What's different in the den this morning?_ → The milk crock. Something about it is off. I should look at it. | MOVE nav_den |  |  |
| 4 | den | _What's different in the den this morning?_ → The milk crock. Something about it is off. I should look at it. | USE empty_jar ON cinder | yes | off-route |
| 5 | den | _A jar of smoke, and a hive of bees..._ → Those bees settle down for Oda's smoke, and I've got a whole jar of it. | LOOK plaques | yes |  |
| 6 | den | _A jar of smoke, and a hive of bees..._ → Those bees settle down for Oda's smoke, and I've got a whole jar of it. | MOVE nav_workshop |  |  |
| 7 | workshop | _A jar of smoke, and a hive of bees..._ → Those bees settle down for Oda's smoke, and I've got a whole jar of it. | HAND mortar_obj | yes |  |
| 8 | workshop | _A jar of smoke, and a hive of bees..._ → Those bees settle down for Oda's smoke, and I've got a whole jar of it. | HAND herb_cabinet |  |  |
| 9 | workshop | (in a dialogue or keypad) | ENTER herb_lock = green,blue,gold,red | yes |  |
| 10 | workshop | _The cabinet's open. Anything in there for hot things?_ → Oda's oven mitts are right there in the open cabinet. I should take them. | HAND herb_cabinet | yes |  |
| 11 | workshop | _I have mitts now. Where do fire-peppers grow?_ → Fire-peppers grow in the warm house, through the glass door in Oda's workshop. With the mitts, I can pick one. | MOVE nav_warmhouse |  |  |
| 12 | warmhouse | _I have mitts now. Where do fire-peppers grow?_ → Fire-peppers grow in the warm house, through the glass door in Oda's workshop. With the mitts, I can pick one. | USE smoke_jar ON beehive | yes |  |
| 13 | warmhouse | _I have mitts now. Where do fire-peppers grow?_ → Fire-peppers grow in the warm house, through the glass door in Oda's workshop. With the mitts, I can pick one. | HAND pepper_plant | yes |  |
| 14 | warmhouse | _Ground together, the Almanac said. What grinds things?_ → Pepper into the mortar and grind it, then the honeycomb, like the Almanac says. The mortar's on Oda's workben… | COMBINE fire_pepper + mortar | yes |  |
| 15 | warmhouse | _Ground together, the Almanac said. What grinds things?_ → Pepper into the mortar and grind it, then the honeycomb, like the Almanac says. The mortar's on Oda's workben… | COMBINE honeycomb + pepper_mortar | yes |  |
| 16 | warmhouse | _Warmed through, and there's no fire anywhere. What's warm without fir…_ → The hot spring in the warm house will warm the tonic through. | USE cold_tonic ON hot_spring | yes |  |
| 17 | warmhouse | _The medicine's ready. So is the patient._ → The medicine's steaming. Better get it into Cinder before it cools. | MOVE nav_workshop_back |  | off-route |
| 18 | workshop | _The medicine's ready. So is the patient._ → The medicine's steaming. Better get it into Cinder before it cools. | MOVE nav_den |  |  |
| 19 | den | _The medicine's ready. So is the patient._ → The medicine's steaming. Better get it into Cinder before it cools. | USE warm_tonic ON cinder | yes |  |
| 20 | den | _I've got a frost-stone in my apron. Where does it live?_ → The frost-stone goes back in the dip in the milk crock's lid. | HAND milk_crock | yes |  |
| 21 | den | _She wants a walk._ → The barn doors are open. Time to walk out with Cinder. | MOVE barn_doors | yes |  |

**Hint warnings: 2** (2 off-route)
- **off-route**, step 4, `den`: "What's different in the den this morning?" names none of what the route does next here: cinder, empty, jar, stall, plaques, oda, workshop, nav, mortar, pestle, obj, herb, cabinet, glass, door, warmhouse, warm, house
- **off-route**, step 17, `warmhouse`: "The medicine's ready. So is the patient." names none of what the route does next here: oda, workshop, nav, back, den
