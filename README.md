# robertobarbolini.it

Il sito di Roberto Barbolini, scrittore e critico.

- `dati/libri/`: un file per libro. Il nome del file è anche l'indirizzo della scheda (`libri.html#nome`).
- `dati/biografia.json`: biografia, premi, curatele e traduzioni.
- `dati/copertine/`: le copertine, come le mostra il pannello.
- `src/`: i modelli delle pagine.
- `sito/`: stile, script, caratteri, immagini e il pannello (`sito/admin`).

Libri e biografia si modificano dal pannello, all'indirizzo `/admin`: ogni salvataggio diventa una modifica
in questo repository, e Netlify rifà il sito da solo.

Le pagine HTML le genera `build.py`: `python3 build.py`. Serve Python 3; Pillow (`requirements.txt`) solo
per preparare le copertine caricate dal pannello. Su Netlify succede da sé, come indicato in `netlify.toml`.
Lo stesso controllo gira su GitHub a ogni salvataggio (`.github/workflows/controllo.yml`): se non passa,
GitHub lo segnala per email.
