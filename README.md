# Reel esercizi

Video verticali (720 × 1280, circa 10 secondi) degli esercizi, in stile studio, con i muscoli che si accendono. La pagina `index.html` li mostra tutti.

I movimenti vengono dalla libreria 3D [esercizi-3d](https://github.com/vaiomatteo-droid/esercizi-3d), che da qui viene **solo letta**: non si modifica mai per fare un video. Lo strumento usa sempre la versione del 31 dicembre 2026 (`VERSIONE` in `strumento/crea.py`), perché quelle dopo cambiano la grafica del corpo. Sono scritti in codice, non ripresi da persone reali: vanno controllati prima di usarli con un cliente.

## Il corpo

L'uomo dei video è nella cartella `corpo`: un modello generato con Tripo, montato sullo scheletro di esercizi-3d. Muscoli e movimenti restano quelli della libreria. Ha due pantaloncini: corto e aderente (`corpo/corto`) dove si illuminano soprattutto gambe e glutei, largo in tutti gli altri esercizi. Lo strumento sceglie da solo in base ai muscoli; per forzarlo si scrive `"pantaloncino": "corto"` o `"largo"` nella riga dell'esercizio in `lista.json`. La versione donna (`--sesso female`) usa ancora il corpo della libreria, nello stile di prima.

## Aggiungere un video

```bash
python3 strumento/crea.py ID --prova     # quattro immagini di prova
python3 strumento/crea.py ID             # video, copertina e voce nel catalogo
```

`lista.json` è la lista dei 100 esercizi da fare, 10 al giorno, in ordine: `--prossimi 10` prende i primi 10 che non hanno ancora il video.

`ID` è il campo `id` del catalogo di esercizi-3d, per esempio `spacewheel-squat`. Opzioni: `--giro 40` (gradi di cui gira la camera), `--da 25` (da dove parte), `--vicino 0.8`, `--firma "TESTO"`, `--sesso female`. Le inquadrature speciali di un esercizio si scrivono in `lista.json` (`giro`, `da`, `vicino`) e lo strumento le usa da solo. Poi commit e push di `video`, `copertine` e `catalogo.json`.

## Licenze

Corpo maschile: Modello 3D Tripo, CC BY 4.0 ([testo](corpo/LICENZA.txt)); chi pubblica i video deve citarlo. Movimenti, corpo femminile e player: MIT, © Mustafa Cihat Aykaş ([testo](LICENZA-MODELLI.txt)). Macchine da palestra: gym3d, MIT ([testo](LICENZA-MACCHINE.txt)). Carattere Barlow: OFL ([testo](font/LICENZA-OFL.txt)).
