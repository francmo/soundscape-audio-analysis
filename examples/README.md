# Example

`mountain-village.flac` is one minute recorded from a balcony in a mountain village in Italy, in December 2026. Birds call in the first forty seconds, a vehicle passes in the last twenty. Stereo, 44.1 kHz, 16 bit.

The recording was cleaned before this extract was made. Background noise was lowered by 10 dB, bird calls were raised by 3 dB, and the level was set to -23 LUFS. The measurements describe this edited version.

The files in [`output/`](output/) come from version 0.22.0, with this command on macOS.

```sh
soundscape analyze examples/mountain-village.flac --output examples/output --no-agent
```

| File | Content |
|---|---|
| [`mountain-village_report.pdf`](output/mountain-village_report.pdf) | The report, in Italian, 16 pages |
| [`mountain-village_summary.json`](output/mountain-village_summary.json) | All the measurements. The two long strings in `clap` are the embeddings that `vocab-eval` reads |
| [`graphics/`](output/graphics/) | Waveform, spectrogram, mean spectrum, bands, hum check, ecoacoustic profile, dynamic form, sections, families of semantic tags |

Recorded by Francesco Mariano. Recording and results are under [CC BY 4.0](../LICENSE-CC-BY-4.0).
