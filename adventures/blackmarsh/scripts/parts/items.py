"""The inventory (each item's name, blurb, Look and icon), the combinations (near misses last) and the flags.

Part of Blackmarsh's generator (scripts/build_adventure.py runs the parts in order). Edit here, never adventure.json."""
from .chow_hall import *  # noqa: F401,F403  (everything the parts before this one define)

# ═════════════════════════════════════════════════════════════════════════
# 3. ITEMS, COMBINATIONS, FLAGS
# ═════════════════════════════════════════════════════════════════════════
items = [
    inv_item("styrofoam_cup", "Styrofoam Cup", "Breakfast's cup. It bends, but it holds water.", "tube", "A styrofoam cup. Holds coffee, water, or the contents of a toilet bowl, scoop by scoop."),
    inv_item("butter_foil", "Butter Foil", "A butter-pat wrapper, licked clean. Shiny side out.", "chip", "A square of foil, licked clean. Thin, shiny, and it conducts electricity, which is more than most things in here do."),
    inv_item("spork", "Spork", "Standard issue. Plastic, so nobody gets ideas.", "knife", "A spork. Half spoon, half fork, all disappointment. Folded double, the handle would be stiff."),
    inv_item("bent_spork", "Bent Spork", "My spork, folded double. Stiff as a screwdriver now.", "wrench", "The handle's folded double: flat, stiff, about the width of a screw slot."),
    inv_item("blanket_thread", "Blanket Thread", "Ten feet of gray wool, picked out of my blanket.", "rope", "Ten feet of gray thread. On its own it won't go anywhere: it needs something heavy on the end."),
    inv_item("bread_pawn", "Bread Pawn", "Chewed, dried, heavy as a sinker. It'll drag a line.", "gem", "A white pawn of chewed bread, dried hard as a knuckle. A tiny, heavy, edible paperweight."),
    inv_item("fishing_line", "Fishing Line", "Thread with a pawn on the end. It travels under doors.", "rope", "Thread and a weight: a line. Flick it under a door and it'll travel."),
    inv_item("hook_line", "Hook Line", "The line, with the spork tied on to grab things.", "rope", "The line with the bent spork tied on as a hook. Still slides under doors. Now it grabs things, too."),
    inv_item("kite", "Kite", "Pencil numbers, folded into a triangle. His hand leans left.", "note", "Rows of numbers in pencil: 124:7:7, 23:4:9, 91:5:3... Chapter, verse, word. It's a book code, and I know which book.",
         examine_first=[I("look", M(f"Preacher's kite, decoded: {KITE_TEXT}"), [F("kite_read")])]),
    inv_item("reply_kite", "Preacher's Answer", "1:3:7 and on. This time he doesn't say which book.", "note", "Preacher's answer, in numbers: 1:3:7, 27:1:4, 18:28:2... Chapter, verse, word, like before.",
         examine_first=[I("look", M(f"Preacher's answer, decoded: {REPLY_TEXT}"), [F("reply_read")])]),
    inv_item("danny_letter", "Letter to Danny", "Three lines. Took me two years.", "document", "Three lines to Danny. Took me two years and one night to write. Preacher can get it into the mail."),
    inv_item("pencil_stub", "Pencil Stub", "Two inches of pencil, sharpened with my thumbnail.", "matches", "Two inches of pencil. In the Hole that's a printing press."),
    inv_item("order_kite", "Order Kite", "Blades, a light, a map. In God's own numbers.", "document", "Two hacksaw blades, a light, a map of whatever's under this floor. In numbers. Folded small."),
    inv_item("broken_radio", "Broken Radio", "Shoes's transistor radio. Not a peep out of it.", "box", "A little transistor radio. I pop the battery door: the contacts are green with corrosion, and one tab has snapped clean off. Two problems. Both fixable."),
    inv_item("toothpaste", "Toothpaste", "Commissary toothpaste. Gritty as sand.", "tube", "Gritty. Mildly abrasive. My old boss cleaned battery terminals with this stuff."),
    inv_item("cleaned_radio", "Cleaned Radio", "Shoes's radio. Clean contacts, one tab still missing.", "box", "The contacts shine now. But one tab's still snapped off. Something thin and metal could bridge the gap."),
    inv_item("fixed_radio", "Fixed Radio", "Shoes's radio, playing. Keep it low.", "antenna", "It crackles, then a saxophone. Shoes is going to cry."),
    inv_item("stamp_book", "Book of Stamps", "Twenty stamps from Shoes. A down payment, if I've got the nerve.", "card", "Twenty stamps. Not a fortune, but real money in here, if you know who needs it."),
    inv_item("steel_mirror", "Steel Mirror", "Four screw holes and a bent corner. It still catches the sun.", "mirror", "Polished steel the size of a paperback. It throws the light like a signal lamp."),
    inv_item("soap_bar", "Soap", "A new bar of white soap. Soft enough to shape.", "box", "A brick of white soap. Soft enough to shape, if you add something to it."),
    inv_item("hair_clump", "Hair", "Shower-drain hair. I don't think about whose.", "tendril", "Dark hair, a hundred men's worth. I hold it at arm's length. It looks like mine from a distance, which is the point."),
    inv_item("toilet_paper", "Toilet Paper", "One gray roll. Two-ply would be a miracle.", "scroll", "One roll. Soaked, it'd mold like clay."),
    inv_item("wet_paper", "Wet Paper", "Soaked toilet paper. Gray mush, ready to shape.", "flask", "Papier-mâché, Hole edition. It needs something to bind it."),
    inv_item("blank_head", "Blank Head", "A bald soap-and-paper head. It needs hair.", "crystal", "A head the size of mine, pale and bald, with a thumbprint nose. It needs hair."),
    inv_item("dummy_head", "Dummy Head", "Me, from the neck up. In the dark, anyway.", "badge", "Soap face, drain hair, a thumbprint nose. My mother would cry."),
    inv_item("sheet_strip", "Sheet Strip", "Torn cotton. Wrapped tight, it makes a grip.", "rope", "A long strip of sheet. Good for bandages, or a grip."),
    inv_item("hacksaw_blade", "Hacksaw Blades", "Two hacksaw blades, no handle. Mind the teeth.", "knife", "Two hacksaw blades, no handle. The teeth bite my fingers just holding them. They need a grip."),
    inv_item("wrapped_blade", "Wrapped Blade", "A blade with a sheet grip. The spare rides in the wrap.", "weapon", "Two blades: one wrapped for a grip, the spare tucked in the wrap. Now I can saw without sawing myself."),
    inv_item("penlight", "Penlight", "From the drop. A beam the size of a dime, and it works.", "flashlight", "A penlight. Click: a beam the size of a dime. In the Hole, that's the sun.",
         examine_first=[I("look", [M("Of course. The penlight."), *light_up()], [INV("chase_dark")])]),   # Look at it in the dark: it lights the tunnel
    inv_item("steel_spoon", "Steel Spoon", "Chow-hall steel. The detector would love it.", "knife", "A steel spoon. Heavy, real, and exactly the kind of metal a metal detector was built for."),
    inv_item("pie_tin", "Pie Tin", "Bright enough to signal with. Exactly what the wand looks for.", "mirror", "An aluminium pie tin, polished like a mirror. A signal lamp in a pinch. Also metal. Very, very metal."),
    inv_item("ruiz_marker", "Dunleavy's Marker", "Dunleavy's debt on Ruiz's page, marked PAID.", "note", "A notebook page: DUNLEAVY, $300, crossed out twice and marked PAID in Ruiz's tidy hand. Worth more than stamps to the right man."),
    inv_item("white_king", "White King", "Bread, rubbed pale. Birdie will know what it means.", "gem", "The white king, molded out of bread by a patient man. When I'm out, I hold it up for Birdie. The white side won."),   # icon: a stand-in from the pawn (build_props.py) until the owner's
    inv_item("tunnel_map", "Tunnel Map", "Left, a river and a little sun. Right, a fire and NO.", "map", "Birdie's drawing, from the county records: my cell, a crawlspace, a ladder, a junction. LEFT goes to the river outfall, with an X and a little sun. RIGHT has a little fire drawn on it and the word NO, underlined twice."),
]

# a craft is worked on screen (panel polish round 1: told, he stood idle), in his hands in front of him, facing us
# (polish round 2: the side-on tray reach with empty hands read as a mime at the air, and he said the line in
# profile): his own front frame with the forearms turned in and a cord between the hands (build_work.py), for about
# as long as the line; not while he lies in the bunk or kneels at the bowl. He faces us after it, so the line stays
# said to camera (Ground Rule 27).
def CRAFT(line, prop=""):
    """The craft pose for a combination whose words are `line`, held for as long as they are said (their clip, else
    their reading time); `prop`: the thing between his fists (build_work.py PROPS: the set `work_<prop>`)."""
    held = round(max(2.4, voicekit.say_seconds(line, VOICES, os.path.join(HERE, ".."))), 1)
    return IF([{"type": "not_hiding"}], [{"type": "play_pose", "facing": "down",
                                         "steps": [{"sprite_set": f"work_{prop}" if prop else "work", "seconds": held}],
                                         "then": [{"type": "set_character", "facing": "down"}]}])


def craft(a, b, result, message, then=(), prop="", **kw):
    """A combination worked in his hands (CRAFT, with `prop` between his fists) while he says `message`, then `then`."""
    return combo(a, b, result, message, then=[CRAFT(message, prop), *then], **kw)


combinations = [
    craft("blanket_thread", "bread_pawn", "fishing_line", "I tie the thread round the pawn's neck. Thread and weight: a fishing line, Hole style.", then=[SCORE("line", 2)], prop="line"),
    craft("fishing_line", "bent_spork", "hook_line", "I tie the bent spork to the end of the line: a hook. It'll still slide under a door, and now it'll grab what it finds.", prop="hook"),
    craft("broken_radio", "toothpaste", "cleaned_radio", "I scrub the green crust off the contacts with a dab of gritty toothpaste. They come up shining. One tab is still snapped off, though.", prop="radio"),
    craft("cleaned_radio", "butter_foil", "fixed_radio", "I fold the foil into a tight little strip and wedge it in where the tab snapped. Click: static, then a saxophone. I turn it off before Kroll hears.", prop="foil"),
    craft("wet_paper", "soap_bar", "blank_head", "I knead the soap into the wet paper until it holds a shape, and sculpt a head. A thumb for a nose. It's pale, bald and frankly upsetting.", prop="head"),
    craft("blank_head", "hair_clump", "dummy_head", "I press the hair onto the head while the soap's still tacky. It's me. A worse-looking me, from the door, in the dark.", then=[SF("dummy_made")], prop="hair"),
    craft("hacksaw_blade", "sheet_strip", "wrapped_blade", "I wrap the strip tight round one end of a blade and tuck the spare in the wrap. A handle. Now I can saw without sawing myself.", prop="blade"),
    # near misses: a line instead of the generic one, and nothing is used up (the result is an input, already held)
    combo("toilet_paper", "soap_bar", "toilet_paper", "Dry paper and soap just crumble. Wet, though, this would hold a shape.", consumes=False),
    combo("soap_bar", "hair_clump", "soap_bar", "Hair needs something to stick to. Something head-shaped, first.", consumes=False),
    combo("kite", "pencil_stub", "kite", "Write on his kite? My answer gets its own paper, once I know what I'm asking for.", consumes=False),
    combo("wet_paper", "hair_clump", "wet_paper", "Hair on sludge just sinks in. It needs the soap kneaded through first.", consumes=False),
    combo("broken_radio", "butter_foil", "broken_radio", "The tab's only half of it. These contacts are green right through: no strip of foil talks through that. Clean them first.", consumes=False),
    combo("blanket_thread", "spork", "blanket_thread", "Too light. It'd float on the draft under the door. A line wants something heavy on the end.", consumes=False),
    combo("blanket_thread", "styrofoam_cup", "blanket_thread", "A cup on a string. It'd skate under the door and stop dead on the first bump. It wants weight.", consumes=False),
    combo("blanket_thread", "butter_foil", "blanket_thread", "Foil weighs less than the thread does. Something heavy, Gus.", consumes=False),
    combo("fishing_line", "spork", "fishing_line", "Straight, it just dangles. Folded double, it'd hook.", consumes=False),
    combo("hacksaw_blade", "blanket_thread", "hacksaw_blade", "Thread round a blade just cuts itself. I need a strip of cloth, something wide.", consumes=False),
    combo("steel_mirror", "toothpaste", "steel_mirror", "It's polished already. Any brighter and it'd signal on its own.", consumes=False),
]

flags = {f: "false" for f in ["eyes_shut", "shoes_paying", "went_out", "cover", "knocked", "met_preacher", "kite_received", "kite_read", "order_sent", "pencil_given",
         "radio_given", "radio_returned", "knows_debt", "bribed", "signal_sent", "drone_dropped", "sock_got", "tray_kept", "thread_taken",
         "strip_taken", "soap_taken", "pawn_taken", "hair_taken", "mirror_taken", "chase_lit"]}
flags.update(DAY.flags())   # time and sched (went_out and cover are already in, false)
flags.update({f: "false" for f in ("yard_met", "crawl_warned", "escaped", "shoes_heard", "shoes_bye")})
flags.update({"chow_privilege": "false", "chow_left": "3", "ate_chow": "false", "spoon_gone": "false", "marker_given": "false"})
flags.update({f: "false" for f in ("detector_warned", "saw_warned", "light_warned", "cam_warned", "goodbye_said", "dummy_made", "cough_heard")})
flags.update({f: "false" for f in ("kroll_jab_warned", "reply_book", "padlock_warned", "chase_cover", "called_abel")})
flags["slip_day"] = "old"   # "new" on the morning the step-down slip comes (its line reads it; set before the lines play)
flags["kroll_grace"] = "false"   # Kroll lets the first catch on his round go with a warning
flags["on_the_pipe"] = "false"   # Preacher's first pipe scene, and 20 s after it: the yard call waits (always false in the proof)
flags.update({f: "false" for f in ("heard_old_cell", "heard_flushing", "radio_heard", "kroll_paused")})   # first-time lines (folded by the proof)
flags.update({f: "false" for f in ("reply_read", "grille_known", "tunnels_known", "shakedown_done", "shake_warned", "mirror_stashed",
                                   "letter_written", "letter_sent", "steam_warned")})
flags.update({f: "false" for f in STASHED.values()})   # the sock behind the bowl during chow (cell.py SOCK_AWAY / SOCK_BACK)
