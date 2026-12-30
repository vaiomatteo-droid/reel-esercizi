"""Crea i reel verticali (720 x 1280, circa 10 secondi) dagli esercizi della libreria 3D.

    python3 strumento/crea.py spacewheel-squat spacewheel-seated-row
    python3 strumento/crea.py --prossimi 10 --prova                          # i prossimi della lista, solo immagini di prova
    python3 strumento/crea.py --prossimi 10                                  # i prossimi della lista
    python3 strumento/crea.py wall-ball --sesso female --giro 40 --prova     # solo quattro immagini, in /tmp/prova-ID.png

La libreria vaiomatteo-droid/esercizi-3d viene solo letta: se ne scarica una copia in .libreria, che non si carica mai da nessuna parte.
Servono: Python con Playwright e Chromium, Node 22, ffmpeg.
"""
import argparse, base64, json, shutil, subprocess, sys, tempfile, time, urllib.parse, urllib.request
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path

QUI = Path(__file__).resolve().parent; REPO = QUI.parent; LIB = REPO / '.libreria'; PORTA = 5317
FONTE = 'https://github.com/vaiomatteo-droid/esercizi-3d'
MUSCOLI = {'Abductors': 'Abduttori', 'Adductors': 'Adduttori', 'Biceps': 'Bicipiti', 'Calves': 'Polpacci', 'Chest': 'Pettorali', 'Core': 'Core', 'Forearms': 'Avambracci', 'Front Delts': 'Deltoide anteriore', 'Glutes': 'Glutei', 'Hamstrings': 'Femorali',
           'Hip Flexors': 'Flessori dell’anca', 'Lats': 'Gran dorsale', 'Lower Back': 'Lombari', 'Neck': 'Collo', 'Obliques': 'Obliqui', 'Quads': 'Quadricipiti', 'Rear Delts': 'Deltoide posteriore', 'Side Delts': 'Deltoide laterale', 'Tibialis': 'Tibiale anteriore',
           'Traps': 'Trapezio', 'Triceps': 'Tricipiti', 'Upper Back': 'Dorso alto'}

def run(*c, **k): subprocess.run(c, check=True, **k)

def prepara():
    if LIB.exists(): run('git', '-C', LIB, 'fetch', '-q', '--depth', '1', 'origin', 'main'); run('git', '-C', LIB, 'reset', '-q', '--hard', 'origin/main')
    else: run('git', 'clone', '-q', '--depth', '1', FONTE, LIB)
    run('git', '-C', LIB, 'remote', 'set-url', '--push', 'origin', 'NON-CARICARE')      # la libreria non si tocca
    if not (LIB / 'node_modules/@fontsource/barlow-condensed').exists(): run('npm', 'install', '--no-save', '--silent', '@fontsource/barlow-condensed@5', cwd=LIB)
    shutil.copy(QUI / 'reel.html', LIB / 'web/reel.html'); shutil.copy(QUI / 'reel.ts', LIB / 'web/src/reel.ts')
    link = LIB / 'web/node_modules'; link.exists() or link.symlink_to('../node_modules')

def foto(lavoro):
    from playwright.sync_api import sync_playwright
    url, cartella, ks, n, giri = lavoro
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader']); g = b.new_page(viewport={'width': 720, 'height': 1280})
        g.on('pageerror', lambda e: print(e)); g.goto(url); g.wait_for_function("document.title=='done'", timeout=120000)
        for k in ks: (Path(cartella) / f'{k:04}.jpg').write_bytes(base64.b64decode(g.evaluate(f'shot({k / n}, {giri})').split(',')[1]))
        b.close()

def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('id', nargs='*'); a.add_argument('--prossimi', type=int, default=0, help='quanti prendere da lista.json tra quelli senza video'); a.add_argument('--sesso', default='male', choices=['male', 'female']); a.add_argument('--firma', default='CHINESIBIS'); a.add_argument('--giro', default='35', help='gradi di cui gira la camera'); a.add_argument('--vicino', help='larghezza dell’inquadratura per gli esercizi larghi, di norma 0.84'); a.add_argument('--secondi', type=float, default=10); a.add_argument('--prova', action='store_true'); a = a.parse_args()
    if a.prossimi:
        f = REPO / 'catalogo.json'; fatti = {v['id'] for v in json.loads(f.read_text())} if f.exists() else set(); a.id += [v['id'] for v in json.loads((REPO / 'lista.json').read_text()) if v['id'] not in fatti][:a.prossimi]
    if not a.id: sys.exit('La lista è finita: hanno tutti il video.')
    prepara(); tutti = {e['id']: e for e in json.loads((LIB / 'data/catalog.json').read_text())}; manca = [i for i in a.id if i not in tutti]
    if manca: sys.exit('Non sono nella libreria 3D: ' + ', '.join(manca))
    server = subprocess.Popen(['node', 'node_modules/vite/bin/vite.js', 'web', '--port', str(PORTA), '--strictPort'], cwd=LIB, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try: urllib.request.urlopen(f'http://localhost:{PORTA}/reel.html'); break
            except OSError: time.sleep(.5)
        for i in a.id:
            t = time.time(); e = tutti[i]; muscoli = [MUSCOLI[m['name']] for m in sorted(e['muscles'], key=lambda m: -m['share'])[:3]]; giri = max(1, round(a.secondi * e['fps'] / e['frames'])); n = giri * e['frames']; nome = i + ('-donna' if a.sesso == 'female' else '')
            url = f'http://localhost:{PORTA}/reel.html?' + urllib.parse.urlencode({'id': i, 'sex': a.sesso, 'title': e['name'], 'sub': ' · '.join(muscoli), 'sign': a.firma, 'turn': a.giro, **({'near': a.vicino} if a.vicino else {})})
            with tempfile.TemporaryDirectory() as d:
                ks = [round(x * n) for x in (0, .13, .5, .63)] if a.prova else list(range(n)); w = 1 if a.prova else 4
                with ProcessPoolExecutor(w) as pool: list(pool.map(foto, [(url, d, ks[j::w], n, giri) for j in range(w)]))
                if a.prova: run('ffmpeg', '-v', 'error', '-y', '-pattern_type', 'glob', '-i', f'{d}/*.jpg', '-vf', 'scale=360:-1,tile=4x1', '-frames:v', '1', f'/tmp/prova-{nome}.png'); print(f'/tmp/prova-{nome}.png'); continue
                run('ffmpeg', '-v', 'error', '-y', '-framerate', str(e['fps']), '-i', f'{d}/%04d.jpg', '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', REPO / f'video/{nome}.mp4')
                run('ffmpeg', '-v', 'error', '-y', '-i', f'{d}/{round(.55 * n):04}.jpg', '-vf', 'scale=480:-1', '-q:v', '4', REPO / f'copertine/{nome}.jpg')
            f = REPO / 'catalogo.json'; c = json.loads(f.read_text()) if f.exists() else []; voce = dict(id=nome, esercizio=i, nome=e['name'], sesso=a.sesso, muscoli=muscoli, secondi=round(n / e['fps'], 1), creato=date.today().isoformat())
            f.write_text(json.dumps(sorted([v for v in c if v['id'] != nome] + [voce], key=lambda v: v['nome']), ensure_ascii=False, indent=1) + '\n'); print(f"{e['name']}: video/{nome}.mp4, {round(time.time() - t)} s")
    finally: server.terminate()

if __name__ == '__main__': main()
