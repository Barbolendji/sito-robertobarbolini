# robertobarbolini.it

Il sito di Roberto Barbolini, scrittore e critico.

- `dati/`: l'elenco dei libri (`libri.csv`) e delle curatele.
- `src/`: i modelli delle pagine.
- `sito/`: stile, script, caratteri e immagini.

Le pagine HTML le genera `build.py`, che usa solo Python 3: `python3 build.py`.
Su Netlify succede da sé a ogni modifica, come indicato in `netlify.toml`.
