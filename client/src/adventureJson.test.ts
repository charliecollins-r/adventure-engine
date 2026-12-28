import { describe, expect, it } from 'vitest';
import { fetchAdventureJson, workshopAdventure } from './adventureJson';

const doc = () => ({
  metadata: {
    id: 'blackmarsh', title: '  <b>Sly</b>\u202E title ', tagline: 'tag\u200Bline', showcase: true, highlight: '★', menu_audio: 'x.mp3',
    cover: 'javascript:alert(1)', cover_video: ['covers/a.webm', '../../etc/passwd', 'https://evil.example/x.mp4'],
  },
  setting: { dev_skip: [{ label: 'win' }] },
  views: [{ id: 'v', ['__proto__']: { polluted: true } }],
});

describe('workshopAdventure (a Workshop item read as a stranger’s package)', () => {
  it('cleans it, pins its id, and drops what only a shipped adventure may use', () => {
    const s = workshopAdventure(JSON.parse(JSON.stringify(doc())), 'ws-42')!;
    const m = s.metadata as unknown as Record<string, unknown>;
    expect(m.id).toBe('ws-42');
    expect(m.title).toBe('<b>Sly</b> title');
    expect(m.tagline).toBe('tagline');
    for (const k of ['showcase', 'highlight', 'menu_audio', 'cover']) expect(m[k]).toBeUndefined();
    expect(m.cover_video).toEqual(['covers/a.webm']);
    expect((s.setting as unknown as Record<string, unknown>).dev_skip).toBeUndefined();
    expect(({} as Record<string, unknown>).polluted).toBeUndefined();
  });
  it('refuses what is not an adventure', () => {
    expect(workshopAdventure(null, 'ws-1')).toBeNull();
    expect(workshopAdventure([], 'ws-1')).toBeNull();
    expect(workshopAdventure({ metadata: { title: 'x' }, views: [] }, 'ws-1')).toBeNull();
    expect(workshopAdventure({ metadata: { title: ' ' }, views: [{}] }, 'ws-1')).toBeNull();
  });
  it('fetches a shipped adventure as it is and a Workshop item made safe', async () => {
    const f = (async () => new Response(JSON.stringify(doc()))) as unknown as typeof fetch;
    expect((await fetchAdventureJson('blackmarsh', f)).metadata.showcase).toBe(true);
    const ws = await fetchAdventureJson('ws-7', f);
    expect(ws.metadata.id).toBe('ws-7');
    expect(ws.metadata.showcase).toBeUndefined();
    await expect(fetchAdventureJson('ws-7', (async () => new Response('x', { status: 404 })) as unknown as typeof fetch)).rejects.toThrow();
  });
});
