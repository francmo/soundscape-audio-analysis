# Example

`mountain-village.flac` is a one-minute stereo recording made from a balcony in an Italian mountain village in December 2026. Birds call during the first 40 seconds, and a vehicle passes during the last 20. The file is 44.1 kHz, 16-bit FLAC.

The recording was cleaned before this extract was made. Background noise was lowered by 10 dB, bird calls were raised by 3 dB, and the level was set to -23 LUFS. The measurements describe this edited version.

Version 0.22.0 produced the files in [`output/`](output/) on macOS with the following command.

```sh
soundscape analyze examples/mountain-village.flac --output examples/output --no-agent
```

| File | Content |
|---|---|
| [`mountain-village_report.pdf`](output/mountain-village_report.pdf) | The report, in Italian, 16 pages. Page 3 says that the compositional reading is unavailable, because the example was made with `--no-agent` |
| [`mountain-village_summary.json`](output/mountain-village_summary.json) | All the measurements. The two Base64 strings in `clap` encode the audio and prompt embeddings. `vocab-eval` reads the audio embeddings and computes the prompt embeddings of the vocabularies it evaluates |
| [`graphics/`](output/graphics/) | Waveform, spectrogram, mean spectrum, bands, hum check, ecoacoustic profile, dynamic form, sections, families of semantic tags |

The results show some faults of release 0.22.0. The JSON summary reports 111 onsets for the full minute, while counting each 30-second window separately gives 69 and 92, and some sentences of the Italian description are ungrammatical. In the PDF, the introduction to the appendix announces 20 CLAP tags and the table lists 10, and the caption attributes all four flagged tags to speech, while one is flagged for its low score and two come from the words for singing in prompts about a rooster and frogs.

Recorded by Francesco Mariano. Recording and results are under [CC BY 4.0](../LICENSE-CC-BY-4.0).
