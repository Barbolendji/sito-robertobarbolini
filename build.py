#!/usr/bin/env python3
"""Costruisce le pagine del sito.

Legge i modelli in src/ e i dati in dati/, scrive le pagine finite in sito/.
La cartella sito/ è quella da pubblicare su Netlify.

Uso:  python3 build.py        (serve solo Python 3, nessun pacchetto da installare)

Per aggiungere un libro: una riga in più in dati/libri.csv, poi di nuovo python3 build.py.
Per la copertina: la sorgente va in materiali/copertine-sorgenti/<nome>.jpg e il nome nella colonna
«copertina» (<nome>.jpg); poi python3 immagini.py, che prepara le versioni per il web, e python3 build.py.
"""
import csv
import datetime
import hashlib
import html
import json
import re
import struct
from pathlib import Path

RADICE = Path(__file__).resolve().parent
SRC = RADICE / "src"
DATI = RADICE / "dati"
OUT = RADICE / "sito"
# Dove vive il sito adesso.
# Anteprima: l'indirizzo di prova di Netlify, nascosto ai motori di ricerca (serve a farlo vedere a Roberto).
# Lancio: ANTEPRIMA = False, poi python3 build.py e si ripubblica. Indirizzi, anteprima di condivisione,
# sitemap e robots passano al dominio vero e il sito torna visibile ai motori di ricerca.
ANTEPRIMA = True
DOMINIO = "https://roberto-barbolini.netlify.app" if ANTEPRIMA else "https://www.robertobarbolini.it"
EMAIL = "barbobis@gmail.com"
# Oggetto della mail che Netlify manda per ogni messaggio del modulo. Il numero del messaggio lo tiene diverso
# ogni volta: con lo stesso oggetto per tutti, Gmail riunirebbe i messaggi in un'unica conversazione.
# Se il browser ha JavaScript, js/sito.js lo sostituisce col nome di chi scrive («Messaggio di Anna Rossi dal sito»).
OGGETTO_MODULO = "Messaggio dal sito (%{submissionId})"
OGGI = datetime.date.today()

SITI_EDITORI = ("metilene-edizioni.it", "vallecchi-firenze.it", "lanavediteseo.eu")
GRUPPI = ["Narrativa", "Racconti", "Saggi", "Teatro e satira"]


def e(testo):
    return html.escape(str(testo), quote=True)


def slug(testo):
    return re.sub(r"[^a-z0-9]+", "-", testo.lower()).strip("-")


def leggi_csv(nome):
    with open(DATI / nome, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def misure_jpeg(percorso):
    """Larghezza e altezza di un JPEG, senza librerie esterne."""
    with open(percorso, "rb") as f:
        dati = f.read()
    i = 2
    while i < len(dati):
        if dati[i] != 0xFF:
            i += 1
            continue
        marcatore = dati[i + 1]
        lunghezza = struct.unpack(">H", dati[i + 2:i + 4])[0]
        if marcatore in (0xC0, 0xC1, 0xC2):
            altezza, larghezza = struct.unpack(">HH", dati[i + 5:i + 9])
            return larghezza, altezza
        i += 2 + lunghezza
    return None


def con_versione(percorso):
    """Indirizzo di un file del sito con l'impronta del suo contenuto («img/x.webp?v=1a2b3c4d»).
    Le immagini restano in cache nel browser per una settimana (sito/_headers): se una cambia e tiene lo stesso nome,
    chi l'ha già vista continuerebbe a vedere la vecchia. Con l'impronta, file nuovo vuol dire indirizzo nuovo."""
    impronta = hashlib.md5((OUT / percorso).read_bytes()).hexdigest()[:8]
    return f"{percorso}?v={impronta}"


def misure_webp(percorso):
    """Larghezza e altezza di un WebP, senza librerie esterne."""
    with open(percorso, "rb") as f:
        dati = f.read(30)
    blocco = dati[12:16]
    if blocco == b"VP8 ":
        return (struct.unpack("<H", dati[26:28])[0] & 0x3FFF, struct.unpack("<H", dati[28:30])[0] & 0x3FFF)
    if blocco == b"VP8L":
        b = dati[21:25]
        return (1 + (((b[1] & 0x3F) << 8) | b[0]), 1 + (((b[3] & 0x0F) << 10) | (b[2] << 2) | ((b[1] & 0xC0) >> 6)))
    if blocco == b"VP8X":
        return (1 + int.from_bytes(dati[24:27], "little"), 1 + int.from_bytes(dati[27:30], "little"))
    return None


# ---------- Dati ----------

libri = leggi_csv("libri.csv")
for libro in libri:
    libro["anno"] = int(libro["anno"])
libri.sort(key=lambda l: (-l["anno"], l["titolo"]))
curatele = leggi_csv("curatele.csv")


def didascalia(libro):
    if libro["in_uscita"]:
        return f"{libro['editore']}, {libro['in_uscita']}"
    return libro["nuova_edizione"] or f"{libro['editore']}, {libro['anno']}"


# Quanto è larga la copertina in ogni punto del sito, in pixel, misurata nel browser. In pixel e non in rem:
# nell'attributo sizes il rem vale sempre 16px, mentre qui la pagina usa 15px fino a 1500px di larghezza.
# Libri: 15rem nel margine, 7.5rem nella scheda sul telefono. Home: 8rem nel margine. Novità: 14rem e 8rem.
LARGHEZZE = {
    "libri": "(max-width: 899px) 113px, (min-width: 1500px) 240px, 225px",
    "home": "(min-width: 1500px) 128px, 120px",
    "novita": "(max-width: 899px) 120px, (min-width: 1500px) 224px, 210px",
    "novita-margine": "(min-width: 1500px) 128px, 120px",
    # il ritratto: 20rem nel margine, 8rem sul telefono (7.4rem sotto i 390px)
    "ritratto": "(max-width: 389px) 111px, (max-width: 899px) 120px, (min-width: 1500px) 320px, 300px",
}


def immagine(percorso_jpg, alt, larghezza, caricamento="lazy", extra="", normale=240):
    """<picture>: WebP per schermi normali (<nome>-240.webp) e retina (<nome>.webp), il browser sceglie in base
    a larghezza e densità; JPEG di ripiego per i browser senza WebP. Le versioni le prepara immagini.py."""
    misure = misure_jpeg(OUT / percorso_jpg)
    dimensioni = f' width="{misure[0]}" height="{misure[1]}"' if misure else ""
    img = (f'<img src="{e(con_versione(percorso_jpg))}" alt="{e(alt)}"{dimensioni} loading="{caricamento}" decoding="async"{extra}>')
    jpg = OUT / percorso_jpg
    candidati = [p for p in (jpg.with_name(f"{jpg.stem}-{normale}.webp"), jpg.with_suffix(".webp")) if p.exists()]
    if not candidati:
        return img
    cartella = str(Path(percorso_jpg).parent)
    srcset = ", ".join(f"{con_versione(f'{cartella}/{p.name}')} {misure_webp(p)[0]}w" for p in candidati)
    return f'<picture><source type="image/webp" srcset="{e(srcset)}" sizes="{larghezza}">{img}</picture>'


def copertina(libro, caricamento="lazy", dove="libri"):
    nome = libro["copertina"]
    file = OUT / "img" / "copertine" / nome if nome else None
    if file and file.exists():
        return immagine(f"img/copertine/{nome}", f"Copertina di {libro['titolo']}", LARGHEZZE[dove], caricamento)
    lungo = " lungo" if len(libro["titolo"]) > 26 else ""
    return (f'<span class="tela tela-{slug(libro["gruppo"])}{lungo}" aria-hidden="true">'
            f'<span class="tela-titolo">{e(libro["titolo"])}</span>'
            f'<span class="tela-autore">Roberto Barbolini</span></span>')


def scheda(libro):
    righe = []
    if libro["sottotitolo"]:
        righe.append(f'<p class="scheda-sottotitolo">{e(testo_corrente(libro["sottotitolo"]))}</p>')
    if libro["in_uscita"]:
        righe.append(f'<p class="scheda-dati">{e(libro["genere"])}. <span class="insieme">{e(libro["editore"])}, '
                     f'in uscita a {e(libro["in_uscita"])}.</span></p>')
    else:
        righe.append(f'<p class="scheda-dati">{e(libro["genere"])}. <span class="insieme">{e(libro["editore"])}, '
                     f'{libro["anno"]}.</span></p>')
    if libro["nuova_edizione"]:
        righe.append(f'<p class="scheda-dati">Nuova edizione: {e(libro["nuova_edizione"])}.</p>')
    if libro["nota"]:
        righe.append(f'<p>{e(testo_corrente(libro["nota"]))}</p>')
    if libro["isbn"]:
        etichetta = "ISBN della nuova edizione" if libro["nuova_edizione"] else "ISBN"
        righe.append(f'<p class="scheda-dati">{etichetta} {e(libro["isbn"])}</p>')
    if libro["link"]:
        editore = any(s in libro["link"] for s in SITI_EDITORI)
        testo = "Scheda dell’editore" if editore else "Scheda in libreria"
        righe.append(f'<p><a href="{e(libro["link"])}" target="_blank" rel="noopener">{testo}</a></p>')
    return "\n".join(righe)


def presentazione(libro):
    """La frase dell'autore sul libro (colonna «presentazione»), la stessa della home: nella scheda sta subito
    sotto il titolo; sul telefono a tutta misura, sotto copertina e dati. L'ordine lo decide il CSS."""
    if not libro.get("presentazione"):
        return ""
    return f'<p class="scheda-presentazione">{e(testo_corrente(libro["presentazione"]))}</p>\n'


PAROLE_DI_TRE = {"una", "uno", "gli", "con", "per", "tra", "fra", "del", "dei", "dal", "dai", "nel", "nei", "sul"}


def lega_nomi(testo):
    """Nome e cognome non si separano («Sherlock Holmes»). Le catene di maiuscole si legano a coppie
    («San Cataldo» + «Cemetery Blues»): legate tutte insieme non entrerebbero nella riga del telefono."""
    return re.sub(r"\b([A-ZÀ-Ý][a-zà-ÿ]+) ([A-ZÀ-Ý][a-zà-ÿ]\w*)", "\\1\u00a0\\2", testo)


# A capo che le regole non vedono: il verbo non si stacca dal nome («sceglie Chico / e altri racconti»)
# e la via dal suo nome («in via / Pastrengo»).
LEGAMI_A_MANO = {"sceglie Chico": "sceglie\u00a0Chico", "via Pastrengo": "via\u00a0Pastrengo"}


def senza_vedove(testo):
    """Spazi indivisibili: articoli, preposizioni e congiunzioni brevi restano attaccati alla parola che segue
    («a Joyce», «una deviazione»), e nome e cognome non si separano («Sherlock Holmes»)."""
    for da, a in LEGAMI_A_MANO.items():
        testo = testo.replace(da, a)
    testo = re.sub(r"(?<!\S)(\w{1,3}) ",
                   lambda m: m.group(1) + ("\u00a0" if len(m.group(1)) <= 2 or m.group(1).lower() in PAROLE_DI_TRE else " "),
                   testo)
    return lega_nomi(testo)


ARTICOLI_LUNGHI = {"una", "uno", "gli"}


def testo_corrente(testo):
    """Nel testo corrente meno legami che nei titoli, per non irrigidire gli a capo: restano attaccate alla parola
    che segue le parole di una o due lettere («a», «da», «mi») e gli articoli; le preposizioni di tre lettere
    («con», «per») possono restare a fine riga. I nomi non si separano, fino a tre parole di fila
    («Thomas De Quincey», «Emilia Romagna Teatro»), e la «&» resta fra i suoi due nomi («Greco & Greco»)."""
    testo = re.sub(r"(?<!\S)(\w+) ",
                   lambda m: m.group(1) + ("\u00a0" if len(m.group(1)) <= 2 or m.group(1).lower() in ARTICOLI_LUNGHI else " "),
                   testo)
    testo = re.sub(r" (&(?:amp;)?) ", "\u00a0\\1\u00a0", testo)

    def lega(m):
        # un nome legato non supera i 22 caratteri: più lungo non entrerebbe nella riga di un telefono stretto
        parole = m.group(0).split(" ")
        while len(parole) > 1 and len(" ".join(parole)) > 22:
            parole.pop()
        tenute = " ".join(parole)
        return tenute.replace(" ", "\u00a0") + m.group(0)[len(tenute):]

    return re.sub(r"\b[A-ZÀ-Ý][a-zà-ÿ]+(?: [A-ZÀ-Ý][a-zà-ÿ]\w*){1,2}", lega, testo)


def testo_corrente_html(html):
    """Le stesse regole su un pezzo di pagina già scritto in HTML: tocca solo il testo, mai i tag."""
    return "".join(pezzo if pezzo.startswith("<") else testo_corrente(pezzo)
                   for pezzo in re.split(r"(<[^>]+>)", html))


def voce(libro, modo):
    titolo = (f'<span class="titolo"><span class="carta"><span class="segno">{e(senza_vedove(libro["titolo"]))}</span></span></span>'
              f'<span class="puntini" aria-hidden="true"></span>'
              f'<span class="anno">{libro["anno"]}</span>')
    attributi = (f'class="voce" data-gruppo="{slug(libro["gruppo"])}" '
                 f'data-didascalia="{e(didascalia(libro))}"')
    if modo == "link":
        return (f'<li {attributi}>'
                f'<a class="riga" href="libri.html#{libro["slug"]}">{titolo}</a>'
                f'<figure class="copertina" hidden>{copertina(libro, dove="home")}</figure></li>')
    return (f'<li {attributi}>\n<details name="libro" id="{libro["slug"]}">\n'
            f'<summary>{titolo}</summary>\n'
            f'<div class="scheda">\n<figure class="copertina">{copertina(libro)}</figure>\n'
            f'<div class="scheda-testo">\n{scheda(libro)}\n</div>\n{presentazione(libro)}</div>\n</details>\n</li>')


def pannello():
    return ('<aside class="pannello" aria-hidden="true">'
            '<div class="pannello-cornice"></div><p class="pannello-didascalia"></p></aside>')


def indice(elenco, nome, modo, classe, coda=""):
    voci = "\n".join(voce(l, modo) for l in elenco)
    return (f'<div class="blocco-indice" data-indice="{nome}">\n'
            f'<ol class="indice {classe}">\n{voci}\n</ol>\n{pannello()}\n{coda}</div>')


def filtri():
    conteggi = {g: sum(1 for l in libri if l["gruppo"] == g) for g in GRUPPI}
    pulsanti = [f'<button class="filtro" type="button" data-filtro="tutti" aria-pressed="true">'
                f'<span class="segno">Tutti</span><span class="conta">{len(libri)}</span></button>']
    for g in GRUPPI:
        pulsanti.append(f'<button class="filtro" type="button" data-filtro="{slug(g)}" aria-pressed="false">'
                        f'<span class="segno">{e(g)}</span><span class="conta">{conteggi[g]}</span></button>')
    return ('<div class="filtri" role="group" aria-label="Mostra i libri per genere">\n'
            + "\n".join(pulsanti) + '\n</div>\n<p id="stato-filtro" class="stato-filtro" aria-live="polite"></p>')


def novita():
    """Il libro uscito per ultimo nella colonna di testo, quello annunciato nel margine."""
    usciti = [l for l in libri if not l["in_uscita"]]
    ultimo = max(usciti, key=lambda l: l["anno"])
    prossimi = [l for l in libri if l["in_uscita"]]

    def volume(libro, classe, quando, vetrina=False, dove="novita"):
        sotto = f'<p class="volume-sottotitolo">{e(libro["sottotitolo"])}</p>\n' if libro["sottotitolo"] else ""
        extra = ""
        if vetrina:
            if libro.get("presentazione"):
                extra += f'<p class="volume-presentazione">{e(testo_corrente(libro["presentazione"]))}</p>\n'
            extra += f'<p class="volume-link"><a href="libri.html#{libro["slug"]}">Scheda del libro</a></p>\n'
        return (f'<article class="volume {classe}">\n'
                f'<a class="volume-copertina" href="libri.html#{libro["slug"]}" tabindex="-1" aria-hidden="true">'
                f'{copertina(libro, "eager", dove)}</a>\n<div class="volume-testo">\n'
                f'<p class="volume-quando">{e(quando)}</p>\n'
                f'<h3><a href="libri.html#{libro["slug"]}">{e(libro["titolo"])}</a></h3>\n{sotto}'
                f'<p class="volume-editore">{e(libro["editore"])}</p>\n</div>\n{extra}</article>')

    pezzi = [volume(ultimo, "volume-principale", f"Uscito nel {ultimo['anno']}", vetrina=True)]
    pezzi += [volume(p, "volume-margine", f"In arrivo, {p['in_uscita']}", dove="novita-margine") for p in prossimi[:1]]
    return ('<section class="sezione novita" id="novita" aria-labelledby="titolo-novita">\n'
            '<h2 id="titolo-novita">Novità</h2>\n' + "\n".join(pezzi) + '\n</section>')


def elenco_curatele():
    righe = []
    for c in curatele:
        di = f' di {e(c["autore"])}' if c["autore"] else ""
        righe.append(f'<li><cite>{e(c["titolo"])}</cite>{di}, {e(c["edizione"])}. {e(c["contributo"])}</li>')
    return '<ul class="elenco">\n' + "\n".join(righe) + "\n</ul>"


# ---------- Parti comuni ----------

PERSONA = {
    "@type": "Person",
    "name": "Roberto Barbolini",
    "birthDate": "1951-07-22",
    "birthPlace": "Formigine",
    "jobTitle": "Scrittore e critico",
    "url": DOMINIO + "/",
    "image": DOMINIO + "/img/ritratto.jpg",
    "sameAs": ["https://it.wikipedia.org/wiki/Roberto_Barbolini"],
}


def jsonld(dati):
    testo = json.dumps({"@context": "https://schema.org", **dati}, ensure_ascii=False, indent=1)
    return f'<script type="application/ld+json">\n{testo}\n</script>'


def testa(titolo, descrizione, percorso, extra=""):
    url = f"{DOMINIO}/{percorso}"
    return f"""<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titolo)}</title>
<meta name="description" content="{e(descrizione)}">
<link rel="canonical" href="{url}">
<link rel="preload" href="fonts/etbook-tondo.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="css/stile.css">
<link rel="icon" href="favicon.ico" sizes="32x32">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<meta name="theme-color" content="#fffff8">
<meta property="og:type" content="website">
<meta property="og:locale" content="it_IT">
<meta property="og:site_name" content="Roberto Barbolini">
<meta property="og:title" content="{e(titolo)}">
<meta property="og:description" content="{e(descrizione)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{DOMINIO}/{con_versione('img/condivisione.jpg')}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:alt" content="Roberto Barbolini: «Scrivo racconti brevi e provo a farvi ridere»">
<meta name="twitter:card" content="summary_large_image">
{extra}""".rstrip()


def testata(attuale):
    def link(href, testo):
        corrente = ' aria-current="page"' if href == attuale else ""
        return f'<a href="{href}"{corrente}><span class="segno">{testo}</span></a>'
    return (f'<header class="testata pagina">\n<p class="firma"><a href="index.html">Roberto Barbolini</a>'
            f'<span class="qualifica">scrittore e critico, nato nel&nbsp;1951</span></p>\n'
            f'<nav aria-label="Sezioni del sito">{link("libri.html", "Libri")}'
            f'{link("biografia.html", "Biografia")}{link("#contatti", "Contatti")}</nav>\n</header>')


def modulo():
    """Modulo dei contatti, gestito da Netlify Forms: ogni messaggio arriva per email a Roberto.
    - data-netlify: Netlify trova il modulo quando pubblica il sito (serve «Form detection» attivo) e aggiunge
      da sé il campo nascosto form-name.
    - name="email": nella mail di notifica «Rispondi» va direttamente a chi ha scritto.
    - subject: l'oggetto della mail (vedi OGGETTO_MODULO).
    - bot-field: trappola per i programmi che riempiono i moduli da soli. È nascosto: una persona non lo vede.
    - action: dopo l'invio Netlify mostra grazie.html.
    - .manca: l'avviso sotto il campo sbagliato, in italiano. Con JavaScript lo mostra la classe .errato (js/sito.js),
      senza JavaScript :user-invalid. La nuvoletta del browser sparisce dopo pochi secondi e parla la lingua del browser.
    - pattern sull'email: type="email" accetta anche «anna.rossi@gmail», senza punto; così Roberto non potrebbe rispondere.
    Come si attiva su Netlify e a chi arrivano le mail: appunti del progetto, sezione «Modulo dei contatti»."""
    return f"""<form class="modulo" name="contatti" method="POST" action="/grazie" data-netlify="true" netlify-honeypot="bot-field">
<input type="hidden" name="subject" value="{e(OGGETTO_MODULO)}">
<p class="trappola" hidden><label>Lasciate vuoto questo campo: <input name="bot-field" tabindex="-1" autocomplete="off"></label></p>
<p class="campo"><label for="modulo-nome">Nome</label>
<input id="modulo-nome" name="nome" type="text" autocomplete="name" autocapitalize="words" enterkeyhint="next" maxlength="100" required aria-describedby="manca-nome">
<span class="manca" id="manca-nome">Scrivete il vostro nome.</span></p>
<p class="campo"><label for="modulo-email">Email</label>
<input id="modulo-email" name="email" type="email" autocomplete="email" enterkeyhint="next" maxlength="200" required aria-describedby="manca-email" pattern="[^@\\s]+@[^@\\s]+\\.[^@\\s]{{2,}}" title="Un indirizzo completo, come nome@esempio.it">
<span class="manca" id="manca-email">Scrivete un indirizzo completo (come&nbsp;nome@esempio.it).</span></p>
<p class="campo"><label for="modulo-messaggio">Messaggio</label>
<textarea id="modulo-messaggio" name="messaggio" rows="6" maxlength="5000" required aria-describedby="manca-messaggio"></textarea>
<span class="manca" id="manca-messaggio">Scrivete il messaggio.</span></p>
<p class="invio"><button type="submit">Invia il messaggio</button></p>
<p class="modulo-nota">Nome, email e messaggio servono solo a rispondervi. <a href="privacy.html">Informativa sulla privacy</a></p>
</form>"""


def piede(con_modulo=True):
    """Il piede di ogni pagina: Contatti (col modulo, tranne che in grazie.html) e colofone."""
    if con_modulo:
        scrivimi = (f'<div class="scrivimi">\n<p>Per presentazioni, interviste e altre richieste, scrivetemi qui&nbsp;sotto '
                    f'o&nbsp;a&nbsp;<a href="mailto:{EMAIL}">{EMAIL}</a></p>\n{modulo()}\n</div>')
    else:
        scrivimi = (f'<p>Per presentazioni, interviste e altre richieste, scrivetemi '
                    f'a&nbsp;<a href="mailto:{EMAIL}">{EMAIL}</a></p>')
    return f"""<footer class="piede pagina" id="contatti">
<h2>Contatti</h2>
{scrivimi}
<div class="colofone">
<p class="minore"><a href="https://it.wikipedia.org/wiki/Roberto_Barbolini">Roberto Barbolini su Wikipedia</a></p>
<p class="minore">© {OGGI.year} Roberto Barbolini</p>
<p class="minore">Composto in ET Book</p>
</div>
</footer>"""


# ---------- Pagine ----------

def libro_jsonld(l):
    dati = {"@type": "Book", "name": l["titolo"], "author": {"@type": "Person", "name": "Roberto Barbolini"},
            "datePublished": str(l["anno"]), "publisher": {"@type": "Organization", "name": l["editore"]},
            "url": f"{DOMINIO}/libri.html#{l['slug']}"}
    if l["sottotitolo"]:
        dati["alternativeHeadline"] = l["sottotitolo"]
    if l["isbn"]:
        dati["isbn"] = l["isbn"]
    return dati


PREMI = [
    "Premio Dessì per la narrativa, 1992, con La strada fantasma",
    "Premio Guareschi e Premio Parco Majella, 2021, con Il maiale e lo sciamano",
    "Premio Res Aulica, 2024, con Breve brevissimo",
]

PAGINE = {
    "index.html": dict(
        titolo="Roberto Barbolini, scrittore",
        descrizione="Roberto Barbolini scrive racconti brevi e prova a farvi ridere. Romanzi, racconti e saggi dal 1981 a oggi.",
        percorso="",
        extra=jsonld(PERSONA),
        segnaposti={
            "{{NOVITA}}": novita,
            "{{RITRATTO}}": lambda: immagine("img/ritratto.jpg", "Roberto Barbolini", LARGHEZZE["ritratto"],
                                             "eager", ' fetchpriority="high"', normale=320),
            "{{INDICE_HOME}}": lambda: indice([l for l in libri if l["in_home"]], "home", "link", "indice-home",
                                              f'<p class="tutti"><a href="libri.html">Tutti i {len(libri)} libri, '
                                              f'{min(l["anno"] for l in libri)}–{max(l["anno"] for l in libri)}</a></p>\n'),
        },
    ),
    "libri.html": dict(
        titolo="Libri di Roberto Barbolini",
        descrizione="Tutti i libri di Roberto Barbolini: romanzi, racconti e saggi dal 1981 a oggi.",
        percorso="libri.html",
        extra=jsonld({"@type": "ItemList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "item": libro_jsonld(l)} for i, l in enumerate(libri)]}),
        segnaposti={
            "{{FILTRI}}": filtri,
            "{{INDICE_COMPLETO}}": lambda: indice(libri, "completo", "dettagli", "indice-completo"),
        },
    ),
    "biografia.html": dict(
        titolo="Biografia di Roberto Barbolini",
        descrizione="Roberto Barbolini, nato a Formigine nel 1951: giornalista, critico teatrale, scrittore e saggista.",
        percorso="biografia.html",
        extra=jsonld({**PERSONA, "award": PREMI}),
        segnaposti={"{{CURATELE}}": elenco_curatele},
        a_capo=True,
    ),
    "privacy.html": dict(
        titolo="Privacy, Roberto Barbolini",
        descrizione="Come vengono trattati i dati lasciati nel modulo dei contatti. Il sito non usa cookie.",
        percorso="privacy.html",
        extra="",
        segnaposti={"{{EMAIL}}": lambda: f'<a href="mailto:{EMAIL}">{EMAIL}</a>'},
    ),
    # la pagina che Netlify mostra dopo l'invio del modulo (action="/grazie"): fuori dalla sitemap e dai motori
    "grazie.html": dict(
        titolo="Messaggio inviato, Roberto Barbolini",
        descrizione="Il messaggio è stato inviato.",
        percorso="grazie.html",
        extra='<meta name="robots" content="noindex">',
        segnaposti={},
        modulo=False,
    ),
    "404.html": dict(
        titolo="Pagina non trovata, Roberto Barbolini",
        descrizione="Questa pagina non esiste.",
        percorso="404.html",
        extra='<meta name="robots" content="noindex">\n<base href="/">',
        segnaposti={},
    ),
}


def costruisci():
    for nome, pagina in PAGINE.items():
        modello = (SRC / nome).read_text(encoding="utf-8")
        modello = modello.replace("{{TESTA}}", testa(pagina["titolo"], pagina["descrizione"],
                                                      pagina["percorso"], pagina["extra"]))
        modello = modello.replace("{{TESTATA}}", testata(nome)).replace("{{PIEDE}}", piede(pagina.get("modulo", True)))
        for segnaposto, funzione in pagina["segnaposti"].items():
            modello = modello.replace(segnaposto, funzione())
        rimasti = re.findall(r"\{\{[A-Z_]+\}\}", modello)
        if rimasti:
            raise SystemExit(f"{nome}: segnaposti non sostituiti {rimasti}")
        if pagina.get("a_capo"):
            # pagine scritte a mano (la biografia): gli a capo seguono le regole del testo corrente
            modello = re.sub(r"<main\b.*?</main>", lambda m: testo_corrente_html(m.group(0)), modello, flags=re.S)
        if nome == "privacy.html":
            # il link della nota sotto il modulo porta a questa stessa pagina
            modello = modello.replace('<a href="privacy.html">Informativa sulla privacy</a>',
                                      '<a href="privacy.html" aria-current="page">Informativa sulla privacy</a>')
        (OUT / nome).write_text(modello, encoding="utf-8")

    pubbliche = ["", "libri.html", "biografia.html"]
    voci = "\n".join(f"<url><loc>{DOMINIO}/{p}</loc><lastmod>{OGGI.isoformat()}</lastmod></url>" for p in pubbliche)
    (OUT / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{voci}\n</urlset>\n', encoding="utf-8")
    # File di servizio per Netlify: durata della cache e, in anteprima, il divieto di indicizzare
    testate = ("/fonts/*\n  Cache-Control: public, max-age=31536000, immutable\n"
               "/img/*\n  Cache-Control: public, max-age=604800\n")
    if ANTEPRIMA:
        testate += ("# Anteprima: i motori di ricerca restano fuori. Sparisce con ANTEPRIMA = False in build.py\n"
                    "/*\n  X-Robots-Tag: noindex\n")
    (OUT / "_headers").write_text(testate, encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {DOMINIO}/sitemap.xml\n", encoding="utf-8")

    print(f"Fatto: {len(PAGINE)} pagine, {len(libri)} libri, "
          f"{sum(1 for l in libri if not copertina(l).startswith('<span'))} copertine vere.")
    if ANTEPRIMA:
        print(f"ANTEPRIMA: indirizzi su {DOMINIO}, sito nascosto ai motori di ricerca. "
              "Per il lancio: ANTEPRIMA = False in build.py.")


if __name__ == "__main__":
    costruisci()
