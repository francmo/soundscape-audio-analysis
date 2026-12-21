# Soundscape Audio Analysis

A Python toolkit for the technical and compositional analysis of soundscapes, field recordings and electroacoustic music. It works from the command line and as a [Claude Code](https://code.claude.com/docs/en/skills) skill.

[Changelog](CHANGELOG.md) | [Example](examples/) | [Soundscape Annotation Atelier](https://atelier.francescomariano.art/) | [Versione italiana](README.it.md)

![Log-frequency spectrogram of the example recording, with short bird calls in the first half and the broad band of a passing vehicle after 40 seconds](docs/images/spectrogram.png)

## What it does

You give it a recording, or a folder of recordings, and it writes three things.

- **A JSON summary** with the measurements, ready for scripts, statistics and other tools.
- **Charts** of the signal, the spectrum, the ecoacoustic profile and how the recording changes over time.
- **A PDF report** in Italian that brings together measurements, charts and a section-by-section description.

It is designed for composers, sound artists, field recordists, teachers and researchers who want to set what they can measure beside what they hear in a place. It comes from teaching and research at Italian academies of fine arts and conservatories.

## The example

The [`examples/`](examples/) folder contains a one-minute recording made in an Italian mountain village, along with the JSON summary, charts and PDF report that the toolkit produced from it. Birds call for 40 seconds, and then a vehicle passes.

![Three pages of the PDF report, with the overview, the spectral bands and the structural sections](docs/images/report.png)

Three pages from the [PDF report](examples/output/mountain-village_report.pdf), showing the overview, the spectral bands and the structural sections.

![Energy curve of the example, with short peaks for the bird calls and a climax at 49 seconds](docs/images/dynamic-form.png)

The dynamic form, with the peak of the passing vehicle at 49 seconds.

The recording splits into two sections at 40 seconds. Biophony dominates the first, and in the second the classifier hears a vehicle. The same example shows where the models go wrong. PANNs gives "Owl" the highest average score. The closest Italian CLAP prompt describes a Nordic coastal village with gulls, and the summary flags it as a likely hallucination.

## Install

You need Git, Python 3.12, FFmpeg and wget, which fetches the PANNs labels on first use. Development and testing take place on Apple silicon Macs, and the CI workflow targets Ubuntu.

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

`constraints.txt` pins the package versions tested with release 0.22.0. With PyTorch 2.16, the latest at the time of testing, the PANNs checkpoint fails to load. `torchvision` and `mistune` are named on the command line because CLAP and the PDF reports need them and the `requirements.txt` of this release leaves them out. On Linux without a GPU, add `--extra-index-url https://download.pytorch.org/whl/cpu` to the first `pip install` for the smaller build of PyTorch. On macOS the environment takes about 3 GB.

## Quick start

```sh
soundscape analyze examples/mountain-village.flac --no-agent --output results
```

The results are `results/mountain-village_summary.json`, `results/mountain-village_report.pdf` and the PNG files in `results/graphics/`. Without `--output` they go beside the recording.

The first run downloads the neural models, about 330 MB for PANNs in `~/panns_data`, 2.4 GB for CLAP in `~/.cache/clap` and 500 MB of text models in the Hugging Face cache. To try the toolkit without downloading model weights, disable both classifiers. Levels, spectrum, indices, form and charts remain.

```sh
soundscape analyze examples/mountain-village.flac --no-semantic --no-clap --no-agent --output results
```

| Command | What it does |
|---|---|
| `analyze` | Analyses a file, or the audio files at the top level of a folder. WAV, FLAC, AIFF, MP3, OGG and M4A |
| `report` | Analyses a folder and compares the recordings in one PDF with comparative charts and a synthesis written by Claude. `--no-synth` leaves the synthesis out |
| `report-resynth` | Asks Claude again for the synthesis of an existing comparative report |
| `report-merge` | Writes a synthesis from a local Markdown file into an existing comparative report, in place |
| `tabulate` | Exports a folder of summaries to CSV. `--group-by-parent` or `--group-map` adds group medians |
| `enrich` | Adds the analysis to an Annotation Atelier project |
| `compare` | Measures the agreement between a listener's annotation and the analysis |
| `benchmark` | Compares a written interpretation with one of 14 reference analyses of the electroacoustic repertoire, with heuristic scores |
| `vocab-eval` | Evaluates one or two CLAP vocabularies on summaries that keep the audio embeddings, against a CSV of labels |
| `agent` | Asks Claude for a compositional reading of an existing summary |
| `profile`, `init-profiles` | List, show and build reference profiles |
| `version` | Prints the version |

`soundscape <command> --help` lists the options, in Italian. For long `analyze` and `report` jobs, `--low-impact` asks the numerical libraries for four threads, keeps any thread settings already in the environment and tries to lower the process priority.

## Use it as a Claude Code skill

Clone the repository into your Claude Code skills directory and create the environment there, in `venv/`.

```sh
git clone https://github.com/francmo/soundscape-audio-analysis.git ~/.claude/skills/soundscape-audio-analysis
cd ~/.claude/skills/soundscape-audio-analysis
python3.12 -m venv venv
. venv/bin/activate
pip install -r requirements.txt torchvision mistune -c constraints.txt
```

Ask Claude Code to analyse a recording or compare a folder of recordings. Claude reads [`SKILL.md`](SKILL.md) and runs the commands through `bin/soundscape`, which activates the environment. The wrapper runs from the skill folder, so give absolute paths for recordings, annotations and output folders. The compositional reading expects an agent definition, `soundscape-composer-analyst`, kept outside this repository.

## What it measures

| Area | Measurements |
|---|---|
| Level and dynamics | Peak, RMS, crest factor, dynamic range, noise floor, integrated loudness and loudness range (EBU R128), true peak |
| Technical checks | Clipping and DC offset on every channel at the native sample rate, with a fallback to the downmix recorded in `source` and `fallback_reason`. Mains hum at 50 and 60 Hz and their harmonics against a local baseline |
| Spectrum | Energy in seven bands from sub-bass to brilliance, centroid, spectral spread, rolloff, flatness, flux, zero-crossing rate |
| Events | Onset count and density, with the times of the first 200 onsets |
| Ecoacoustic indices | ACI, NDSI, acoustic entropy H and BI, plus ADI and AEI with `--ecoacoustic extended`. The toolkit uses its own implementation by default, [scikit-maad](https://github.com/scikit-maad/scikit-maad) with `--ecoacoustic-backend maad` |
| Sound sources | 527 AudioSet classes from [PANNs CNN14](https://github.com/qiuqiangkong/audioset_tagging_cnn) every ten seconds, with gain applied in memory before classification for recordings below -45 LUFS |
| Semantic tags | 251 Italian prompts ranked by [LAION-CLAP](https://github.com/LAION-AI/CLAP) every ten seconds. Heuristic checks flag some global tags, by category, score and specific words, partly against PANNs, so a tag without a flag can simply fall outside the rules. `--clap-vocab` evaluates your own vocabularies separately |
| Form | From 20 seconds, two to eight sections from changes in level, timbre and sources. An energy curve with its phases, suggested layers and relations between sections |
| Channels | Levels and bands for each channel, with names assigned from the number of channels, from mono to 7.1.4 |
| Speech | Transcription with Whisper large-v3, with `--speech`, or automatically when Speech ranks first in at least 80 per cent of the classifier's windows. Silero must detect at least two seconds of speech before Whisper runs. `--no-speech` keeps it off |

Definitions and formulas of the indices, for the default implementation, are in [`references/taxonomies/ecoacoustic_indices.md`](references/taxonomies/ecoacoustic_indices.md), in Italian.

## The JSON summary

The summary is standard JSON, with `null` for a value that could not be measured. These are some of its blocks, from the example.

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

Other blocks include `hum`, `semantic`, `clap`, `speech`, `multichannel`, `time_fields`, `dynamic_form`, `suggested_layers`, `suggested_relations`, `narrative` and `timings`. `calc_revision` changes whenever a release changes a calculated value. Compare summaries that share the calculation revision, the minor version, the ecoacoustic engine and the BI scale (`bi_unit`).

## With the Annotation Atelier

The [Soundscape Annotation Atelier](https://github.com/francmo/soundscape-annotation-atelier) is a web app for annotating the same recordings by ear. The two share a controlled vocabulary of 128 terms in eight taxonomies (Schaeffer, Smalley, Schafer, Krause, Chion, Truax, Westerkamp, Wishart), whose master copy is [`references/taxonomies.json`](references/taxonomies.json), and a JSON interchange format.

```sh
soundscape enrich project.annotation.json recording_summary.json --output enriched.annotation.json
soundscape compare project.annotation.json recording_summary.json
```

`enrich` replaces the `analysis` block of the project with levels, bands, tags and the suggested form, keeps the other project data and writes schema version 1.2. It checks neither that the summary belongs to the same recording nor that it is complete. To keep the original, write to another file with `--output`. `compare` checks section boundaries within a three-second tolerance (precision, recall, F1). For the Krause source families it reports the share of one-second bins in agreement, Cohen's kappa on the dominant family and the coverage of each annotation, and it gives descriptive matches for the other taxonomies. To compare sources, the summary needs the semantic analysis. The schemas are in [`templates/`](templates/).

The method behind the two tools, from first listening to the comparison with the analysis, is described in the working paper [Soundscape Annotation](https://doi.org/10.5281/zenodo.20282495), in Italian with an English edition.

## What leaves your computer

The measurements run locally. The network comes in at two points.

- **Model downloads.** On first use the toolkit downloads PANNs from Zenodo and GitHub, CLAP and its text models from Hugging Face, and Whisper large-v3 (about 3 GB) when a transcription starts. YAMNet, with `--semantic-backend yamnet`, comes from TensorFlow Hub. `benchmark --method embedding` and `--method hybrid` load a sentence-transformers model of about 1 GB from Hugging Face, after the optional packages in `requirements-embedding.txt`, and fall back to the lexical method without them.
- **Calls to Claude** through the `claude` command, when it is installed.
  - `analyze` asks for a compositional reading by default, for PDF output. The prompt carries the instructions, the segmented description and hints, and Claude reads a reduced summary with technical and semantic data, sections, any attribution given with `--known-piece`, up to 3,000 characters of the transcript and its first 15 segments. Claude reads a temporary copy with the file name masked, while the prompt names the path of that copy, and diagnostic messages in the summary can carry local paths. If the masked copy cannot be written, the original reduced summary goes out. A failed call is tried again. `--no-agent` switches the reading off, and the `agent` command asks for it on an existing summary.
  - `report` asks for a synthesis of the whole folder. Its prompt carries the corpus title (the folder name by default), the number and duration of the files analysed successfully and local paths. Claude is asked to read reduced summaries that keep the file names and any transcript already in them, and a style reference, the bundled Villa Ficana report or the file given with `--golden`. A failed call is tried again, with a fallback model after a timeout. `--no-synth` skips the call and still saves the prompt, which `report-resynth` sends later.
  - The translation of a transcript runs only with `SOUNDSCAPE_TRADUZIONE_CLOUD=1`, and then it sends the whole original transcript, in parts above 8,000 characters, also with `--no-agent`. Without it, the summary and the `_transcript.txt` file keep the full original transcript, the PDF prints it up to 2,000 characters and ten shortened segments beyond that, and the reduced summary for the reading carries up to 3,000 characters.

To avoid calls to Claude, run `analyze` with `--no-agent --no-speech` and `report` with `--no-synth`. To avoid model downloads as well, add `--no-semantic --no-clap` to `analyze`, while `report` always analyses with PANNs and CLAP. When you use the toolkit as a skill, your conversation goes through Claude Code.

## Limits

- **Language.** Report, description, messages and CLAP prompts are in Italian, and the automatic description has some ungrammatical sentences. `--lang en` and `--birdnet` are accepted and have no effect yet. `--report md` writes no Markdown and skips the PDF and the compositional reading, while JSON, charts and any transcript remain. For the summary alone, use `--report json --no-graphics --no-speech`.
- **Compositional reading.** Claude Code 2.1.353 rejects the way release 0.22.0 names the agent, so the report comes out without the reading. With a missing or failed reading, `agent` writes the diagnostic message over any previous `_agent.md`, and `agent --pdf` also replaces the report with one that has at most three charts (spectrogram, sections, bands). Keep a copy or use another output folder. The measurements and the charts of `analyze` were tested and work.
- **Folders.** `analyze` reads only the top level of a folder. Two recordings with the same name before the extension, such as `walk.wav` and `walk.flac`, or with names that differ only in spaces and underscores, write to the same output files. The command exits with status 0 even when a file fails.
- **Labels are guesses.** The two models were trained on general audio, and quiet, distant or layered sounds confuse them. The checks against PANNs also flag animal sounds whose Italian prompt contains a word for singing. Read the labels while you listen.
- **Indices need comparable recordings.** Spectrum, indices and energy curve use a 22.05 kHz signal, with a Nyquist frequency of 11.025 kHz, while section boundaries also use the classifiers, PANNs at 32 kHz and CLAP at 48 kHz (YAMNet at 16 kHz). The default ACI adds up five-second blocks, so it grows with duration. Equipment, distance and processing can change the indices. With the classifier on, the summary marks a recording as outside the ecological reading when Music or Speech comes first with a score of at least 0.15 and no natural class reaches 0.05, and it adds a caveat to an NDSI of at least 0.30 when water scores at least 0.10 and above animals.
- **Sections.** The toolkit identifies sections on ten-second windows. From 20 seconds there are always at least two sections, even when the sound is uniform. Under 20 seconds there is one section with placeholder values.
- **Benchmark.** In the lexical method, precision and recall of the stylistic references share the same formula. With every method, the text taken from a PDF runs from the reading to the colophon, so the technical sections and tables after it enter the comparison. Pass the interpretation alone in a Markdown or text file with `--agent-source`, and use the scores as exploratory.
- **Outdated help.** The help text for `--ecoacoustic-backend` mentions a change planned for version 0.10.0. `SKILL.md` gives `--compare all` as default, while the command line uses `none`, lists BirdNET among the functions, calls the transcription opt-in and says that the agent receives the full summary. The behaviour described in this README is the one of release 0.22.0, which writes the JSON summary with every report format.
- **Reference profiles.** The four profiles (Parmegiani, Westerkamp, Ferrari, Krause) are estimates from the literature, and `--compare` is experimental.
- **PDF attribution.** The name of the author of the toolkit, written in the code, is in the metadata and the colophon of the single and comparative reports and in the metadata of the PDF of `compare`. The author's institution is on the cover of the single report and in the colophon of the comparative one.

## Tests

```sh
python -m pytest tests/ -q -m "not models"   # about half a minute, no downloads
python -m pytest tests/ -q -rs               # with the neural models
```

The CI workflow installs the toolkit on Ubuntu with the same constraints, runs the first suite and analyses the example without the neural models. Fourteen tests carry the `models` marker. Some of them also need Apple silicon (MPS), `SOUNDSCAPE_BENCHMARK=1`, the packages in `requirements-embedding.txt`, a recording of Italian speech of your own in `tests/fixtures/speech_italian.wav`, or the CLAP checkpoint already in place when pytest starts. When a requirement is missing, pytest skips the test and `-rs` shows why.

## How to cite

Please cite the software and the working paper. On GitHub, *Cite this repository* copies the software citation.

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
  note        = {In Italian, with an English edition}
}
```

The DOI of the software above belongs to version 0.22.0. [10.5281/zenodo.24985918](https://doi.org/10.5281/zenodo.24985918) always leads to the latest version, and so does the DOI of the working paper.

## Licenses

- Code under the [Apache License 2.0](LICENSE).
- Vocabularies, taxonomies, templates, reference analyses, documentation, images and the example, recording included, under [CC BY 4.0](LICENSE-CC-BY-4.0).
- Third-party software, models and fonts under their own licenses. [`NOTICE`](NOTICE) names the main ones.

Made by [Francesco Mariano](https://www.francescomariano.art/en/), composer and sound artist.
