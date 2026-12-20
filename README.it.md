# Soundscape Audio Analysis

Un toolkit Python per l'analisi tecnica e compositiva di soundscape, field recording e musica elettroacustica. Si usa da riga di comando e come skill di [Claude Code](https://code.claude.com/docs/en/skills).

[Changelog](CHANGELOG.md) | [Esempio](examples/) | [Soundscape Annotation Atelier](https://atelier.francescomariano.art/) | [English version](README.md)

![Spettrogramma a frequenza logaritmica della registrazione d'esempio, con brevi richiami di uccelli nella prima parte e la banda larga di un mezzo che passa dopo i 40 secondi](docs/images/spectrogram.png)

## Che cosa fa

Riceve una registrazione, o una cartella di registrazioni, e scrive tre cose.

- **Un summary JSON** con tutte le misure, pronto per script, statistiche e altri strumenti.
- **I grafici** del segnale, dello spettro, del profilo ecoacustico e della forma nel tempo.
- **Un report PDF** in italiano, che porta sulla pagina numeri, grafici e una descrizione per segmenti.

È pensato per chi compone, per chi registra sul campo, per chi insegna e per chi fa ricerca, e vuole delle misure da mettere accanto al proprio ascolto. Nasce dalla didattica e dalla ricerca nelle accademie di belle arti e nei conservatori italiani.

## L'esempio

[`examples/`](examples/) contiene un minuto registrato in un paese di montagna in Italia, con il summary, i grafici e il report che il toolkit ne ha ricavato. Gli uccelli cantano per quaranta secondi, poi passa un mezzo.

![Tre pagine del report PDF, con la sintesi, le bande dello spettro e le sezioni strutturali](docs/images/report.png)

Tre pagine del [report PDF](examples/output/mountain-village_report.pdf), con la sintesi, le bande dello spettro e le sezioni.

![Curva dell'energia dell'esempio, con picchi brevi per i richiami e il climax a 49 secondi](docs/images/dynamic-form.png)

La forma dinamica, con il picco del mezzo che passa a 49 secondi.

Il confine fra le due sezioni cade a 40 secondi, nella prima prevale la biofonia e nella seconda il classificatore sente un veicolo. Lo stesso esempio mostra dove i modelli sbagliano. Il classificatore chiama gufo gli uccelli, e il prompt italiano più vicino è un villaggio nordico costiero con i gabbiani, che il summary segnala come probabile allucinazione.

## Installazione

Servono Python 3.12, FFmpeg e, per il primo scaricamento delle etichette di PANNs, wget. Lo sviluppo e le prove girano su macOS con Apple Silicon, l'integrazione continua su Ubuntu.

```sh
brew install python@3.12 ffmpeg wget              # macOS
sudo apt install python3.12-venv ffmpeg wget      # Debian e Ubuntu

git clone https://github.com/francmo/soundscape-audio-analysis.git
cd soundscape-audio-analysis
python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements.txt torchvision -c constraints.txt
pip install -e .
```

`constraints.txt` fissa le versioni su cui la release è stata provata, e i modelli neurali dipendono da quelle. Su Linux senza GPU si aggiunge `--extra-index-url https://download.pytorch.org/whl/cpu` al primo `pip install`, per la versione più piccola di PyTorch. L'ambiente occupa circa 3 GB.

## Primo avvio

```sh
soundscape analyze examples/mountain-village.flac --no-agent --output risultati
```

I risultati sono `risultati/mountain-village_summary.json`, `risultati/mountain-village_report.pdf` e i PNG in `risultati/graphics/`. Senza `--output` finiscono accanto alla registrazione.

Al primo uso si scaricano i modelli neurali, circa 330 MB per PANNs in `~/panns_data`, 2,4 GB per CLAP in `~/.cache/clap` e 500 MB di modelli di testo nella cache di Hugging Face. Per una prima prova senza scaricare niente si spengono. Livelli, spettro, indici, forma e grafici restano.

```sh
soundscape analyze examples/mountain-village.flac --no-semantic --no-clap --no-agent --output risultati
```

| Comando | Che cosa fa |
|---|---|
| `analyze` | Analizza un file, o tutti i file di una cartella. WAV, FLAC, AIFF, MP3, OGG e M4A |
| `report` | Confronta una cartella di registrazioni in un solo PDF con grafici comparativi. `--no-synth` lascia fuori il testo scritto da Claude |
| `report-merge`, `report-resynth` | Aggiungono una sintesi scritta a un report comparativo già fatto, o la riscrivono |
| `tabulate` | Porta una cartella di summary in tabelle CSV, con le mediane per gruppo |
| `enrich` | Aggiunge l'analisi a un progetto dell'Annotation Atelier |
| `compare` | Misura l'accordo fra l'annotazione di chi ascolta e l'analisi |
| `benchmark` | Confronta una lettura scritta con una delle 14 analisi di riferimento del repertorio elettroacustico |
| `vocab-eval` | Valuta uno o due vocabolari CLAP su registrazioni etichettate |
| `agent` | Chiede a Claude una lettura compositiva di un summary già fatto |
| `profile`, `init-profiles` | Elencano, mostrano e costruiscono i profili di riferimento |
| `version` | Scrive la versione |

`soundscape <comando> --help` elenca le opzioni. Per i lavori lunghi su un computer in uso, `--low-impact` abbassa thread e priorità.

## Come skill di Claude Code

Si clona la repository nella cartella delle skill e lì si crea l'ambiente, in `venv/`.

```sh
git clone https://github.com/francmo/soundscape-audio-analysis.git ~/.claude/skills/soundscape-audio-analysis
cd ~/.claude/skills/soundscape-audio-analysis
python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements.txt torchvision -c constraints.txt
```

Poi si chiede a Claude Code ciò che serve, per esempio «analizza questo field recording» o «confronta le registrazioni di questa cartella», e Claude legge [`SKILL.md`](SKILL.md) e lancia i comandi con `bin/soundscape`, che attiva l'ambiente da solo.

## Che cosa misura

| Area | Misure |
|---|---|
| Livello e dinamica | Picco, RMS, fattore di cresta, gamma dinamica, rumore di fondo, loudness integrata e gamma di loudness (EBU R128), picco reale |
| Controlli tecnici | Clipping e DC offset su ogni canale alla frequenza di campionamento del file, ronzio di rete a 50 e 60 Hz e armoniche rispetto a una baseline locale |
| Spettro | Energia in sette bande da sub-bass a brilliance, centroide, ampiezza, rolloff, piattezza, flusso, attraversamenti dello zero |
| Eventi | Istanti di attacco e densità |
| Indici ecoacustici | ACI, NDSI, entropia acustica H e BI, più ADI e AEI con `--ecoacoustic extended`. Implementazione propria di serie, [scikit-maad](https://github.com/scikit-maad/scikit-maad) con `--ecoacoustic-backend maad` |
| Sorgenti | 527 classi AudioSet da [PANNs CNN14](https://github.com/qiuqiangkong/audioset_tagging_cnn) ogni dieci secondi, con un guadagno in memoria per le registrazioni molto deboli |
| Etichette semantiche | 251 prompt italiani ordinati da [LAION-CLAP](https://github.com/LAION-AI/CLAP) ogni dieci secondi, con un segno sulle etichette che l'altro classificatore smentisce. `--clap-vocab` aggiunge i propri prompt |
| Forma | Da due a otto sezioni secondo i cambi di livello, timbro e sorgenti, una curva dell'energia con le sue fasi, strati e relazioni suggerite fra le sezioni |
| Canali | Livelli e bande per ogni canale, da mono a 7.1.4 |
| Parlato | Trascrizione con Whisper large-v3, con `--speech`, oppure da sola quando il parlato domina almeno l'80 per cento della registrazione. `--no-speech` la tiene spenta |

Definizioni e formule degli indici stanno in [`references/taxonomies/ecoacoustic_indices.md`](references/taxonomies/ecoacoustic_indices.md).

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

`hum`, `semantic`, `clap`, `speech`, `multichannel`, `time_fields`, `dynamic_form`, `suggested_layers`, `suggested_relations` e `narrative` tengono il resto. `calc_revision` cambia ogni volta che una release cambia un valore calcolato, quindi si confrontano fra loro i summary che hanno la stessa.

## Con l'Annotation Atelier

Il [Soundscape Annotation Atelier](https://github.com/francmo/soundscape-annotation-atelier) è un'app web per annotare a orecchio le stesse registrazioni. I due strumenti condividono un vocabolario controllato di 128 termini in otto tassonomie (Schaeffer, Smalley, Schafer, Krause, Chion, Truax, Westerkamp, Wishart), la cui copia canonica è [`references/taxonomies.json`](references/taxonomies.json), e un formato di scambio JSON che conserva i blocchi aggiunti da ciascuno.

```sh
soundscape enrich progetto.annotation.json registrazione_summary.json --output arricchito.annotation.json
soundscape compare progetto.annotation.json registrazione_summary.json
```

`enrich` scrive nel progetto i livelli, le bande, le etichette e la forma suggerita, da rivedere nell'Atelier. Senza `--output` aggiorna il file del progetto stesso. `compare` dice quanto orecchio e macchina concordano sui confini strutturali (precisione, richiamo, F1), sulle famiglie di sorgenti secondo per secondo (quota di accordo e kappa di Cohen) e sulla copertura di ogni annotazione. Gli schemi stanno in [`templates/`](templates/).

Il metodo dei due strumenti, dal primo ascolto al confronto con l'analisi, è descritto nel working paper [Soundscape Annotation](https://doi.org/10.5281/zenodo.20282495), in italiano con edizione inglese.

## Che cosa esce dal computer

Tutte le misure girano in locale. Tre funzioni chiamano Claude con il comando `claude`, quando è installato.

- `analyze` chiede una lettura compositiva. Manda un summary ridotto con il nome del file mascherato, la descrizione per segmenti e la trascrizione, quando c'è. `--no-agent` la spegne.
- `report` chiede una sintesi scritta del confronto. `--no-synth` la spegne.
- La traduzione di una trascrizione resta spenta finché non si imposta `SOUNDSCAPE_TRADUZIONE_CLOUD=1`.

## Limiti

- **Lingua.** Report, descrizione, messaggi e prompt CLAP sono in italiano. `--lang en` è accettata e per ora non cambia niente, come `--birdnet` e `--report md`.
- **Lettura compositiva.** Le versioni recenti di Claude Code (2.1.353 nella prova) rifiutano il modo in cui la release 0.22.0 chiama l'agente, quindi il report esce senza la lettura. Tutto il resto funziona.
- **Le etichette sono ipotesi.** I due modelli sono addestrati su audio generico, e i suoni deboli, lontani o sovrapposti li confondono. Le etichette si leggono ascoltando.
- **Gli indici vogliono registrazioni confrontabili.** Spettro, indici e forma si calcolano a 22,05 kHz, quindi ciò che sta sopra gli 11 kHz resta fuori. L'ACI cresce con la durata. Attrezzatura, distanza e trattamento cambiano ogni indice.
- **Sezioni.** La forma si taglia su finestre di dieci secondi. Dai 20 secondi in su ha sempre almeno due sezioni, anche in una registrazione uniforme.
- **Profili di riferimento.** I quattro profili (Parmegiani, Westerkamp, Ferrari, Krause) sono stime dalla letteratura, e `--compare` è sperimentale.
- **Copertina del report.** Il PDF porta il nome e l'istituzione dell'autore del toolkit, scritti in `scripts/report_pdf.py`.

## Prove

```sh
python -m pytest tests/ -q -m "not models"   # circa mezzo minuto, senza scaricare niente
python -m pytest tests/ -q                   # con i modelli neurali
```

L'integrazione continua installa il toolkit su Ubuntu, lancia la prima suite e analizza l'esempio senza i modelli neurali. Le 14 prove marcate `models` girano sulla macchina di sviluppo.

## Come citare

Si citano il software e il working paper. GitHub offre la citazione del software anche sotto *Cite this repository*.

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

Il DOI del software qui sopra è quello della versione 0.22.0. [10.5281/zenodo.24985918](https://doi.org/10.5281/zenodo.24985918) porta sempre all'ultima, e così il DOI del working paper.

## Licenze

- Codice sotto [Apache License 2.0](LICENSE).
- Vocabolari, tassonomie, template, analisi di riferimento, documentazione ed esempio, registrazione compresa, sotto [CC BY 4.0](LICENSE-CC-BY-4.0).
- Software, modelli e font di terzi sotto le loro licenze. [`NOTICE`](NOTICE) elenca i principali.

Realizzato da [Francesco Mariano](https://www.francescomariano.art/), compositore e artista sonoro.
