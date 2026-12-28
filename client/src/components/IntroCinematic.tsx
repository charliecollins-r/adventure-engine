/**
 * The intro cinematic (setting.intro_scenes): painted scenes with animated sprites, lights, particles,
 * a slow camera, narration lines (with optional voice clips; radio lines get a radio filter), music and
 * sound. Everything comes from the adventure JSON. Drawn on one canvas; the text is DOM over it.
 * Click / Space / Enter: next line. Escape or "skip intro": straight to the game.
 */
import { useCallback, useEffect, useRef, useState, type CSSProperties } from 'react';
import { talkSignal, isSpoken, startMouth, tapLevel, flapLevel } from '../talkSignal';
import { mouthShape, MOUTH_COLOR } from './Mouth';
import { trackAudioContext } from '../audioBus';
import type { IntroScene, IntroLine, IntroEffect, IntroEmitter, IntroSound, LightSource } from '../engine/types';
import { ParticleSystem, resolveEmitter, hashSeed } from '../engine/particles';
import { drawPainted, drawPixel } from './ParticleCanvas';
import { resolveAsset } from '../engine/assetResolver';
import type { AdventureEngine } from '../engine/AdventureEngine';
import { CutsceneFeedEl } from './CctvFeed';
import { pickSize } from '../engine/sizes';
import { cameraAt, coverCamera, spriteAt, lineSeconds, hash01, cueSeconds, dissolveAlpha, sceneLoopVolume, LOOP_VOLUME, MUSIC_VOLUME, SOUND_VOLUME, type CueTimes } from '../engine/introTimeline';

interface Props {
  scenes: IntroScene[];
  adventureId: string;
  /** The title card before the first scene; none for a mid-game cutscene. */
  title?: string;
  onComplete: () => void;
  /** Escape or "skip intro" (default: onComplete). */
  onSkip?: () => void;
  /** At the end, the music still playing is handed to the game (which fades it into the first room's music) instead
   *  of being cut: the element, its file, already at the volume it was heard at. Without it, it fades out. */
  onMusicHandoff?: (audio: HTMLAudioElement, file: string) => void;
  /** The skip button's label. Default "skip intro ›". */
  skipLabel?: string;
  /** Co-op: it plays through on its own on every screen; no skip button, and clicks and keys don't move it on. */
  locked?: boolean;
  /** Play inside the game's picture box (the page keeps its title bar and panels) instead of full screen. */
  embedded?: boolean;
  /** The game's current verb cursor, so the cursor is the same from the first frame to play. */
  cursor?: string;
  /** Right-click: the game cycles its verb even during the cinematic. */
  onCycleVerb?: () => void;
  /** The running game, for scenes that show a room live (`feed`). Without it a feed scene is black. */
  engine?: AdventureEngine;
  /** setting.pixel_art: draw pictures and sprites nearest-neighbour (no smoothing) and particles on the game's grid. */
  pixelArt?: { width: number; height: number };
}

const W = 1920;
const H = 1080;
/** 960x720 authoring space → canvas pixels. */
const SX = W / 960;
const SY = H / 720;
const FADE_S = 0.7;
/** Seconds a `dissolve` cross-fades one scene into the next, unless the scene sets `transition_seconds`. */
export const DISSOLVE_S = 1.6;
/** The title card: a slow fade up out of black, a hold, a fade down. */
const TITLE_MS = 5000;
/** Default gains are introTimeline's SOUND_VOLUME, LOOP_VOLUME (scene.loop_volume overrides) and MUSIC_VOLUME (scene.music_volume).
 *  While a voice speaks: music drops to MUSIC_DUCK, loops to LOOP_DUCK (gently, so beds don't pump between lines). */
const MUSIC_DUCK = 0.4;
const LOOP_DUCK = 0.7;
const VOICE_VOLUME = 1.0;
/** The caption backing stays up between two lines of a scene whose pause is at most this many seconds, so a run of
 *  lines doesn't dim and lift the picture under them on every line (Halfmoon's polish round 6: the sea pumped bright
 *  and dark four times in 25 s). A longer pause, a scene's end or a card lets it fade. */
export const BAND_HOLD_GAP = 2.5;
/** Does the caption backing hold through to `next` (the scene's next line, if any)? */
export function bandHoldsTo(next?: { pause?: number; style?: string } | null): boolean {
  return !!next && next.style !== 'card' && (next.pause ?? 0.4) <= BAND_HOLD_GAP;
}

/** A playing clip and the volume it should sit at before ducking and fades. */
interface Track { file: string; audio: HTMLAudioElement; base: number; ducked: boolean; gain: number }

/** Ramp a track's own gain (0..1) to `to` over `ms`, then optionally stop it. */
function ramp(t: Track, to: number, ms: number, stop = false) {
  const from = t.gain; const t0 = performance.now();
  const id = window.setInterval(() => {
    const k = Math.min(1, (performance.now() - t0) / Math.max(1, ms));
    t.gain = from + (to - from) * k;
    if (k >= 1) { clearInterval(id); if (stop) { t.audio.pause(); t.audio.src = ''; } }
  }, 30);
}

type Phase = 'title' | 'scene' | 'out' | 'in' | 'done';

export function IntroCinematic({ scenes, adventureId, title, onComplete, onSkip, onMusicHandoff, skipLabel, locked, embedded, cursor, onCycleVerb, engine, pixelArt }: Props) {
  /** Canvas pixels per game pixel in a pixel-art game (0: a painted game, drawn smooth). */
  const grid = pixelArt?.width ? W / pixelArt.width : 0;
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const engineRef = useRef(engine);
  engineRef.current = engine;
  const images = useRef(new Map<string, HTMLImageElement>());
  const [sceneIndex, setSceneIndex] = useState(-1);
  const [lineIndex, setLineIndex] = useState(-1);
  const [lineVisible, setLineVisible] = useState(false);
  /** The caption backing held up between two lines of a scene (bandHoldsTo): only the words fade between them. */
  const [bandHeld, setBandHeld] = useState(false);
  const [phase, setPhase] = useState<Phase>('title');
  const sceneStart = useRef(performance.now());
  /** A dissolve: the outgoing scene's last frame, drawn over the incoming scene and fading away. */
  const ghost = useRef<{ canvas: HTMLCanvasElement; start: number; seconds: number } | null>(null);
  const fade = useRef<{ color: string; alpha: number; from: number; to: number; start: number; seconds: number; curve?: number }>({ color: '0,0,0', alpha: 1, from: 1, to: 0, start: performance.now(), seconds: FADE_S });
  const music = useRef<Track | null>(null);
  /** The current scene's sounds and loops (faded out when the scene ends, unless the next scene loops the same file). */
  const sceneTracks = useRef<Track[]>([]);
  const voice = useRef<HTMLAudioElement | null>(null);
  /** 0 = no voice, 1 = a voice is speaking; eased every frame and mapped to MUSIC_DUCK / LOOP_DUCK. */
  const duck = useRef(0);
  const cues = useRef<CueTimes>({ lines: [], end: null });
  // keyed by scene and sound: a draw frame still on the last scene after begin() must not replay its sounds
  const playedSounds = useRef(new Set<string>());
  const audioCtx = useRef<AudioContext | null>(null);
  const timers = useRef<number[]>([]);
  const lineDone = useRef(false);
  const lineToken = useRef(0);
  const finished = useRef(false);

  const url = useCallback((p: string) => resolveAsset(adventureId, p), [adventureId]);
  const later = (fn: () => void, ms: number) => { timers.current.push(window.setTimeout(fn, ms)); };
  const clearTimers = () => { timers.current.forEach(clearTimeout); timers.current = []; };

  /** Start a scene sound (one-shot or loop). Loops are ducked under voices; one-shots play as authored. */
  const playTrack = (snd: IntroSound) => {
    const a = new Audio(url(snd.file));
    a.loop = !!snd.loop;
    const t: Track = { file: snd.file, audio: a, base: snd.volume ?? (snd.loop ? LOOP_VOLUME : SOUND_VOLUME), ducked: !!snd.loop, gain: 1 };
    a.volume = t.base * (t.ducked ? 1 - (1 - LOOP_DUCK) * duck.current : 1);
    a.play().catch(() => {});
    if (!snd.loop) a.addEventListener('ended', () => { sceneTracks.current = sceneTracks.current.filter((x) => x !== t); });
    sceneTracks.current.push(t);
  };

  // Preload every picture the cinematic uses.
  useEffect(() => {
    const files = new Set<string>();
    for (const s of scenes) {
      if (s.background) files.add(s.background);
      for (const sp of s.sprites ?? []) { files.add(sp.file); for (const sz of sp.sizes ?? []) if (sz.file) files.add(sz.file); }
      for (const e of s.effects ?? []) if (e.type === 'backdrop') files.add(e.image);
    }
    for (const f of files) {
      const img = new Image();
      img.src = url(f);
      images.current.set(f, img);
    }
  }, [scenes, url]);

  const stopVoice = () => {
    if (voice.current) { voice.current.pause(); voice.current = null; }
  };

  const skipped = useRef(false);
  /** `cut`: the last shot is the picture play starts on, so hand over at once with no fade to black. */
  const finish = useCallback((cut = false) => {
    if (finished.current) return;
    finished.current = true;
    clearTimers();
    stopVoice();
    for (const t of sceneTracks.current) ramp(t, 0, 500, true);
    sceneTracks.current = [];
    if (music.current && onMusicHandoff) { onMusicHandoff(music.current.audio, music.current.file); music.current = null; }
    else if (music.current) { ramp(music.current, 0, 600, true); music.current = null; }
    setPhase('done');
    if (cut && !skipped.current) { onComplete(); return; }
    fade.current = { color: '0,0,0', alpha: fade.current.alpha, from: fade.current.alpha, to: 1, start: performance.now(), seconds: 0.6 };
    window.setTimeout(skipped.current && onSkip ? onSkip : onComplete, 650);
  }, [onComplete, onSkip, onMusicHandoff]);
  const skip = useCallback(() => { skipped.current = true; finish(); }, [finish]);

  // Title card, then the first scene.
  useEffect(() => {
    later(() => goTo(0, 'fade'), title ? TITLE_MS : 0);
    return () => {
      clearTimers(); stopVoice();
      for (const t of sceneTracks.current) t.audio.pause();
      music.current?.audio.pause();
      audioCtx.current?.close().catch(() => {});
    };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  /** Play a voice clip; radio lines go through a band-pass with crackle. Resolves with its duration (s) or null. */
  const playVoice = (line: IntroLine, onEnd: () => void): Promise<number | null> => new Promise((resolve) => {
    if (!line.voice) { resolve(null); return; }
    const a = new Audio(url(line.voice));
    a.volume = typeof line.volume === 'number' ? Math.max(0, Math.min(1, line.volume)) : VOICE_VOLUME;
    voice.current = a;
    let settled = false;
    const done = (v: number | null) => { if (!settled) { settled = true; resolve(v); } };
    a.addEventListener('loadedmetadata', () => done(Number.isFinite(a.duration) ? a.duration : null));
    a.addEventListener('error', () => done(null));
    a.addEventListener('ended', () => { if (voice.current === a) onEnd(); });
    if (line.style === 'radio') {
      try {
        const ctx = audioCtx.current ?? (audioCtx.current = trackAudioContext(new AudioContext()));
        const src = ctx.createMediaElementSource(a);
        const hp = ctx.createBiquadFilter(); hp.type = 'highpass'; hp.frequency.value = 350;
        const lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 3200;
        const drive = ctx.createWaveShaper();
        const curve = new Float32Array(256);
        for (let i = 0; i < 256; i++) { const x = i / 128 - 1; curve[i] = Math.tanh(x * 3); }
        drive.curve = curve;
        const gain = ctx.createGain();
        src.connect(hp).connect(lp).connect(drive).connect(gain).connect(ctx.destination);
        const amount = line.static ?? 0.3;
        // Crackle: filtered noise under the voice, and dropouts when the signal is bad.
        const len = ctx.sampleRate * 2;
        const buf = ctx.createBuffer(1, len, ctx.sampleRate);
        const d = buf.getChannelData(0);
        for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * (Math.random() < 0.02 ? 1 : 0.25);
        const noise = ctx.createBufferSource(); noise.buffer = buf; noise.loop = true;
        const nf = ctx.createBiquadFilter(); nf.type = 'bandpass'; nf.frequency.value = 2200;
        const ng = ctx.createGain(); ng.gain.value = 0.015 + amount * 0.06;
        noise.connect(nf).connect(ng).connect(ctx.destination);
        noise.start();
        a.addEventListener('ended', () => noise.stop());
        a.addEventListener('pause', () => { try { noise.stop(); } catch { /* already stopped */ } });
        // a bad signal drops out briefly now and then, never long enough to lose a word
        if (amount > 0.45) {
          const id = window.setInterval(() => {
            if (a.paused) { clearInterval(id); return; }
            gain.gain.setTargetAtTime(Math.random() < amount * 0.12 ? 0.3 : 1, ctx.currentTime, 0.03);
          }, 260);
        }
        ctx.resume().catch(() => {});
      } catch { /* no Web Audio: play it clean */ }
    } else if (isSpoken(line.text, line.spoken)) {
      // the player saying it out loud: sprites with a `mouth` open it with his voice
      let read: () => number;
      try {
        const ctx = audioCtx.current ?? (audioCtx.current = trackAudioContext(new AudioContext()));
        const src = ctx.createMediaElementSource(a);
        src.connect(ctx.destination);
        read = tapLevel(ctx, src);
        ctx.resume().catch(() => {});
      } catch { read = flapLevel(); }
      startMouth(a, read);
    }
    a.play().catch(() => done(null));
  });

  const showLine = (si: number, li: number) => {
    const scene = scenes[si];
    const line = scene?.lines?.[li];
    if (!line) { endScene(si); return; }
    stopVoice();
    const token = ++lineToken.current;
    lineDone.current = false;
    cues.current.lines[li] = (performance.now() - sceneStart.current) / 1000;
    setLineIndex(li);
    setLineVisible(true);
    setBandHeld(false);
    // Each line ends exactly once: by its clip's 'ended', or by the safety timer if the clip never reports.
    // The token stops a late timer from a finished line ending (and re-starting) the line after it.
    const next = () => {
      if (token !== lineToken.current || lineDone.current) return;
      lineDone.current = true;
      setLineVisible(false);
      const nextLine = scene.lines?.[li + 1];
      setBandHeld(bandHoldsTo(nextLine));
      later(() => showLine(si, li + 1), ((nextLine?.pause ?? 0.4) * 1000));
    };
    playVoice(line, next).then((secs) => {
      if (finished.current) return;
      // Without a clip, time the line by its length; with one, 'ended' advances it (this is a safety net).
      later(next, lineSeconds(line, secs) * 1000 + (secs ? 1500 : 0));
    });
  };

  const endScene = (si: number) => {
    const scene = scenes[si];
    const elapsed = (performance.now() - sceneStart.current) / 1000;
    if (cues.current.end == null) cues.current.end = elapsed;
    const wait = Math.max(scene.tail ?? 1, (scene.hold ?? 0) - elapsed);
    later(() => goTo(si + 1, scene.transition ?? 'fade'), wait * 1000);
  };

  const goTo = (si: number, transition: 'fade' | 'cut' | 'flash' | 'dissolve') => {
    if (finished.current) return;
    if (si >= scenes.length) { finish(scenes[scenes.length - 1]?.transition === 'cut'); return; }
    const begin = () => {
      stopVoice();
      const scene = scenes[si];
      sceneStart.current = performance.now();
      cues.current = { lines: [], end: null };
      // forget only this scene's sounds: the last scene's stay played, so a draw frame still on it can't replay them
      playedSounds.current.forEach((k) => { if (k.startsWith(`${si}:`)) playedSounds.current.delete(k); });
      setSceneIndex(si);
      setLineIndex(-1);
      setLineVisible(false);
      setBandHeld(false);
      setPhase('scene');
      // Music: crossfade on a new file, fade out on null, carry on when omitted or the same.
      if (scene.music === null) { if (music.current) { ramp(music.current, 0, 1500, true); music.current = null; } }
      else if (scene.music && music.current?.file !== scene.music) {
        if (music.current) ramp(music.current, 0, 1500, true);
        const m = new Audio(url(scene.music)); m.loop = scene.music_loop !== false;
        const t: Track = { file: scene.music, audio: m, base: scene.music_volume ?? MUSIC_VOLUME, ducked: true, gain: 0 };
        m.volume = 0; m.play().catch(() => {});
        ramp(t, 1, 1500);
        music.current = t;
      } else if (music.current && scene.music_volume != null) music.current.base = scene.music_volume;
      // The previous scene's sounds fade out, except a loop this scene loops too (it just carries on).
      const keep = scene.loop;
      const carried: Track[] = [];
      for (const t of sceneTracks.current) {
        if (keep && t.file === keep && t.audio.loop) { t.base = sceneLoopVolume(scene); carried.push(t); }
        else ramp(t, 0, 700, true);
      }
      sceneTracks.current = carried;
      if (scene.loop && !carried.length) playTrack({ file: scene.loop, loop: true, volume: sceneLoopVolume(scene) });
      if (scene.sound) playTrack({ file: scene.sound, volume: SOUND_VOLUME });
      const color = transition === 'flash' ? '255,255,255' : '0,0,0';
      // a flash decays fast at first (ease-out), so the white never sits as a flat grey over a dark scene
      const blend = transition === 'cut' || transition === 'dissolve';
      fade.current = { color, alpha: blend ? 0 : 1, from: blend ? 0 : 1, to: 0, curve: transition === 'flash' ? 3 : 1,
        start: performance.now(), seconds: scene.fade_in ?? (si === 0 ? 3.5 : transition === 'flash' ? 1.0 : FADE_S) };
      later(() => showLine(si, 0), ((scene.lines?.[0]?.pause ?? 0.8) * 1000));
    };
    if (transition === 'cut' || si === 0) { begin(); return; }
    if (transition === 'dissolve') {
      // keep the outgoing frame and fade it off the incoming scene, which starts at once (no black between)
      const src = canvasRef.current;
      if (src) {
        const c = document.createElement('canvas'); c.width = src.width; c.height = src.height;
        c.getContext('2d')?.drawImage(src, 0, 0);
        ghost.current = { canvas: c, start: performance.now(), seconds: Math.max(0.05, scenes[si - 1]?.transition_seconds ?? DISSOLVE_S) };
      }
      begin();
      return;
    }
    const color = transition === 'flash' ? '255,255,255' : '0,0,0';
    setPhase('out');
    fade.current = { color, alpha: 0, from: 0, to: 1, start: performance.now(), seconds: transition === 'flash' ? 0.18 : FADE_S };
    later(begin, (transition === 'flash' ? 0.2 : FADE_S) * 1000);
  };

  /** Next line now (click / Space / Enter). */
  const advance = useCallback(() => {
    if (phase !== 'scene' || lineIndex < 0 || lineDone.current) return;
    stopVoice();
    clearTimers();
    lineToken.current++;
    lineDone.current = true;
    setLineVisible(false);
    const scene = scenes[sceneIndex];
    setBandHeld(bandHoldsTo(scene.lines?.[lineIndex + 1]));
    if (lineIndex + 1 < (scene.lines?.length ?? 0)) later(() => showLine(sceneIndex, lineIndex + 1), 250);
    else goTo(sceneIndex + 1, scene.transition ?? 'fade');
  }, [phase, lineIndex, sceneIndex, scenes]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (locked) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') skip();
      else if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); advance(); }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [advance, skip, locked]);

  // The render loop.
  useEffect(() => {
    let raf = 0;
    const draw = (now: number) => {
      const canvas = canvasRef.current;
      const ctx = canvas?.getContext('2d');
      if (ctx) {
        ctx.setTransform(1, 0, 0, 1, 0, 0);
        const scene = scenes[sceneIndex];
        // a live feed scene shows the room under the canvas: clear it instead of painting black
        if (scene?.feed && engineRef.current && phase === 'scene') ctx.clearRect(0, 0, W, H);
        else { ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H); }
        const t = (now - sceneStart.current) / 1000;
        // mixer: ease the duck toward its target, apply it to music and loops
        const speaking = voice.current && !voice.current.paused ? 1 : 0;
        // dip quickly when a voice starts, recover slowly after it ends
        duck.current += (speaking - duck.current) * (speaking ? 0.12 : 0.025);
        const mix = (tr: Track, depth: number) => {
          const d = tr.ducked ? 1 - (1 - depth) * duck.current : 1;
          tr.audio.volume = Math.max(0, Math.min(1, tr.base * tr.gain * d));
        };
        if (music.current) mix(music.current, MUSIC_DUCK);
        sceneTracks.current.forEach((tr) => mix(tr, LOOP_DUCK));
        // cue-placed sounds
        if (scene && phase === 'scene') (scene.sounds ?? []).forEach((snd, i) => {
          const key = `${sceneIndex}:${i}`;
          if (playedSounds.current.has(key)) return;
          const at = cueSeconds(snd.cue, cues.current);
          if (at != null && t >= at + (snd.delay ?? 0)) { playedSounds.current.add(key); playTrack(snd); }
        });
        if (scene && phase !== 'title') drawScene(ctx, scene, t, images.current, cues.current, grid);
        const gh = ghost.current;
        if (gh) {
          const gk = dissolveAlpha((now - gh.start) / 1000, gh.seconds);
          if (gk <= 0) ghost.current = null;
          else { ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = gk; ctx.drawImage(gh.canvas, 0, 0); ctx.globalAlpha = 1; }
        }
        const f = fade.current;
        const k = Math.min(1, (now - f.start) / 1000 / f.seconds);
        f.alpha = f.from + (f.to - f.from) * (f.curve && f.curve !== 1 ? 1 - Math.pow(1 - k, f.curve) : k);
        if (f.alpha > 0.001) {
          ctx.setTransform(1, 0, 0, 1, 0, 0);
          ctx.fillStyle = `rgba(${f.color},${f.alpha})`;
          ctx.fillRect(0, 0, W, H);
        }
      }
      raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [scenes, sceneIndex, phase]);

  const scene = scenes[sceneIndex];
  const line = scene?.lines?.[lineIndex];
  const card = (!scene?.background && !scene?.feed) || line?.style === 'card';

  return (
    <div data-intro-cinematic style={{ ...(embedded ? styles.overlayEmbedded : styles.overlay), ...(cursor ? { cursor } : {}) }}
      onClick={(e) => { if (!locked && !(e.target as HTMLElement).closest('[data-skip-intro]')) advance(); }}
      onContextMenu={(e) => { e.preventDefault(); onCycleVerb?.(); }}>
      <div style={embedded ? styles.stageEmbedded : styles.stage}>
        {phase === 'scene' && scene?.feed && engine && <CutsceneFeedEl engine={engine} feed={scene.feed} />}
        <canvas ref={canvasRef} width={W} height={H} style={{ ...styles.canvas, position: 'relative', ...(grid ? { imageRendering: 'pixelated' } : null) }} data-pixel-art={grid ? 'on' : undefined} />
        {phase === 'title' && title && <div style={styles.title}>{title}</div>}
        {/* a title card scene lands at full strength with its blast (a quick rise), holds for the scene and fades at its end */}
        {phase === 'scene' && scene?.title_card && <div key={`title-${sceneIndex}`} data-title-card style={{ ...styles.title, ...styles.titleCard,
          animation: `intro-title-card ${(scene.hold ?? 4) + (scene.tail ?? 0)}s ease-out both` }}>{scene.title_card}</div>}
        {line && (
          <div data-intro-line style={{
            ...(card ? styles.card : styles.band),
            // the backing holds between a scene's lines (bandHeld): only the words fade, so the picture under it
            // doesn't dim and lift on every line
            opacity: lineVisible || (bandHeld && !card) ? 1 : 0,
            // the dark band comes up first and goes last, so its first and last frames are never bare words over a
            // bright painting (the Marguerite's round 20: the line faded in over the reef's sand ahead of its backing)
            // (a scene's first line mounts already visible, so the same order is kept on mount by `backwards` animations,
            // which hand back to the inline opacity once they end)
            ...(card ? null : { transition: lineVisible || bandHeld ? 'opacity 0.3s ease' : 'opacity 0.45s ease 0.2s',
              animation: 'intro-band-in 0.3s ease backwards' }),
          }}>
            <div style={{ ...(line.style === 'radio' ? styles.radio : card ? styles.cardText : styles.narration),
              ...(card ? null : { opacity: lineVisible ? 1 : 0,
                transition: lineVisible ? 'opacity 0.45s ease 0.3s' : 'opacity 0.35s ease',
                animation: 'intro-text-in 0.75s ease backwards' }) }}>
              {line.style === 'radio' && <span style={styles.radioTag}>RADIO</span>}
              {line.text.split('\n').map((t, i) => <div key={i}>{t}</div>)}
            </div>
          </div>
        )}
      </div>
      {phase !== 'done' && !locked && (
        <button data-skip-intro style={embedded ? { ...styles.skip, position: 'absolute', right: '10px', top: '44px', bottom: 'auto' } : styles.skip} onClick={skip}>{skipLabel ?? 'skip intro ›'}</button>
      )}
    </div>
  );
}

// ── drawing ───────────────────────────────────────────────────────────────

function drawScene(ctx: CanvasRenderingContext2D, scene: IntroScene, t: number, images: Map<string, HTMLImageElement>, cueTimes: CueTimes, grid = 0) {
  const smooth = !grid;   // pixel art: nearest-neighbour, every picture on its own pixel grid
  /** Seconds since this thing's cue, or null if the cue hasn't happened. */
  const since = (cue?: string) => { const c = cueSeconds(cue, cueTimes); return c == null ? null : t - c; };
  let shakeX = 0, shakeY = 0, shakeMax = 0;
  for (const e of scene.effects ?? []) {
    const et = since(e.cue);
    if (e.type === 'shake' && et != null && et >= (e.delay ?? 0) && et < (e.until ?? Infinity)) {
      shakeX += (Math.random() * 2 - 1) * e.amount * SX;
      shakeY += (Math.random() * 2 - 1) * e.amount * SY;
      shakeMax += e.amount;
    }
  }
  // the camera never shows past the painting's edges, shake included
  const cam = coverCamera(cameraAt(scene.camera, t), shakeMax);
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.translate(W / 2 + shakeX, H / 2 + shakeY);
  ctx.scale(cam.zoom, cam.zoom);
  ctx.translate(-W / 2 - cam.x * SX, -H / 2 - cam.y * SY);

  const bg = scene.background ? images.get(scene.background) : undefined;
  if (bg?.complete && bg.naturalWidth) {
    // cover-fit, like room backgrounds
    const s = Math.max(W / bg.naturalWidth, H / bg.naturalHeight);
    const dw = bg.naturalWidth * s, dh = bg.naturalHeight * s;
    ctx.imageSmoothingEnabled = smooth;
    ctx.drawImage(bg, (W - dw) / 2, (H - dh) / 2, dw, dh);
  }
  // backdrop: a second painting cross-faded over the background
  for (const e of scene.effects ?? []) {
    if (e.type !== 'backdrop') continue;
    const et = since(e.cue);
    const img = images.get(e.image);
    if (et == null || !img?.complete || !img.naturalWidth) continue;
    const k = Math.min(1, Math.max(0, (et - (e.delay ?? 0)) / Math.max(0.001, e.seconds)));
    const a = (e.from ?? 0) + ((e.to ?? 1) - (e.from ?? 0)) * k;
    if (a <= 0) continue;
    const s = Math.max(W / img.naturalWidth, H / img.naturalHeight);
    ctx.globalAlpha = a;
    ctx.imageSmoothingEnabled = smooth;
    ctx.drawImage(img, (W - img.naturalWidth * s) / 2, (H - img.naturalHeight * s) / 2, img.naturalWidth * s, img.naturalHeight * s);
    ctx.globalAlpha = 1;
  }

  (scene.effects ?? []).forEach((e, k) => { const et = since(e.cue); if ((e.type === 'shade' || e.type === 'stars_out') && et != null) drawEffect(ctx, e, et, k, grid); });  // behind the sprites
  (scene.effects ?? []).forEach((e, k) => { const et = since(e.cue); if (isEmitter(e) && et != null) drawEmitter(ctx, e, et, k, grid, 'back'); });

  // where every sprite is this frame (ropes attach to them)
  const states = (scene.sprites ?? []).map((sp) => {
    const st0 = since(sp.cue);
    if (st0 == null) return null;
    const st = spriteAt(sp, st0);
    const gone = since(sp.until_cue ?? undefined);
    if (sp.until_cue && gone != null) st.opacity *= Math.max(0, 1 - gone / Math.max(0.01, sp.fade ?? 0.4));
    return st;
  });

  for (const e of scene.effects ?? []) {
    if (e.type !== 'rope') continue;
    const et = since(e.cue);
    if (et == null || et < (e.delay ?? 0) || et >= (e.until ?? Infinity)) continue;
    let to = e.to;
    let alpha = 1;
    if (e.to_sprite != null) {
      const st = states[e.to_sprite];
      if (!st || !st.visible) continue;
      const [ox, oy] = e.offset ?? [0, 0];
      to = [st.x + ox * st.scale, st.y + oy * st.scale];
      alpha = st.opacity;
    }
    if (!to) continue;
    const [x1, y1] = [e.from[0] * SX, e.from[1] * SY];
    const [x2, y2] = [to[0] * SX, to[1] * SY];
    const sag = (e.sag ?? 40) * SY;
    const [r, g, b] = e.color ?? [230, 120, 40];
    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.lineCap = 'round';
    ctx.lineWidth = (e.width ?? 3) * SX + 2;
    ctx.strokeStyle = 'rgba(20,12,8,0.9)';
    const path = () => { ctx.beginPath(); ctx.moveTo(x1, y1); ctx.quadraticCurveTo((x1 + x2) / 2, Math.max(y1, y2) + sag, x2, y2); };
    path(); ctx.stroke();
    ctx.lineWidth = (e.width ?? 3) * SX;
    ctx.strokeStyle = `rgb(${r},${g},${b})`;
    path(); ctx.stroke();
    ctx.restore();
  }

  for (let i = 0; i < (scene.sprites ?? []).length; i++) {
    const sp = scene.sprites![i];
    const st = states[i];
    if (!st) continue;
    // `size` with `sizes`: the drawn sheet nearest the size (pixel art: exactly as drawn), as a sprite set's sizes
    const sh = sp.sizes?.length
      ? pickSize({ file: sp.file, frame_width: sp.frame_width, frame_height: sp.frame_height, scale: st.scale, sizes: sp.sizes }, st.size, !!grid)
      : { file: sp.file, frame_width: sp.frame_width, frame_height: sp.frame_height, scale: st.scale * st.size, index: 0, size: 1 };
    const img = images.get(sh.file);
    if (!st.visible || st.opacity <= 0 || !img?.complete || !img.naturalWidth) continue;
    const dw = sh.frame_width * sh.scale * 2;
    const dh = sh.frame_height * sh.scale * 2;
    ctx.save();
    ctx.globalAlpha = st.opacity;
    if (sp.filter) ctx.filter = sp.filter;
    ctx.imageSmoothingEnabled = smooth;
    ctx.imageSmoothingQuality = 'high';
    // rotate about the sprite's centre; (x, y) is its feet
    ctx.translate(st.x * SX, st.y * SY - dh / 2);
    if (st.rotation) ctx.rotate((st.rotation * Math.PI) / 180);
    if (sp.flip) ctx.scale(-1, 1);
    ctx.drawImage(img, st.column * sh.frame_width, (sp.row ?? 0) * sh.frame_height, sh.frame_width, sh.frame_height,
      -dw / 2, -dh / 2, dw, dh);
    // the player's mouth opens with his spoken lines (the same transform, so it follows flips and rotation); its
    // points belong to the sheet's own size
    const open = sp.mouth && sh.index === 0 ? talkSignal.get() : null;
    if (sp.mouth && open) {
      const m = mouthShape(sp.mouth, st.column, open), k = dw / sp.frame_width;
      ctx.filter = 'none';
      ctx.fillStyle = sp.mouth.color ?? MOUTH_COLOR;
      ctx.beginPath();
      ctx.ellipse(-dw / 2 + m.x * k, -dh / 2 + (m.y + m.h * 0.2) * k, (m.w / 2) * k, (m.h / 2) * k, 0, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  for (const light of scene.ambient_lighting?.lights ?? []) drawLight(ctx, light, t);
  (scene.effects ?? []).forEach((e, k) => {
    const et = since(e.cue);
    if (et == null) return;
    if (isEmitter(e)) drawEmitter(ctx, e, et, k, grid, 'front');
    else if (e.type !== 'shade' && e.type !== 'stars_out' && e.type !== 'backdrop' && e.type !== 'shake' && e.type !== 'rope') drawEffect(ctx, e, et, k, grid);
  });
}

function drawLight(ctx: CanvasRenderingContext2D, light: LightSource, t: number) {
  const phase = light.phase ?? 0;
  const pulse = (Math.sin(t * light.pulse_speed * Math.PI * 2 + phase) + 0.3 * Math.sin(t * light.pulse_speed * 1.7 * Math.PI * 2 + phase + 1.3)) / 1.3;
  const alpha = Math.max(0, light.alpha + light.alpha * light.pulse_amount * pulse);
  const radius = light.radius * W * (1 + pulse * 0.08);
  const cx = light.x * W, cy = light.y * H;
  const [r, g, b] = light.color;
  const grad = ctx.createRadialGradient(cx, cy, 0, cx, cy, radius);
  grad.addColorStop(0, `rgba(${r},${g},${b},${alpha})`);
  grad.addColorStop(0.4, `rgba(${r},${g},${b},${alpha * 0.5})`);
  grad.addColorStop(1, `rgba(${r},${g},${b},0)`);
  ctx.fillStyle = grad;
  ctx.fillRect(cx - radius, cy - radius, radius * 2, radius * 2);
}

/** An intro particles effect's ramp at `local` seconds after its delay (`t`: seconds into the scene, or after its cue):
 *  `fade` (0..1: up from `fade_in`, down to 0 at `until` over the `fade_out` seconds before it) and when particle n
 *  is born (`grow`: spread evenly over the grow seconds; null while unborn; without grow, all at once). */
export function particleRamp(e: { count: number; fade_in?: number; grow?: number; until?: number; fade_out?: number },
  local: number, t = local): { fade: number; born: (n: number) => number | null } {
  let fade = e.fade_in && e.fade_in > 0 ? Math.max(0, Math.min(1, local / e.fade_in)) : 1;
  if (e.until != null) {
    const left = e.until - t;
    fade *= e.fade_out && e.fade_out > 0 ? Math.max(0, Math.min(1, left / e.fade_out)) : left > 0 ? 1 : 0;
  }
  const grow = e.grow && e.grow > 0 ? e.grow : 0;
  return { fade, born: (n) => {
    if (!grow) return -Infinity;
    const at = (n / Math.max(1, e.count)) * grow;
    return local >= at ? at : null;
  } };
}

/** An intro particles effect written as a room emitter (`kind`, IntroEmitter). */
export const isEmitter = (e: IntroEffect): e is IntroEmitter => e.type === 'particles' && typeof (e as IntroEmitter).kind === 'string';

/** Each emitter effect's particle system, stepped to the scene's clock: built on first draw, rebuilt if the clock goes
 *  back (a replay), stepped in slices of at most 1/15 s so a dropped frame doesn't clump the particles. */
const emitterRuns = new WeakMap<IntroEmitter, { sys: ParticleSystem; at: number }>();

export function emitterParticles(e: IntroEmitter, local: number, k: number, layer: 'back' | 'front') {
  let run = emitterRuns.get(e);
  if (!run || local < run.at) {
    const { type: _t, delay: _d, cue: _c, when: _w, anchor: _a, ...rest } = e;
    const resolved = resolveEmitter(rest, (hashSeed('intro') + Math.imul(k + 1, 0x9e3779b1)) >>> 0);
    run = { sys: new ParticleSystem([resolved]), at: 0 };
    emitterRuns.set(e, run);
  }
  while (run.at < local) {
    const dt = Math.min(1 / 15, local - run.at);
    run.sys.step(dt, [true]);
    run.at += dt;
  }
  return run.sys.particles(layer);
}

function drawEmitter(ctx: CanvasRenderingContext2D, e: IntroEmitter, t: number, k: number, grid: number, layer: 'back' | 'front') {
  if ((e.layer === 'front' ? 'front' : 'back') !== layer) return;
  const local = t - (e.delay ?? 0);
  if (local < 0) return;
  const ps = emitterParticles(e, local, k, layer);
  ctx.save();
  if (grid) { ctx.scale(grid, grid); drawPixel(ctx, ps, W / grid / 960); }
  else { ctx.scale(W / 1920, H / 1080); drawPainted(ctx, ps); }
  ctx.restore();
}

function drawEffect(ctx: CanvasRenderingContext2D, e: IntroEffect, t: number, k: number, grid = 0) {
  const local = t - (e.delay ?? 0);
  if (local < 0) return;
  if (e.type === 'shade') {
    const a = e.from + (e.to - e.from) * Math.min(1, local / Math.max(0.001, e.seconds));
    const [x, y, w, h] = e.area ?? [0, 0, 960, 720];
    const [r, g, b] = e.color ?? [0, 0, 0];
    const X = x * SX, Y = y * SY, Wd = w * SX, Hd = h * SY;
    if (e.direction === 'down' || e.direction === 'up') {
      const grad = ctx.createLinearGradient(0, Y, 0, Y + Hd);
      const top = e.direction === 'down' ? a : 0, bottom = e.direction === 'down' ? 0 : a;
      grad.addColorStop(0, `rgba(${r},${g},${b},${top})`);
      grad.addColorStop(0.55, `rgba(${r},${g},${b},${(top + bottom) / 2 + a * 0.25})`);
      grad.addColorStop(1, `rgba(${r},${g},${b},${bottom})`);
      ctx.fillStyle = grad;
    } else ctx.fillStyle = `rgba(${r},${g},${b},${a})`;
    ctx.fillRect(X, Y, Wd, Hd);
    return;
  }
  if (e.type === 'stars_out') {
    const [x, y, w, h] = e.area;
    const [r, g, b] = e.color ?? [255, 255, 255];
    for (let n = 0; n < e.count; n++) {
      const rx = hash01(k, n, 1), ry = hash01(k, n, 2), rs = hash01(k, n, 3);
      // each star dies when the front reaches it (with a little jitter), flaring briefly first
      const along = e.from === 'left' ? rx : e.from === 'top' ? ry : 1 - rx;
      const dies = e.seconds * Math.min(1, Math.max(0, along * 0.85 + rs * 0.15));
      const left = dies - local;
      if (left < -0.35) continue;
      let alpha = 0.55 + 0.45 * Math.sin(local * (1.5 + rs * 3) + n);
      if (left < 0) alpha *= Math.max(0, 1 + left / 0.35);
      else if (left < 0.3) alpha = Math.min(1, alpha + (0.3 - left) * 2);
      const s = (e.size ?? 2.5) * SX * (0.6 + rs * 0.9) * (left < 0.3 && left > 0 ? 1.6 : 1);
      ctx.fillStyle = `rgba(${r},${g},${b},${Math.max(0, alpha)})`;
      ctx.fillRect((x + rx * w) * SX - s / 2, (y + ry * h) * SY - s / 2, s, s);
    }
    return;
  }
  if (e.type === 'particles' && !isEmitter(e)) {
    const [x, y, w, h] = e.area;
    const [r, g, b] = e.color;
    const size = (e.size ?? 3) * SX;
    const speed = e.speed ?? 30;
    const ramp = particleRamp(e, local, t);
    if (ramp.fade <= 0) return;
    for (let n = 0; n < e.count; n++) {
      const rx = hash01(k, n, 1), ry = hash01(k, n, 2), rs = hash01(k, n, 3);
      // grow: particle n is born at its share of the grow seconds, and starts from the emitter (a rise from the
      // area's bottom, a fall from its top) instead of already spread over the area
      const born = ramp.born(n);
      if (born == null) continue;
      const age = local - born;
      let px = x + rx * w, py = y + ry * h, alpha = (e.alpha ?? 0.8) * ramp.fade * Math.min(1, age / 0.4);
      const sp = speed * (0.5 + rs);
      if (e.motion === 'rise' || e.motion === 'fall') {
        const travel = e.grow ? (sp * age) % h : ((ry * h + sp * local) % h);
        py = e.motion === 'rise' ? y + h - travel : y + travel;
        px += Math.sin(local * (0.8 + rs) + n) * 4;
        const edge = Math.min(e.grow && sp * age < h ? h : travel, h - travel) / (h * 0.15);
        alpha *= Math.min(1, edge);
      } else if (e.motion === 'drift') {
        const ang = rs * Math.PI * 2;
        px = x + ((rx * w + Math.cos(ang) * sp * local) % w + w) % w;
        py = y + ((ry * h + Math.sin(ang) * sp * local) % h + h) % h;
      } else {
        alpha *= 0.5 + 0.5 * Math.sin(local * (1 + rs * 3) + n);
      }
      if (grid) {
        // whole game pixels on the game's grid, opacity in four steps (as view.particles draws pixel art)
        const s = Math.max(1, Math.round((size * (0.6 + rs * 0.8)) / grid)) * grid;
        const a = Math.round(Math.max(0, Math.min(1, alpha)) * 4) / 4;
        if (a <= 0) continue;
        ctx.fillStyle = `rgba(${r},${g},${b},${a})`;
        ctx.fillRect(Math.round((px * SX - s / 2) / grid) * grid, Math.round((py * SY - s / 2) / grid) * grid, s, s);
        continue;
      }
      ctx.fillStyle = `rgba(${r},${g},${b},${Math.max(0, alpha)})`;
      const s = size * (0.6 + rs * 0.8);
      ctx.fillRect(px * SX - s / 2, py * SY - s / 2, s, s);
    }
    return;
  }
  if (e.type === 'sweep') {
    const [x, y, w, h] = e.area;
    const [r, g, b] = e.color;
    const p = (local % e.period) / e.period;
    const pos = p < 0.5 ? p * 2 : 2 - p * 2;
    const cy = (y + pos * h) * SY;
    const band = 18 * SY;
    const a = e.alpha ?? 0.6;
    const grad = ctx.createLinearGradient(0, cy - band, 0, cy + band);
    grad.addColorStop(0, `rgba(${r},${g},${b},0)`);
    grad.addColorStop(0.5, `rgba(${r},${g},${b},${a})`);
    grad.addColorStop(1, `rgba(${r},${g},${b},0)`);
    ctx.fillStyle = grad;
    ctx.fillRect(x * SX, cy - band, w * SX, band * 2);
    ctx.fillStyle = `rgba(${r},${g},${b},${a * 0.12})`;
    ctx.fillRect(x * SX, y * SY, w * SX, h * SY);
    return;
  }
  if (e.type === 'sparks') {
    if (e.until != null && t >= e.until) return;
    const burst = Math.floor(local / e.every);
    const bt = local - burst * e.every;
    if (bt > 0.45) return;
    const [r, g, b] = e.color ?? [255, 230, 140];
    for (let n = 0; n < 10; n++) {
      const ang = hash01(burst, n, 4) * Math.PI * 2;
      const v = 60 + hash01(burst, n, 5) * 90;
      const px = (e.at[0] + Math.cos(ang) * v * bt) * SX;
      const py = (e.at[1] + Math.sin(ang) * v * bt + 40 * bt * bt) * SY;
      ctx.fillStyle = `rgba(${r},${g},${b},${1 - bt / 0.45})`;
      ctx.fillRect(px - 3, py - 3, 6, 6);
    }
  }
}

const styles: Record<string, CSSProperties> = {
  overlay: {
    position: 'fixed', inset: 0, background: '#000', zIndex: 2000, display: 'flex',
    alignItems: 'center', justifyContent: 'center', userSelect: 'none', cursor: 'pointer',
  },
  stage: { position: 'relative', width: 'min(100vw, calc(100vh * 16 / 9))', aspectRatio: '16 / 9' },
  overlayEmbedded: { position: 'absolute', inset: 0, background: '#000', zIndex: 60, userSelect: 'none', cursor: 'pointer', overflow: 'hidden' },
  stageEmbedded: { position: 'relative', width: '100%', height: '100%' },
  canvas: { width: '100%', height: '100%', display: 'block' },
  title: {
    position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center',
    fontFamily: 'Georgia, serif', fontSize: 'clamp(22px, 4vw, 44px)', letterSpacing: '6px', color: '#c0a030',
    textTransform: 'uppercase', textShadow: '0 0 24px rgba(192,160,48,0.35)', animation: `intro-title ${TITLE_MS}ms ease-in-out both`,
  },
  titleCard: {
    color: '#f2cf5c', fontSize: 'clamp(28px, 5.4vw, 64px)',
    textShadow: '0 0 18px rgba(255,210,90,0.75), 0 0 54px rgba(255,170,40,0.45), 0 2px 0 #3a2a08',
  },
  band: {
    position: 'absolute', left: 0, right: 0, bottom: 0, padding: '5% 8% 3.5%',
    // round 19 (the Marguerite's polish lead: gold words over the reef's bright sand and coral read faintly): the
    // backing holds darker further up under the words, and the words carry a dark outline (styles.narration)
    background: 'linear-gradient(to top, rgba(0,0,0,0.88), rgba(0,0,0,0.74) 58%, rgba(0,0,0,0))',
    transition: 'opacity 0.5s ease', textAlign: 'center', pointerEvents: 'none',
  },
  card: {
    position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center',
    padding: '0 12%', transition: 'opacity 0.8s ease', textAlign: 'center', pointerEvents: 'none',
  },
  narration: {
    // a landscape phone (under 560 px tall) reads it at 7vh, up to 27px of the stage, which the stage's own scale
    // (0.72 at 844x390) shows at about 19.5px on screen, not 11.6 (Follow the Water's first-room panel round 3);
    // `(560px - 100vh) * 100` is negative on any taller screen, so the desktop size is the clamp alone, as before
    fontFamily: 'Georgia, serif', fontSize: 'max(clamp(13px, 1.9vw, 22px), min(7vh, 27px, calc((560px - 100vh) * 100)))', lineHeight: 1.6, color: '#e2cf96',
    textShadow: '0 0 2px #000, 0 1px 2px #000, 0 2px 6px rgba(0,0,0,0.9)', maxWidth: '900px', margin: '0 auto',
    // a two-line caption broken into even lines, never a word or two left alone on the last (Halfmoon polish round 7:
    // "Board about it." on its own row under a full one); the words are the recording's, so only the break moves
    textWrap: 'balance',
  },
  cardText: {
    fontFamily: 'Georgia, serif', fontSize: 'clamp(15px, 2.4vw, 28px)', lineHeight: 1.9, color: '#c9b47a',
  },
  radio: {
    fontFamily: '"Courier New", monospace', fontStyle: 'italic', fontSize: 'clamp(12px, 1.7vw, 19px)',
    lineHeight: 1.6, color: '#9fe3d6', textShadow: '0 0 6px rgba(80,220,200,0.4), 0 2px 3px #000',
    maxWidth: '860px', margin: '0 auto', textWrap: 'balance',
  },
  radioTag: {
    display: 'inline-block', fontStyle: 'normal', fontSize: '0.65em', letterSpacing: '2px', padding: '1px 6px',
    border: '1px solid rgba(159,227,214,0.6)', borderRadius: '3px', marginBottom: '4px', opacity: 0.8,
  },
  skip: {
    // the menu's gold on dark glass: readable over any painting
    position: 'fixed', right: '16px', bottom: '14px', background: 'rgba(12,10,8,0.62)', border: '1px solid rgba(232,200,120,0.55)',
    color: '#f0d58a', fontFamily: 'monospace', fontSize: '13px', letterSpacing: '1px', padding: '7px 14px',
    borderRadius: '6px', cursor: 'pointer', zIndex: 2001, backdropFilter: 'blur(6px)', textShadow: '0 1px 2px #000',
  },
};

if (typeof document !== 'undefined' && !document.getElementById('intro-cinematic-kf')) {
  const el = document.createElement('style');
  el.id = 'intro-cinematic-kf';
  el.textContent = '@keyframes intro-title { 0% { opacity: 0 } 12% { opacity: 0 } 50% { opacity: 1 } 80% { opacity: 1 } 100% { opacity: 0 } }'
    + ' @keyframes intro-band-in { 0% { opacity: 0 } 100% { opacity: 1 } }'
    + ' @keyframes intro-text-in { 0% { opacity: 0 } 40% { opacity: 0 } 100% { opacity: 1 } }'
    + ' @keyframes intro-title-card { 0% { opacity: 0; transform: scale(1.06) } 5% { opacity: 1; transform: scale(1) } 88% { opacity: 1 } 100% { opacity: 0 } }';
  document.head.appendChild(el);
}
