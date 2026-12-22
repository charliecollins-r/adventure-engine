"""Layout guides for the Dec 18 2026 redraw of Ida and the people: one mannequin per frame, drawn on the game's own
480x270 grid and blown up 1376/480 (nearest), so each guide is at once a pose guide, a size guide (every figure exactly
as many blocks tall as in the game) and a pixel-size reference (a guide block is a room block). Near limbs orange and
drawn on top, far limbs purple and drawn behind; heads grey with a nose that shows the way she faces.

    python3 scripts/layout_guide.py      # sprites/raw/ref_layout_ida.png, ref_layout_poses.png
    python3 scripts/layout_guide.py grab # sprites/raw/ref_layout_grab.png (the arm-forward reaches)
"""
import math, os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'sprites', 'raw')
BG, BODY, HEAD, NEAR, FAR, MID = (236, 236, 236), (72, 72, 72), (120, 120, 120), (255, 140, 0), (110, 30, 150), (150, 150, 150)
K = 1376 / 480


def pt(o, ang, ln):
    """From o, ln game pixels at ang degrees (0 = straight down, + = toward the way she faces, to the right)."""
    return (o[0] + ln * math.sin(math.radians(ang)), o[1] + ln * math.cos(math.radians(ang)))


class G:
    def __init__(self, w, h):
        self.im = Image.new('RGB', (w, h), BG)
        self.d = ImageDraw.Draw(self.im)
        self.s = 1.0
        self.ratio = {480: 9 / 16, 553: 672 / 1584}.get(w)

    def line(self, a, b, col, w):
        self.d.line([a, b], fill=col, width=w)
        r = w / 2 - 0.5
        self.d.ellipse([b[0] - r, b[1] - r, b[0] + r, b[1] + r], fill=col)

    def leg(self, hip, th, sh, col, toe=1, foot=9):
        z = self.s
        k = pt(hip, th, 20 * z)
        a = pt(k, sh, 18 * z)
        self.line(hip, k, col, round(7 * z))
        self.line(k, a, col, round(6 * z))
        self.line((a[0] - 3 * toe * z, a[1] + 1), (a[0] + foot * toe * z, a[1] + 1), col, round(5 * z))    # the boot
        return a

    def arm(self, sh, up, lo, col):
        z = self.s
        e = pt(sh, up, 14 * z)
        hnd = pt(e, lo, 13 * z)
        self.line(sh, e, col, round(6 * z))
        self.line(e, hnd, col, round(5 * z))
        self.d.ellipse([hnd[0] - 3, hnd[1] - 3, hnd[0] + 3, hnd[1] + 3], fill=col)

    def head(self, c, face):
        z = self.s
        self.d.ellipse([c[0] - 11 * z, c[1] - 11 * z, c[0] + 11 * z, c[1] + 11 * z], fill=HEAD)
        if face in ('r', 'l'):
            s = z if face == 'r' else -z
            self.d.polygon([(c[0] + 10 * s, c[1] - 3 * z), (c[0] + 15 * s, c[1] + z), (c[0] + 10 * s, c[1] + 4 * z)], fill=HEAD)
        elif face == 'f':
            self.d.ellipse([c[0] - 6 * z, c[1] - 5 * z, c[0] + 6 * z, c[1] + 7 * z], fill=(205, 205, 205))   # the front window

    def side(self, x, base, legs, arms, lean=0, crouch=0, face='r'):
        """A standing or walking figure seen side-on, 94 game pixels from head top to soles on `base`."""
        z = self.s
        hip = (x, base - 41 * z + crouch)
        nt, ns, ft, fs = legs
        na, nl, fa, fl = arms
        top = pt(hip, 180 - lean, 32 * z)
        sh = pt(hip, 180 - lean, 28 * z)
        self.arm(sh, fa, fl, FAR)
        self.leg(hip, ft, fs, FAR)
        self.d.polygon([pt(hip, -90, 9 * z), pt(hip, 90, 9 * z), pt(top, 90, 10 * z), pt(top, -90, 10 * z)], fill=BODY)
        self.head(pt(top, 180 - lean, 10 * z), face)
        self.leg(hip, nt, ns, NEAR)
        self.arm(sh, na, nl, NEAR)

    def front(self, x, base, lstep=0, rstep=0, la=0, ra=0, face='f'):
        """A figure toward us (face 'f') or away ('b'); a step lifts that boot's sole (rstep: her right, our left)."""
        z = self.s
        hip_y = base - 41 * z
        self.d.rectangle([x - 13 * z, hip_y - 33 * z, x + 13 * z, hip_y + 4 * z], fill=BODY)
        for sx, step in ((-7 * z, rstep), (7 * z, lstep)):
            self.line((x + sx, hip_y), (x + sx, base - 2 - step), MID, round(9 * z))
            self.line((x + sx - 4 * z, base - 2 - step), (x + sx + 4 * z, base - 2 - step), MID, round(5 * z))
        for sx, a in ((-15 * z, ra), (15 * z, la)):
            self.line((x + sx, hip_y - 30 * z), (x + sx - (2 if sx < 0 else -2), hip_y - 2 * z + a), MID, round(6 * z))
        self.head((x, hip_y - 44 * z), face)

    def save(self, name):
        big = self.im.resize((round(self.im.width * K), round(self.im.height * K)), Image.NEAREST)
        big = big.crop((0, big.height - round(big.width * self.ratio), big.width, big.height)) if self.ratio else big
        big.save(os.path.join(OUT, name))
        return big.size


# (near thigh, near shin, far thigh, far shin), (near arm upper, lower, far arm upper, lower): degrees, + = forward
WALK = [((24, 14, -20, -34), (-22, -30, 20, 30)),     # contact: near leg in front, far arm forward
        ((2, 0, 22, -36), (0, 0, 0, 0)),              # pass on the near leg, far boot lifted
        ((24, 14, -20, -34), (20, 30, -22, -30)),     # contact again, the NEAR arm forward (code swaps the legs)
        ((2, 0, 22, -36), (0, 0, 0, 0))]
STAND = ((0, 0, 0, 0), (2, 2, -2, -2))


def swimmer(g, x, y, stroke):
    """A swimmer side-on facing right, her middle at (x, y); limb directions in degrees from straight ahead (+ = down)."""
    def d(o, a, ln):
        return (o[0] + ln * math.cos(math.radians(a)), o[1] + ln * math.sin(math.radians(a)))
    na, fa, nl, fl = stroke
    hip, sh = (x - 20, y), (x + 10, y)
    for (u, l), o, col, w in ((fl, hip, FAR, 7), (fa, sh, FAR, 6)):
        m = d(o, u, 20 if o is hip else 14); g.line(o, m, col, w); g.line(m, d(m, l, 18 if o is hip else 13), col, w - 1)
    g.d.polygon([(hip[0], y - 9), (x + 14, y - 9), (x + 14, y + 9), (hip[0], y + 9)], fill=BODY)
    g.head((x + 24, y - 2), 'r')
    for (u, l), o, col, w in ((nl, hip, NEAR, 7), (na, sh, NEAR, 6)):
        m = d(o, u, 20 if o is hip else 14); g.line(o, m, col, w); g.line(m, d(m, l, 18 if o is hip else 13), col, w - 1)


# a breaststroke that loops 4 -> 1: (near arm upper, lower), (far arm), (near leg thigh, shin), (far leg)
STROKE = [((-4, -6), (2, 0), (178, 180), (182, 180)),        # 1 glide: arms reaching ahead past the helmet
          ((40, 70), (50, 80), (170, 150), (190, 210)),       # 2 pull: arms sweep out and down, knees bend
          ((150, 170), (160, 176), (160, 175), (200, 188)),   # 3 arms swept back along her sides, legs kicked apart
          ((80, -20), (90, -10), (175, 178), (185, 182))]     # 4 recover: elbows in, hands drawn up under the helmet
ROW1, ROW2 = 101, 203                 # two rows of standing figures 94 blocks tall, and a short row under them


def ida_sheet():
    """16:9: row 1 idle front, side, back, the walk toward us (4); row 2 the side walk (4), the walk away (3);
    row 3 the four swim strokes and lying face down."""
    g = G(480, 270)
    cx = [34 + 68.5 * i for i in range(7)]
    g.front(cx[0], ROW1)
    g.side(cx[1], ROW1, *STAND)
    g.front(cx[2], ROW1, face='b')
    for i, (l, r, la, ra) in enumerate([(0, 3, -4, 4), (0, 0, 0, 0), (3, 0, 4, -4), (0, 0, 0, 0)]):
        g.front(cx[3 + i], ROW1, l, r, la, ra)
    for i, (legs, arms) in enumerate(WALK):
        g.side(cx[i] - 4, ROW2, legs, arms, lean=4)
    for i, (l, r) in enumerate([(0, 3), (0, 0), (3, 0)]):
        g.front(cx[4 + i], ROW2, l, r, face='b')
    for i, st in enumerate(STROKE):
        swimmer(g, 72 + 92 * i, 242, st)
    x, y = 452, 250                   # lying face down on the bottom, helmet to the right
    g.d.polygon([(x - 26, y - 8), (x + 8, y - 8), (x + 8, y + 8), (x - 26, y + 8)], fill=BODY)
    g.line((x - 26, y + 2), (x - 64, y + 4), NEAR, 7)
    g.line((x + 4, y + 6), (x - 18, y + 9), NEAR, 5)
    g.head((x + 18, y), 'r')
    return g.save('ref_layout_ida.png')


def poses_sheet():
    """16:9, eight to a row: row 1 kneel, pry, hammer, spanner, reach up afloat, on the line, float toward us, float
    side-on; row 2 slumped on her knees, Sully walking (2), at the charge, pointing up, Teo at the pump (down, up),
    Teo talking; row 3 Odile sitting, with the doll, the two portraits."""
    g = G(480, 270)
    cx = [30 + 60 * i for i in range(8)]
    g.side(cx[0], ROW1, (80, 0, 0, -88), (40, 20, 30, 10), lean=30, crouch=16)      # kneel, hands down in front
    g.side(cx[1], ROW1, (30, 10, -28, -20), (40, 70, 34, 64), lean=20, crouch=6)    # pry: a bar levered down
    g.side(cx[2], ROW1, (12, 4, -14, -10), (160, -160, 10, 40), lean=-4)            # hammer raised high
    g.side(cx[3], ROW1, (10, 2, -10, -6), (40, 100, 30, 90), lean=6)                # spanner at chest height
    g.side(cx[4], ROW1 - 4, (4, -6, -6, -14), (176, 178, -10, -6))                  # reach up, afloat (socks)
    g.side(cx[5], ROW1, (8, -10, -8, 10), (160, 172, 150, 168))                     # on the line, hands above
    g.front(cx[6], ROW1 - 4, 2, 0, -8, -8)                                          # float toward us, arms out
    g.side(cx[7], ROW1 - 4, (6, -12, -8, -16), (30, 40, 24, 34))                    # float side-on, arms out ahead
    g.side(cx[0] - 8, ROW2, (80, 0, 0, -88), (10, 0, 6, 0), lean=50, crouch=26)     # slumped on her knees
    for i, (legs, arms) in enumerate(WALK[:2]):                                     # Sully
        g.side(cx[1 + i] + 8, ROW2, legs, arms, lean=4)
    g.side(cx[3], ROW2, (80, 0, 0, -88), (40, 30, 30, 20), lean=24, crouch=16)
    g.front(cx[4], ROW2, ra=-40)
    g.s = 80 / 94                                                                   # Teo is shorter
    g.side(cx[5], ROW2, (10, 0, -14, -8), (60, 90, 50, 80), lean=28, crouch=6)
    g.side(cx[6], ROW2, (6, 0, -10, -4), (150, 170, 140, 160), lean=8)
    g.front(cx[7], ROW2, la=-8)
    g.s = 1.0
    b3 = 266
    for c in (60, 160):                                                             # Odile sitting: 60 blocks
        g.d.rectangle([c - 11, b3 - 48, c + 11, b3 - 22], fill=BODY)
        g.d.rectangle([c - 12, b3 - 24, c + 12, b3 - 16], fill=MID)
        g.d.rectangle([c - 10, b3 - 16, c + 10, b3], fill=MID)
        g.head((c, b3 - 50), 'f')
    for c in (300, 400):                                                            # portraits: 60 blocks
        g.d.rectangle([c - 26, b3 - 30, c + 26, b3], fill=BODY)
        g.d.ellipse([c - 17, b3 - 60, c + 17, b3 - 20], fill=HEAD)
    return g.save('ref_layout_poses.png')


def deaths_sheet():
    """16:9, six to a row (Dec 19 2026: a one-off reaction for each death): row 1 the hose cut (hands to the back of
    the helmet), going up like a cork (boots off, toward us, arms flung up), tangled in the net (struggling, then
    sagging), thrown back by the blast, recoiling from the moray; row 2 shielding the helmet from the falling rail,
    yanked forward by the grouper, doubled over a stung hand, hands on the window (out of air), hauled up by the hose,
    lying on her back."""
    g = G(480, 270)
    cx = [40 + 80 * i for i in range(6)]
    R2 = ROW2 + 14                                                                  # clear of row 1's knees
    g.side(cx[0], ROW1, (6, 0, -8, -4), (196, 150, 190, 146), lean=-4)              # hands to the hose coupling
    g.front(cx[1], ROW1 - 8, 4, 0, -46, -46)                                        # cork: arms flung up (socks)
    g.side(cx[2], ROW1, (14, 0, -16, -12), (168, 176, 70, 90), lean=-8)             # tangled: one arm up, fighting
    g.side(cx[3] - 8, ROW1, (80, 0, 0, -88), (20, 10, 14, 6), lean=46, crouch=24)   # tangled: sagging to her knees
    g.side(cx[4], ROW1, (24, 14, -28, -22), (110, 120, 100, 112), lean=-34)         # thrown back by the blast
    g.side(cx[5], ROW1, (-10, -4, -24, -16), (124, 168, 116, 160), lean=-16)        # recoil: hands up at the window
    g.side(cx[0], R2, (70, -10, -10, -80), (176, 230, 170, 226), lean=24, crouch=18)   # shielding her helmet
    g.side(cx[1], R2, (30, 12, -34, -30), (92, 90, -40, -34), lean=36)            # yanked forward by the arm
    g.side(cx[2], R2, (24, 8, -10, -4), (50, 130, 40, 124), lean=56, crouch=12)   # doubled over the stung hand
    g.front(cx[3], R2, 0, 0, -30, -30)                                            # out of air: hands to the window
    g.side(cx[4], R2 - 4, (8, -8, -10, 10), (172, 178, 166, 176))                # hauled up: hanging, arms up
    x, y = cx[5] + 4, R2 - 8                                                      # lying on her back, helmet right
    g.d.polygon([(x - 26, y - 8), (x + 8, y - 8), (x + 8, y + 8), (x - 26, y + 8)], fill=BODY)
    g.line((x - 26, y), (x - 64, y - 2), NEAR, 7)
    g.line((x + 2, y - 6), (x - 14, y - 14), NEAR, 5)
    g.d.ellipse([x + 8, y - 12, x + 30, y + 10], fill=HEAD)
    g.d.ellipse([x + 13, y - 14, x + 25, y - 2], fill=(205, 205, 205))             # the front window, up
    return g.save('ref_layout_deaths.png')


def float_sheet():
    """16:9, three to a row (Dec 20 2026: floating is always the prone swim, the owner's word): row 1 the tip forward
    from floating upright in her socks to the glide (leaning a third of the way, two thirds, then the glide itself, so
    the frames match it); row 2 afloat and prone: both hands up behind the helmet at the hose coupling (the leak clamp),
    fouled in the net, and yanked forward by the near hand."""
    g = G(480, 270)
    g.side(80, 112, (-6, -2, -14, -8), (40, 50, 30, 40), lean=30)                   # tipping: a third of the way
    g.side(240, 104, (-40, -36, -50, -44), (80, 90, 70, 84), lean=62)               # two thirds: nearly flat
    swimmer(g, 400, 80, STROKE[0])                                                  # the glide
    swimmer(g, 80, 210, ((-80, -150), (-70, -140), (178, 180), (182, 180)))         # hands up to the hose coupling
    swimmer(g, 240, 210, ((-90, -60), (150, 170), (150, 120), (205, 230)))          # fouled: near arm up, fighting
    swimmer(g, 400, 210, ((-2, -2), (150, 160), (192, 205), (168, 150)))            # yanked ahead by the near hand
    return g.save('ref_layout_float.png')


def strike_sheet():
    """16:9, three side-on figures facing right (round 9: the stern climax's answer tapped on the hull plating, side-on
    toward Sully): the hammer raised high behind her helmet, half-way down, and struck straight out ahead at chest
    height, as on a wall in front of her. Each near hand holds the hammer, drawn as a dark stick with its head across
    the end."""
    g = G(480, 270)
    base = 206
    for x, (up, lo), (hand_ang, ln) in ((100, (196, 214), (262, 13)), (240, (120, 140), (160, 13)),
                                        (380, (84, 88), (168, 13))):
        g.side(x, base, (12, 4, -12, -8), (up, lo, -4, -4))
        hip = (x, base - 41)
        sh = pt(hip, 180, 28)
        hand = pt(pt(sh, up, 14), lo, 13)
        tip = pt(hand, hand_ang, ln)
        g.line(hand, tip, (30, 30, 30), 2)
        a, b = pt(tip, hand_ang + 90, 4), pt(tip, hand_ang - 90, 4)
        g.line(a, b, (30, 30, 30), 4)
    return g.save('ref_layout_strike.png')


def grab_sheet():
    """16:9, three figures facing right (Dec 22 2026: a pickup is seen taken; her reach sheet has both arms overhead and
    her kneel is too low for a bench or a hook): standing, the near arm reaching forward to waist height (the launch's
    bench); standing, the near arm reaching straight forward at shoulder height (a hook); afloat and prone, the near arm
    reaching forward and up (a high bunk)."""
    g = G(480, 270)
    base = 206
    g.side(100, base, (8, 2, -10, -6), (40, 70, -4, -4), lean=8)                  # forward to waist height
    g.side(240, base, (8, 2, -10, -6), (94, 98, -4, -4))                          # straight forward, shoulder height
    swimmer(g, 380, 176, ((-30, -36), (150, 160), (178, 180), (182, 180)))         # afloat, forward and up
    return g.save('ref_layout_grab.png')


if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['grab']:
        print(grab_sheet())
    if sys.argv[1:] == ['deaths']:
        print(deaths_sheet())
    elif sys.argv[1:] == ['float']:
        print(float_sheet())
    elif sys.argv[1:] == ['strike']:
        print(strike_sheet())
    else:
        print(ida_sheet(), poses_sheet(), deaths_sheet())
