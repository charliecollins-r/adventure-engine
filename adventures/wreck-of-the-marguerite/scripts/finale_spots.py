"""Where everyone stands in the finale on the launch at sunset (view `sunset`, 960x720, sprite feet bottom-centre), read
by build_adventure.py (the staged finale) and build_win.py (the win card, drawn from the same moment).

Odile sits on the coiled hose, Ida stands beside her bareheaded, Teo stands at the Edison with his hands on it (round 7:
he used to mime the pump mid-deck) while Anton's cylinder turns on its mandrel, and the Corbetts' launch comes in from
the right to lie off the starboard rail, IN the sea: a band of the painting's own sea is drawn in front of its hull's
last rows (`SEA_BAND`, build_win.py), so it never floats on top of the water.
"""
ODILE = (360, 612)
IDA = (450, 627)
TEO = (568, 459)            # left of the Edison's cabinet, facing it, his hands on the machine
CYLINDER = (622, 347)       # the wax cylinder on the Edison's mandrel (sprites/edison_cylinder.png)
BOAT_FROM = (955, 318)       # its bow just in at the right edge (it fades in as it starts to glide)
BOAT_AT = (790, 318)         # Sully at its stern, inside the frame; its funnel against the sun
BOAT_SECONDS = 4.5
# the sea in front of the launch's hull: low-pixel rows and columns of sunset_low.png, only its sea pixels (never the
# rail or the Edison's horn), the top edge rolling a row like the swell; the hull's last four rows go under
SEA_BAND = {'top': 115, 'bottom': 121, 'x0': 336, 'x1': 480,
            # round 18: the overlay for her at rest (build_win.py `moored`) runs three rows lower, for her reflection
            'moored_bottom': 123}
# the camera on Anton's cylinder: everyone, the Edison, the helmet on its bench and the launch alongside in one frame
FOCUS = (576, 424)
ZOOM = 1.25
# the push-in as Sully takes off his cap (round 16): the frame's left edge clear of Ida's head (at 1.7 it cut it in half)
# Round 17 (the panel: Odile was half off the frame's left edge): 44 units left, so at 1.5 the frame's left edge is at
# 276 and Odile (360, about 34 game pixels wide) is whole; Sully at the launch's stern stays inside its right edge; and
# 16 lower, so Ida's boots (about y 626) clear the frame's foot (it ends at 636)
# Round 18 (the panel: the top caption covered the launch, and Sully stood at the frame's right edge by the Items tab):
# 1.35 (533 units tall, 711 wide) with the frame's top at 110, so the caption box (its first 18% of the frame, to about
# 206) ends above the launch's funnel tip (216) and Ida's boots (627) are still in at its foot (643); the frame's right
# edge on the room's (960), the furthest left it can go, puts Sully (x about 877) 11% in from the right, clear of the tab
# (he can't come further in: the room ends 83 units past him, and the launch can't move left onto the Edison's horn)
# Round 19 (the director: a two-line caption, Sully's "He pulled me out of the stokehold...", covered the launch's
# funnel): a two-line box ends a quarter of the way down the screen (180 of 720 at 1280x720), and the funnel's tip is
# at about y 182 in the room, Ida's boots at about 624. At 1.15 (626 units tall) on 325 the tip shows at about 188 on a
# 720 screen, under the box, and the boots at about 704, inside the foot; its right edge on the room's (960) keeps
# Sully clear of the tab (filmed at 1280x720 and 1920x1080: playthrough-out tour `win-finale-film`)
CAP_FOCUS = (576, 325)
CAP_ZOOM = 1.15
