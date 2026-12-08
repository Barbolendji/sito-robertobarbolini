/* Roberto Barbolini, sito d'autore.
   Indice dei titoli: copertina accanto al titolo, filtri per genere, apertura da link.
   La scheda aperta tiene la copertina e aggiorna l'indirizzo. */
(function () {
  "use strict";

  var blocchi = document.querySelectorAll("[data-indice]");
  if (!blocchi.length) return;

  // Mostra nel pannello la copertina della voce e la segna come attiva
  function mostra(blocco, voce) {
    if (!voce || voce.hidden) return;
    var attuale = blocco.querySelector(".voce.attiva");
    if (attuale === voce) return;
    if (attuale) attuale.classList.remove("attiva");
    voce.classList.add("attiva");

    var pannello = blocco.querySelector(".pannello");
    if (!pannello) return;
    var figura = voce.querySelector(".copertina");
    pannello.querySelector(".pannello-cornice").innerHTML = figura ? figura.innerHTML : "";
    pannello.querySelector(".pannello-didascalia").textContent = voce.getAttribute("data-didascalia") || "";
    pannello.classList.remove("cambia");
    void pannello.offsetWidth;
    pannello.classList.add("cambia");
  }

  // La scheda aperta tiene per sé il pannello: finché è sullo schermo, copertina e didascalia
  // sono le sue, e passare il mouse su un altro titolo non le cambia.
  function schedaInVista(blocco) {
    var aperta = blocco.querySelector("details[open]");
    if (!aperta) return null;
    var scatola = aperta.getBoundingClientRect();
    return scatola.bottom > 0 && scatola.top < window.innerHeight ? aperta.closest(".voce") : null;
  }

  function anteprima(blocco, voce) {
    var ferma = schedaInVista(blocco);
    if (!ferma || ferma === voce) mostra(blocco, voce);
  }

  // Quando la scheda aperta torna sullo schermo, il pannello torna alla sua copertina
  var ritorno = "IntersectionObserver" in window ? new IntersectionObserver(function (viste) {
    viste.forEach(function (vista) {
      var dettagli = vista.target;
      if (vista.isIntersecting && dettagli.open) mostra(dettagli.closest("[data-indice]"), dettagli.closest(".voce"));
    });
  }) : null;

  // L'indirizzo segue il libro aperto (libri.html#il-salto-del-cavallo), senza aggiungere passi alla cronologia
  function segnaIndirizzo(id) {
    if (!window.history || !history.replaceState) return;
    if (decodeURIComponent(window.location.hash.slice(1)) === id) return;
    try {
      history.replaceState(null, "", id ? "#" + id : window.location.pathname + window.location.search);
    } catch (errore) { /* l'indirizzo resta com'è */ }
  }

  function primaVisibile(blocco) {
    var voci = blocco.querySelectorAll(".voce:not(.voce-tutti)");
    for (var i = 0; i < voci.length; i++) {
      if (!voci[i].hidden) return voci[i];
    }
    return null;
  }

  blocchi.forEach(function (blocco) {
    blocco.querySelectorAll(".voce").forEach(function (voce) {
      var attivatore = voce.querySelector("summary, .riga");
      if (!attivatore || !voce.querySelector(".copertina")) return;
      attivatore.addEventListener("pointerenter", function (evento) {
        if (evento.pointerType === "mouse") anteprima(blocco, voce);
      });
      attivatore.addEventListener("focus", function () {
        anteprima(blocco, voce);
      });

      var dettagli = voce.querySelector("details");
      if (dettagli) {
        dettagli.addEventListener("toggle", function () {
          if (!dettagli.open) {
            if (ritorno) ritorno.unobserve(dettagli);
            if (!blocco.querySelector("details[open]")) segnaIndirizzo("");
            return;
          }
          mostra(blocco, voce);
          // Una scheda aperta alla volta, anche dove name="" non è supportato
          blocco.querySelectorAll("details[open]").forEach(function (altro) {
            if (altro !== dettagli) altro.open = false;
          });
          if (ritorno) ritorno.observe(dettagli);
          segnaIndirizzo(dettagli.id);
        });
      }
    });
    mostra(blocco, primaVisibile(blocco));
  });

  // Filtri per genere nella pagina Libri
  var filtri = document.querySelectorAll("[data-filtro]");
  var completo = document.querySelector('[data-indice="completo"]');
  var stato = document.getElementById("stato-filtro");

  filtri.forEach(function (pulsante) {
    pulsante.addEventListener("click", function () {
      var gruppo = pulsante.getAttribute("data-filtro");
      var visibili = 0;
      filtri.forEach(function (altro) {
        altro.setAttribute("aria-pressed", String(altro === pulsante));
      });
      completo.querySelectorAll(".voce").forEach(function (voce) {
        var mostrata = gruppo === "tutti" || voce.getAttribute("data-gruppo") === gruppo;
        voce.hidden = !mostrata;
        if (mostrata) visibili++;
        else {
          var aperto = voce.querySelector("details[open]");
          if (aperto) aperto.open = false;
        }
      });
      var attuale = completo.querySelector(".voce.attiva");
      mostra(completo, attuale && !attuale.hidden ? attuale : primaVisibile(completo));
      if (stato) stato.textContent = visibili === 1 ? "1 libro" : visibili + " libri";
    });
  });

  // Da un link come libri.html#sade-in-drogheria: apre la scheda di quel libro
  function apriDaIndirizzo() {
    var id = decodeURIComponent(window.location.hash.slice(1));
    if (!id) return;
    var dettagli = document.getElementById(id);
    if (!dettagli || dettagli.tagName !== "DETAILS") return;
    var voce = dettagli.closest(".voce");
    if (voce.hidden) {
      var tutti = document.querySelector('[data-filtro="tutti"]');
      if (tutti) tutti.click();
    }
    dettagli.open = true;
    mostra(dettagli.closest("[data-indice]"), voce);
    dettagli.scrollIntoView({ block: "center" });
  }

  apriDaIndirizzo();
  window.addEventListener("hashchange", apriDaIndirizzo);

  // Indice della home: puntini a passo fisso, in colonna da una riga all'altra.
  // Ogni fila finisce sul filo dell'anno; il margine sinistro (quello del CSS) cambia di mezzo passo
  // al massimo perché la fila sia un multiplo del passo: nessun puntino tagliato, e il bianco
  // dopo il titolo resta vicino a quello prima dell'anno.
  var PASSO = 9;
  var file = document.querySelectorAll(".indice-home .puntini");
  function allineaPuntini() {
    file.forEach(function (fila) { fila.style.marginLeft = ""; });
    file.forEach(function (fila) {
      var resto = fila.getBoundingClientRect().width % PASSO;
      if (resto > PASSO / 2) resto -= PASSO;
      if (Math.abs(resto) <= 0.05) return;
      var base = parseFloat(getComputedStyle(fila).marginLeft) || 0;
      fila.style.marginLeft = (base + resto).toFixed(2) + "px";
    });
  }
  // Indice completo: i puntini sono lo sfondo del titolo, ancorati all'anno. Una striscia di carta
  // parte da sinistra e arriva al primo passo intero dopo il titolo, così nessun puntino è tagliato.
  // Se ne resterebbero meno di tre, la striscia li copre tutti: un puntino solo non guida l'occhio.
  var MINIMO = 3;
  var titoliCompleti = document.querySelectorAll(".indice-completo .titolo");
  function copriPuntini() {
    titoliCompleti.forEach(function (titolo) {
      var carta = titolo.querySelector(".carta");
      var righe = carta ? carta.getClientRects() : [];
      if (!righe.length) return; // voce nascosta da un filtro
      var scatola = titolo.getBoundingClientRect();
      var liberi = Math.floor((scatola.right - righe[righe.length - 1].right + 0.05) / PASSO);
      var copri = liberi < MINIMO ? scatola.width : scatola.width - liberi * PASSO;
      titolo.style.setProperty("--copri", copri.toFixed(2) + "px");
    });
  }

  function allineaTutto() {
    if (file.length) allineaPuntini();
    if (titoliCompleti.length) copriPuntini();
  }

  if (file.length || titoliCompleti.length) {
    if (file.length) document.documentElement.classList.add("puntini-a-passo");
    allineaTutto();
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(allineaTutto);
    var attesa = 0;
    window.addEventListener("resize", function () {
      cancelAnimationFrame(attesa);
      attesa = requestAnimationFrame(allineaTutto);
    });
    // le voci che un filtro rimette in pagina vanno rimisurate
    filtri.forEach(function (pulsante) {
      pulsante.addEventListener("click", copriPuntini);
    });
  }
})();

/* Modulo dei contatti. L'oggetto della mail porta il nome di chi scrive («Messaggio di Anna Rossi dal sito»).
   Con lo stesso oggetto per tutti, Gmail riunirebbe in un'unica conversazione i messaggi di persone diverse.
   Senza JavaScript resta l'oggetto scritto nella pagina, col numero del messaggio (OGGETTO_MODULO in build.py). */
(function () {
  "use strict";

  var modulo = document.querySelector("form.modulo");
  if (!modulo) return;
  var pulsante = modulo.querySelector(".invio button");
  var etichetta = pulsante.textContent;
  var campi = modulo.querySelectorAll(".campo input, .campo textarea");
  document.documentElement.classList.add("js");
  // Firefox ricorda il pulsante disattivato anche dopo un ricaricamento
  pulsante.disabled = false;

  // I controlli restano quelli del browser (obbligatori, indirizzo email), ma senza la sua nuvoletta: copriva
  // l'avviso sotto il campo dicendo la stessa cosa. Senza JavaScript la nuvoletta resta.
  modulo.noValidate = true;
  // e senza nuvoletta il title dell'email mostrerebbe solo un suggerimento grigio di sistema, doppione dell'avviso
  modulo.elements.email.removeAttribute("title");
  // l'avviso si legge solo quando c'è un errore (vedi segna); senza JavaScript resta sempre collegato
  Array.prototype.forEach.call(campi, function (campo) {
    campo.removeAttribute("aria-describedby");
  });

  // L'avviso dell'email dice che cosa manca. Senza JavaScript resta quello generico scritto nella pagina.
  function avvisoEmail(valore) {
    valore = valore.trim();
    if (!valore) return "Scrivete il vostro indirizzo email.";
    if (valore.indexOf("@") < 0) return "Manca la chiocciola @ (come\u00a0nome@esempio.it).";
    if (!/@[^@\s]+\.[^@\s.]{2,}$/.test(valore)) return "Manca la parte finale dell\u2019indirizzo (come\u00a0.it\u00a0o\u00a0.com).";
    return "Scrivete un indirizzo completo (come\u00a0nome@esempio.it).";
  }

  // Segna un campo: .errato accende l'avviso sotto (vedi «Campo sbagliato» in stile.css), aria-invalid lo fa
  // sentire ai lettori di schermo.
  function segna(campo) {
    var sbagliato = !campo.validity.valid;
    campo.parentNode.classList.toggle("errato", sbagliato);
    campo.setAttribute("aria-invalid", sbagliato ? "true" : "false");
    if (sbagliato) campo.setAttribute("aria-describedby", "manca-" + campo.name);
    else campo.removeAttribute("aria-describedby");
    if (campo.name === "email") document.getElementById("manca-email").textContent = avvisoEmail(campo.value);
  }

  // Invio in Nome o Email porta al primo campo vuoto invece di spedire: altrimenti gli avvisi comparirebbero
  // su campi non ancora raggiunti. Con tutto compilato, Invio spedisce come sempre.
  modulo.addEventListener("keydown", function (evento) {
    if (evento.key !== "Enter" || evento.isComposing || evento.target.tagName !== "INPUT") return;
    for (var i = 0; i < campi.length; i++) {
      if (!campi[i].value.trim()) {
        evento.preventDefault();
        campi[i].focus();
        return;
      }
    }
  });

  // A ogni controllo fallito il browser lancia «invalid» su ogni campo sbagliato: si segnano tutti insieme.
  // Da lì in poi ogni campo si aggiorna mentre si scrive.
  modulo.addEventListener("invalid", function (evento) {
    modulo.classList.add("provato");
    if (evento.target.parentNode.classList.contains("campo")) segna(evento.target);
  }, true);

  modulo.addEventListener("input", function (evento) {
    if (modulo.classList.contains("provato") && evento.target.parentNode.classList.contains("campo")) segna(evento.target);
  });

  modulo.addEventListener("submit", function (evento) {
    var valido = modulo.checkValidity();
    if (modulo.classList.contains("provato")) Array.prototype.forEach.call(campi, segna);
    if (!valido) {
      evento.preventDefault();
      modulo.querySelector(".campo.errato input, .campo.errato textarea").focus();
      return;
    }
    var nome = modulo.elements.nome.value.replace(/\s+/g, " ").trim().slice(0, 60);
    if (nome) modulo.elements.subject.value = "Messaggio di " + nome + " dal sito";
    // si vede che è partito, e non si invia due volte
    pulsante.disabled = true;
    pulsante.textContent = "Invio in corso…";
  });

  // tornando indietro alla pagina, il pulsante torna com'era
  window.addEventListener("pageshow", function (evento) {
    if (evento.persisted) {
      pulsante.disabled = false;
      pulsante.textContent = etichetta;
    }
  });

  // Safari su iPhone mostra lo stato premuto (:active) solo se la pagina ascolta il tocco
  document.addEventListener("touchstart", function () {}, { passive: true });
})();
