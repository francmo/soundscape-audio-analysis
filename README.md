# Soundscape Audio Analysis

A Python toolkit for the technical and compositional analysis of soundscapes, field recordings and electroacoustic music. It works from the command line and as a [Claude Code](https://code.claude.com/docs/en/skills) skill.

[Changelog](CHANGELOG.md) | [Example](examples/) | [Soundscape Annotation Atelier](https://atelier.francescomariano.art/) | [Versione italiana](README.it.md)

![Log-frequency spectrogram of the example recording, with short bird calls in the first half and the broad band of a passing vehicle after 40 seconds](docs/images/spectrogram.png)

## What it does

You give it a recording, or a folder of recordings, and it writes three things.

- **A JSON summary** with every measurement, ready for scripts, statistics and other tools.
- **Charts** of the signal, the spectrum, the ecoacoustic profile and the form in time.
- **A PDF report** in Italian that puts numbers, charts and a segmented description on the page.

It is made for composers, sound artists, field recordists, teachers and researchers who listen to a place and want measurements to set beside their own listening. It comes from teaching and research at Italian academies of fine arts and conservatories.

## The example

[`examples/`](examples/) holds one minute recorded in a mountain village in Italy, with the summary, the charts and the report that the toolkit wrote from it. Birds call for forty seconds, then a vehicle passes.

![Three pages of the PDF report, with the synthesis, the spectral bands and the structural sections](docs/images/report.png)

Three pages of the [PDF report](examples/output/mountain-village_report.pdf), with the synthesis, the spectral bands and the sections.

![Energy curve of the example, with short peaks for the bird calls and a climax at 49 seconds](docs/images/dynamic-form.png)

The dynamic form, with the peak of the passing vehicle at 49 seconds.

The boundary between the two sections falls at 40 seconds, biophony prevails in the first and the classifier hears a vehicle in the second. The same example shows where the models go wrong. The classifier calls the birds an owl, and the closest Italian prompt is a Nordic coastal village with gulls, which the summary flags as a likely hallucination.

## Install

You need Python 3.12, FFmpeg and, for the first download of the PANNs labels, wget. Development and tests run on macOS with Apple silicon, continuous integration on Ubuntu.

```sh
brew install python@3.12 ffmpeg wget              # macOS
sudo apt install python3.12-venv ffmpeg wget      # Debian and Ubuntu

git clone https://github.com/francmo/soundscape-audio-analysis.git
cd soundscape-audio-analysis
python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements.txt torchvision -c constraints.txt
pip install -e .
```

`constraints.txt` pins the versions on which the release was tested, and the neural models depend on them. On Linux without a GPU, add `--extra-index-url https://download.pytorch.org/whl/cpu` to the first `pip install` for the smaller build of PyTorch. The environment takes about 3 GB.

## Quick start

```sh
soundscape analyze examples/mountain-village.flac --no-agent --output results
```

The results are `results/mountain-village_summary.json`, `results/mountain-village_report.pdf` and the PNG files in `results/graphics/`. Without `--output` they go beside the recording.

The first run downloads the neural models, about 330 MB for PANNs in `~/panns_data`, 2.4 GB for CLAP in `~/.cache/clap` and 500 MB of text models in the Hugging Face cache. For a first try without any download, switch them off. Levels, spectrum, indices, form and charts stay.

```sh
soundscape analyze examples/mountain-village.flac --no-semantic --no-clap --no-agent --output results
```

| Command | What it does |
|---|---|
| `analyze` | Analyses a file, or every file in a folder. WAV, FLAC, AIFF, MP3, OGG and M4A |
| `report` | Compares a folder of recordings in one PDF with comparative charts. `--no-synth` leaves out the text written by Claude |
| `report-merge`, `report-resynth` | Add a written synthesis to an existing comparative report, or write it again |
| `tabulate` | Turns a folder of summaries into CSV tables, with medians by group |
| `enrich` | Adds the analysis to a project of the Annotation Atelier |
| `compare` | Measures the agreement between a listener's annotation and the analysis |
| `benchmark` | Compares a written reading with one of 14 reference analyses of the electroacoustic repertoire |
| `vocab-eval` | Evaluates one or two CLAP vocabularies against labelled recordings |
| `agent` | Asks Claude for a compositional reading of an existing summary |
| `profile`, `init-profiles` | List, show and build reference profiles |
| `version` | Prints the version |

`soundscape <command> --help` lists the options, in Italian. For long jobs on a computer in use, `--low-impact` lowers threads and priority.

## Use it as a Claude Code skill

Clone the repository into the folder of your skills and create the environment there, in `venv/`.

```sh
git clone https://github.com/francmo/soundscape-audio-analysis.git ~/.claude/skills/soundscape-audio-analysis
cd ~/.claude/skills/soundscape-audio-analysis
python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements.txt torchvision -c constraints.txt
```

Then ask Claude Code for what you need, for example "analyse this field recording" or "compare the recordings in this folder", and it reads [`SKILL.md`](SKILL.md) and runs the commands through `bin/soundscape`, which activates the environment by itself.

## What it measures

| Area | Measurements |
|---|---|
| Level and dynamics | Peak, RMS, crest factor, dynamic range, noise floor, integrated loudness and loudness range (EBU R128), true peak |
| Technical checks | Clipping and DC offset on every channel at the native sample rate, mains hum at 50 and 60 Hz and their harmonics against a local baseline |
| Spectrum | Energy in seven bands from sub-bass to brilliance, centroid, spread, rolloff, flatness, flux, zero-crossing rate |
| Events | Onset times and density |
| Ecoacoustic indices | ACI, NDSI, acoustic entropy H and BI, plus ADI and AEI with `--ecoacoustic extended`. Own implementation by default, [scikit-maad](https://github.com/scikit-maad/scikit-maad) with `--ecoacoustic-backend maad` |
| Sound sources | 527 AudioSet classes from [PANNs CNN14](https://github.com/qiuqiangkong/audioset_tagging_cnn) every ten seconds, with a gain in memory for very quiet recordings |
| Semantic tags | 251 Italian prompts ranked by [LAION-CLAP](https://github.com/LAION-AI/CLAP) every ten seconds, with a flag on tags that the other classifier contradicts. `--clap-vocab` adds your own prompts |
| Form | Two to eight sections from changes in level, timbre and sources, an energy curve with its phases, suggested layers and relations between sections |
| Channels | Levels and bands for each channel, from mono to 7.1.4 |
| Speech | Transcription with Whisper large-v3, with `--speech`, or by itself when speech dominates at least 80 per cent of the recording. `--no-speech` keeps it off |

Definitions and formulas of the indices are in [`references/taxonomies/ecoacoustic_indices.md`](references/taxonomies/ecoacoustic_indices.md), in Italian.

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

`hum`, `semantic`, `clap`, `speech`, `multichannel`, `time_fields`, `dynamic_form`, `suggested_layers`, `suggested_relations` and `narrative` hold the rest. `calc_revision` changes whenever a release changes a calculated value, so compare summaries that share it.

## With the Annotation Atelier

The [Soundscape Annotation Atelier](https://github.com/francmo/soundscape-annotation-atelier) is a web app for annotating the same recordings by ear. The two share a controlled vocabulary of 128 terms in eight taxonomies (Schaeffer, Smalley, Schafer, Krause, Chion, Truax, Westerkamp, Wishart), whose master copy is [`references/taxonomies.json`](references/taxonomies.json), and a JSON interchange format that keeps the blocks each tool adds.

```sh
soundscape enrich project.annotation.json recording_summary.json --output enriched.annotation.json
soundscape compare project.annotation.json recording_summary.json
```

`enrich` writes the levels, the bands, the tags and the suggested form into the project, to review in the Atelier. Without `--output` it updates the project file itself. `compare` reports how far ear and machine agree on structural boundaries (precision, recall, F1), on families of sources second by second (share of agreement and Cohen's kappa) and on the coverage of each annotation. The schemas are in [`templates/`](templates/).

The method behind the two tools, from first listening to the comparison with the analysis, is described in the working paper [Soundscape Annotation](https://doi.org/10.5281/zenodo.20282495), in Italian with an English edition.

## What leaves your computer

Every measurement runs locally. Three functions call Claude through the `claude` command, when it is installed.

- `analyze` asks for a compositional reading. It sends a reduced summary with the file name masked, the segmented description and the transcript, when there is one. `--no-agent` switches it off.
- `report` asks for a written synthesis of the comparison. `--no-synth` switches it off.
- The translation of a transcript stays off until you set `SOUNDSCAPE_TRADUZIONE_CLOUD=1`.

## Limits

- **Language.** Report, description, messages and CLAP prompts are in Italian. `--lang en` is accepted and changes nothing yet, like `--birdnet` and `--report md`.
- **Compositional reading.** Recent versions of Claude Code (2.1.353 in the test) reject the way release 0.22.0 calls the agent, so the report comes out without the reading. Everything else is unaffected.
- **Labels are guesses.** The two models were trained on general audio, and quiet, distant or layered sounds confuse them. Read the labels while you listen.
- **Indices need comparable recordings.** Spectrum, indices and form are computed at 22.05 kHz, so nothing above 11 kHz counts. ACI grows with duration. Equipment, distance and processing change every index.
- **Sections.** The form is cut on ten-second windows. From 20 seconds up it always has at least two sections, also in a uniform recording.
- **Reference profiles.** The four profiles (Parmegiani, Westerkamp, Ferrari, Krause) are estimates from the literature, and `--compare` is experimental.
- **Cover of the report.** The PDF carries the name and the institution of the author of the toolkit, written in `scripts/report_pdf.py`.

## Tests

```sh
python -m pytest tests/ -q -m "not models"   # about half a minute, no downloads
python -m pytest tests/ -q                   # with the neural models
```

Continuous integration installs the toolkit on Ubuntu, runs the first suite and analyses the example without the neural models. The 14 tests marked `models` run on the development machine.

## How to cite

Please cite the software and the working paper. GitHub also offers the citation of the software under *Cite this repository*.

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

The DOI of the software above belongs to version 0.22.0. [10.5281/zenodo.24985918](https://doi.org/10.5281/zenodo.24985918) always leads to the latest one, and so does the DOI of the working paper.

## Licenses

- Code under the [Apache License 2.0](LICENSE).
- Vocabularies, taxonomies, templates, reference analyses, documentation and the example, recording included, under [CC BY 4.0](LICENSE-CC-BY-4.0).
- Third-party software, models and fonts under their own licenses. [`NOTICE`](NOTICE) names the main ones.

Made by [Francesco Mariano](https://www.francescomariano.art/en/), composer and sound artist.
