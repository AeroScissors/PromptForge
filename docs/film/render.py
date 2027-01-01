"""Renders the README film (index.html) with Playwright's Chromium, ffmpeg and Pillow. Needs internet for the two fonts.

  python render.py sheet 1 4.2 9.5     # single moments on one contact sheet, to check the layout
  python render.py all                 # ../media/promptforge.mp4 and ../media/promptforge.webp
"""
import base64
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
FPS, WORKERS = 30, 8


def shoot(times, names, kind='jpeg'):
    with sync_playwright() as p:
        browser = p.chromium.launch(args=['--allow-file-access-from-files'])  # lets the canvas export local images
        page = browser.new_page()
        page.goto((HERE / 'index.html').as_uri() + '?t=0')
        page.evaluate('ready.then(() => 1)')
        if not page.evaluate("document.fonts.check('700 60px Archivo') && [...document.fonts].some(f => f.status === 'loaded')"):
            raise SystemExit('The fonts did not load; check the internet connection.')
        for t, name in zip(times, names):
            data = page.evaluate(f"render({t}), document.getElementById('c').toDataURL('image/{kind}', .95)")
            Path(name).write_bytes(base64.b64decode(data.split(',')[1]))
        browser.close()


def main():
    mode, args = sys.argv[1], sys.argv[2:]
    with tempfile.TemporaryDirectory() as tmp:
        if mode == 'sheet':
            times = [float(a) for a in args]
            shoot(times, [f'{tmp}/{i:03d}.jpg' for i in range(len(times))])
            cols = min(3, len(times))
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{tmp}/%03d.jpg', '-vf',
                            f'scale=840:-1,tile={cols}x{-(-len(times) // cols)}:padding=6', '-frames:v', '1', 'sheet.jpg'], check=True)
            return
        duration = float((HERE / 'index.html').read_text(encoding='utf-8').split('DURATION = ')[1].split('\n')[0])
        frames = range(round(duration * FPS))
        parts = [frames[i::WORKERS] for i in range(WORKERS)]
        with ProcessPoolExecutor(WORKERS) as pool:
            list(pool.map(shoot, [[i / FPS for i in part] for part in parts], [[f'{tmp}/{i:05d}.jpg' for i in part] for part in parts]))
        media = HERE.parent / 'media'
        media.mkdir(exist_ok=True)
        source = ['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', f'{tmp}/%05d.jpg']
        subprocess.run([*source, '-vf', 'scale=out_range=tv,format=yuv420p', '-c:v', 'libx264', '-crf', '26', '-preset', 'slow', '-movflags', '+faststart',
                        str(media / 'promptforge.mp4')], check=True)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(media / 'promptforge.mp4'), '-vf', 'fps=12,scale=800:-1:flags=lanczos',
                        f'{tmp}/w%04d.png'], check=True)
        first, *rest = [Image.open(f).convert('RGB') for f in sorted(Path(tmp).glob('w*.png'))]
        # kmax=1 stores whole frames: the encoder's "nearly unchanged" shortcut leaves squares in the dark gradient
        first.save(media / 'promptforge.webp', save_all=True, append_images=rest, duration=83, loop=0, quality=50, method=4, kmin=0, kmax=1)


if __name__ == '__main__':
    main()
