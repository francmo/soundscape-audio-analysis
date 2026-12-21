# Soundscape Audio Analysis

Un toolkit Python per l'analisi tecnica e compositiva di soundscape, field recording e musica elettroacustica. Si usa da riga di comando e come skill di [Claude Code](https://code.claude.com/docs/en/skills).

[Changelog](CHANGELOG.md) | [Esempio](examples/) | [Soundscape Annotation Atelier](https://atelier.francescomariano.art/) | [English version](README.md)

![Spettrogramma a frequenza logaritmica della registrazione d'esempio, con brevi richiami di uccelli nella prima parte e la banda larga di un mezzo che passa dopo i 40 secondi](docs/images/spectrogram.png)

## Che cosa fa

Riceve una registrazione, o una cartella di registrazioni, e scrive tre cose.

- **Un summary JSON** con le misure, pronto per script, statistiche e altri strumenti.
- **I grafici** del segnale, dello spettro, del profilo ecoacustico e di come la registrazione cambia nel tempo.
- **Un report PDF** in italiano, che mette insieme misure, grafici e una descrizione sezione per sezione.

È pensato per compositori, artisti sonori, fonici di campo, docenti e ricercatori che vogliono mettere ciò che si misura accanto a ciò che sentono in un luogo. Nasce dalla didattica e dalla ricerca nelle accademie di belle arti e nei conservatori italiani.

## L'esempio

La cartella [`examples/`](examples/) contiene un minuto registrato in un paese di montagna in Italia, con il summary JSON, i grafici e il report PDF che il toolkit ne ha ricavato. Gli uccelli cantano per 40 secondi, poi passa un mezzo.

![Tre pagine del report PDF, con la sintesi, le bande dello spettro e le sezioni strutturali](docs/images/report.png)

Tre pagine del [report PDF](examples/output/mountain-village_report.pdf), con la sintesi, le bande dello spettro e le sezioni strutturali.

![Curva dell'energia dell'esempio, con picchi brevi per i richiami e il climax a 49 secondi](docs/images/dynamic-form.png)

La forma dinamica, con il picco del mezzo che passa a 49 secondi.

La registrazione si divide in due sezioni a 40 secondi. Nella prima prevale la biofonia, nella seconda il classificatore sente un veicolo. Lo stesso esempio mostra dove i modelli sbagliano. L'etichetta di PANNs col punteggio medio più alto è «Owl», gufo. Il prompt CLAP italiano più vicino descrive un villaggio nordico costiero con i gabbiani, e il summary lo segnala come probabile allucinazione.

## Installazione

Servono Git, Python 3.12, FFmpeg e wget, che al primo uso scarica le etichette di PANNs. Lo sviluppo e le prove si fanno su Mac con Apple Silicon, e l'integrazione continua gira su Ubuntu.

```sh
brew install git python@3.12 ffmpeg wget                    # macOS
sudo apt install git python3.12-venv ffmpeg wget            # Ubuntu 24.04

git clone https://github.com/francmo/soundscape-audio-analysis.git
cd soundscape-audio-analysis
python3.12 -m venv venv
. venv/bin/activate
pip install -r requirements.txt torchvision mistune -c constraints.txt
pip install -e .
```

`constraints.txt` fissa le versioni dei pacchetti su cui è stata provata la release 0.22.0. Con PyTorch 2.16, l'ultimo al momento della prova, il checkpoint di PANNs non si carica. `torchvision` e `mistune` stanno nel comando perché servono a CLAP e ai report PDF e il `requirements.txt` di questa release li lascia fuori. Su Linux senza GPU si aggiunge `--extra-index-url https://download.pytorch.org/whl/cpu` al primo `pip install`, per la versione più piccola di PyTorch. Su macOS l'ambiente occupa circa 3 GB.

## Primo avvio

```sh
soundscape analyze examples/mountain-village.flac --no-agent --output risultati
```

I risultati sono `risultati/mountain-village_summary.json`, `risultati/mountain-village_report.pdf` e i PNG in `risultati/graphics/`. Senza `--output` finiscono accanto alla registrazione.

Al primo uso si scaricano i modelli neurali, circa 330 MB per PANNs in `~/panns_data`, 2,4 GB per CLAP in `~/.cache/clap` e 500 MB di modelli di testo nella cache di Hugging Face. Per provare il toolkit senza scaricare i pesi dei modelli si spengono i due classificatori. Livelli, spettro, indici, forma e grafici restano.

```sh
soundscape analyze examples/mountain-village.flac --no-semantic --no-clap --no-agent --output risultati
```

| Comando | Che cosa fa |
|---|---|
| `analyze` | Analizza un file, o i file audio al primo livello di una cartella. WAV, FLAC, AIFF, MP3, OGG e M4A |
| `report` | Analizza una cartella e confronta le registrazioni in un solo PDF, con grafici comparativi e una sintesi scritta da Claude. `--no-synth` lascia fuori la sintesi |
| `report-resynth` | Chiede di nuovo a Claude la sintesi di un report comparativo già fatto |
| `report-merge` | Scrive in un report comparativo già fatto una sintesi presa da un file Markdown locale, sostituendo il PDF |
| `tabulate` | Porta una cartella di summary in tabelle CSV. `--group-by-parent` o `--group-map` aggiungono le mediane per gruppo |
| `enrich` | Aggiunge l'analisi a un progetto dell'Annotation Atelier |
| `compare` | Misura l'accordo fra l'annotazione di chi ascolta e l'analisi |
| `benchmark` | Confronta un'interpretazione scritta con una delle 14 analisi di riferimento del repertorio elettroacustico, con punteggi euristici |
| `vocab-eval` | Valuta uno o due vocabolari CLAP su summary che conservano gli embedding audio, rispetto a un CSV di etichette |
| `agent` | Chiede a Claude una lettura compositiva di un summary già fatto |
| `profile`, `init-profiles` | Elencano, mostrano e costruiscono i profili di riferimento |
| `version` | Scrive la versione |

`soundscape <comando> --help` elenca le opzioni. Per i lavori lunghi di `analyze` e `report`, `--low-impact` chiede quattro thread alle librerie numeriche, rispetta le impostazioni dei thread già presenti nell'ambiente e prova ad abbassare la priorità del processo.

## Come skill di Claude Code

Si clona la repository nella cartella delle skill e lì si crea l'ambiente, in `venv/`.

```sh
git clone https://github.com/francmo/soundscape-audio-analysis.git ~/.claude/skills/soundscape-audio-analysis
cd ~/.claude/skills/soundscape-audio-analysis
python3.12 -m venv venv
. venv/bin/activate
pip install -r requirements.txt torchvision mistune -c constraints.txt
```

Si chiede a Claude Code di analizzare una registrazione o di confrontare una cartella di registrazioni. Claude legge [`SKILL.md`](SKILL.md) e lancia i comandi con `bin/soundscape`, che attiva l'ambiente. Il wrapper lavora dalla cartella della skill, quindi registrazioni, annotazioni e cartelle di uscita si indicano con percorsi assoluti. La lettura compositiva si aspetta la definizione di un agente, `soundscape-composer-analyst`, che sta fuori da questa repository.

## Che cosa misura

| Area | Misure |
|---|---|
| Livello e dinamica | Picco, RMS, fattore di cresta, gamma dinamica, rumore di fondo, loudness integrata e gamma di loudness (EBU R128), picco reale |
| Controlli tecnici | Clipping e DC offset su ogni canale alla frequenza di campionamento del file, con il ripiego sul downmix registrato in `source` e `fallback_reason`. Ronzio di rete a 50 e 60 Hz e armoniche rispetto a una baseline locale |
| Spettro | Energia in sette bande da sub-bass a brilliance, centroide, dispersione spettrale, rolloff, piattezza, flusso, tasso di attraversamento dello zero |
| Eventi | Numero e densità degli attacchi, con gli istanti dei primi 200 |
| Indici ecoacustici | ACI, NDSI, entropia acustica H e BI, più ADI e AEI con `--ecoacoustic extended`. Il toolkit usa di serie un'implementazione propria, [scikit-maad](https://github.com/scikit-maad/scikit-maad) con `--ecoacoustic-backend maad` |
| Sorgenti | 527 classi AudioSet da [PANNs CNN14](https://github.com/qiuqiangkong/audioset_tagging_cnn) ogni dieci secondi, con un guadagno applicato in memoria prima della classificazione per le registrazioni sotto -45 LUFS |
| Etichette semantiche | 251 prompt italiani ordinati da [LAION-CLAP](https://github.com/LAION-AI/CLAP) ogni dieci secondi. Controlli euristici segnalano alcune etichette globali, per categoria, punteggio e parole specifiche, in parte rispetto a PANNs, quindi un'etichetta senza segnalazione può semplicemente stare fuori dalle regole. `--clap-vocab` valuta a parte i propri vocabolari |
| Forma | Dai 20 secondi, da due a otto sezioni secondo i cambi di livello, timbro e sorgenti. Una curva dell'energia con le sue fasi, strati suggeriti e possibili relazioni fra le sezioni |
| Canali | Livelli e bande per ogni canale, con i nomi assegnati dal numero dei canali, da mono a 7.1.4 |
| Parlato | Trascrizione con Whisper large-v3, con `--speech`, oppure in automatico quando Speech è al primo posto in almeno l'80 per cento delle finestre del classificatore. Whisper parte quando Silero trova almeno due secondi di parlato. `--no-speech` la tiene spenta |

Definizioni e formule degli indici, per l'implementazione di serie, stanno in [`references/taxonomies/ecoacoustic_indices.md`](references/taxonomies/ecoacoustic_indices.md).

## Il summary JSON

Il summary è JSON standard, con `null` per un valore che non si è potuto misurare. Questi sono alcuni dei suoi blocchi, presi dall'esempio.

```jsonc
{
  "version": "0.22.0",
  "calc_revision": "0.22.0",
  "metadata": { "filename": "mountain-village.flac", "duration_s": 60.0, "sr": 44100 },
  "technical": { "lufs": { "integrated_lufs": -23.0, "lra": 23.9, "true_peak_db": -6.8 } },
  "spectral": {
    "timbre": { "spectral_centroid_hz": 1729.0 },
    "bands_schafer": { "Mid": { "range_hz": [500, 2000], "energy_pct": 46.97 } }
  },
  "ecoacoustic": {
    "aci": 4284.94,
    "ndsi": { "ndsi": -0.325 },
    "h_entropy": { "h_total": 0.691 },
    "bi": 107.38,
    "bi_unit": "dB·kHz"
  },
  "structure": {
    "sections": [
      { "id": "S1", "t_start_s": 0.0, "t_end_s": 40.0, "krause": "biofonia" },
      { "id": "S2", "t_start_s": 40.0, "t_end_s": 60.0, "krause": "mista" }
    ]
  }
}
```

Fra gli altri blocchi ci sono `hum`, `semantic`, `clap`, `speech`, `multichannel`, `time_fields`, `dynamic_form`, `suggested_layers`, `suggested_relations`, `narrative` e `timings`. `calc_revision` cambia quando una release modifica un valore calcolato. Si confrontano i summary che hanno la stessa revisione del calcolo, la stessa versione minore, lo stesso motore ecoacustico e la stessa scala del BI (`bi_unit`).

## Con l'Annotation Atelier

Il [Soundscape Annotation Atelier](https://github.com/francmo/soundscape-annotation-atelier) è un'app web per annotare a orecchio le stesse registrazioni. I due strumenti condividono un vocabolario controllato di 128 termini in otto tassonomie (Schaeffer, Smalley, Schafer, Krause, Chion, Truax, Westerkamp, Wishart), la cui copia canonica è [`references/taxonomies.json`](references/taxonomies.json), e un formato di scambio JSON.

```sh
soundscape enrich progetto.annotation.json registrazione_summary.json --output arricchito.annotation.json
soundscape compare progetto.annotation.json registrazione_summary.json
```

`enrich` sostituisce il blocco `analysis` del progetto con livelli, bande, etichette e forma suggerita, conserva gli altri dati del progetto e scrive la versione 1.2 dello schema. Il comando non verifica che il summary sia completo né che appartenga alla registrazione annotata. Per conservare l'originale si scrive in un altro file con `--output`. `compare` controlla i confini delle sezioni con una tolleranza di tre secondi (precisione, richiamo, F1). Per le famiglie di sorgenti di Krause riporta la quota di secondi in accordo, il kappa di Cohen sulla famiglia dominante e la copertura di ogni annotazione, e per le altre tassonomie dà corrispondenze descrittive. Per confrontare le sorgenti serve un summary con l'analisi semantica. Gli schemi stanno in [`templates/`](templates/).

Il metodo dei due strumenti, dal primo ascolto al confronto con l'analisi, è descritto nel working paper [Soundscape Annotation](https://doi.org/10.5281/zenodo.20282495), in italiano con edizione inglese.

## Che cosa esce dal computer

Le misure girano in locale. La rete entra in due punti.

- **Scaricamento dei modelli.** Al primo uso il toolkit scarica PANNs da Zenodo e GitHub, CLAP e i suoi modelli di testo da Hugging Face, e Whisper large-v3 (circa 3 GB) quando parte una trascrizione. YAMNet, con `--semantic-backend yamnet`, arriva da TensorFlow Hub. `benchmark --method embedding` e `--method hybrid` caricano da Hugging Face un modello di sentence-transformers di circa 1 GB, dopo i pacchetti facoltativi di `requirements-embedding.txt`, e senza quei pacchetti ripiegano sul metodo lessicale.
- **Chiamate a Claude** con il comando `claude`, quando è installato.
  - `analyze` chiede di serie una lettura compositiva, per l'uscita PDF. Il prompt porta le istruzioni, la descrizione per segmenti e alcuni suggerimenti, e Claude legge un summary ridotto con dati tecnici e semantici, sezioni, l'eventuale attribuzione data con `--known-piece`, fino a 3.000 caratteri della trascrizione e i suoi primi 15 segmenti. Claude legge una copia temporanea col nome del file mascherato, mentre il prompt nomina il percorso di quella copia, e i messaggi diagnostici del summary possono portare percorsi locali. Se la copia mascherata non si scrive, esce il summary ridotto originale. Una chiamata fallita si ripete. `--no-agent` spegne la lettura, e il comando `agent` la chiede su un summary già fatto.
  - `report` chiede una sintesi dell'intera cartella. Il prompt porta il titolo del corpus (di serie il nome della cartella), numero e durata dei file analizzati con successo e percorsi locali. A Claude si chiede di leggere summary ridotti che conservano i nomi dei file e le trascrizioni già presenti, e un riferimento di stile, il report di Villa Ficana incluso nella repository o il file dato con `--golden`. Una chiamata fallita si ripete, col modello di riserva dopo un timeout. `--no-synth` salta la chiamata e salva comunque il prompt, che `report-resynth` manda più tardi.
  - La traduzione di una trascrizione parte solo con `SOUNDSCAPE_TRADUZIONE_CLOUD=1`, e allora manda l'intera trascrizione originale, a pezzi oltre gli 8.000 caratteri, anche con `--no-agent`. Senza, il summary e il file `_transcript.txt` tengono la trascrizione originale intera, il PDF la stampa fino a 2.000 caratteri e oltre dà dieci segmenti accorciati, e il summary ridotto per la lettura ne porta fino a 3.000 caratteri.

Per evitare le chiamate a Claude si lancia `analyze` con `--no-agent --no-speech` e `report` con `--no-synth`. Per evitare anche gli scaricamenti dei modelli si aggiunge `--no-semantic --no-clap` ad `analyze`, mentre `report` analizza sempre con PANNs e CLAP. Quando si usa il toolkit come skill, la conversazione passa da Claude Code.

## Limiti

- **Lingua.** Report, descrizione, messaggi e prompt CLAP sono in italiano, e la descrizione automatica ha alcune frasi sgrammaticate. `--lang en` e `--birdnet` sono accettate e per ora restano senza effetto. `--report md` non scrive Markdown e salta il PDF e la lettura compositiva, mentre restano JSON, grafici ed eventuali trascrizioni. Per il solo summary si usa `--report json --no-graphics --no-speech`.
- **Lettura compositiva.** Claude Code 2.1.353 rifiuta il modo in cui la release 0.22.0 nomina l'agente, quindi il report esce senza la lettura. Con una lettura mancata o fallita, `agent` scrive il messaggio diagnostico sopra un eventuale `_agent.md` precedente, e `agent --pdf` sostituisce anche il report con uno che ha al più tre grafici (spettrogramma, sezioni, bande). Conviene tenerne una copia o usare un'altra cartella di uscita. Le misure e i grafici di `analyze` sono stati provati e funzionano.
- **Cartelle.** `analyze` legge il solo primo livello di una cartella. Due registrazioni con lo stesso nome prima dell'estensione, come `passeggiata.wav` e `passeggiata.flac`, o con nomi che differiscono solo per spazi e trattini bassi, scrivono negli stessi file di uscita. Il comando esce con stato 0 anche quando un file fallisce.
- **Le etichette sono ipotesi.** I due modelli sono addestrati su audio generico, e i suoni deboli, lontani o sovrapposti li confondono. I controlli rispetto a PANNs segnalano anche suoni animali il cui prompt italiano contiene una parola del canto. Le etichette si leggono ascoltando.
- **Gli indici vogliono registrazioni confrontabili.** Spettro, indici e curva dell'energia usano un segnale a 22,05 kHz, con la frequenza di Nyquist a 11,025 kHz, mentre i confini delle sezioni usano anche i classificatori, PANNs a 32 kHz e CLAP a 48 kHz (YAMNet a 16 kHz). L'ACI di serie somma blocchi di cinque secondi, quindi cresce con la durata. Attrezzatura, distanza e trattamento possono cambiare gli indici. Col classificatore acceso, il summary segna una registrazione come fuori dalla lettura ecologica quando Music o Speech è al primo posto con un punteggio di almeno 0,15 e nessuna classe naturale arriva a 0,05, e aggiunge un avviso a un NDSI di almeno 0,30 quando l'acqua ha un punteggio di almeno 0,10 e superiore a quello degli animali.
- **Sezioni.** Il toolkit trova le sezioni su finestre di dieci secondi. Dai 20 secondi in su le sezioni sono sempre almeno due, anche con un suono uniforme. Sotto i 20 secondi c'è una sezione sola, con valori segnaposto.
- **Benchmark.** Nel metodo lessicale precisione e richiamo delle parentele stilistiche hanno la stessa formula. Con ogni metodo il testo preso da un PDF va dalla lettura al colofone, quindi entrano nel confronto anche le sezioni tecniche e le tabelle che la seguono. L'interpretazione da sola si passa in un file Markdown o di testo con `--agent-source`, e i punteggi valgono come esplorativi.
- **Aiuto superato.** L'aiuto di `--ecoacoustic-backend` cita un cambio previsto per la versione 0.10.0. `SKILL.md` dà come predefinito `--compare all`, mentre la riga di comando usa `none`, mette BirdNET fra le funzioni, chiama la trascrizione facoltativa e dice che l'agente riceve il summary completo. Il comportamento descritto qui è quello della release 0.22.0, che scrive il summary JSON con ogni formato di report.
- **Profili di riferimento.** I quattro profili (Parmegiani, Westerkamp, Ferrari, Krause) sono stime dalla letteratura, e `--compare` è sperimentale.
- **Attribuzione nei PDF.** Il nome dell'autore del toolkit, scritto nel codice, sta nei metadati e nel colofone dei report singoli e comparativi e nei metadati del PDF di `compare`. L'istituzione dell'autore sta sulla copertina del report singolo e nel colofone di quello comparativo.

## Prove

```sh
python -m pytest tests/ -q -m "not models"   # circa mezzo minuto, senza scaricare niente
python -m pytest tests/ -q -rs               # con i modelli neurali
```

L'integrazione continua installa il toolkit su Ubuntu con gli stessi vincoli, lancia la prima suite e analizza l'esempio senza i modelli neurali. Quattordici prove portano il marcatore `models`. Alcune chiedono anche Apple Silicon (MPS), `SOUNDSCAPE_BENCHMARK=1`, i pacchetti di `requirements-embedding.txt`, una propria registrazione di parlato italiano in `tests/fixtures/speech_italian.wav`, o il checkpoint di CLAP già presente all'avvio di pytest. Se manca un requisito, pytest salta la prova e `-rs` ne mostra il motivo.

## Come citare

Si citano il software e il working paper. Su GitHub, *Cite this repository* copia la citazione del software.

```bibtex
@software{mariano2026soundscapeskill,
  author  = {Mariano, Francesco},
  title   = {{Soundscape Audio Analysis}},
  year    = {2026},
  version = {v0.22.0},
  doi     = {10.5281/zenodo.25318141},
  url     = {https://github.com/francmo/soundscape-audio-analysis}
}

@techreport{mariano2026soundscape,
  author      = {Mariano, Francesco},
  title       = {{Soundscape Annotation: workflow iterativo,
                  stratificazione interpretativa e calibrazione di
                  una skill di analisi audio in didattica AFAM}},
  institution = {Accademia di Belle Arti di Macerata},
  year        = {2026},
  month       = {11},
  type        = {Working Paper},
  number      = {v1.1},
  doi         = {10.5281/zenodo.20282495},
  url         = {https://doi.org/10.5281/zenodo.20282495},
  note        = {In italiano, con edizione inglese}
}
```

Il DOI del software qui sopra è quello della versione 0.22.0. [10.5281/zenodo.24985918](https://doi.org/10.5281/zenodo.24985918) porta sempre all'ultima versione, e così il DOI del working paper.

## Licenze

- Codice sotto [Apache License 2.0](LICENSE).
- Vocabolari, tassonomie, template, analisi di riferimento, documentazione, immagini ed esempio, registrazione compresa, sotto [CC BY 4.0](LICENSE-CC-BY-4.0).
- Software, modelli e font di terzi sotto le loro licenze. [`NOTICE`](NOTICE) elenca i principali.

Realizzato da [Francesco Mariano](https://www.francescomariano.art/), compositore e artista sonoro.
