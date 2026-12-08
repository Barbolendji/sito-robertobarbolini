/* Pannello del sito: le foto caricate e qualche scritta (in fondo).
   Prima che una foto parta verso il sito, il browser la gira nel verso giusto, la riduce (al massimo
   1600 pixel di lato) e la salva di nuovo in JPEG. Così nel repository, che è pubblico, non arrivano mai
   le foto originali con i loro dati nascosti: posizione GPS, telefono, data dello scatto.
   Vale per ogni campo di caricamento del pannello: intercetta la scelta del file prima di Decap
   e gli passa la versione pulita. Le versioni per il web le prepara poi build.py. */
(function () {
  "use strict";

  var LATO = 1600;
  var QUALITA = 0.88;
  var FOTO = /\.(jpe?g|png|webp|heic|heif|avif|gif|bmp|tiff?)$/i;

  // «Copertina Nuova (1).JPG» diventa «copertina-nuova-1-mj8k2c1x.jpg». La coda (l'ora del caricamento)
  // tiene i nomi tutti diversi: una foto chiamata come un'altra già caricata non la sostituisce.
  function nome(file) {
    var base = file.name.replace(/\.[^.]+$/, "").normalize("NFD").replace(/[̀-ͯ]/g, "")
      .toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 40).replace(/-+$/, "");
    return (base || "copertina") + "-" + Date.now().toString(36) + ".jpg";
  }

  function conImmagine(file) {
    return new Promise(function (fatto, errore) {
      var indirizzo = URL.createObjectURL(file);
      var img = new Image();
      img.onload = function () { fatto(img); };
      img.onerror = function () { URL.revokeObjectURL(indirizzo); errore(new Error("illeggibile")); };
      img.src = indirizzo;
    });
  }

  function apri(file) {
    if (window.createImageBitmap) {
      return createImageBitmap(file, { imageOrientation: "from-image" }).catch(function () { return conImmagine(file); });
    }
    return conImmagine(file);
  }

  function prepara(file) {
    return apri(file).then(function (im) {
      var scala = Math.min(1, LATO / Math.max(im.width, im.height));
      var tela = document.createElement("canvas");
      tela.width = Math.round(im.width * scala);
      tela.height = Math.round(im.height * scala);
      var g = tela.getContext("2d");
      g.fillStyle = "#ffffff";
      g.fillRect(0, 0, tela.width, tela.height);
      g.imageSmoothingQuality = "high";
      g.drawImage(im, 0, 0, tela.width, tela.height);
      if (im.close) im.close();
      return new Promise(function (fatto, errore) {
        tela.toBlob(function (dati) {
          if (dati) fatto(new File([dati], nome(file), { type: "image/jpeg", lastModified: Date.now() }));
          else errore(new Error("non salvata"));
        }, "image/jpeg", QUALITA);
      });
    });
  }

  document.addEventListener("change", function (evento) {
    var campo = evento.target;
    if (!campo || campo.type !== "file") return;
    if (campo.dataset.preparata === "1") {
      delete campo.dataset.preparata;
      return;
    }
    var file = campo.files && campo.files[0];
    if (!file || !(/^image\//.test(file.type) || FOTO.test(file.name))) return;
    evento.stopImmediatePropagation();
    evento.stopPropagation();
    prepara(file).then(function (pronta) {
      var elenco = new DataTransfer();
      elenco.items.add(pronta);
      campo.files = elenco.files;
      campo.dataset.preparata = "1";
      campo.dispatchEvent(new Event("change", { bubbles: true }));
    }, function () {
      campo.value = "";
      window.alert("Questa immagine non si riesce ad aprire. Provate a salvarla come JPEG " +
        "(per esempio facendone uno screenshot) e a caricarla di nuovo.");
    });
  }, true);

  /* Le scritte. Nell'italiano di Decap qualcosa è rimasto in inglese («Upload») o suona strano
     («Prendi selezionato»): qui le versioni giuste. Decap parte solo dopo averle ricevute,
     da avviaPannello() in index.html, così le usa fin dalla prima schermata. */
  var PAROLE = {
    app: { header: { media: "Immagini" } },
    collection: { collectionTop: { viewAsList: "Elenco", viewAsGrid: "Griglia" } },
    editor: {
      // togliere un libro: il tasto e la domanda di conferma (il secondo passo)
      editor: {
        onDeletePublishedEntry: "Vuoi davvero togliere questo libro dal sito? Se poi cambi idea, chiedi a Diego: si può recuperare.",
        onDeleteWithUnsavedChanges: "Vuoi davvero togliere questo libro dal sito? Le modifiche non salvate andranno perse. Se poi cambi idea, chiedi a Diego: si può recuperare."
      },
      editorToolbar: { deleteEntry: "Togli questo libro", deletePublishedEntry: "Togli questo libro", deleting: "Tolgo il libro…" },
      editorControl: { field: { widgetLabel: "Campo %{widgetLabel}" } },
      // gli avvisi dei campi sono già frasi intere (config.yml): niente «non corrisponde allo schema»
      editorControlPane: { widget: { regexPattern: "%{pattern}", required: "Questo campo è obbligatorio." } },
      editorWidgets: { object: { expand: "Apri", collapse: "Chiudi" } }
    },
    mediaLibrary: {
      mediaLibrary: { onDelete: "Eliminare questa immagine? Se un libro la usa, sul sito tornerà la copertina in tela." },
      mediaLibraryModal: {
        upload: "Carica", download: "Scarica", deleteSelected: "Elimina",
        chooseSelected: "Usa questa", close: "Chiudi"
      }
    },
    ui: {
      settingsDropdown: { account: "Account" },
      toast: {
        missingRequiredField: "C'è un campo da sistemare (è segnato in rosso). Poi salvate di nuovo.",
        onFailToDelete: "Il libro non è stato tolto (%{details}). Riprova tra poco o chiedi a Diego.",
        entrySaved: "Salvato. Il sito si aggiorna da solo in un paio di minuti.",
        entryPublished: "Salvato. Il sito si aggiorna da solo in un paio di minuti."
      }
    }
  };

  function unisci(base, nuove) {
    var tutto = {};
    Object.keys(base || {}).forEach(function (k) { tutto[k] = base[k]; });
    Object.keys(nuove).forEach(function (k) {
      tutto[k] = typeof nuove[k] === "object" ? unisci(base && base[k], nuove[k]) : nuove[k];
    });
    return tutto;
  }

  window.CMS_MANUAL_INIT = true;
  window.avviaPannello = function () {
    try {
      window.CMS.registerLocale("it", unisci(window.CMS.getLocale("it"), PAROLE));
    } finally {
      window.CMS.init();
    }
  };
})();
