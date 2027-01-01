"""Reel con il movimento corretto, senza toccare esercizi-3d, lo strumento o il corpo.

    python3 correzioni/corretti.py prepara                 # copia di lavoro dei movimenti in /tmp/movimenti-corretti, con le correzioni gia' salvate
    (si corregge la riga dell'esercizio in /tmp/movimenti-corretti/motions/sets/*.py; spiegazioni in motions/README.md e all'inizio di motions/flow.py)
    python3 correzioni/corretti.py crea ID ... [--prova]   # ricalcola quei movimenti e crea i video (o le prove) come strumento/crea.py
    python3 correzioni/corretti.py salva                   # scrive le correzioni in correzioni/movimenti.diff

Il rig 'mix' ha la mano destra aperta e la sinistra chiusa: serve quando una mano appoggia e l'altra tiene un peso.
Serve numpy.
"""
import json, os, shutil, subprocess, sys
from pathlib import Path
QUI = Path(__file__).resolve().parent; REPO = QUI.parent; LAV = Path('/tmp/movimenti-corretti'); DIFF = QUI / 'movimenti.diff'
sys.dont_write_bytecode = True; sys.path.insert(0, str(REPO / 'strumento'))
import crea
TIPI = dict(weld='<u2', uv='<u2', indices='<u2', spans='u1', bones='u1', bind='<f4', sotto='<u2')

def mix(da, a):
    """Corpo con la mano destra aperta (palm-flat) e la sinistra chiusa (grip)."""
    import numpy as np
    def leggi(n):
        h = json.loads((da / f'{n}.json').read_text()); raw = (da / f'{n}.bin').read_bytes(); return h, {k: np.frombuffer(raw[o:o + l], TIPI[k]) for k, (o, l) in h['layout'].items()}
    h, g = leggi('body-grip-male'); f = leggi('body-palm-flat-male')[1]; R = [i for i, j in enumerate(h['joints']) if j in ('fore0R', 'fore1R', 'fore2R', 'gripR')]
    usa = np.zeros(len(g['spans']), bool)
    for x in (g, f): usa[np.repeat(np.arange(len(x['spans'])), x['spans'])[np.isin(x['bones'], R)]] = True
    fine = {id(x): np.r_[0, np.cumsum(x['spans'].astype(int))] for x in (g, f)}; ossa, pesi = [], []
    for v, u in enumerate(usa): x = f if u else g; e = fine[id(x)]; ossa.append(x['bones'][e[v]:e[v + 1]]); pesi.append(x['bind'].reshape(-1, 4)[e[v]:e[v + 1]])
    n = {**g, 'spans': np.where(usa, f['spans'], g['spans']).astype('u1'), 'bones': np.concatenate(ossa), 'bind': np.concatenate(pesi).ravel()}; raw, lay = b'', {}
    for k in h['layout']: b = n[k].tobytes(); lay[k] = [len(raw), len(b)]; raw += b; raw += b'\0' * (-len(raw) % 4)
    (a / 'body-mix-male.bin').write_bytes(raw); (a / 'body-mix-male.json').write_text(json.dumps({**h, 'layout': lay}))

def prepara():
    crea.prepara(); shutil.rmtree(LAV, ignore_errors=True); LAV.mkdir()
    for d in ('motions', 'tools', 'data'): shutil.copytree(crea.LIB / d, LAV / d, ignore=shutil.ignore_patterns('corpo', '__pycache__', 'body-mix-*'))
    if DIFF.exists(): subprocess.run(['patch', '-p1', '-s', '-i', DIFF], cwd=LAV, check=True)
    mix(LAV / 'data/rigs', LAV / 'data/rigs'); print('Copia di lavoro:', LAV)

def sincronizza(ids):
    """Nella copia locale .libreria, che non si carica mai: clip corrette, attrezzi nuovi, corpo mix."""
    D = crea.LIB / 'data'
    for i in ids: shutil.copy(LAV / f'data/clips/{i}-male.bin', D / 'clips')
    for f in (LAV / 'data/equipment').iterdir():
        if not (D / 'equipment' / f.name).exists(): shutil.copy(f, D / 'equipment')
    nuovi = {e['id']: e for e in json.loads((LAV / 'data/catalog.json').read_text())}; c = json.loads((D / 'catalog.json').read_text())
    for e in c:
        if e['id'] in ids: e.update({k: nuovi[e['id']][k] for k in ('frames', 'fps', 'muscles')})
    (D / 'catalog.json').write_text(json.dumps(c)); k = crea.LIB / 'web/src/player/skin.ts'; t = k.read_text(); v = "const open = rig.includes('-palm-')"
    if '-mix-' not in t: assert v in t; k.write_text(t.replace(v, v + " || (rig.includes('-mix-') && name.endsWith('R'))"))
    for f in LAV.glob('data/rigs/body-mix-*'): shutil.copy(f, D / 'rigs')
    for d in (D / 'corpo', D / 'corpo/corto'): mix(d, d)

def main():
    cosa, resto = (sys.argv[1:2] or [''])[0], sys.argv[2:]
    if cosa == 'prepara': prepara()
    elif cosa == 'crea':
        ids = [a for a in resto if a in {e['id'] for e in json.loads((LAV / 'data/catalog.json').read_text())}]
        if not ids: sys.exit('Nessun ID valido.')
        subprocess.run([sys.executable, 'motions/build.py', *ids], cwd=LAV, check=True, env={**os.environ, 'GOOD': '1', 'SEX': 'male'})
        prima = crea.prepara; crea.prepara = lambda: (prima(), sincronizza(ids)); sys.argv = ['crea.py', *resto]; crea.main()
    elif cosa == 'salva':
        subprocess.run(['git', '-C', crea.LIB, 'checkout', '-q', '--', 'motions'], check=True)
        r = subprocess.run(['diff', '-ruN', '-x', '__pycache__', f'{crea.LIB}/motions', f'{LAV}/motions'], capture_output=True, text=True)
        if r.returncode > 1: sys.exit(r.stderr)
        t = r.stdout.replace(f'{crea.LIB}/', 'a/').replace(f'{LAV}/', 'b/'); DIFF.write_text('\n'.join(x for x in t.split('\n') if not x.startswith('diff -ruN'))); print(DIFF)
    else: sys.exit(__doc__)
if __name__ == '__main__': main()
