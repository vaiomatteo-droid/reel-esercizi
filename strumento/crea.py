"""Crea i reel verticali (720 x 1280, circa 10 secondi) dagli esercizi della libreria 3D.

    python3 strumento/crea.py spacewheel-squat spacewheel-seated-row
    python3 strumento/crea.py --prossimi 10 --prova                          # i prossimi della lista, solo immagini di prova
    python3 strumento/crea.py --prossimi 10                                  # i prossimi della lista
    python3 strumento/crea.py wall-ball --giro 40 --prova                    # solo quattro immagini, in /tmp/prova-ID.png

Il corpo maschile sta nella cartella corpo (Tripo, CC BY 4.0). Con --sesso female si usa ancora il corpo della libreria 3D, nello stile di prima.

La libreria vaiomatteo-droid/esercizi-3d viene solo letta: se ne scarica una copia in .libreria, che non si carica mai da nessuna parte.
Servono: Python con Playwright e Chromium, Node 22, ffmpeg.
"""
import argparse, base64, json, shutil, subprocess, sys, tempfile, time, urllib.parse, urllib.request
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path

QUI = Path(__file__).resolve().parent; REPO = QUI.parent; LIB = REPO / '.libreria'; PORTA = 5317
FONTE = 'https://github.com/vaiomatteo-droid/esercizi-3d'
VERSIONE = 'e453347b5466b1760a40a252d28246f7060cd98b'      # esercizi-3d al 31 dicembre 2026: le versioni dopo cambiano la grafica del corpo e qui il corpo non si vede piu'
MUSCOLI = {'Abductors': 'Abduttori', 'Adductors': 'Adduttori', 'Biceps': 'Bicipiti', 'Calves': 'Polpacci', 'Chest': 'Pettorali', 'Core': 'Core', 'Forearms': 'Avambracci', 'Front Delts': 'Deltoide anteriore', 'Glutes': 'Glutei', 'Hamstrings': 'Femorali',
           'Hip Flexors': 'Flessori dell’anca', 'Lats': 'Gran dorsale', 'Lower Back': 'Lombari', 'Neck': 'Collo', 'Obliques': 'Obliqui', 'Quads': 'Quadricipiti', 'Rear Delts': 'Deltoide posteriore', 'Side Delts': 'Deltoide laterale', 'Tibialis': 'Tibiale anteriore',
           'Traps': 'Trapezio', 'Triceps': 'Tricipiti', 'Upper Back': 'Dorso alto'}

GAMBE = {'Abductors', 'Adductors', 'Calves', 'Glutes', 'Hamstrings', 'Hip Flexors', 'Quads', 'Tibialis'}

def corto(e, scelta=None):
    """Pantaloncino corto solo dove si illuminano soprattutto gambe e glutei; largo dove lavorano addome, busto o braccia."""
    if scelta: return scelta == 'corto'
    m = e['muscles']; return max(m, key=lambda x: x['share'])['name'] in GAMBE or sum(x['share'] for x in m if x['name'] in GAMBE) > sum(x['share'] for x in m) / 2

def run(*c, **k): subprocess.run(c, check=True, **k)

def prepara():
    if not LIB.exists(): run('git', 'clone', '-q', '--depth', '1', FONTE, LIB)
    run('git', '-C', LIB, 'fetch', '-q', '--depth', '1', 'origin', VERSIONE); run('git', '-C', LIB, 'reset', '-q', '--hard', VERSIONE)
    run('git', '-C', LIB, 'remote', 'set-url', '--push', 'origin', 'NON-CARICARE')      # la libreria non si tocca
    if not (LIB / 'node_modules/@fontsource/barlow-condensed').exists(): run('npm', 'install', '--no-save', '--silent', '@fontsource/barlow-condensed@5', cwd=LIB)
    (LIB / '.git/info/exclude').write_text('/data/corpo/\n/web/reel*.html\n/web/src/reel*.ts\n')
    shutil.copytree(REPO / 'corpo', LIB / 'data/corpo', dirs_exist_ok=True)
    for n in ('reel', 'reel-donna'): shutil.copy(QUI / f'{n}.ts', LIB / f'web/src/{n}.ts'); (LIB / f'web/{n}.html').write_text((QUI / 'reel.html').read_text().replace('/src/reel.ts', f'/src/{n}.ts'))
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
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('id', nargs='*'); a.add_argument('--prossimi', type=int, default=0, help='quanti prendere da lista.json tra quelli senza video'); a.add_argument('--sesso', default='male', choices=['male', 'female']); a.add_argument('--firma', default='CHINESIBIS'); a.add_argument('--giro', help='gradi di cui gira la camera, di norma 35'); a.add_argument('--da', help='gradi di cui spostare il punto di partenza della camera, di norma 0'); a.add_argument('--vicino', help='larghezza dell’inquadratura per gli esercizi larghi, di norma 0.84'); a.add_argument('--secondi', type=float, default=10); a.add_argument('--prova', action='store_true'); a = a.parse_args()
    if a.prossimi:
        f = REPO / 'catalogo.json'; fatti = {v['id'] for v in json.loads(f.read_text())} if f.exists() else set(); a.id += [v['id'] for v in json.loads((REPO / 'lista.json').read_text()) if v['id'] not in fatti][:a.prossimi]
    scelte = {v['id']: v for v in json.loads((REPO / 'lista.json').read_text())}      # "giro", "da", "vicino" e "pantaloncino" (corto o largo) di un esercizio si possono scrivere in lista.json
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
            camera = lambda k, normale: getattr(a, k) or scelte.get(i, {}).get(k, normale)
            url = f'http://localhost:{PORTA}/reel{"-donna" if a.sesso == "female" else ""}.html?' + urllib.parse.urlencode({'id': i, 'sex': a.sesso, 'title': e['name'], 'sub': ' · '.join(muscoli), 'sign': a.firma, 'turn': camera('giro', 35), 'start': camera('da', 0), 'near': camera('vicino', .84)} | ({'short': 1} if corto(e, scelte.get(i, {}).get('pantaloncino')) else {}))
            with tempfile.TemporaryDirectory() as d:
                ks = [round(x * n) for x in (0, .13, .5, .63)] if a.prova else list(range(n)); w = 1 if a.prova else 4
                with ProcessPoolExecutor(w) as pool: list(pool.map(foto, [(url, d, ks[j::w], n, giri) for j in range(w)]))
                if a.prova: run('ffmpeg', '-v', 'error', '-y', '-pattern_type', 'glob', '-i', f'{d}/*.jpg', '-vf', 'scale=360:-1,tile=4x1', '-frames:v', '1', f'/tmp/prova-{nome}.png'); print(f'/tmp/prova-{nome}.png'); continue
                run('ffmpeg', '-v', 'error', '-y', '-framerate', str(e['fps']), '-i', f'{d}/%04d.jpg', '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', REPO / f'video/{nome}.mp4')
                run('ffmpeg', '-v', 'error', '-y', '-i', f'{d}/{round(.55 * n):04}.jpg', '-vf', 'scale=480:-1', '-q:v', '4', REPO / f'copertine/{nome}.jpg')
            f = REPO / 'catalogo.json'; c = json.loads(f.read_text()) if f.exists() else []; voce = dict(id=nome, esercizio=i, nome=e['name'], sesso=a.sesso, muscoli=muscoli, secondi=round(n / e['fps'], 1), creato=next((v['creato'] for v in c if v['id'] == nome), date.today().isoformat()))      # un video rifatto tiene la sua data
            f.write_text(json.dumps(sorted([v for v in c if v['id'] != nome] + [voce], key=lambda v: v['nome']), ensure_ascii=False, indent=1) + '\n'); print(f"{e['name']}: video/{nome}.mp4, {round(time.time() - t)} s")
    finally: server.terminate()

if __name__ == '__main__': main()
