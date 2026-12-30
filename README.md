# Reel esercizi

Video verticali (720 × 1280, circa 10 secondi) degli esercizi, in stile studio, con i muscoli che si accendono. La pagina `index.html` li mostra tutti.

I movimenti vengono dalla libreria 3D [esercizi-3d](https://github.com/vaiomatteo-droid/esercizi-3d), che da qui viene **solo letta**: non si modifica mai per fare un video. Sono scritti in codice, non ripresi da persone reali: vanno controllati prima di usarli con un cliente.

## Aggiungere un video

```bash
python3 strumento/crea.py ID --prova     # quattro immagini di prova
python3 strumento/crea.py ID             # video, copertina e voce nel catalogo
```

`lista.json` è la lista dei 100 esercizi da fare, 10 al giorno, in ordine: `--prossimi 10` prende i primi 10 che non hanno ancora il video.

`ID` è il campo `id` del catalogo di esercizi-3d, per esempio `spacewheel-squat`. Opzioni: `--sesso female`, `--giro 40`, `--vicino 0.8`, `--firma "TESTO"`. Poi commit e push di `video`, `copertine` e `catalogo.json`.

## Licenze

Modelli, corpo e player: MIT, © Mustafa Cihat Aykaş ([testo](LICENZA-MODELLI.txt)). Macchine da palestra: gym3d, MIT ([testo](LICENZA-MACCHINE.txt)). Carattere Barlow: OFL ([testo](font/LICENZA-OFL.txt)).
