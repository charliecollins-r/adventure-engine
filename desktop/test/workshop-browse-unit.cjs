/**
 * Browsing the Workshop (workshop-browse.cjs and workshop.cjs's browse, subscribe and preview) against fakes: the
 * page's arguments checked, a stranger's text cleaned, only Steam's exact image hosts fetched (redirects too), only
 * real pictures under the size cap handed over as data: URLs, queries paced, only this app's items shown, subscribing
 * only to an item the panel listed, paging, the IPC answering and never rejecting, and the stand-in Workshop folder's
 * catalog and previews (ADVENTURE_WORKSHOP_FAKE).
 * Run: node test/workshop-browse-unit.cjs   (plain Node; exit 1 on a failure)
 */
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const h = require('./steam-harness.cjs');
const B = require('../workshop-browse.cjs');
const W = require('../workshop.cjs');

const t = h.makeCheck('workshop-browse-unit');
const { check } = t;
const tick = (ms = 0) => new Promise((r) => setTimeout(r, ms));
const APP = 480;

const PNG = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 0, 0, 0, 13, 0x49, 0x48, 0x44, 0x52]);
const JPG = Buffer.from([0xff, 0xd8, 0xff, 0xe0, 0, 16, 0x4a, 0x46, 0x49, 0x46, 0, 1, 1]);
const SVG = Buffer.from('<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"/>');
const HTML = Buffer.from('<!doctype html><script>alert(1)</script>');

/** A stand-in fetch: url → { status, body, headers } (or a function of the request); records every request. */
function fakeFetch(routes) {
  const seen = [];
  const f = async (url, init) => {
    seen.push({ url, init });
    const r = typeof routes === 'function' ? routes(url, init) : routes[url];
    if (r instanceof Promise) return r;
    if (!r) return new Response('nope', { status: 404 });
    return new Response(r.body ?? null, { status: r.status ?? 200, headers: r.headers ?? {} });
  };
  f.seen = seen;
  return f;
}

const steamItem = (id, extra = {}) => ({
  publishedFileId: BigInt(id), creatorAppId: APP, consumerAppId: APP, title: `Item ${id}`, description: 'A short one.', tags: ['Cozy'],
  timeCreated: 1765000000, timeUpdated: 1766000000, numUpvotes: 9, numDownvotes: 1, banned: false,
  statistics: { numUniqueSubscriptions: 42n }, previewUrl: `https://images.steamusercontent.com/ugc/${id}/AB/`, ...extra,
});

(async () => {
  // ---- the page's arguments ----
  {
    const ok = B.browseQuery({ sort: 'popular', tags: ['Pixel art', 'Cozy'], page: 3 });
    check(ok && ok.sort === 'popular' && ok.page === 3 && JSON.stringify(ok.tags) === '["Cozy","Pixel art"]', 'a good query is kept (tags in one order, so it caches as one)');
    check(JSON.stringify(B.browseQuery({ sort: 'newest' })) === '{"sort":"newest","tags":[],"page":1}', 'page 1 and no tags by default');
    const bad = [null, undefined, 5, 'popular', [], { sort: 'mostHated' }, { sort: 'toString' }, { sort: '__proto__' }, { sort: 'popular', page: 0 },
      { sort: 'popular', page: B.MAX_PAGE + 1 }, { sort: 'popular', page: '2' }, { sort: 'popular', page: 2.5 }, { sort: 'popular', page: NaN },
      { sort: 'popular', tags: 'Cozy' }, { sort: 'popular', tags: ['Not a tag'] }, { sort: 'popular', tags: ['Cozy', 'Cozy'] },
      { sort: 'popular', tags: [{ toString: () => 'Cozy' }] }, { sort: 'popular', tags: B.BROWSE_TAGS.slice(0, B.MAX_TAGS + 1) }];
    for (const q of bad) check(B.browseQuery(q) === null, `refused: ${JSON.stringify(q) ?? String(q)}`);
    const sneaky = { get sort() { throw new Error('boom'); } };
    check(B.browseQuery(sneaky) === null, 'a getter that throws is refused, not thrown');
  }

  // ---- a stranger's text ----
  {
    check(B.cleanText('Hello\u202Eevil\u202C \u200Bworld\u0000!', 100) === 'Hello evil world !', `bidi overrides, zero-width and NUL are stripped (${B.cleanText('Hello\u202Eevil\u202C \u200Bworld\u0000!', 100)})`);
    check(B.cleanText('[b]Bold[/b] [url=https://x.example]click[/url] see https://evil.example/a?b and www.evil.example', 200) === 'Bold click see and', `BBCode and links removed (${B.cleanText('[b]Bold[/b] [url=https://x.example]click[/url] see https://evil.example/a?b and www.evil.example', 200)})`);
    check(B.cleanText('steam://run/1 javascript:alert(1) <script>x</script>', 200).indexOf('steam://') === -1, 'steam:// links removed');
    check(B.cleanText('<img src=x onerror=alert(1)>', 200) === '<img src=x onerror=alert(1)>', 'HTML stays as plain text (React escapes it; it is never parsed)');
    check(B.cleanText('q\u0301\u0302\u0303\u0304\u0305a', 100) === 'q\u0301\u0302a', 'runs of combining marks are capped at two');
    check(B.cleanText('line\nbreak\r\n\ttab', 100) === 'line break tab', 'line breaks and tabs become spaces');
    const long = B.cleanText('😀'.repeat(400), 128);
    check(Array.from(long).length === 128 && long.endsWith('…') && !/[\uD800-\uDBFF](?![\uDC00-\uDFFF])|(?<![\uD800-\uDBFF])[\uDC00-\uDFFF]/.test(long), 'long text is cut by characters, never mid-emoji');
    check(B.cleanText(5, 10) === '' && B.cleanText({}, 10) === '' && B.cleanText('\u0000\u0007', 10) === '', 'not text, or nothing left: empty');
    check(B.cleanText('x'.repeat(5_000_000), 300).length === 300, 'a huge text is cut first, then cleaned');
  }

  // ---- ids, counts, hosts, items ----
  {
    check(B.idOf(123n) === '123' && B.idOf('0123') === '123' && B.idOf('0') === null && B.idOf((1n << 64n)) === null && B.idOf('1e3') === null && B.idOf(5) === null, 'ids: digits only, 1 to 2^64-1');
    check(B.count(5n) === 5 && B.count(-1) === undefined && B.count(1e30, 100) === 100 && B.count(2n ** 80n, 10) === 10 && B.count('5') === undefined && B.count(NaN) === undefined, 'counts: whole numbers in range');
    const good = 'https://images.steamusercontent.com/ugc/1/A/';
    check(B.previewUrl(good) === good && !!B.previewUrl('https://steamuserimages-a.akamaihd.net/ugc/1/A/'), "Steam's two image hosts are allowed");
    for (const u of ['http://images.steamusercontent.com/ugc/1/', 'https://images.steamusercontent.com.evil.example/x', 'https://evil.example/images.steamusercontent.com',
      'https://user:pw@images.steamusercontent.com/x', 'https://images.steamusercontent.com:8443/x', 'https://images.steamusercontent.com./x', 'https://IMAGES.steamusercontent.com@evil.example/',
      'file:///etc/passwd', 'data:image/png;base64,AAAA', 'javascript:alert(1)', 'https://steamcommunity.com/x', 'https://xn--mages-steamusercontent-0zb.com/', '', 'https://' + 'a'.repeat(3000)]) {
      check(B.previewUrl(u) === null, `not an allowed preview: ${u.slice(0, 80)}`);
    }
    check(B.previewUrl('https://IMAGES.SteamUserContent.com/ugc/1/') === 'https://images.steamusercontent.com/ugc/1/', 'host names compare in lower case');

    const r = B.reduceItem(steamItem('77', { title: 'Title\u202E', description: '[i]Go[/i] to https://evil.example', tags: ['Cozy', 'cozy', 'x'.repeat(40), 7, 'Pixel art'], previewUrl: 'https://evil.example/p.png' }), APP);
    check(r && r.item === '77' && r.title === 'Title' && r.description === 'Go to', `an item reduced to clean text (${JSON.stringify(r)})`);
    check(JSON.stringify(r.tags) === JSON.stringify(['Cozy', 'x'.repeat(23) + '…', 'Pixel art']), `tags cleaned, repeats dropped (${JSON.stringify(r.tags)})`);
    check(r.preview === false && !('previewUrl' in r), 'a preview on another host is dropped');
    check(r.subscribers === 42 && r.upvotes === 9 && r.downvotes === 1 && r.updated === 1766000000, 'numbers kept');
    check(B.reduceItem(steamItem('78', { creatorAppId: 999 }), APP) === null && B.reduceItem(steamItem('79', { consumerAppId: 999 }), APP) === null, "another app's item is dropped");
    check(B.reduceItem(steamItem('80', { banned: true }), APP) === null, 'a banned item is dropped');
    check(B.reduceItem({ publishedFileId: 'x' }, APP) === null && B.reduceItem(null, APP) === null, 'a malformed item is dropped');
    const thrower = { get publishedFileId() { throw new Error('x'); } };
    check(B.reduceItem(thrower, APP) === null, 'an item whose getter throws is dropped, not thrown');
    check(B.reduceItem(steamItem('81', { title: '' }), APP).title === 'Workshop adventure 81', 'an empty title gets a stand-in');
  }

  // ---- pictures by their bytes ----
  {
    check(B.sniffImage(PNG) === 'image/png' && B.sniffImage(JPG) === 'image/jpeg', 'PNG and JPEG by their first bytes');
    check(B.sniffImage(Buffer.from('GIF89a......')) === 'image/gif' && B.sniffImage(Buffer.from('RIFF\0\0\0\0WEBPVP8 ')) === 'image/webp', 'GIF and WebP');
    check(B.sniffImage(SVG) === null && B.sniffImage(HTML) === null && B.sniffImage(Buffer.from('RIFF\0\0\0\0WAVEfmt ')) === null && B.sniffImage(Buffer.alloc(3)) === null, 'SVG, HTML, a WAV and too few bytes are not pictures');
  }

  // ---- fetching a preview ----
  {
    const U = 'https://images.steamusercontent.com/ugc/1/A/';
    let f = fakeFetch({ [U]: { body: PNG, headers: { 'content-type': 'text/html' } } });
    const d = await B.fetchPreview(U, { fetchImpl: f });
    check(d === `data:image/png;base64,${PNG.toString('base64')}` && B.DATA_URL.test(d), 'a PNG comes back as a data: URL typed by its bytes, whatever the header said');
    check(f.seen[0].init.redirect === 'manual' && f.seen[0].init.credentials === 'omit', 'redirects are followed by hand and no credentials are sent');
    f = fakeFetch({ [U]: { body: SVG, headers: { 'content-type': 'image/svg+xml' } } });
    check(await B.fetchPreview(U, { fetchImpl: f }) === null, 'an SVG is refused (it is not one of the four types)');
    f = fakeFetch({ [U]: { body: HTML, headers: { 'content-type': 'image/png' } } });
    check(await B.fetchPreview(U, { fetchImpl: f }) === null, 'an HTML page posing as a PNG is refused');
    f = fakeFetch({ [U]: { body: Buffer.concat([PNG, Buffer.alloc(2048)]) } });
    check(await B.fetchPreview(U, { fetchImpl: f, limits: { ...B.PREVIEW_LIMITS, bytes: 1024 } }) === null, 'a picture over the size cap is refused (read stopped at the cap)');
    f = fakeFetch({ [U]: { body: PNG, headers: { 'content-length': String(10 * 1024 * 1024) } } });
    check(await B.fetchPreview(U, { fetchImpl: f }) === null, 'a declared length over the cap is refused before reading');
    f = fakeFetch({ [U]: { status: 302, headers: { location: 'https://evil.example/p.png' } }, 'https://evil.example/p.png': { body: PNG } });
    check(await B.fetchPreview(U, { fetchImpl: f }) === null && f.seen.length === 1, 'a redirect to another host is never followed');
    const U2 = 'https://steamuserimages-a.akamaihd.net/ugc/1/A/';
    f = fakeFetch({ [U]: { status: 301, headers: { location: U2 } }, [U2]: { body: JPG } });
    check((await B.fetchPreview(U, { fetchImpl: f }) || '').startsWith('data:image/jpeg;base64,'), "a redirect to Steam's other image host is followed");
    f = fakeFetch((url) => ({ status: 302, headers: { location: url + 'x/' } }));
    check(await B.fetchPreview(U, { fetchImpl: f }) === null && f.seen.length === B.PREVIEW_LIMITS.redirects + 1, 'a redirect loop stops');
    f = fakeFetch({ [U]: { status: 500 } });
    check(await B.fetchPreview(U, { fetchImpl: f }) === null, 'a server error is null');
    check(await B.fetchPreview('https://evil.example/x', { fetchImpl: fakeFetch({}) }) === null, 'a URL off the list is never fetched');
    const boom = async () => { throw new Error('network down'); };
    check(await B.fetchPreview(U, { fetchImpl: boom }) === null, 'a fetch that throws is null, not a rejection');
    const hang = () => new Promise(() => {});
    const t0 = Date.now();
    check(await B.fetchPreview(U, { fetchImpl: hang, limits: { ...B.PREVIEW_LIMITS, timeoutMs: 50 } }) === null && Date.now() - t0 < 1000, 'a fetch that never answers times out');
    // a fetch that followed a redirect on its own and ended elsewhere
    const sly = async () => Object.assign(new Response(PNG, { status: 200 }), {});
    const slyRes = async () => { const r = await sly(); Object.defineProperty(r, 'url', { value: 'https://evil.example/' }); return r; };
    check(await B.fetchPreview(U, { fetchImpl: slyRes }) === null, 'a response that ended on another host is refused');
  }

  // ---- pacing and the cache ----
  {
    let clock = 0;
    const p = B.pacer({ gapMs: 0, perMinute: 3, now: () => clock });
    const a = await Promise.all([p.run(() => 1), p.run(() => 2), p.run(() => 3)]);
    check(JSON.stringify(a) === '[1,2,3]', 'queries run one after another');
    check(await p.run(() => 4).then(() => 'ran', (e) => e.message) === 'busy', 'the fourth in a minute is refused (busy)');
    clock += 60_000;
    check(await p.run(() => 5) === 5, 'a minute later queries run again');
    const c = B.previewCache({ ...B.PREVIEW_LIMITS, cacheEntries: 2, cacheBytes: 100 });
    c.set('a', 'x'.repeat(10)); c.set('b', 'y'.repeat(10)); c.get('a'); c.set('c', 'z');
    check(c.has('a') && !c.has('b') && c.has('c'), 'the preview cache drops the least recently used');
    c.set('d', 'w'.repeat(200));
    check(c.size <= 1, 'and keeps under its byte budget');
  }

  // ---- browse, subscribe and preview through createWorkshop (a fake steamworks.js) ----
  {
    const calls = [];
    const many = Array.from({ length: 120 }, (_, i) => steamItem(String(5000 + i)));
    let subs = ['5001'];
    const knobs = {};
    const workshop = {
      getSubscribedItems: () => subs.map((x) => BigInt(x)),
      state: (b) => (subs.includes(b.toString()) ? 1 | 32 : 0),
      installInfo: () => null, downloadInfo: () => null,
      download: (b, high) => { calls.push(`download ${b} ${high}`); return true; },
      subscribe: async (b) => { calls.push(`subscribe ${b}`); if (knobs.subRejects) throw new Error('no'); subs.push(b.toString()); },
      unsubscribe: async () => {},
      getItems: async (ids) => ({ items: ids.map((b) => many.find((x) => x.publishedFileId === b) || null), wasCached: false }),
      getAllItems: async (page, qt, it, creator, consumer, config) => {
        calls.push({ page, qt, it, creator, consumer, config });
        if (knobs.hang) return new Promise(() => {});
        if (knobs.reject) throw new Error('UGC down');
        const list = [...many, steamItem('9999', { creatorAppId: 1234 }), steamItem('9998', { banned: true })];
        return { items: list.slice((page - 1) * 50, page * 50), returnedResults: 50, totalResults: 122, wasCached: false };
      },
    };
    const U5000 = 'https://images.steamusercontent.com/ugc/5000/AB/';
    const pic = fakeFetch((url) => (url === U5000 ? { body: PNG } : url.includes('/ugc/5002/') ? { body: SVG } : { status: 404 }));
    let clock = 1_000_000;
    const ws = W.createWorkshop({ getClient: () => ({ workshop, overlay: { activateToWebPage: (u) => calls.push(`overlay ${u}`) } }), getWindow: () => null, appId: APP, timeoutMs: 80, fetchImpl: pic, now: () => clock, openExternal: (u) => calls.push(`open ${u}`) });

    const r1 = await ws.browse({ sort: 'popular', tags: ['Cozy'], page: 1 });
    const q = calls.find((c) => typeof c === 'object');
    check(r1.ok && q.creator === APP && q.consumer === APP && q.qt === 12 && q.it === 0 && q.page === 1, `one query for this app only, by subscriptions (${JSON.stringify(q, (k, v) => (typeof v === 'bigint' ? String(v) : v))})`);
    check(JSON.stringify(q.config.requiredTags) === '["Cozy"]' && q.config.matchAnyTag === false, 'tags are required (all of them)');
    check(r1.items.length === 50 && r1.pages === 3 && r1.total === 122 && JSON.stringify(r1.tagList) === JSON.stringify(B.BROWSE_TAGS), `a page of 50, 3 pages, the tag list (${r1.items.length}, ${r1.pages})`);
    check(r1.items.every((x) => !('previewUrl' in x)) && r1.items[0].preview === true, 'no preview URL in the answer; the page asks by item');
    calls.length = 0;
    const again = await ws.browse({ sort: 'popular', tags: ['Cozy'], page: 1 });
    check(again === r1 && calls.length === 0, 'the same query within 30 s is answered from the cache');
    clock += 31_000;
    const r3 = await ws.browse({ sort: 'popular', tags: ['Cozy'], page: 3 });
    check(r3.ok && r3.items.length === 20 && !r3.items.some((x) => x.item === '9999' || x.item === '9998'), "the last page leaves out another app's item and a banned one");
    await ws.browse({ sort: 'trending', page: 1 });
    const tq = calls.filter((c) => typeof c === 'object').pop();
    check(tq.qt === 3 && tq.config.rankedByTrendDays === 7 && !('requiredTags' in tq.config), 'trending asks for a 7-day trend, no tags');
    check((await ws.browse({ sort: 'evil' })).reason === 'bad-request' && (await ws.browse({ sort: 'subscribed', tags: ['Cozy'] })).reason === 'bad-request', 'bad queries are refused in main too');

    const mine = await ws.browse({ sort: 'subscribed' });
    check(mine.ok && mine.items.length === 1 && mine.items[0].item === '5001' && mine.total === 1, `subscribed: this player's items (${JSON.stringify(mine.items.map((x) => x.item))})`);

    // previews: only for listed items, by item id
    check(await ws.preview('5000') === `data:image/png;base64,${PNG.toString('base64')}`, "a listed item's preview comes back as a data: URL");
    const n = pic.seen.length;
    check(await ws.preview('5000') && pic.seen.length === n, 'and is cached');
    check(await ws.preview('5002') === null, 'a preview that is not a real picture is null');
    check(await ws.preview('424242') === null && await ws.preview('../x') === null && await ws.preview(5000) === null, 'an item never listed, or not an id, gets nothing (nothing fetched)');
    check(!pic.seen.some((s) => !s.url.startsWith('https://images.steamusercontent.com/')), 'nothing but the allowed host was ever fetched');

    // subscribing
    check((await ws.subscribe('777777')).reason === 'not-listed' && !calls.includes('subscribe 777777'), 'an item the panel never listed is not subscribed to');
    check((await ws.subscribe('x')).reason === 'bad-item', 'a bad id is refused');
    const s1 = await ws.subscribe('5003');
    check(s1.ok && calls.includes('subscribe 5003') && calls.includes('download 5003 true'), 'a listed item is subscribed to and downloaded at once');
    check((await ws.subscribe('5003')).ok && calls.filter((c) => c === 'subscribe 5003').length === 1, 'subscribing again does nothing more');
    knobs.subRejects = true;
    check((await ws.subscribe('5004')).reason === 'failed', "Steam's refusal answers failed");
    knobs.subRejects = false;
    let busy = null;
    for (let i = 10; i < 30 && !busy; i++) { const r = await ws.subscribe(String(5000 + i)); if (!r.ok) busy = r.reason; }
    check(busy === 'busy', `subscriptions are paced (${busy})`);

    // the item's page: a listed item may open, an unknown one may not
    check(ws.open('5010', 'overlay') === true && calls.includes('overlay https://steamcommunity.com/sharedfiles/filedetails/?id=5010'), "a listed item's page opens in the overlay");
    check(ws.open('888888', 'overlay') === false, "an unknown item's page doesn't");

    // failures answer, never throw; a hang is bounded
    knobs.reject = true; clock += 31_000;
    check((await ws.browse({ sort: 'newest', page: 2 })).reason === 'failed', 'a failed query answers failed');
    knobs.reject = false; knobs.hang = true;
    const t0 = Date.now();
    check((await ws.browse({ sort: 'newest', page: 3 })).reason === 'failed' && Date.now() - t0 < 2000, 'a query Steam never answers is bounded');
    knobs.hang = false;

    // too many queries in a minute
    let got = null;
    for (let i = 1; i <= 40 && !got; i++) { clock += 0; const r = await ws.browse({ sort: 'newest', page: 10 + i }); if (!r.ok && r.reason === 'busy') got = i; }
    check(!!got, `queries are rate-limited (busy after ${got})`);

    const none = W.createWorkshop({ getClient: () => null, getWindow: () => null });
    check((await none.browse({ sort: 'popular' })).reason === 'no-steam' && (await none.subscribe('1')).reason === 'not-listed' && await none.preview('1') === null, 'no Steam: answers, no throw');
    const oldBinding = W.createWorkshop({ getClient: () => ({ workshop: { getSubscribedItems: () => [] } }), getWindow: () => null });
    check((await oldBinding.browse({ sort: 'popular' })).reason === 'failed', 'a binding without getAllItems answers failed');
  }

  // ---- the IPC: refused for anyone but the game's main frame, never rejecting for it ----
  {
    const frame = { url: 'app://game/index.html' };
    const sender = { isDestroyed: () => false, mainFrame: frame };
    const win = { isDestroyed: () => false, webContents: sender };
    const good = { sender, senderFrame: frame };
    const handlers = {};
    const thrower = { getSubscribedItems: () => { throw new Error('x'); }, getAllItems: () => { throw new Error('sync throw'); } };
    const ws = W.createWorkshop({ getClient: () => ({ workshop: thrower }), getWindow: () => win, timeoutMs: 50 });
    ws.listen({ handle: (c, fn) => { handlers[c] = fn; } });
    const r = await handlers['workshop:browse'](good, { sort: 'popular' });
    check(r && r.ok === false, `a binding that throws still answers (${JSON.stringify(r)})`);
    check((await handlers['workshop:subscribe'](good, { toString: () => '1' })).reason === 'bad-item', 'an object posing as an id is refused');
    check(await handlers['workshop:preview'](good, '1') === null, 'preview answers null');
    for (const ch of ['workshop:browse', 'workshop:subscribe', 'workshop:preview']) {
      const ev = { sender: {}, senderFrame: { url: 'https://evil.example/' } };
      const res = await Promise.resolve().then(() => handlers[ch](ev, { sort: 'popular' })).then(() => 'answered', (e) => e.message);
      check(res === 'refused', `${ch} refuses a caller that isn't the game`);
    }
  }

  // ---- the stand-in Workshop folder: a catalog to browse, previews from covers ----
  {
    const repo = path.resolve(__dirname, '..', '..');
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'workshop-browse-'));
    const sample = JSON.parse(fs.readFileSync(path.join(repo, '.claude/skills/adventure-builder/examples/snowbound-observatory/adventure.json'), 'utf8'));
    const mk = (base, id, title, tags, cover) => {
      const dir = path.join(base, id);
      fs.mkdirSync(path.join(dir, 'covers'), { recursive: true });
      const s = JSON.parse(JSON.stringify(sample));
      Object.assign(s.metadata, { title, tags, tagline: `${title}, briefly` });
      if (cover) { s.metadata.cover = 'covers/c.png'; fs.writeFileSync(path.join(dir, 'covers', 'c.png'), cover); } else delete s.metadata.cover;
      fs.writeFileSync(path.join(dir, 'adventure.json'), JSON.stringify(s));
    };
    mk(tmp, '4242', 'Installed One', ['theme: cozy', 'style: pixel art'], PNG);
    fs.mkdirSync(path.join(tmp, 'available'));
    mk(path.join(tmp, 'available'), '5555', 'Available One', ['theme: mystery'], PNG);
    mk(path.join(tmp, 'available'), '5556', 'Sneaky Cover', ['theme: mystery'], null);
    // a cover that climbs out of its folder
    const sneaky = JSON.parse(fs.readFileSync(path.join(tmp, 'available', '5556', 'adventure.json'), 'utf8'));
    sneaky.metadata.cover = '../5555/covers/c.png';
    fs.writeFileSync(path.join(tmp, 'available', '5556', 'adventure.json'), JSON.stringify(sneaky));
    fs.writeFileSync(path.join(tmp, 'catalog.json'), JSON.stringify({
      5555: { subscribers: 9000, description: 'Watch [b]this[/b] https://evil.example \u202Egnp.exe' },
      6000: { title: 'Another app', creatorAppId: 1234 },
      6001: { title: 'Evil preview', previewUrl: 'https://evil.example/x.png' },
    }));
    const ws = W.createWorkshop({ getClient: () => null, getWindow: () => null, fakeDir: tmp, appId: APP });
    const r = await ws.browse({ sort: 'popular' });
    check(r.ok && r.items[0].item === '5555' && r.items.length === 4, `the stand-in lists its items, most subscribed first, not another app's (${JSON.stringify(r.items && r.items.map((x) => x.item))})`);
    const a = r.items[0];
    check(a.description === 'Watch this gnp.exe' && JSON.stringify(a.tags) === '["Mystery"]', `its text is cleaned (${a.description})`);
    const tagged = await ws.browse({ sort: 'newest', tags: ['Cozy'] });
    check(tagged.ok && tagged.items.length === 1 && tagged.items[0].item === '4242', 'a tag filters');
    check((await ws.preview('5555') || '').startsWith('data:image/png;base64,'), "the stand-in's preview is the item's cover, through the same checks");
    check(await ws.preview('5556') === null, 'a cover path that climbs out of its folder is not served');
    check(await ws.preview('6001') === null, 'a preview on another host is never fetched');
    check((await ws.subscribe('5555')).ok, 'subscribing to an available item works');
    const l1 = ws.list();
    check(l1.ok && l1.items.some((x) => x.item === '5555' && (x.state === 'downloading' || x.state === 'queued')), `it starts downloading (${JSON.stringify(l1.items)})`);
    const mine = await ws.browse({ sort: 'subscribed' });
    check(mine.ok && mine.items.map((x) => x.item).sort().join(',') === '4242,5555', 'the subscribed tab lists both');
    check((await ws.subscribe('6001')).reason === 'failed', 'an item with no folder fails to subscribe');
    fs.rmSync(tmp, { recursive: true, force: true });
  }

  await tick();
  t.done();
})();
