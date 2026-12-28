import { describe, expect, it } from 'vitest';
import { bendNeeded, bendPoint, liftPoint, objectBehind, restClamp, restX, riseShift, roundTurn, slackPoints, tetherPath, trailPoints } from './tetherPath';

const nums = (d: string) => d.replace(/[A-Z]/g, ' ').trim().split(/\s+/).map(Number);

describe('tetherPath', () => {
  it('hangs one sagging curve with no points', () => {
    expect(tetherPath([0, 0], 30, [], [100, 0])).toBe('M 0 0 Q 50 30 100 0');
  });

  it('bends through via and rest points with curves, never straight corners', () => {
    const d = tetherPath([0, 0], 30, [[100, 100], [200, 100], [200, 200]], [200, 150]);
    expect(d).not.toContain(' L ');
    expect(d.match(/ C /g)).toHaveLength(3);
    expect(d.startsWith('M 0 0 Q 50 130 100 100')).toBe(true);
    expect(d.endsWith(' 200 150')).toBe(true);
  });

  it('leaves the first point along the sag curve (no kink)', () => {
    const d = tetherPath([0, 0], 30, [[100, 100], [300, 100]], [300, 50]);
    const n = nums(d);
    // Q control (50, 130), point (100, 100); first C control c1 = p1 + (p2 - q) / 6
    const [qx, qy, ax, ay, c1x, c1y] = n.slice(2, 8);
    const inDir = [ax - qx, ay - qy], outDir = [c1x - ax, c1y - ay];
    const cross = inDir[0] * outDir[1] - inDir[1] * outDir[0];
    const dot = inDir[0] * outDir[0] + inDir[1] * outDir[1];
    expect(dot).toBeGreaterThan(0);
    expect(Math.abs(cross) / (Math.hypot(...inDir) * Math.hypot(...outDir))).toBeLessThan(0.75);
  });

  it('makes the same commands for the same points, so a bob can animate between two', () => {
    const shape = (d: string) => d.replace(/[-\d.]+/g, '#');
    expect(shape(tetherPath([0, 0], 20, [[50, 60], [90, 60]], [90, 40])))
      .toBe(shape(tetherPath([0, 0], 20, [[50, 60], [90, 64]], [90, 44])));
  });
});

describe('a resting line rises up his back (rest_behind)', () => {
  it('comes down behind him on a side-on frame, under the clip otherwise', async () => {
    const { restX, sideBehind } = await import('./tetherPath');
    expect(sideBehind('right', false)).toBe(-1);   // facing right, his back to the left
    expect(sideBehind('right', true)).toBe(1);     // the right row flipped to face left
    expect(sideBehind('left', false)).toBe(1);
    expect(sideBehind('down', false)).toBe(0);
    expect(sideBehind('up', true)).toBe(0);
    expect(restX(100, -1, 20, 2)).toBe(60);
    expect(restX(100, 1, 20, 2)).toBe(140);
    expect(restX(100, 0, 20, 2)).toBe(100);
    expect(restX(100, -1, undefined, 2)).toBe(100);
    // rest_side: a front or back frame lays it to the side the line comes from; a side-on frame ignores it
    expect(restX(100, 0, 20, 2, 15, -1)).toBe(70);
    expect(restX(100, 0, 20, 2, 15, 1)).toBe(130);
    expect(restX(100, -1, 20, 2, 15, 1)).toBe(60);
    expect(restX(100, 0, undefined, 2, undefined, 1)).toBe(100);
    // front or back on: never under the figure (half its drawn frame and a little), whatever rest_side says
    expect(restX(100, 0, 20, 2, 2, -1, 62)).toBe(38);
    expect(restX(100, 0, 20, 2, 60, 1, 62)).toBe(220);
    expect(restX(100, -1, 20, 2, 2, 1, 62)).toBe(60);   // side-on frames keep rest_behind
  });
});

describe('restClamp', () => {
  it('never lays a resting line beyond the last fixed point it comes from (no hairpin)', () => {
    // the ladder's head at 490, the figure at 530: laid 120 toward the ladder it would fall at 410
    expect(restClamp(410, 490, 530)).toBe(510);
    expect(restClamp(610, 570, 530)).toBe(550);
  });
  it('leaves a rest point between the source and the figure, or away from the source, as laid', () => {
    expect(restClamp(410, 300, 530)).toBe(410);
    expect(restClamp(590, 300, 530)).toBe(590);
  });
});

// sprite set `tether_trail`: on a side-on frame the line runs back over the figure before it clips on
describe('trailPoints', () => {
  it('lays the points toward the figure\'s back, mirrored with the frame, farthest first', () => {
    const trail: [number, number][] = [[40, -10], [120, 30]];
    expect(trailPoints(trail, [500, 300], -1, 1, 0.75)).toEqual([[380, 322.5], [460, 292.5]]);
    expect(trailPoints(trail, [500, 300], 1, 1, 0.75)).toEqual([[620, 322.5], [540, 292.5]]);
  });

  it('none on a front or back frame, or with no trail', () => {
    expect(trailPoints([[40, -10]], [500, 300], 0, 1, 1)).toEqual([]);
    expect(trailPoints(undefined, [500, 300], -1, 1, 1)).toEqual([]);
  });

  // polish round 6: a trail that ran out past the line's next point made it double back in a U or a hairpin
  it('turns toward the next fixed point: no point past it (less a margin)', () => {
    const trail: [number, number][] = [[30, 4], [130, 30]];
    // facing right (her back to the left), the next point far behind: both points
    expect(trailPoints(trail, [500, 300], -1, 1, 1, 200)).toEqual([[370, 330], [470, 304]]);
    // the next point 100 behind: the far point (130) would overshoot it, the near one stays
    expect(trailPoints(trail, [500, 300], -1, 1, 1, 400)).toEqual([[470, 344], [470, 304]]);
    // 158 behind: the far point would stop 28 short of it and the line drop straight down beside it: no more than halfway
    expect(trailPoints(trail, [480, 300], -1, 1, 1, 322)).toEqual([[450, 344], [450, 304]]);
    // mirrored: facing left, the next point 100 to the right
    expect(trailPoints(trail, [500, 300], 1, 1, 1, 600)).toEqual([[530, 344], [530, 304]]);
  });

  it('keeps one short point behind the clip, and turns down under it, when the next point is ahead of her', () => {
    expect(trailPoints([[40, 4], [130, 30]], [500, 300], -1, 1, 1, 800)).toEqual([[470, 344], [470, 304]]);
    expect(trailPoints([[20, 4]], [500, 300], -1, 2, 0.5, 800)).toEqual([[460, 322], [460, 302]]);
  });

  it('is decided by the x\'s alone (a bob keeps the same number of points)', () => {
    const trail: [number, number][] = [[30, 4], [130, 30]];
    expect(trailPoints(trail, [500, 300], -1, 1, 1, 400).length).toBe(trailPoints(trail, [500, 296], -1, 1, 1, 400).length);
  });
});

// a line laid down a wall to the floor that must climb back up turns through a U
describe('bendNeeded / bendPoint', () => {
  it('a line that comes down and leaves back up almost the way it came needs a bend', () => {
    expect(bendNeeded([332, 520], [322, 652], [450, 280])).toBe(true);
    expect(bendPoint([322, 652], [450, 280], 25)).toEqual([347, 644.5]);
    expect(bendPoint([322, 652], [200, 280], 25)).toEqual([297, 644.5]);
  });

  it('a line that goes on through the point, or turns at a right angle, needs none', () => {
    expect(bendNeeded([0, 668], [240, 676], [400, 400])).toBe(false);
    expect(bendNeeded([0, 600], [200, 600], [400, 600])).toBe(false);
  });
});

// a resting line that turns back on itself on the floor rounds the corner (a U, never a V)
describe('roundTurn', () => {
  it('adds a point past the corner and up where the line doubles back', () => {
    expect(roundTurn([100, 600], [300, 600], [200, 400], 20)).toEqual([[300, 600], [320, 584]]);
    expect(roundTurn([500, 600], [300, 600], [400, 400], 20)).toEqual([[300, 600], [280, 584]]);
  });

  it('leaves a corner the line goes on through, or rises straight up from, as it is', () => {
    expect(roundTurn([100, 600], [300, 600], [400, 400], 20)).toEqual([[300, 600]]);
    expect(roundTurn([100, 600], [300, 600], [295, 400], 20)).toEqual([[300, 600]]);
  });
});

// the floor corner of a resting line: the curve leaves it along the rise, not sagging under the floor first
describe('liftPoint', () => {
  it('a point r on from the corner toward the clip', () => {
    expect(liftPoint([600, 300], [600, 100], 20)).toEqual([600, 280]);
    const [x, y] = liftPoint([600, 300], [900, -100], 25);
    expect(Math.round(x)).toBe(615); expect(Math.round(y)).toBe(280);
  });
  it('straight up, no more than halfway, when the clip is close', () => {
    expect(liftPoint([600, 300], [610, 280], 22)).toEqual([600, 300 - Math.hypot(10, 20) / 2]);
  });
});

describe('a fixed point right beside her (polish round 7)', () => {
  it('goes straight from a porthole beside her instead of down to the floor and back up', async () => {
    const { directIndex } = await import('./tetherPath');
    // the stair hall: the porthole's rim, down the wainscot to the boards; she floats with her helmet just above the rim
    const chain: [number, number][] = [[334, 436], [332, 520], [322, 652]];
    expect(directIndex(chain, [314, 331], 1, 1, 664)).toBe(0);
    // across the room from it, the line still lies along the floor
    expect(directIndex(chain, [640, 331], 1, 1, 664)).toBe(-1);
  });

  it('keeps a line that goes on up to her (a ladder head, a ledge)', async () => {
    const { directIndex } = await import('./tetherPath');
    // the boiler room's ledge: up the ladder, over the lip onto the boards behind her boots
    const chain: [number, number][] = [[100, 512], [255, 668], [490, 604], [490, 352], [496, 314]];
    expect(directIndex(chain, [520, 120], 1, 1, 326)).toBe(-1);
    expect(directIndex(chain, [500, 330], 1, 1, 340)).toBe(-1);
  });

  it('measures in 960x720 units at any screen scale', async () => {
    const { directIndex } = await import('./tetherPath');
    const s = 2;
    expect(directIndex([[334 * s, 436 * s * 0.75]], [314 * s, 331 * s * 0.75], s, s * 0.75, 664 * s * 0.75)).toBe(0);
  });
});

describe('the last stretch to the figure (polish round 7)', () => {
  it('never bulges above the higher of its two ends (no hook over her back)', () => {
    // coming up steeply from a trail point below and behind the clip
    const d = tetherPath([0, 300], 6, [[100, 300], [300, 260], [380, 204]], [412, 200]);
    const n = nums(d);
    const [c1y, c2y] = [n[n.length - 5], n[n.length - 3]];
    expect(c1y).toBeGreaterThanOrEqual(200);
    expect(c2y).toBeGreaterThanOrEqual(200);
  });
});

describe('a resting line never runs past the point it rises to (polish round 7)', () => {
  it('comes down under the clip when the figure faces the line\'s source', async () => {
    const { restPastTarget } = await import('./tetherPath');
    // from the left (330), laid 60 behind a figure facing left (corner 510), rising to her front at 422: no J
    expect(restPastTarget(510, 330, 422)).toBe(422);
    expect(restPastTarget(100, 600, 420)).toBe(420);
  });
  it('leaves a corner short of the target alone', async () => {
    const { restPastTarget } = await import('./tetherPath');
    expect(restPastTarget(390, 330, 440)).toBe(390);
    expect(restPastTarget(500, 600, 440)).toBe(500);
  });
});

describe('no loop where a short stretch meets a long one (polish round 7)', () => {
  it('keeps each handle within half its stretch', () => {
    // along the sand to a corner, a lift point 22 on, then 200 up to her back: no J at the corner
    const d = tetherPath([0, 676], 6, [[330, 676], [622, 666], [624, 644]], [642, 450]);
    const n = nums(d);
    // the corner -> lift stretch is the second C: its handles stay within 11 of their ends
    const cs = d.split(' C ').slice(1).map((c) => c.trim().split(/\s+/).map(Number));
    const [c1x, c1y, c2x, c2y, ex, ey] = cs[1];
    expect(Math.hypot(c1x - 622, c1y - 666)).toBeLessThanOrEqual(11.1);
    expect(Math.hypot(c2x - ex, c2y - ey)).toBeLessThanOrEqual(11.1);
    expect(n.length).toBeGreaterThan(0);
  });
});

describe('objectBehind (a side-on pose prop carrying the hero hose)', () => {
  it('puts the line behind a figure drawn facing right, and behind a flipped one on the right', () => {
    expect(objectBehind({ side_on: true })).toBe(-1);
    expect(objectBehind({ side_on: true, flip: true })).toBe(1);
    expect(objectBehind({ flip: true })).toBe(0);
  });
  it('lays a flipped kneel hose down behind her back, not in front of her faceplate', () => {
    // the Marguerite conger kneel: facing left (flipped) at x 498, the line coming from the left along the floor
    const x = 498, scale = 1;
    const flipped = restX(x, objectBehind({ side_on: true, flip: true }), 60, scale, 120, -1);
    expect(flipped).toBeGreaterThan(x);   // behind her, to the right
    const plain = restX(x, objectBehind({ flip: true }), 60, scale, 120, -1);
    expect(plain).toBeLessThan(x);        // without side_on it came down in front of her
  });
});

describe('slackPoints', () => {
  it('bows a long run across the floor down through its middle, and leaves short or steep runs as they are', () => {
    expect(slackPoints([[100, 500], [500, 600]], 0.05, 160)).toEqual([[100, 500], [300, 570], [500, 600]]);
    expect(slackPoints([[100, 500], [200, 520]], 0.05, 160)).toEqual([[100, 500], [200, 520]]);    // short
    expect(slackPoints([[400, 200], [600, 650]], 0.05, 160)).toEqual([[400, 200], [600, 650]]);    // steep: it hangs
    expect(slackPoints([[100, 500], [500, 600]], undefined, 160)).toEqual([[100, 500], [500, 600]]);
  });
});

describe('riseShift (the Marguerite polish round 9: the teacup crab\'s straight rod)', () => {
  it('leans a long steep rise toward where the line comes from', () => {
    expect(riseShift([800, 612], [805, 360], 0.05, -1, 160)).toBeCloseTo(-25.2);
    expect(riseShift([800, 612], [805, 360], 0.05, 1, 160)).toBeCloseTo(25.2);
  });
  it('leaves a short, shallow or slackless rise alone', () => {
    expect(riseShift([800, 612], [805, 500], 0.05, -1, 160)).toBe(0);
    expect(riseShift([500, 612], [805, 360], 0.05, -1, 160)).toBe(0);
    expect(riseShift([800, 612], [805, 360], undefined, -1, 160)).toBe(0);
  });
});

describe('a prone swimmer\'s rise and corners (polish round 12)', () => {
  it('bows a long steep rise the way the floor run was going', async () => {
    const { bowPlan, bowPoints, BOW } = await import('./tetherPath');
    const from: [number, number] = [0, 600];
    const pts: [number, number][] = [[300, 620], [500, 620], [490, 200], [470, 160]];
    const plan = bowPlan(from, pts, 50);
    expect(plan).toEqual([0, 1, 0]);    // only the plumb rise, bowed right (the run went right)
    const out = bowPoints(pts, plan);
    expect(out).toHaveLength(5);
    expect(out[2][0]).toBeCloseTo(495 + BOW * 420);
    expect(out[2][1]).toBeCloseTo(410);
  });
  it('leaves a rise with no level stretch before it, a shallow rise and a drop alone', async () => {
    const { bowPlan } = await import('./tetherPath');
    expect(bowPlan([200, 650], [[210, 640], [212, 300]], 50)).toEqual([0]);   // straight up out of a hatch
    expect(bowPlan([0, 600], [[300, 600], [600, 500]], 50)).toEqual([0]);   // shallow
    expect(bowPlan([0, 300], [[300, 300], [300, 600]], 50)).toEqual([0]);   // going down
  });
  it('rounds a corner sharper than 60 degrees into two points, but not a doubling back or a gentle bend', async () => {
    const { filletPlan, filletPoints } = await import('./tetherPath');
    const from: [number, number] = [0, 0];
    const pts: [number, number][] = [[100, 0], [100, 100]];
    const plan = filletPlan(from, pts, [150, 130]);
    expect(plan).toEqual([true, false]);
    const out = filletPoints(from, pts, [150, 130], plan, 16);
    expect(out).toEqual([[84, 0], [100, 16], [100, 100]]);
    expect(filletPlan([0, 0], [[100, 0]], [0, 5])).toEqual([false]);     // back the way it came: its own U points
    expect(filletPlan([0, 0], [[100, 0]], [200, 30])).toEqual([false]);  // a gentle bend
  });
  it('cuts a short stretch\'s corner by at most 40% of it', async () => {
    const { filletPoints } = await import('./tetherPath');
    const out = filletPoints([0, 0], [[100, 0]], [100, 10], [true], 16);
    expect(out[1]).toEqual([100, 4]);
  });
});
