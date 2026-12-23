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
SEA_BAND = {'top': 115, 'bottom': 121, 'x0': 336, 'x1': 480}
# the camera on Anton's cylinder: everyone, the Edison, the helmet on its bench and the launch alongside in one frame
FOCUS = (576, 424)
ZOOM = 1.25
# the push-in as Sully takes off his cap (round 16): the frame's left edge clear of Ida's head (at 1.7 it cut it in half)
# Round 17 (the panel: Odile was half off the frame's left edge): 44 units left, so at 1.5 the frame's left edge is at
# 276 and Odile (360, about 34 game pixels wide) is whole; Sully at the launch's stern stays inside its right edge; and
# 16 lower, so Ida's boots (about y 626) clear the frame's foot (it ends at 636)
CAP_FOCUS = (596, 396)
CAP_ZOOM = 1.5
