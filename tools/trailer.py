"""Release media from recordings of the patched games (tools/cap.sh -> work/media/cap/NAME.mp4) and from their films (work/media/NAME.sfd).
trailer.py KEY shots   -> work/pages/KEY/media/NN_name.png      trailer.py KEY gif -> work/pages/KEY/media/SLUG.gif, at most 1 MB
trailer.py KEY trailer -> dist/trailers/SLUG-trailer.mp4 (KEY = series: all games), 1920x1080 30 fps, cut to a song of the game
Rows of a trailer: ('card', seconds, lines) | ('song', until) film=(clip, offset) at the song's own second | (clip, start, seconds). Needs ffmpeg, gifsicle."""
import os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(R); sys.path.insert(0, R + '/tools')
W, H, GW, FPS, WHITE, GOLD = 1920, 1080, 1440, 30, (255, 255, 255), (255, 214, 120)
SERIF, PLAIN = 'fonts/DMSerifDisplay-Regular.ttf', 'fonts/MPLUSRounded1c-ExtraBold.ttf'
from trailer_cuts import G


def src(n): return next(p for p in ('work/media/cap/%s.mp4' % n, 'work/media/%s.sfd' % n) if os.path.exists(p))


def shape(n):
    """films as the console shows them: 384x288 is 2:1, 480x352 is 640x352, everything else fills a 4:3 screen"""
    if '/cap/' in src(n): return 4 / 3
    q = subprocess.run(['ffprobe', '-v', 'quiet', '-select_streams', 'v:0', '-show_entries', 'stream=width', '-of', 'csv=p=0', src(n)], capture_output=True, text=True).stdout.split()[0].strip(',')
    return {'384': 2, '480': 640 / 352}.get(q, 4 / 3)


def boxed(n, start, count, w, h, fps=FPS):
    """clip() at its own shape on a black w x h picture"""
    a = shape(n); cw, ch = min(w, round(h * a / 2) * 2), min(h, round(w / a / 2) * 2)
    for f in clip(n, start, count, cw, ch, fps):
        if (cw, ch) != (w, h): im = Image.new('RGB', (w, h)); im.paste(f, ((w - cw) // 2, (h - ch) // 2)); f = im
        yield f


def clip(n, start, count, w, h, fps=FPS):
    """count pictures from second `start`; the last one is held when the source ends"""
    p = subprocess.Popen(['ffmpeg', '-loglevel', 'quiet', '-ss', str(start), '-i', src(n), '-an', '-vf', ('crop=1264:948:8:0,' if '/cap/' in src(n) else '') + f'fps={fps},scale={w}:{h}:flags=lanczos,setsar=1', '-frames:v', str(count), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    last, got = None, 0
    for _ in range(count):
        b = p.stdout.read(w * h * 3)
        if len(b) == w * h * 3: last = Image.frombytes('RGB', (w, h), b); got += 1
        assert last is not None and got > count * .8 - 3 or len(b), (n, start, 'too short')
        yield last
    p.stdout.close(); p.wait()


def frame(g):
    im = Image.new('RGB', (W, H), g['back']); d = ImageDraw.Draw(im); x = (W - GW) // 2; d.rectangle((x - 10, 0, x + GW + 9, H), fill=g['edge']); return im


def card(g, lines):
    im = Image.new('RGB', (W, H), g['back']); d = ImageDraw.Draw(im)
    for y in (0, H - 64): d.rectangle((0, y, W, y + 63), fill=g['edge'])
    gap = 32; y = (H - sum(s + gap for _, s, _ in lines) + gap) // 2
    for t, s, c in lines:
        f = ImageFont.truetype(SERIF if s >= 80 else PLAIN, s); assert d.textlength(t, f) < W - 100, t
        d.text((W // 2, y + s // 2), t, c, f, 'mm', stroke_width=max(2, s // 26), stroke_fill=(0, 0, 0)); y += s + gap
    return im


def trailer(k):
    g = G[k]; side = frame(g); x = (W - GW) // 2; total = 0; song, t0 = g['song']; plan = []
    for r in g['trailer']:
        n = round((r[1] - t0) * FPS) - total if r[0] == 'song' else round((r[1] if r[0] == 'card' else r[2]) * FPS); assert n > FPS, (r, n); plan.append((r, n, total)); total += n
    secs = total / FPS; os.makedirs('dist/trailers', exist_ok=True); out = 'dist/trailers/%s-trailer.mp4' % g['slug']; black = Image.new('RGB', (W, H))
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-ss', str(t0), '-i', song, '-map', '0:v', '-map', '1:a',
                          '-af', f'afade=in:d=0.5,loudnorm=I=-15:TP=-1.5,aresample=48000,afade=out:st={secs - 3}:d=3,apad', '-t', str(secs), '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p',
                          '-c:a', 'aac', '-b:a', '256k', '-ac', '2', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    i = 0
    for r, n, at in plan:
        if r[0] == 'card': it = iter([card(g, r[2])] * n)
        else:
            name, start = (g['film'][0], t0 + at / FPS + g['film'][1]) if r[0] == 'song' else r[:2]; wide = shape(name) > 1.5; c = boxed(name, start, n, W if wide else GW, H)
            def framed(c=c, wide=wide):
                for f in c:
                    if wide: yield f; continue
                    im = side.copy(); im.paste(f, (x, 0)); yield im
            it = framed()
        for j, im in enumerate(it):
            a = min(1, (i + 1) / 12, (total - i) / 24, (j + 1) / 5 if r[0] == 'card' else 1); p.stdin.write((Image.blend(black, im, a) if a < 1 else im).tobytes()); i += 1
    p.stdin.close(); assert p.wait() == 0 and i == total, 'ffmpeg failed'; print(out, round(secs, 1), 's', os.path.getsize(out) >> 20, 'MB')


def media(k):
    d = 'work/pages/%s/media' % k; os.makedirs(d, exist_ok=True); return d


def shots(k):
    d = media(k); [os.remove(d + '/' + f) for f in os.listdir(d) if f.endswith('.png')]; L = G[k]['shots']; sheet = Image.new('RGB', (480 * 3, 360 * (-(-len(L) // 3))))
    for i, (name, n, t) in enumerate(L):
        im = next(boxed(n, t, 1, 640, 480)); im.quantize(256, dither=Image.NONE).save('%s/%02d_%s.png' % (d, i + 1, name), optimize=True); sheet.paste(im.resize((480, 360)), (i % 3 * 480, i // 3 * 360))
    sheet.save('work/pages/%s.png' % k)


def gif(k):
    out, raw = '%s/%s.gif' % (media(k), G[k]['slug']), 'work/pages/%s-raw.gif' % k; fr = [f for n, t, s in G[k]['gif'] for f in boxed(n, t, round(s * 8), 400, 300, 8)]
    pal = Image.new('RGB', (1600, 1200)); [pal.paste(fr[i * len(fr) // 16], (i % 4 * 400, i // 4 * 300)) for i in range(16)]; pal = pal.quantize(128); q = [x.quantize(palette=pal, dither=Image.NONE) for x in fr]
    q[0].save(raw, save_all=True, append_images=q[1:], duration=125, loop=0)
    for lossy in range(0, 201, 20):
        subprocess.run(['gifsicle', '-O3', f'--lossy={lossy}', raw, '-o', out], check=True, stderr=subprocess.DEVNULL)
        if os.path.getsize(out) <= 1_000_000: return print(out, os.path.getsize(out), 'lossy', lossy, len(fr), 'frames')
    raise SystemExit('GIF is over 1 MB (%d): shorten it' % os.path.getsize(out))


if __name__ == '__main__': {'shots': shots, 'gif': gif, 'trailer': trailer}[sys.argv[2]](sys.argv[1])
