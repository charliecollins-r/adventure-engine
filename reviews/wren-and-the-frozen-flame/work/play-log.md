# Wren and the Frozen Flame playthrough

Route: route.json, 36 steps, through the player's clicks.

**Start** in `den`: Cinder? Breakfast! Your favorite. Burnt oats.


## The den: the opening

**002. waits 16.0 s** (in `den`)

**003. look cinder** (in `den`)
> Cinder. Usually she's the color of a hot coal. Today she's the pink of a boiled ham, and that's all wrong.
> There's frost on her whiskers. Frost! On a fire dragon!

**004. look milk_crock** (in `den`)
> The milk's gone warm. That's odd. The frost-stone in the lid keeps it cold, and...
> The frost-stone's gone. It always sits in that little dip in the lid.

**005. look hoard** (in `den`)
> There's a bare patch in the middle of her hoard, and the straw around it is stiff with frost.
> Frost on the gap, and frost on her whiskers. Cinder, you swallowed the frost-stone, didn't you?

**006. look plaques** (in `den`)
> The stall plaques. Oda paints each dragon's egg on its plaque. The dates are in her stable book, and I know them by heart.
> Pudding, gold egg: two summers after Thistle. Bramble, green: the winter of the big flood.
> Cinder, red: last spring, the baby. Thistle, blue: the spring after Bramble.

**007. look oda_note** (in `den`)
> "Back Thursday. Feed everyone. Don't let anyone eat anything weird. O." Sorry, Master Oda.


## The workshop

**009. move nav_workshop** (in `workshop`)

**010. look almanac** (in `workshop`)
> Frostbelly! "When a dragon swallows something cold, its flame goes out. Signs: shivers, frosty whiskers, gray smoke for sneezes."
> "The cure: grind one fire-pepper, then grind in honeycomb so the dragon will take it, then warm it through. Handle fire-peppers with MITTS." Oda's underlined mitts three times.

**011. look herb_cabinet** (in `workshop`)
> Oda's herb cabinet. She keeps her spare mitts in there so I stop burning holes in her good ones. Four painted eggs on the front: red, green, gold, blue. Her note: "Eggs in the order they hatched, eldest first."

**012. hand herb_cabinet** (in `workshop`)

**013. presses the keypad: green, blue, gold, red** (in `workshop`)
> *Keypad closed.*
> Green, blue, gold, red. Click. The doors swing open. Oven mitts, right at the front.

**014. closes the puzzle widget: nothing was open** (in `workshop`)

**015. hand herb_cabinet** (in `workshop`)
> Oda's spare oven mitts, all scorched. Borrowing these.

**016. hand mortar_obj** (in `workshop`)
> I'll borrow the mortar and pestle.

**017. hand jar_obj** (in `workshop`)
> An empty jar. I'll take it. You never know.


## Catch a sneeze

**019. move nav_den** (in `den`)

**020. use_item empty_jar on cinder** (in `den`)
> AH-CHOO! Gray smoke, right in the jar. Lid on, quick. Got it.


## The warm house

**022. move nav_workshop** (in `workshop`)

**023. move nav_warmhouse** (in `warmhouse`)

**024. look pepper_plant** (in `warmhouse`)
> Fire-peppers, red as coals and warm to stand next to. Oda says one bite could light a candle across the room. Never touch them bare-handed.

**025. hand pepper_plant** (in `warmhouse`)
> Mitts on. I pick the reddest one. I can feel the heat right through the mitts.

**026. look smoker** (in `warmhouse`)
> Oda's bee smoker. One last wisp of yesterday's smoke, and nothing left in it to burn. The only flame around here is sniffly and gray.

**027. use_item smoke_jar on beehive** (in `warmhouse`)
> I open the jar under the hive. The smoke curls in, and the buzzing slows to a drowsy hum. I lift out a dripping piece of honeycomb.

**028. combine mortar + fire_pepper** (in `warmhouse`)
> I drop the fire-pepper in and grind. My eyes are watering already.

**029. combine pepper_mortar + honeycomb** (in `warmhouse`)
> In goes the honeycomb. I grind until it's a sticky red paste. Now to warm it through.

**030. use_item cold_tonic on hot_spring** (in `warmhouse`)
> I hold the mortar in the spring until it steams. It smells like a bonfire in a bakery.


## The cure

**032. move nav_workshop_back** (in `workshop`)

**033. move nav_den** (in `den`)

**034. use_item warm_tonic on cinder** (in `den`)
> She gulps it down in one go. Then her eyes go very wide...
> HIC! The frost-stone shoots out of her mouth, and I catch it in my apron. So does my hair ribbon. And there's her flame!
> She sneezes at the hearth, and it lights with a WHUMP. She's red as a coal again.
> She looks very pleased with herself. And this frost-stone belongs back in the milk crock.

**035. use_item frost_stone on milk_crock** (in `den`)
> Plink. Back in its dip, and the milk shivers cold. Behind me, Cinder noses the barn doors open. Sunshine!

**036. hand barn_doors** (in `den`)
> Cinder bounds past me into the sunshine. Wait for me!
> **GAME OVER (win): Warm Again** Cinder's out in the yard, setting fire to dandelions, and the milk is cold again. Thursday can take its time.


**End:** view `den`, score 20, game over (win).
Route errors: 0. Page errors: none.
