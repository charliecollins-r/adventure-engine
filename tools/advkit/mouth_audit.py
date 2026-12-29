"""Mouth audit: is every talking mouth on the face it belongs to, on every frame?

Every sprite that moves a mouth while a line is said (the hero's sprite sets and the pose objects that stand in for
him, and people with a `speaker`) is composited here exactly as the player draws it (client/src/talkOverlay.ts,
TalkOverlayPatch.tsx, Mouth.tsx, CharacterSprite.tsx, SpriteObject.tsx):

- a `talk_overlay` patch: its widest shape (the last row of the overlay sheet), top-left at the frame's `anchor`
  (one for every frame, one per base column, or one per frame row-major), inside the frame's own box, so the
  frame's mirroring carries it; drawn only for the facings `overlayFacesThisWay` allows (default every facing but
  "up");
- a `mouth` spec: the engine's dark ellipse at `points[column]`;
- a `talk` sheet (a set's `talk` set, or an object sprite's `talk` rows): whole frames that replace the figure, so
  they are compared with the frame they stand in for.

It writes one contact sheet per adventure at 300% (each frame with its mouth open, and the face beside it at 800%)
and checks each frame:

  off figure   the open mouth's pixels lie over transparent pixels of the frame (a mouth floating in the air)
  drift        between two frames of one loop the face moves one way and the mouth another by 2+ pixels (the face is
               found by matching the frame's own pixels round the mouth in the next frame)
  beside the head  (a note) the cue lies wholly off the figure: bubbles from a helmet, not a mouth
  no-op        (a note) the frame's patch changes nothing: a face turned away or covered
  far          the mouth is 2+ pixels from where the same mouth sits on the other frames of the set once the
               head's own movement is taken off (a lone frame whose anchor was measured wrong)
  talk jump    a whole talk frame differs from the frame it replaces outside a small mouth box (the head jumps when
               he speaks)

The checks only point; a person looks at every sheet.

    python3 tools/advkit/mouth_audit.py adventures/<id>/adventure.json [--out playthrough-out/mouth-audit/<id>]
            [--only name[,name]] [--strict]

--strict exits 1 when any frame is flagged (accept a set by name with `metadata.lint.mouth_audit`: {name: why}).
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

ZOOM = 3          # the contact sheet's frames
INFO = {"no-op", "beside the head"}    # reported, never a failure: a turned-away face, a voice cue off the head
FACE_ZOOM = 8     # the face crop beside each frame
FACE_W, FACE_H = 16, 12


# ── reading the adventure ─────────────────────────────────────────────────────────────────────────────────────────

def overlay_faces(overlay: dict, facing: str) -> bool:
    """client/src/talkOverlay.ts overlayFacesThisWay."""
    dirs = overlay.get("directions")
    if dirs:
        return facing in dirs or (facing == "left" and "right" in dirs)
    return facing != "up"


def overlay_pick(overlay: dict, cols: int, rows: int, c: int, r: int):
    """client/src/talkOverlay.ts talkOverlayPatch: (sx, sy-shape-free anchor x, y, overlay column) for frame (c, r)."""
    anchors = overlay.get("anchor") or []
    if not anchors:
        return None
    cols, rows = max(1, cols), max(1, rows)
    c, r = max(0, min(cols - 1, c)), max(0, min(rows - 1, r))
    idx = r * cols + c

    def pick(count):
        return idx if count >= cols * rows and rows > 1 else c if count >= cols else 0
    a = anchors[min(pick(len(anchors)), len(anchors) - 1)]
    if a is None:
        return None
    return int(round(a[0])), int(round(a[1])), pick(overlay.get("columns") or 1)


def entries(adv: dict):
    """Every sprite that draws a talking mouth: dicts with who, name, file, fw, fh, columns, rows, facings (one per
    row), and overlay / mouth / talk (a talk set's block or an object's talk rows)."""
    ch = adv.get("character") or {}
    sets = ch.get("sprite_sets") or {}
    fw0, fh0 = ch.get("frame_width"), ch.get("frame_height")
    talk_sets = {s.get("talk") for s in sets.values() if s.get("talk")}
    for name, s in sets.items():
        if name in talk_sets and not s.get("talk_overlay") and not s.get("mouth"):
            continue                                    # a talk set is audited with the set it speaks for
        dirs = s.get("directions") or ["down", "left", "right", "up"]
        e = dict(who="hero", name=name, file=s["file"], fw=s.get("frame_width", fw0), fh=s.get("frame_height", fh0),
                 columns=s.get("columns", 1), rows=s.get("rows", 1), facings=[dirs[i] if i < len(dirs) else "down"
                                                                              for i in range(s.get("rows", 1))])
        if s.get("talk_overlay"):
            e["overlay"] = s["talk_overlay"]
        elif s.get("mouth"):
            e["mouth"] = s["mouth"]
        elif s.get("talk") and s["talk"] in sets:
            t = sets[s["talk"]]
            e["talk_set"] = dict(name=s["talk"], file=t["file"], fw=t.get("frame_width", fw0),
                                 fh=t.get("frame_height", fh0), columns=t.get("columns", 1),
                                 directions=t.get("directions") or ["down", "left", "right", "up"])
        else:
            continue
        yield e
    for o in adv.get("objects") or []:
        sp = o.get("sprite") or {}
        if not (sp.get("talk_overlay") or sp.get("mouth") or sp.get("talk")):
            continue
        e = dict(who=("npc:" + "/".join(sp["speaker"] if isinstance(sp["speaker"], list) else [sp["speaker"]]))
                 if sp.get("speaker") else "pose", name=o["id"], file=sp["file"], fw=sp["frame_width"],
                 fh=sp["frame_height"], columns=sp.get("columns", 1), rows=1, facings=["down"])
        if sp.get("talk_overlay"):
            e["overlay"] = sp["talk_overlay"]
        elif sp.get("mouth"):
            e["mouth"] = sp["mouth"]
        else:
            e["talk_rows"] = sp["talk"]
        yield e


# ── compositing ───────────────────────────────────────────────────────────────────────────────────────────────────

_cache: dict = {}


def load(root: str, rel: str) -> np.ndarray:
    p = os.path.join(root, rel)
    if p not in _cache:
        _cache[p] = np.asarray(Image.open(p).convert("RGBA")).copy()
    return _cache[p]


def frame_of(sheet: np.ndarray, fw: int, fh: int, c: int, r: int) -> np.ndarray:
    f = np.zeros((fh, fw, 4), np.uint8)
    part = sheet[r * fh:(r + 1) * fh, c * fw:(c + 1) * fw]
    f[:part.shape[0], :part.shape[1]] = part
    return f


def over(dst: np.ndarray, src: np.ndarray, x: int, y: int) -> None:
    """Alpha-composite src onto dst at (x, y), clipped (the patch is drawn inside the frame's box; outside it still
    shows on screen, so a patch hanging off the frame is kept as off-figure by the caller)."""
    h, w = src.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(dst.shape[1], x + w), min(dst.shape[0], y + h)
    if x0 >= x1 or y0 >= y1:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x].astype(float)
    d = dst[y0:y1, x0:x1].astype(float)
    a = s[..., 3:4] / 255.0
    out_a = a + d[..., 3:4] / 255.0 * (1 - a)
    rgb = np.where(out_a > 0, (s[..., :3] * a + d[..., :3] * (d[..., 3:4] / 255.0) * (1 - a)) / np.maximum(out_a, 1e-6), 0)
    dst[y0:y1, x0:x1, :3] = rgb.round().astype(np.uint8)
    dst[y0:y1, x0:x1, 3:4] = (out_a * 255).round().astype(np.uint8)


def open_frame(root: str, e: dict, c: int, r: int):
    """(base frame, frame with the mouth wide open, mouth mask of changed pixels, pixels hanging off the frame)."""
    sheet = load(root, e["file"])
    base = frame_of(sheet, e["fw"], e["fh"], c, r)
    out = base.copy()
    off_frame = 0
    if "overlay" in e:
        ov = e["overlay"]
        if not overlay_faces(ov, e["facings"][r] if r < len(e["facings"]) else "down"):
            return base, None, None, 0
        p = overlay_pick(ov, e["columns"], e["rows"], c, r)
        if p is None:
            return base, None, None, 0
        x, y, oc = p
        osheet = load(root, ov["file"])
        ow, oh = ov["frame_width"], ov["frame_height"]
        shape = max(1, ov.get("shapes", 1)) - 1
        patch = osheet[shape * oh:(shape + 1) * oh, oc * ow:(oc + 1) * ow]
        opaque = patch[..., 3] > 0
        ys, xs = np.nonzero(opaque)
        off_frame = int(np.sum((xs + x < 0) | (xs + x >= e["fw"]) | (ys + y < 0) | (ys + y >= e["fh"])))
        over(out, patch, x, y)
    elif "mouth" in e:
        m = e["mouth"]
        pts = m["points"]
        px, py = pts[min(c, len(pts) - 1)]
        h = max(1.0, m.get("open", m["width"] / 2))
        w = m["width"]
        im = Image.fromarray(out)
        ImageDraw.Draw(im).ellipse([px - w / 2, py - h * 0.3, px + w / 2, py + h * 0.7], fill=(42, 15, 12, 255))
        out = np.asarray(im).copy()
    mask = np.any(out != base, axis=2)
    return base, out, mask, off_frame


# ── checks ────────────────────────────────────────────────────────────────────────────────────────────────────────

def centre(mask: np.ndarray):
    ys, xs = np.nonzero(mask)
    return (float(xs.mean()), float(ys.mean())) if len(xs) else None


def face_shift(a: np.ndarray, b: np.ndarray, cx: float, cy: float, rad=(5, 4), search=6):
    """Where the pixels round (cx, cy) in frame a went in frame b: (dx, dy, score), score the mean difference per
    pixel (0..255) at the best shift, or None when the window is mostly empty."""
    rx, ry = rad
    x0, y0 = int(round(cx)) - rx, int(round(cy)) - ry
    win = _crop(a, x0, y0, 2 * rx + 1, 2 * ry + 1).astype(int)
    if np.count_nonzero(win[..., 3]) < win.shape[0] * win.shape[1] * 0.4:
        return None
    best = None
    for dy in range(-search, search + 1):
        for dx in range(-search, search + 1):
            cand = _crop(b, x0 + dx, y0 + dy, 2 * rx + 1, 2 * ry + 1).astype(int)
            wa, wb = win[..., 3:4] / 255.0, cand[..., 3:4] / 255.0
            diff = np.abs(win[..., :3] * wa - cand[..., :3] * wb).sum(axis=2) + np.abs(win[..., 3] - cand[..., 3])
            s = float(diff.mean()) + 0.5 * (abs(dx) + abs(dy))      # prefer the smaller move on a tie
            if best is None or s < best[2]:
                best = (dx, dy, s)
    return best


def _crop(f: np.ndarray, x: int, y: int, w: int, h: int) -> np.ndarray:
    out = np.zeros((h, w, 4), np.uint8)
    x0, y0, x1, y1 = max(0, x), max(0, y), min(f.shape[1], x + w), min(f.shape[0], y + h)
    if x0 < x1 and y0 < y1:
        out[y0 - y:y1 - y, x0 - x:x1 - x] = f[y0:y1, x0:x1]
    return out


def audit_entry(root: str, e: dict):
    """Frames [(r, c, base, opened, mouth centre, flags)] and the entry's own flags."""
    frames, flags = [], []
    if "talk_set" in e or "talk_rows" in e:
        return audit_talk(root, e)
    for r in range(e["rows"]):
        row = []
        for c in range(e["columns"]):
            base, opened, mask, off_frame = open_frame(root, e, c, r)
            fl = []
            m = None
            if opened is not None:
                m = centre(mask)
                if m is None:
                    fl.append("no-op")
                else:
                    off = int(np.sum(mask & (base[..., 3] == 0))) + off_frame
                    if off and off >= int(mask.sum()):
                        fl.append("beside the head")      # a cue wholly off the figure (bubbles), not a mouth
                    elif off:
                        fl.append(f"off figure ({off} px)")
            row.append([r, c, base, opened, m, fl])
        # drift: the face round the mouth moves one way, the mouth another (consecutive frames, and the loop round)
        live = [f for f in row if f[4] is not None]
        for a, b in zip(live, live[1:] + (live[:1] if len(live) > 2 else [])):
            if a is b:
                continue
            got = face_shift(a[2], b[2], *a[4])
            if got is None or got[2] > 60:
                continue
            ex, ey = b[4][0] - a[4][0], b[4][1] - a[4][1]
            err = max(abs(got[0] - ex), abs(got[1] - ey))
            if err >= 2:
                b[5].append(f"drift {got[0] - ex:+.0f},{got[1] - ey:+.0f} from col {a[1]}")
        # far: against the set's median mouth, once each frame's head shift from the first live frame is known
        if len(live) >= 3:
            ref = live[0]
            pos = []
            for f in live:
                got = (0, 0, 0) if f is ref else face_shift(ref[2], f[2], *ref[4], search=10)
                if got is None or got[2] > 60:
                    continue
                pos.append((f, f[4][0] - got[0], f[4][1] - got[1]))
            if len(pos) >= 3:
                mx = float(np.median([p[1] for p in pos]))
                my = float(np.median([p[2] for p in pos]))
                for f, x, y in pos:
                    if max(abs(x - mx), abs(y - my)) >= 2:
                        f[5].append(f"far {x - mx:+.0f},{y - my:+.0f}")
        frames.extend(row)
    return frames, flags


def audit_talk(root: str, e: dict):
    """A talk sheet replaces the whole frame: each talk frame against the frame it stands in for."""
    frames, flags = [], []
    sheet = load(root, e["file"])
    if "talk_set" in e:
        t = e["talk_set"]
        tsheet = load(root, t["file"])
        for r, facing in enumerate(e["facings"]):
            f2 = "right" if facing == "left" else facing
            if f2 not in t["directions"]:
                continue
            tr = t["directions"].index(f2)
            base = frame_of(sheet, e["fw"], e["fh"], 0, r)
            for c in range(t["columns"]):
                tf = frame_of(tsheet, t["fw"], t["fh"], c, tr)
                frames.append(talk_frame(base, tf, r, c))
    else:
        t = e["talk_rows"]
        tsheet = load(root, t["file"])
        for c in range(e["columns"]):
            base = frame_of(sheet, e["fw"], e["fh"], c, 0)
            for tr in range(t.get("rows", 1)):
                tf = frame_of(tsheet, e["fw"], e["fh"], c, tr)
                frames.append(talk_frame(base, tf, tr, c))
    return frames, flags


def talk_frame(base, tf, r, c):
    if base.shape != tf.shape:
        return [r, c, base, tf, None, ["talk frame size differs"]]
    diff = np.any(base != tf, axis=2)
    fl = []
    m = centre(diff)
    if m is not None:
        ys, xs = np.nonzero(diff)
        lim = max(7, round(base.shape[0] * 0.08))      # a mouth box: 7 game pixels, or 8% of a tall painted frame
        if xs.max() - xs.min() > lim or ys.max() - ys.min() > lim:
            fl.append(f"talk jump ({xs.max() - xs.min() + 1}x{ys.max() - ys.min() + 1} px changed)")
    return [r, c, base, tf, m, fl]


# ── the contact sheet ─────────────────────────────────────────────────────────────────────────────────────────────

def _up(a: np.ndarray, k: int) -> Image.Image:
    return Image.fromarray(np.kron(a, np.ones((k, k, 1), np.uint8)) if k > 1 else a)


def checker(w: int, h: int, cell=6) -> Image.Image:
    yy, xx = np.mgrid[0:h, 0:w]
    v = np.where(((xx // cell) + (yy // cell)) % 2, 70, 90).astype(np.uint8)
    return Image.fromarray(np.dstack([v, v, v + 10, np.full_like(v, 255)]))


def tile(f) -> Image.Image:
    r, c, base, opened, m, fl = f
    shown = opened if opened is not None else base
    big = _up(shown, ZOOM)
    if m is not None:
        x0, y0 = int(round(m[0])) - FACE_W // 2, int(round(m[1])) - FACE_H // 2
        face = _up(_crop(shown, x0, y0, FACE_W, FACE_H), FACE_ZOOM)
        fb = _up(_crop(base, x0, y0, FACE_W, FACE_H), FACE_ZOOM)
    else:
        face = fb = Image.new("RGBA", (FACE_W * FACE_ZOOM, FACE_H * FACE_ZOOM), (0, 0, 0, 0))
    w = big.width + 4 + face.width
    h = max(big.height, face.height * 2 + 4) + 26
    t = checker(w, h)
    t.alpha_composite(big, (0, 0))
    t.alpha_composite(fb, (big.width + 4, 0))
    t.alpha_composite(face, (big.width + 4, face.height + 4))
    d = ImageDraw.Draw(t)
    d.text((2, h - 24), f"r{r} c{c}", fill=(230, 230, 230, 255))
    if opened is None:
        d.text((2, h - 12), "no mouth (facing)", fill=(150, 150, 150, 255))
    elif fl:
        d.text((2, h - 12), "; ".join(fl)[:60], fill=(255, 90, 90, 255))
    if fl:
        d.rectangle([0, 0, w - 1, h - 1], outline=(255, 60, 60, 255), width=2)
    return t


def sheet_for(blocks, title: str) -> Image.Image:
    rows = []
    for label, frames in blocks:
        tiles = [tile(f) for f in frames]
        per = max(1, min(len(tiles), max(1, 2400 // max(t.width + 6 for t in tiles))))
        lines = [tiles[i:i + per] for i in range(0, len(tiles), per)]
        for i, line in enumerate(lines):
            w = sum(t.width + 6 for t in line) + 6
            h = max(t.height for t in line) + (22 if i == 0 else 6)
            im = Image.new("RGBA", (w, h), (24, 24, 30, 255))
            if i == 0:
                ImageDraw.Draw(im).text((6, 4), label, fill=(255, 220, 120, 255))
            x = 6
            for t in line:
                im.alpha_composite(t, (x, h - t.height - 3))
                x += t.width + 6
            rows.append(im)
    W = max([r.width for r in rows] + [600])
    H = sum(r.height for r in rows) + 30
    out = Image.new("RGBA", (W, H), (16, 16, 20, 255))
    ImageDraw.Draw(out).text((6, 8), title, fill=(255, 255, 255, 255))
    y = 30
    for r in rows:
        out.alpha_composite(r, (0, y))
        y += r.height
    return out


def faces_pages(blocks, title: str, per_row=6, rows_per_page=10, win=(18, 14), k=8):
    """The faces alone, closed beside open, 500%: what a person checks frame by frame."""
    tiles = []
    for label, frames in blocks:
        name = label.split("  ")[1] if "  " in label else label
        seen = set()
        for f in frames:
            r, c, base, opened, m, fl = f
            if m is None:
                continue
            key = (opened.tobytes(), round(m[0]), round(m[1]))
            if key in seen and not fl:
                continue                    # the same picture again (a held frame): shown once
            seen.add(key)
            ww, wh = max(win[0], round(base.shape[0] * 0.24)), max(win[1], round(base.shape[0] * 0.18))
            x0, y0 = int(round(m[0])) - ww // 2, int(round(m[1])) - wh * 2 // 3
            size = (round(win[0] * k), round(win[1] * k))
            a = Image.fromarray(_crop(base, x0, y0, ww, wh)).resize(size, Image.NEAREST)
            b = Image.fromarray(_crop(opened, x0, y0, ww, wh)).resize(size, Image.NEAREST)
            t = checker(a.width * 2 + 4, a.height + 14)
            t.alpha_composite(a, (0, 14))
            t.alpha_composite(b, (a.width + 4, 14))
            d = ImageDraw.Draw(t)
            d.text((2, 1), f"{name} r{r}c{c}"[:40], fill=(255, 220, 120, 255) if not fl else (255, 90, 90, 255))
            tiles.append(t)
    pages = []
    n = per_row * rows_per_page
    for i in range(0, len(tiles), n):
        chunk = tiles[i:i + n]
        tw, th = chunk[0].width + 6, chunk[0].height + 6
        rows = (len(chunk) + per_row - 1) // per_row
        im = Image.new("RGBA", (tw * per_row + 6, th * rows + 26), (16, 16, 20, 255))
        ImageDraw.Draw(im).text((6, 6), f"{title} faces {i // n + 1}", fill=(255, 255, 255, 255))
        for j, t in enumerate(chunk):
            im.alpha_composite(t, (6 + (j % per_row) * tw, 24 + (j // per_row) * th))
        pages.append(im)
    return pages


# ── command line ──────────────────────────────────────────────────────────────────────────────────────────────────

def run(path: str, out: str | None = None, only=None, max_h=6000):
    root = os.path.dirname(os.path.abspath(path))
    adv = json.load(open(path))
    aid = os.path.basename(root)
    blocks, report = [], []
    for e in entries(adv):
        if only and e["name"] not in only:
            continue
        frames, _ = audit_entry(root, e)
        if not frames:
            continue
        kind = "overlay" if "overlay" in e else "mouth" if "mouth" in e else "talk sheet"
        blocks.append((f"{e['who']}  {e['name']}  ({kind}, {e['file']})", frames))
        for f in frames:
            for fl in f[5]:
                report.append((e["name"], f[0], f[1], fl))
    paths = []
    if out:
        os.makedirs(out, exist_ok=True)
        for old in os.listdir(out):
            if old.startswith(("mouths_", "faces_")) and old.endswith(".png"):
                os.remove(os.path.join(out, old))
        chunks, part, h = [], [], 0
        for b in blocks:
            bh = 300 * (1 + len(b[1]) // 6)
            if part and h + bh > max_h:
                chunks.append(part)
                part, h = [], 0
            part.append(b)
            h += bh
        if part:
            chunks.append(part)
        for n, part in enumerate(chunks, 1):
            p = os.path.join(out, f"mouths_{n:02d}.png")
            sheet_for(part, f"{aid} ({n}/{len(chunks)}): mouths open at 300%; face at 800%, closed above open").convert("RGB").save(p)
            paths.append(p)
        for n, im in enumerate(faces_pages(blocks, aid), 1):
            p = os.path.join(out, f"faces_{n:02d}.png")
            im.convert("RGB").save(p)
            paths.append(p)
    return blocks, report, paths


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("adventure")
    ap.add_argument("--out")
    ap.add_argument("--only")
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args(argv)
    aid = os.path.basename(os.path.dirname(os.path.abspath(a.adventure)))
    out = a.out or os.path.join("playthrough-out", "mouth-audit", aid)
    blocks, report, paths = run(a.adventure, out, set(a.only.split(",")) if a.only else None)
    adv = json.load(open(a.adventure))
    accept = ((adv.get("metadata") or {}).get("lint") or {}).get("mouth_audit") or {}
    nframes = sum(len(b[1]) for b in blocks)
    print(f"{aid}: {len(blocks)} talking sprites, {nframes} frames")
    bad = [x for x in report if x[3] not in INFO and x[0] not in accept]
    for name, r, c, fl in report:
        mark = " (accepted)" if name in accept else ""
        print(f"  {name} r{r} c{c}: {fl}{mark}")
    for p in paths:
        print("  sheet:", p)
    if a.strict and bad:
        print(f"mouth audit: {len(bad)} flagged frames")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
