# Wren and the Frozen Flame: every player-facing line

Each entry: `[kind] where {when}` then the text. Kinds: line (what the hero says or narrates; [voiced] = has a recorded clip; other speakers in quotes), choice (a dialogue option), death, win, item (name: description), hint, fallback (catch-alls, incl. failed combinations).

| Kind | Entries | Unique | Characters (unique) |
| --- | --- | --- | --- |
| line | 152 | 146 | 10,746 |
| choice | 0 | 0 | 0 |
| death | 1 | 1 | 142 |
| win | 2 | 1 | 121 |
| item | 10 | 10 | 491 |
| hint | 39 | 13 | 1,038 |
| fallback | 14 | 14 | 611 |

[line] cinder.look {cinder:cured}
    Cinder, warm as a fresh loaf. She's watching the barn doors. Somebody wants a walk.
[line] cinder.look {knows_swallowed=true}
    Frosty whiskers, a frost-stone in her belly, and that look she gives me when the oats are late.
[line] cinder.look [beat 1]
    Cinder. Usually she's the color of a hot coal. Today she's the pink of a boiled ham, and that's all wrong.
[line] cinder.look [beat 2]
    There's frost on her whiskers. Frost! On a fire dragon!
[line] cinder.hand {cinder:cured}
    She leans into my hand. Like holding a teapot.
[line] cinder.hand
    She's as cold as a cellar floor. She nudges my hand anyway.
[line] cinder.talk {cinder:cured}
    Who's a toasty girl? You are. Yes, you are.
[line] cinder.talk {knows_swallowed=true}
    Cinder. Did you eat the frost-stone? She looks at her hoard, then at me, then very hard at the ceiling. Then she hiccups a little puff of frost.
[line] cinder.talk [beat 1]
    Hey, girl. What's wrong? Tell me where it hurts.
[line] cinder.talk [beat 2]
    She sneezes a puff of gray smoke in my face.
[line] cinder.use_item[empty_jar] [play_pose then]
    AH-CHOO! Gray smoke, right in the jar. Lid on, quick. Got it.
[line] cinder.use_item[warm_tonic] [play_pose step 3] [beat 1]
    She gulps it down in one go. Then her eyes go very wide...
[line] cinder.use_item[warm_tonic] [play_pose step 3] [beat 2]
    HIC! The frost-stone shoots out of her mouth, and I catch it in my apron. So does my hair ribbon. And there's her flame!
[line] cinder.use_item[warm_tonic] [play_pose step 3] [beat 3]
    She sneezes at the hearth, and it lights with a WHUMP. She's red as a coal again.
[line] cinder.use_item[warm_tonic] [play_pose step 3] [beat 4]
    She looks very pleased with herself. And this frost-stone belongs back in the milk crock.
[line] cinder.use_item[cold_tonic]
    She sniffs it, sneezes, and turns her nose up. The Almanac said warmed through.
[line] cinder.use_item[pepper_mortar]
    She sniffs the pepper and sneezes. It needs the honeycomb, or she won't touch it.
[line] cinder.use_item[fire_pepper] {read_almanac=true}
    She sniffs it and sneezes smoke at me. Not raw, then.
[line] cinder.use_item[fire_pepper]
    She sniffs it and sneezes smoke at me. Maybe it's not that simple.
[line] cinder.use_item[honeycomb]
    Honeycomb on its own won't fix a frozen flame. I'd better look this up properly.
[line] cinder.use_item[oven_mitts]
    Oven mitts are for hot things. She's the opposite of hot right now.
[line] cinder.use_item[mortar]
    An empty mortar won't help her. Something has to go in it first.
[line] cinder.use_item[smoke_jar]
    I think she'd rather keep her smoke in the jar now, thanks.
[line] cinder.use_item[frost_stone]
    Oh no. She's not having it back. It goes in the milk crock.
[line] hoard.look {knows_swallowed=true}
    Spoons, buttons, a doorknob, and a frosty bare patch where the frost-stone used to sit.
[line] hoard.look [beat 1] {stone_missing=true}
    There's a bare patch in the middle of her hoard, and the straw around it is stiff with frost.
[line] hoard.look [beat 2] {stone_missing=true}
    Frost on the gap, and frost on her whiskers. Cinder, you swallowed the frost-stone, didn't you?
[line] hoard.look
    Her hoard: spoons, a heap of buttons, a brass doorknob and Oda's spare keys. There's a frosty bare patch in the middle, where something round used to sit.
[line] hoard.hand
    Take something from a dragon's hoard? Even a sick dragon would notice.
[line] hoard.talk {cinder:cured}
    Hello, spoons. My hair ribbon's turned up, no thanks to you.
[line] hoard.talk
    Hello, spoons. Have any of you seen my hair ribbon? She had it last week.
[line] hoard.use_item[frost_stone]
    Not back in the hoard. It lives in the milk crock.
[line] milk_crock.look {stone_back=true}
    Cold milk again, and the frost-stone back in its dip. Everything where it belongs.
[line] milk_crock.look {cinder:cured}
    Still warm. The frost-stone in my apron goes back in the dip in the lid.
[line] milk_crock.look {stone_missing=true}
    Warm milk. Nobody's having cold milk until that frost-stone comes back.
[line] milk_crock.look [beat 1] {hoard_seen=true}
    The milk's gone warm, and the frost-stone's gone from the lid. And that frosty patch in her hoard...
[line] milk_crock.look [beat 2] {hoard_seen=true}
    Frost on the gap, and frost on her whiskers. Cinder, you swallowed the frost-stone, didn't you?
[line] milk_crock.look [beat 1]
    The milk's gone warm. That's odd. The frost-stone in the lid keeps it cold, and...
[line] milk_crock.look [beat 2]
    The frost-stone's gone. It always sits in that little dip in the lid.
[line] milk_crock.hand {stone_back=true}
    Cold again. I'll leave the lid be.
[line] milk_crock.hand {has frost_stone}
    Plink. Back in its dip, and the milk shivers cold. Behind me, Cinder noses the barn doors open. Sunshine!
[line] milk_crock.hand {stone_missing=true}
    I lift the lid. Warm milk, and an empty dip where the frost-stone should be.
[line] milk_crock.hand
    I lift the lid. Warm milk, and an empty dip where the frost-stone should be. Where did it go?
[line] milk_crock.talk
    Don't worry. Nobody has to drink you warm.
[line] milk_crock.use_item[frost_stone]
    Plink. Back in its dip, and the milk shivers cold. Behind me, Cinder noses the barn doors open. Sunshine!
[line] hearth.look {cinder:cured}
    Roaring away. One sneeze from Cinder, and the whole den smells of woodsmoke again.
[line] hearth.look
    Cold as a stone. Cinder lights it every morning with one sneeze, usually before I'm awake.
[line] hearth.hand {cinder:cured}
    Warm hands at last.
[line] hearth.hand
    Cold ashes, and no flint. Around here, Cinder is the flint.
[line] hearth.use_item[cold_tonic]
    No fire in it to warm anything. Not until Cinder's better.
[line] hearth.use_item[fire_pepper]
    It glows, but it won't catch. Its fire's all on the inside, like Cinder's.
[line] hearth.use_item[smoke_jar]
    Smoke's no use without a fire under it.
[line] plaques.look [beat 1]
    The stall plaques. Oda paints each dragon's egg on its plaque. The dates are in her stable book, and I know them by heart.
[line] plaques.look [beat 2]
    Pudding, gold egg: two summers after Thistle. Bramble, green: the winter of the big flood.
[line] plaques.look [beat 3]
    Cinder, red: last spring, the baby. Thistle, blue: the spring after Bramble.
[line] plaques.hand
    They're nailed up high. Oda doesn't trust me with a hammer.
[line] plaques.talk
    Morning, everyone. The others are up in the high meadow with Oda, sunning themselves.
[line] oda_note.look {cinder:cured}
    I've added a line at the bottom: "Cinder ate something weird. Fixed it. Also found my ribbon. W."
[line] oda_note.look {knows_swallowed=true}
    "Back Thursday. Feed everyone. Don't let anyone eat anything weird. O." Sorry, Master Oda.
[line] oda_note.look
    Master Oda's note: "Back Thursday. Feed everyone. Don't let anyone eat anything weird. O."
[line] oda_note.hand
    I'll leave it up. It makes me feel like she's still here, frowning at me.
[line] barn_doors.look {barn_doors:open}
    Wide open, and the sun is pouring in. Time for a walk.
[line] barn_doors.look {cinder:cured}
    Cinder's staring at them, tail going. First the frost-stone goes back in the milk.
[line] barn_doors.look
    The big barn doors. The yard's out there, and the sun.
[line] barn_doors.hand {barn_doors:open}
    Cinder bounds past me into the sunshine. Wait for me!
[win] barn_doors.hand [traverse then] {barn_doors:open}
    Warm Again: Cinder's out in the yard, setting fire to dandelions, and the milk is cold again. Thursday can take its time.
[line] barn_doors.move {barn_doors:open}
    Cinder bounds past me into the sunshine. Wait for me!
[win] barn_doors.move [traverse then] {barn_doors:open}
    Warm Again: Cinder's out in the yard, setting fire to dandelions, and the milk is cold again. Thursday can take its time.
[line] barn_doors.hand {cinder:cured}
    In a minute, girl. First the frost-stone goes back in the milk.
[line] barn_doors.move {cinder:cured}
    In a minute, girl. First the frost-stone goes back in the milk.
[line] barn_doors.hand
    Not without Cinder. And she's in no state for a walk.
[line] barn_doors.move
    Not without Cinder. And she's in no state for a walk.
[line] nav_workshop.look
    Master Oda's workshop is through there. Books, jars, and a lot of things I'm not allowed to touch.
[line] almanac.look {read_almanac=true}
    Frostbelly: grind a fire-pepper, then the honeycomb, and warm it through. Mitts for the pepper. Oda's margin note: "Spare mitts in the herb cabinet. WREN, USE THEM. O."
[line] almanac.look [beat 1] {knows_swallowed=true}
    Frostbelly! "When a dragon swallows something cold, its flame goes out. Signs: shivers, frosty whiskers, gray smoke for sneezes."
[line] almanac.look [beat 2] {knows_swallowed=true}
    "The cure: grind one fire-pepper, then grind in honeycomb so the dragon will take it, then warm it through. Handle fire-peppers with MITTS." Oda's underlined mitts three times.
[line] almanac.look
    Hundreds of ailments, from Ash-Rot to Wing-Itch. Frost on a fire dragon... I need to know what she got into before I know where to look.
[line] almanac.hand {read_almanac=true}
    I leave it open at Frostbelly. I'll need it.
[line] almanac.hand
    I flip through it. Ash-Rot, Scale-Pox, Wing-Itch... I need to know what I'm looking for.
[line] almanac.talk
    Tell me what's wrong with her. ...It's a book, Wren.
[line] herb_cabinet.look {cabinet_open=true}
    Open. Shelves of herbs I'm absolutely not allowed to touch.
[line] herb_cabinet.look
    Oda's herb cabinet. She keeps her spare mitts in there so I stop burning holes in her good ones. Four painted eggs on the front: red, green, gold, blue. Her note: "Eggs in the order they hatched, eldest first."
[line] herb_cabinet.hand {cabinet_open=true, !got_mitts=true}
    Oda's spare oven mitts, all scorched. Borrowing these.
[line] herb_cabinet.hand {cabinet_open=true}
    I've got the mitts. The rest is Oda's.
[line] herb_cabinet.hand
    Locked. The eggs go in hatching order, and I'd need to know who hatched when.
[line] herb_cabinet.talk
    Open sesame? ...Oda would never pick a password that easy.
[line] cauldron.look {cinder:cured}
    Still cold. The den's hearth is roaring, though. Oda can light this one herself on Thursday.
[line] cauldron.look
    Oda's big cauldron. Cold, because the fire's out. Because Cinder's out.
[line] cauldron.hand
    Nothing to light under it. I'd have to warm things some other way.
[line] cauldron.use_item[cold_tonic]
    Cold iron, cold paste. I need hot water from somewhere.
[line] cauldron.use_item[pepper_mortar]
    No fire under it, and it still needs the honeycomb anyway.
[line] cauldron.use_item[fire_pepper]
    I'm not boiling the only pepper I've got. Not in a cold pot, anyway.
[line] mortar_obj.look
    Oda's stone mortar and pestle. Heavy enough to crack a walnut, or a toe.
[line] mortar_obj.hand
    I'll borrow the mortar and pestle.
[line] mortar_obj.use_item[fire_pepper]
    I'll take the mortar first, then grind the pepper in it.
[line] mortar_obj.use_item[honeycomb]
    I'll take the mortar first. Pepper in, then honeycomb.
[line] jar_obj.look
    An empty jar with a lid. Good for catching things.
[line] jar_obj.hand
    An empty jar. I'll take it. You never know.
[line] fireflies.look
    A jar of fireflies. Oda says they're cheaper than candles. Oda counts everything.
[line] fireflies.hand
    Not a chance. She'd know if one went missing.
[line] fireflies.talk
    Hello, little lights. Keep glowing.
[line] nav_warmhouse.look
    The glass door to the warm house. Green leaves press against the glass. It's summer in there.
[line] nav_den.look
    Back to the den, and Cinder.
[line] pepper_plant.look
    Fire-peppers, red as coals and warm to stand next to. Oda says one bite could light a candle across the room. Never touch them bare-handed.
[line] pepper_plant.hand {got_pepper=true}
    One's plenty. Any more and my mitts will start smoking.
[line] pepper_plant.hand [play_pose then] {has oven_mitts}
    Mitts on. I pick the reddest one. I can feel the heat right through the mitts.
[line] pepper_plant.hand
    OW! Ow, ow, ow. Hot! I need something to protect my hands. Oda keeps mitts somewhere...
[line] pepper_plant.talk [beat 1] {has fire_pepper, pepper_warned=true}
    Oh, go on. Just one tiny nibble. To see what all the fuss is about.
[death] pepper_plant.talk [beat 2] {has fire_pepper, pepper_warned=true}
    Well, That's One Way to Get a Flame: One nibble, and I breathe fire for the first time in my life. My braid didn't survive, and neither did I.
[line] pepper_plant.talk {has fire_pepper}
    I could nibble the one I picked... Oda's voice in my head: "Dragon medicine, Wren. It'd cook a person from the inside." Then again, how bad could one bite be?
[line] pepper_plant.talk
    Eat one? I'm brave, not daft.
[line] pepper_plant.use_item[oven_mitts] [play_pose then] {!got_pepper=true}
    Mitts on. I pick the reddest one. I can feel the heat right through the mitts.
[line] smoker.look {cinder:cured}
    Oda's bee smoker. Now there's fire in the den, and nothing to carry it here in. Typical.
[line] smoker.look
    Oda's bee smoker. One last wisp of yesterday's smoke, and nothing left in it to burn. The only flame around here is sniffly and gray.
[line] smoker.hand
    Burned out. Just ash and that one sad wisp. Not enough to calm a single bee.
[line] smoker.use_item[fire_pepper]
    It glows, but it doesn't burn. All its fire's on the inside. Like Cinder's, normally.
[line] smoker.use_item[smoke_jar]
    I'll skip the smoker. The jar does the same job.
[line] beehive.look {got_honey=true}
    Sleepy bees. One of them might be snoring. Do bees snore?
[line] beehive.look
    Oda's beehive. She gives the bees a puff of smoke before she takes any honeycomb, and they forgive her every time.
[line] beehive.hand {got_honey=true}
    I've got my honeycomb. Let them sleep.
[line] beehive.hand
    The bees boil out in a buzzing cloud. Nope! Not without some smoke to calm them.
[line] beehive.talk
    Hello, bees. Could I have a bit of honeycomb? ...They buzz louder. That's a no.
[line] beehive.use_item[smoke_jar] [play_pose then]
    I open the jar under the hive. The smoke curls in, and the buzzing slows to a drowsy hum. I lift out a dripping piece of honeycomb.
[line] beehive.use_item[empty_jar]
    An empty jar won't calm them. A jar full of smoke might.
[line] hot_spring.look
    A little hot spring, bubbling up through the rocks. It's what keeps the warm house warm.
[line] hot_spring.hand
    Hot! Too hot for my fingers. Hot enough to warm something through, though.
[line] hot_spring.talk
    Thank you for staying hot when nobody else could.
[line] hot_spring.use_item[cold_tonic] [play_pose then]
    I hold the mortar in the spring until it steams. It smells like a bonfire in a bakery.
[line] hot_spring.use_item[pepper_mortar]
    It's only half done. It still needs the honeycomb.
[line] hot_spring.use_item[fire_pepper]
    Boiled pepper? The Almanac said grind it with the honeycomb first.
[line] hot_spring.use_item[warm_tonic]
    It's warm already. Better get it to Cinder before it cools.
[line] hot_spring.use_item[empty_jar]
    Hot water in a jar would be cold by the time I got it to the den. Better to warm the medicine right here.
[line] hot_spring.use_item[mortar]
    Warm an empty mortar? The medicine has to be in it first.
[line] nav_workshop_back.look
    Back to the workshop.
[item] oven_mitts
    Oven Mitts: Oda's thick, scorched oven mitts.
[line] oven_mitts.examine
    Thick leather mitts, scorched all over. Mostly by me.
[item] mortar
    Mortar and Pestle: A stone mortar and pestle, empty.
[line] mortar.examine
    A heavy stone bowl and a stick to grind with.
[item] empty_jar
    Empty Jar: An empty glass jar with a lid.
[line] empty_jar.examine
    An empty jar. Clean, mostly.
[item] smoke_jar
    Jar of Smoke: A jar full of swirling gray smoke.
[line] smoke_jar.examine
    Cinder's sneeze, in a jar. It swirls around like it's annoyed.
[item] fire_pepper
    Fire-Pepper: A glowing red fire-pepper.
[line] fire_pepper.examine
    It glows like a coal, and it's warm even through the mitts.
[item] honeycomb
    Honeycomb: A dripping piece of honeycomb.
[line] honeycomb.examine
    Sticky, golden and smells like summer.
[item] pepper_mortar
    Peppered Mortar: The mortar with a ground fire-pepper in it.
[line] pepper_mortar.examine
    Ground fire-pepper. My eyes water just looking at it. Now the honeycomb.
[item] cold_tonic
    Cold Tonic: Fire-pepper and honeycomb, ground to a paste.
[line] cold_tonic.examine
    A sticky red paste. The Almanac says it has to be warmed through.
[item] frost_stone
    Frost-Stone: Cold as January. It lives in the milk crock's lid.
[line] frost_stone.examine
    Only a little bit slimy. Cinder looks at it like she wants it back.
[item] warm_tonic
    Warm Tonic: The cure, steaming in the mortar.
[line] warm_tonic.examine
    Steaming. My eyebrows can feel it from here. Time for Cinder's medicine.
[line] combine mortar + fire_pepper
    I drop the fire-pepper in and grind. My eyes are watering already.
[line] combine pepper_mortar + honeycomb
    In goes the honeycomb. I grind until it's a sticky red paste. Now to warm it through.
[line] herb_lock [widget prompt]
    Four painted eggs: red, green, gold, blue. Oda's note: "Eggs in the order they hatched, eldest first."
[line] herb_lock [widget fail text]
    The eggs click back. Wrong order.
[line] herb_lock [widget fail text]
    Nope. The doors stay shut.
[line] herb_lock.on_solve
    Green, blue, gold, red. Click. The doors swing open. Oven mitts, right at the front.
[line] herb_lock.on_max_fail
    Guessing won't do it. The stall plaques in the den say who hatched when.
[hint] den {!stone_missing=true}
    The milk crock. Something about it is off. I should look at it.
[hint] den {stone_missing=true, !knows_swallowed=true}
    Cinder hoards shiny things. I should look at her hoard.
[hint] den {knows_swallowed=true, !read_almanac=true}
    The Breeder's Almanac, on the lectern in Oda's workshop. I should look it up.
[hint] den {read_almanac=true, !got_smoke=true}
    Bees calm down with smoke, and Cinder sneezes smoke. I should catch a sneeze in the empty jar from the workshop.
[hint] den {got_smoke=true, !got_honey=true}
    Those bees settle down for Oda's smoke, and I've got a whole jar of it.
[hint] den {read_almanac=true, !cabinet_open=true}
    The stall plaques in the den say when each egg hatched. Cinder's the baby, so she's last, and Bramble came before Thistle.
[hint] den {cabinet_open=true, !got_mitts=true}
    Oda's oven mitts are right there in the open cabinet. I should take them.
[hint] den {got_mitts=true, !got_pepper=true}
    Fire-peppers grow in the warm house, through the glass door in Oda's workshop. With the mitts, I can pick one.
[hint] den {got_pepper=true, got_honey=true, !made_tonic=true}
    Pepper into the mortar and grind it, then the honeycomb, like the Almanac says. The mortar's on Oda's workbench.
[hint] den {made_tonic=true, !tonic_warm=true}
    The hot spring in the warm house will warm the tonic through.
[hint] den {tonic_warm=true, cinder:cold}
    The medicine's steaming. Better get it into Cinder before it cools.
[hint] den {cinder:cured, !stone_back=true}
    The frost-stone goes back in the dip in the milk crock's lid.
[hint] den {stone_back=true}
    The barn doors are open. Time to walk out with Cinder.
[hint] workshop {!stone_missing=true}
    The milk crock. Something about it is off. I should look at it.
[hint] workshop {stone_missing=true, !knows_swallowed=true}
    Cinder hoards shiny things. I should look at her hoard.
[hint] workshop {knows_swallowed=true, !read_almanac=true}
    The Breeder's Almanac, on the lectern in Oda's workshop. I should look it up.
[hint] workshop {read_almanac=true, !got_smoke=true}
    Bees calm down with smoke, and Cinder sneezes smoke. I should catch a sneeze in the empty jar from the workshop.
[hint] workshop {got_smoke=true, !got_honey=true}
    Those bees settle down for Oda's smoke, and I've got a whole jar of it.
[hint] workshop {read_almanac=true, !cabinet_open=true}
    The stall plaques in the den say when each egg hatched. Cinder's the baby, so she's last, and Bramble came before Thistle.
[hint] workshop {cabinet_open=true, !got_mitts=true}
    Oda's oven mitts are right there in the open cabinet. I should take them.
[hint] workshop {got_mitts=true, !got_pepper=true}
    Fire-peppers grow in the warm house, through the glass door in Oda's workshop. With the mitts, I can pick one.
[hint] workshop {got_pepper=true, got_honey=true, !made_tonic=true}
    Pepper into the mortar and grind it, then the honeycomb, like the Almanac says. The mortar's on Oda's workbench.
[hint] workshop {made_tonic=true, !tonic_warm=true}
    The hot spring in the warm house will warm the tonic through.
[hint] workshop {tonic_warm=true, cinder:cold}
    The medicine's steaming. Better get it into Cinder before it cools.
[hint] workshop {cinder:cured, !stone_back=true}
    The frost-stone goes back in the dip in the milk crock's lid.
[hint] workshop {stone_back=true}
    The barn doors are open. Time to walk out with Cinder.
[hint] warmhouse {!stone_missing=true}
    The milk crock. Something about it is off. I should look at it.
[hint] warmhouse {stone_missing=true, !knows_swallowed=true}
    Cinder hoards shiny things. I should look at her hoard.
[hint] warmhouse {knows_swallowed=true, !read_almanac=true}
    The Breeder's Almanac, on the lectern in Oda's workshop. I should look it up.
[hint] warmhouse {read_almanac=true, !got_smoke=true}
    Bees calm down with smoke, and Cinder sneezes smoke. I should catch a sneeze in the empty jar from the workshop.
[hint] warmhouse {got_smoke=true, !got_honey=true}
    Those bees settle down for Oda's smoke, and I've got a whole jar of it.
[hint] warmhouse {read_almanac=true, !cabinet_open=true}
    The stall plaques in the den say when each egg hatched. Cinder's the baby, so she's last, and Bramble came before Thistle.
[hint] warmhouse {cabinet_open=true, !got_mitts=true}
    Oda's oven mitts are right there in the open cabinet. I should take them.
[hint] warmhouse {got_mitts=true, !got_pepper=true}
    Fire-peppers grow in the warm house, through the glass door in Oda's workshop. With the mitts, I can pick one.
[hint] warmhouse {got_pepper=true, got_honey=true, !made_tonic=true}
    Pepper into the mortar and grind it, then the honeycomb, like the Almanac says. The mortar's on Oda's workbench.
[hint] warmhouse {made_tonic=true, !tonic_warm=true}
    The hot spring in the warm house will warm the tonic through.
[hint] warmhouse {tonic_warm=true, cinder:cold}
    The medicine's steaming. Better get it into Cinder before it cools.
[hint] warmhouse {cinder:cured, !stone_back=true}
    The frost-stone goes back in the dip in the milk crock's lid.
[hint] warmhouse {stone_back=true}
    The barn doors are open. Time to walk out with Cinder.
[line] opening (phase start) [beat 1]
    Cinder? Breakfast! Your favorite. Burnt oats.
[line] opening (phase start) [beat 2]
    She's shivering. And her flame's gone out. Dragons don't just go out.
[line] opening (phase start) [beat 3]
    Master Oda's away till Thursday, so it's me. Okay. Deep breath. Work out what's wrong.
[line] setting.ambient_text
    The dragon barn, chilly for once. Cinder is curled up in her nest.
[fallback] fallbacks.look
    Just the {object}. Nothing new there.
[fallback] fallbacks.hand
    I poke the {object}. It doesn't help Cinder.
[fallback] fallbacks.hand
    Fiddling with the {object} won't cure anybody.
[fallback] fallbacks.talk
    The {object} has nothing to say. Unlike me.
[fallback] fallbacks.talk
    I talk to the {object}. It's a good listener.
[fallback] fallbacks.move
    The {object} isn't going anywhere, and neither am I.
[fallback] fallbacks.use_item
    The {item} and the {object}? I can't see how.
[fallback] fallbacks.use_item
    That won't help Cinder.
[fallback] fallbacks.combine
    The {a} and the {b}? That's not in any recipe I know.
[fallback] fallbacks.combine
    The {a} and the {b}? Oda would laugh. Then she'd take them both away.
[fallback] fallbacks.empty.look
    Straw, wood and dragon scratches.
[fallback] fallbacks.empty.hand
    Nothing there but straw.
[fallback] fallbacks.self.look
    That's me. Apron, freckles, and a braid that's given up.
[fallback] fallbacks.self.talk
    Come on, Wren. You can do this. Probably.

## Facts

Every sentence that says where or what colour or how many about the same item (front, back, left, right, a colour, a number), side by side: read each group for a contradiction (the tag's marks on its back in one line and its front in another).

### Oven Mitts
- She's the opposite of hot right now. (cinder.use_item[oven_mitts])
- "The cure: grind one fire-pepper, then grind in honeycomb so the dragon will take it, then warm it through. (almanac.look [beat 2])
- Handle fire-peppers with MITTS." Oda's underlined mitts three times. (almanac.look [beat 2])
- Four painted eggs on the front: red, green, gold, blue. (herb_cabinet.look)
- Her note: "Eggs in the order they hatched, eldest first." (herb_cabinet.look)
- One's plenty. (pepper_plant.hand)
- I pick the reddest one. (pepper_plant.hand [play_pose then])
- I can feel the heat right through the mitts. (pepper_plant.hand [play_pose then])
- Green, blue, gold, red. (herb_lock.on_solve)
- Oven mitts, right at the front. (herb_lock.on_solve)
- Oda's oven mitts are right there in the open cabinet. (den)
- With the mitts, I can pick one. (den)

### Empty Jar
- Gray smoke, right in the jar. (cinder.use_item[empty_jar] [play_pose then])
- Better to warm the medicine right here. (hot_spring.use_item[empty_jar])
- Jar of Smoke: A jar full of swirling gray smoke. (smoke_jar)

### Jar of Smoke
- She sneezes a puff of gray smoke in my face. (cinder.talk [beat 2])
- Gray smoke, right in the jar. (cinder.use_item[empty_jar] [play_pose then])
- Signs: shivers, frosty whiskers, gray smoke for sneezes." (almanac.look [beat 1])
- One last wisp of yesterday's smoke, and nothing left in it to burn. (smoker.look)
- The only flame around here is sniffly and gray. (smoker.look)
- Jar of Smoke: A jar full of swirling gray smoke. (smoke_jar)

### Fire-Pepper
- "The cure: grind one fire-pepper, then grind in honeycomb so the dragon will take it, then warm it through. (almanac.look [beat 2])
- Handle fire-peppers with MITTS." Oda's underlined mitts three times. (almanac.look [beat 2])
- Fire-peppers, red as coals and warm to stand next to. (pepper_plant.look)
- Oda says one bite could light a candle across the room. (pepper_plant.look)
- Fire-Pepper: A glowing red fire-pepper. (fire_pepper)
- With the mitts, I can pick one. (den)

### Honeycomb
- "The cure: grind one fire-pepper, then grind in honeycomb so the dragon will take it, then warm it through. (almanac.look [beat 2])
- Handle fire-peppers with MITTS." Oda's underlined mitts three times. (almanac.look [beat 2])
- I'll take the mortar first. (mortar_obj.use_item[honeycomb])
- The Almanac said grind it with the honeycomb first. (hot_spring.use_item[fire_pepper])
- Sticky, golden and smells like summer. (honeycomb.examine)
- I grind until it's a sticky red paste. (combine pepper_mortar + honeycomb)

### Peppered Mortar
- Something has to go in it first. (cinder.use_item[mortar])
- I'll take the mortar first, then grind the pepper in it. (mortar_obj.use_item[fire_pepper])
- I'll take the mortar first. (mortar_obj.use_item[honeycomb])
- The medicine has to be in it first. (hot_spring.use_item[mortar])

### Frost-Stone
- And this frost-stone belongs back in the milk crock. (cinder.use_item[warm_tonic] [play_pose step 3] [beat 4])
- Cold milk again, and the frost-stone back in its dip. (milk_crock.look)
- The frost-stone in my apron goes back in the dip in the lid. (milk_crock.look)
- Nobody's having cold milk until that frost-stone comes back. (milk_crock.look)
- First the frost-stone goes back in the milk. (barn_doors.look)
- Cinder looks at it like she wants it back. (frost_stone.examine)
- The frost-stone goes back in the dip in the milk crock's lid. (den)


## Items × objects

28 of 152 pairs answer use_item (18%). Per room: Y = the thing has a use_item line for the item, . = only the generic fallback. Rows are the items that can be held there; exits and the thing an item came from are left out.

### workshop

| item | almanac | cauldron | mortar_obj | jar_obj | fireflies | herb_cabinet | answered |
| --- | :-: | :-: | :-: | :-: | :-: | :-: | --- |
| oven_mitts | . | . | . | . | . |  | 0/5 |
| mortar | . | . |  | . | . | . | 0/5 |
| empty_jar | . | . | . |  | . | . | 0/5 |
| smoke_jar | . | . | . | . | . | . | 0/6 |
| fire_pepper | . | Y | Y | . | . | . | 2/6 |
| honeycomb | . | . | Y | . | . | . | 1/6 |
| pepper_mortar | . | Y | . | . | . | . | 1/6 |
| cold_tonic | . | Y | . | . | . | . | 1/6 |
| frost_stone | . | . | . | . | . | . | 0/6 |
| warm_tonic | . | . | . | . | . | . | 0/6 |

### warmhouse

| item | pepper_plant | smoker | beehive | hot_spring | answered |
| --- | :-: | :-: | :-: | :-: | --- |
| oven_mitts | Y | . | . | . | 1/4 |
| mortar | . | . | . | Y | 1/4 |
| empty_jar | . | . | Y | Y | 2/4 |
| smoke_jar | . | Y | Y | . | 2/4 |
| fire_pepper |  | Y | . | Y | 2/3 |
| honeycomb | . | . |  | . | 0/3 |
| pepper_mortar | . | . | . | Y | 1/4 |
| cold_tonic | . | . | . | Y | 1/4 |
| frost_stone | . | . | . | . | 0/4 |
| warm_tonic | . | . | . |  | 0/3 |

### den

| item | cinder | hoard | milk_crock | hearth | plaques | oda_note | answered |
| --- | :-: | :-: | :-: | :-: | :-: | :-: | --- |
| oven_mitts | Y | . | . | . | . | . | 1/6 |
| mortar | Y | . | . | . | . | . | 1/6 |
| empty_jar | Y | . | . | . | . | . | 1/6 |
| smoke_jar |  | . | . | Y | . | . | 1/5 |
| fire_pepper | Y | . | . | Y | . | . | 2/6 |
| honeycomb | Y | . | . | . | . | . | 1/6 |
| pepper_mortar | Y | . | . | . | . | . | 1/6 |
| cold_tonic | Y | . | . | Y | . | . | 2/6 |
| frost_stone |  | Y | Y | . | . | . | 2/5 |
| warm_tonic | Y | . | . | . | . | . | 1/6 |

