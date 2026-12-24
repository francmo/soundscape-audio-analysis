---
name: soundscape-audio-analysis
description: >
  Analisi audio completa per soundscape, field recording e composizione elettroacustica.
  Dalla v0.3 supporta sia singolo file che **report comparativo di corpus**. Calcola
  livelli (peak, RMS, crest, LUFS, true peak), diagnosi tecnica (clipping, DC offset,
  hum 50/60 Hz con baseline locale), spettro (bande Schafer, centroide, spread, rolloff, flatness, flux,
  picchi, onset density), indici ecoacustici (ACI, NDSI, entropia H, BI, ADI/AEI),
  classificazione semantica PANNs CNN14 (default v0.2) o YAMNet legacy con pre-check LUFS,
  auto-tagging CLAP italiano (251 prompt), assi formali Aural Sonology (time-field
  gerarchici, forma dinamica, strati e relazioni suggerite, contratto interchange v1.2
  verso la PWA Annotation Atelier), narrativa italiana segmentata 30 s, confronto
  con profili GRM (Parmegiani, Westerkamp, Ferrari, Krause) e genera report PDF ReportLab
  in stile ABTEC40. Il sotto-comando `report` analizza una cartella di file audio e
  produce un PDF comparativo con grafici comparativi (LUFS, dynamic range, heatmap bande,
  radar ecoacustico, similarità CLAP) e sintesi testuale generata da sessione Claude non
  interattiva che usa il REPORT_ANALISI di Villa Ficana come riferimento di stile.
  Il sotto-comando `benchmark` confronta la lettura dell'agente con analisi gold
  accademiche (metodo lessicale, embedding o ibrido, con rigore statistico); il
  sotto-comando `compare` misura l'accordo fra le annotazioni umane dell'Atelier
  e l'analisi della skill (confini strutturali, famiglia Krause per bin con
  Cohen's kappa, copertura per annotazione). Gestisce file multicanale fino a 7.1.4. Attiva quando l'utente parla di field
  recording, soundscape, analisi spettrale, spettrogramma, LUFS, clipping, hum, YAMNet,
  PANNs, CLAP, bande Schafer, biofonia, antropofonia, geofonia, composizione
  elettroacustica, musique concrète, GRM, Parmegiani, Westerkamp, Ferrari, Krause, report
  comparativo, corpus audio, confronto fra registrazioni, batch di analisi, relazione di
  corpus.
allowed-tools: Read, Grep, Glob, Bash, Write
---

# Soundscape Audio Analysis

Infrastruttura stabile per l'analisi tecnica e compositiva di file audio.
Usa questa skill ogni volta che l'utente chiede di analizzare file audio per scopi
soundscape, field recording, composizione elettroacustica, didattica AFAM, oppure chiede
hum check, LUFS, bande spettrali, classificazione semantica, indici ecoacustici, confronto
con profili di riferimento GRM, generazione di report PDF o schede di field recording.

## Comandi principali

Il comando unificato è un wrapper shell che attiva il virtualenv dedicato ed esegue la
pipeline. Negli esempi più sotto `soundscape` sta per il percorso completo del
wrapper. Due modalità:

```bash
# Analisi di singolo file (o cartella, ogni file produce un PDF separato)
bash ~/.claude/skills/soundscape-audio-analysis/bin/soundscape analyze <path> [flags]

# Report comparativo di un corpus (v0.3): un solo PDF con sintesi
bash ~/.claude/skills/soundscape-audio-analysis/bin/soundscape report <cartella> [flags]

# Integra manualmente una sintesi markdown in un PDF di corpus parziale
bash ~/.claude/skills/soundscape-audio-analysis/bin/soundscape report-merge <pdf> <md>

# Solo lettura compositiva su un summary esistente (iterazione rapida sul prompt)
bash ~/.claude/skills/soundscape-audio-analysis/bin/soundscape agent <summary.json> [--pdf]

# Bridge verso la PWA Annotation Atelier: inietta il blocco analysis (interchange v1.2)
bash ~/.claude/skills/soundscape-audio-analysis/bin/soundscape enrich <annotation.json> <summary.json>

# Benchmark della lettura agente contro un'analisi gold (lexical | embedding | hybrid)
bash ~/.claude/skills/soundscape-audio-analysis/bin/soundscape benchmark <audio> --against <gold.md>

# Confronto annotazione umana dell'Atelier vs analisi della skill (v0.19.0)
bash ~/.claude/skills/soundscape-audio-analysis/bin/soundscape compare <annotation.json> <summary.json> [--pdf out.pdf]

# Valutazione onesta di vocabolari CLAP su un corpus di summary (v0.20.0)
bash ~/.claude/skills/soundscape-audio-analysis/bin/soundscape vocab-eval <summaries_dir> --vocab <voc.json> [--vocab-b <voc2.json>] --truth <truth.csv> --eval-da AAAAMMGG [--sheet <scheda.csv>] [--durata-min 54]

# Estrazione tabellare da un corpus di summary a CSV (v0.20.0)
bash ~/.claude/skills/soundscape-audio-analysis/bin/soundscape tabulate <summaries_dir> [--group-by-parent | --group-map <mappa.csv>]

# Versione corrente (fonte unica: pyproject.toml)
bash ~/.claude/skills/soundscape-audio-analysis/bin/soundscape version
```

Dove `<path>` può essere:
- un singolo file audio (WAV, MP3, FLAC, AIFF, OGG, M4A)
- una cartella contenente più file audio

Flag principali:

- `--semantic/--no-semantic`  classificazione semantica PANNs CNN14 (default attivo; backend YAMNet legacy via `--semantic-backend yamnet`)
- `--ecoacoustic=basic|extended`  indici ecoacustici (default basic: ACI, NDSI, H, BI)
- `--compare=all|<profile_id>|none`  confronto sperimentale con profili GRM (default none)
- `--report=pdf|json|all`      formato output (default pdf, il summary JSON esce sempre; la lettura compositiva esce col PDF)
- `--output=<dir>`              cartella di output (default: dir del file audio)
- `--multichannel=auto|split|downmix-only`  gestione file multicanale (default auto)
- `--agent/--no-agent`          invocazione agente compositivo (default attivo)
- `--speech/--no-speech`        trascrizione dialoghi via faster-whisper + Silero VAD. Senza opzione parte da sola quando Speech è in testa in almeno l'80% delle finestre del classificatore. La traduzione italiana va al cloud (`claude -p`) ed è spenta di default dal 29/11/2026; si accende per una singola esecuzione con `SOUNDSCAPE_TRADUZIONE_CLOUD=1`. L'agente attivo di default riceve ancora il testo trascritto, per tenerlo in locale `--no-agent`
- `--clap-vocab=<file.json>`    vocabolario CLAP dell'utente, ripetibile (v0.20.0): blocchi additivi in `clap.custom_vocabularies` del summary, stessi embedding audio del vocabolario nativo
- `--no-graphics`               salta tutti i grafici PNG, solo con `--report json` (v0.20.0)

### Batch su corpus (via canonica, v0.20.0)

Per analizzare una cartella in batch la via canonica è UNA invocazione sulla
cartella, non un loop esterno file per file: i modelli (PANNs, CLAP, cache
degli embedding dei prompt) si caricano una volta per processo e vengono
riusati su ogni file. Il caso heritage pagava il load 59 volte a sessione
iterando da uno script esterno.

```bash
bash bin/soundscape analyze <cartella> --report json --no-agent \
    --narrative none --no-graphics --low-impact --output <dir>
```

`--no-graphics` evita PNG che un client batch in genere scarta (76 s a
sessione misurati sul campo); i summary JSON con gli embedding CLAP restano
la base per `vocab-eval`, `tabulate`, `report` e per ri-taggare offline con
vocabolari nuovi senza ricatturare l'audio.

Sub-comandi per gestione profili GRM:

```bash
soundscape profile list
soundscape profile show <nome>
soundscape profile build <nome> <audio1> [<audio2> ...] --title "..." --author "..." --year <anno>
```

## Report comparativo di corpus (v0.3)

```bash
soundscape report <cartella> [--output <dir>] [--corpus-title "..."]
                              [--rerun] [--yes] [--model opus]
                              [--no-synth] [--golden <path>]

soundscape report-merge <pdf_parziale> <sintesi.md>
```

`soundscape report` scansiona la cartella indicata, lancia la pipeline `analyze`
su ogni file (con cache di freschezza), raccoglie i summary JSON, genera i
grafici comparativi (LUFS, dynamic range, heatmap bande Schafer, radar
ecoacustico e, con almeno due embedding, similarità CLAP) e invoca una sessione Claude Code non interattiva
che usa il REPORT_ANALISI di Villa Ficana (`references/golden_reports/`) come
riferimento di stile. Il PDF finale unisce panoramica, grafici e sintesi.

Se `claude` non è nel PATH o la sintesi fallisce, il comando salva comunque il
prompt completo in `<out>/corpus_synth_prompt.md` e produce un PDF parziale. Il
sub-comando `report-merge` permette di integrare successivamente una sintesi
markdown esterna nel PDF esistente.

## Workflow tipico

1. **Utente fornisce uno o più file audio** (link Drive, path locale, batch in cartella).
2. **Invoca la skill**: lancia il comando `soundscape analyze` sul path.
3. **Pipeline automatica**:
   - Metadati e caricamento audio (mono/multicanale)
   - Analisi tecnica (livelli, LUFS, clipping, DC, hum con baseline locale)
   - Analisi spettrale (bande Schafer, feature timbriche, onset)
   - Indici ecoacustici
   - Classificazione semantica con pre-check LUFS (se il file è sotto -45 LUFS, applica gain in memoria per evitare il fallimento tipo Villa Ficana 97% Silence)
   - Analisi multicanale se il file ha più di un canale
   - Confronto con profili GRM, solo con `--compare`
   - Generazione grafici (spettrogramma, waveform, timeline, radar)
   - Invocazione dell'agente `soundscape-composer-analyst` per la lettura critica
   - Generazione PDF ReportLab stile ABTEC40
4. **Output**: PDF + JSON summary + PNG nella cartella indicata. La scheda di annotazione da compilare a mano la scrive a parte `scripts/generate_annotation_sheet.py`.

## Quando NON usare questa skill

- Ascolto casuale di un file (usa player standard)
- Conversione di formato senza analisi (usa ffmpeg direttamente)
- Editing audio (usa Reaper, Audacity, Max/MSP)

## Dipendenze

- Python 3.12 (venv dedicata in `venv/`)
- ffmpeg, ffprobe (installati con brew)
- PyTorch + panns-inference (PANNs CNN14, classificatore di default)
- laion-clap per l'auto-tagging italiano
- TensorFlow 2.x + tensorflow-hub solo per il backend YAMNet legacy opzionale
- ReportLab per PDF
- librosa, soundfile, numpy, scipy, matplotlib

Tutte gestite dentro il virtualenv della skill. Il primo uso dei classificatori
scarica i checkpoint nelle cache locali (PANNs ~330 MB, CLAP ~2,35 GB, YAMNet
legacy ~40 MB in `~/.cache/tfhub_modules/`).

## Lezioni critiche applicate

1. **Hum check con baseline locale** (non globale). Vedi `references/lessons_learned.md`.
   La versione con baseline globale che produceva falsi positivi è esplicitamente scartata.
2. **Pre-check LUFS prima di YAMNet**. Se il file è sotto -45 LUFS, applica normalizzazione
   temporanea in memoria per evitare che il modello restituisca "Silence" al 97% (fallimento
   documentato sul file Villa Ficana da 67 minuti a -60 LUFS).

## Firma dei report

La prima riga di `author.txt`, nella cartella della skill (fuori dal repository), va sulla
copertina dei report e nei metadati di ogni PDF. Senza il file escono senza autore.

## Riferimenti

- `references/lessons_learned.md`  bug e correzioni derivate dall'esperienza Villa Ficana
- `references/taxonomies/`          bande Schafer, indici ecoacustici, vocabolario Schaefferiano
- `references/grm_profiles/`        profili di riferimento Parmegiani, Westerkamp, Ferrari, Krause
- `templates/annotation_schema.json`  JSON Schema v1.0 condiviso con la PWA Annotation Atelier
- `templates/interchange_schema_v1.2.json`  contratto Soundscape Interchange 1.x (blocco `analysis`)
- `scripts/load_annotation.py`       loader Python del JSON di annotazione
- `CHANGELOG.md`                    storico versioni

## Integrazione con la PWA Annotation Atelier

La PWA companion `Soundscape Annotation Atelier`
(https://atelier.francescomariano.art/, repo
github.com/francmo/soundscape-annotation-atelier) permette di costruire
annotazioni first-hand sopra un audio caricato localmente, usando lo stesso
vocabolario controllato canonico (Schaeffer, Smalley, Schafer, Krause,
Chion, Truax, Westerkamp, Wishart). L'output è un JSON v1.0 deterministico,
schema definito in `templates/annotation_schema.json`.

La skill consuma il JSON via `scripts/load_annotation.py`:

```python
from scripts.load_annotation import load_annotation

project = load_annotation("./presque_rien.annotation.json")
expected = project.expected_terms  # lista termId per benchmark
```

Workflow tipico:

1. L'utente annota un gold standard in browser (drag selection sul waveform,
   click su termine del vocabolario controllato).
2. Esporta il JSON.
3. `soundscape compare` misura l'accordo fra quell'annotazione e il summary.
   `soundscape benchmark` confronta invece la lettura dell'agente con
   un'analisi di riferimento in Markdown (`references/golden_analyses/`).

## Aggancio con l'agente compositivo

Al termine della pipeline tecnica, il CLI invoca automaticamente l'agente
`soundscape-composer-analyst` (definito in `~/.claude/agents/soundscape-composer-analyst.md`)
passandogli un payload ridotto, col nome del file mascherato, e la descrizione segmentata.
Senza la definizione dell'agente parte il solo prompt di `templates/agent_prompt.md`, che
contiene già le istruzioni. La lettura, in italiano (lettura drammaturgica, scene sonore,
forma e processi, binomi concettuali, parentele stilistiche, criticità tecniche, suggerimenti
compositivi), diventa una sezione del PDF finale.
