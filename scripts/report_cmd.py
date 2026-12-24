"""Orchestrazione del sotto-comando `soundscape report` (v0.3.0).

Flusso:
    1. Scan cartella per file audio (whitelist estensioni).
    2. Stima durata totale via ffprobe.
    3. Conferma interattiva sopra soglia (opt-out con `yes`).
    4. Loop di analisi in-process con cache freschezza timestamp.
    5. Raccolta summary + generazione grafici comparativi.
    6. Costruzione prompt + invocazione claude -p non interattivo.
    7. Composizione PDF via `report_pdf.build_corpus_report`.

Riusa `_analyze_single` importandolo da cli.py per non duplicare la pipeline
del singolo file.
"""
from __future__ import annotations
import json
import sys
from datetime import datetime
from pathlib import Path

import click

from . import config
from . import comparison_plots as cp
from . import report_pdf
from . import report_synthesizer as rs
from .agent_payload import build_agent_payload, write_agent_payload
from .io_loader import load_metadata
from .serialization import dump as dump_json, load as load_json
from .utils import ensure_dir, safe_filename
from .version import skill_version


AUDIO_EXT = (".wav", ".mp3", ".flac", ".aiff", ".aif", ".ogg", ".m4a")


def _iter_audio_paths(folder: Path) -> list[Path]:
    results: list[Path] = []
    for p in sorted(folder.iterdir()):
        if p.is_file() and p.suffix.lower() in AUDIO_EXT:
            results.append(p)
    return results


def _estimate_duration_s(path: Path) -> float:
    """Usa ffprobe per stimare la durata. Ritorna 0.0 se fallisce."""
    try:
        meta = load_metadata(path)
        return float(meta.get("duration_s") or 0.0)
    except Exception:
        return 0.0


# v0.22.0 (revisione di Astra sulla 0.21.0, rilievo N12). Blocchi del summary
# che il report di corpus legge; un summary recente senza uno di questi, o con
# semantica e CLAP spenti, si rianalizza.
BLOCCHI_RICHIESTI = ("metadata", "technical", "spectral", "ecoacoustic",
                     "semantic", "clap")


def _numero(v) -> bool:
    import math
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def motivo_summary_non_valido(data, audio_path: Path | None = None,
                              impronte_vocab: list[str] | None = None) -> str | None:
    """Perché un summary non può entrare nel report di corpus, None se può.

    v0.22.0 (revisione di Astra sulla 0.22.0, rilievi N12-a e N12-b). Un solo
    controllo per la cache e per i summary appena prodotti. Versione minore e
    revisione del calcolo correnti; motore ecoacustico e backend semantico
    dichiarati e uguali a quelli predefiniti, che il PDF del corpus nomina;
    semantica e CLAP eseguite (`enabled` vero come booleano); i blocchi e le
    chiavi annidate che report, grafici e tabelle leggono, coi tipi giusti;
    il file audio del summary uguale a quello del corpus; gli stessi
    vocabolari CLAP aggiuntivi, per impronta SHA-256.
    """
    if not isinstance(data, dict):
        return "radice del JSON diversa da un oggetto"
    summary_ver = str(data.get("version", ""))
    current_ver = skill_version()
    if summary_ver.rsplit(".", 1)[0] != current_ver.rsplit(".", 1)[0]:
        return f"summary v{summary_ver or '?'} contro skill v{current_ver}"
    revisione = str(data.get("calc_revision") or summary_ver)
    if revisione != config.REVISIONE_CALCOLO:
        return f"revisione del calcolo {revisione or '?'} contro {config.REVISIONE_CALCOLO}"
    for blocco in BLOCCHI_RICHIESTI:
        if not isinstance(data.get(blocco), dict):
            return f"summary senza il blocco {blocco}"
    meta, tech, spec = data["metadata"], data["technical"], data["spectral"]
    eco, sem, clap = data["ecoacoustic"], data["semantic"], data["clap"]
    if eco.get("backend_used") != config.ECO_BACKEND:
        return (f"motore ecoacustico {eco.get('backend_used') or 'non dichiarato'} "
                f"contro {config.ECO_BACKEND}")
    if sem.get("enabled") is not True or clap.get("enabled") is not True:
        return "semantica o CLAP non eseguite nel summary"
    if sem.get("backend") != config.SEMANTIC_BACKEND:
        return (f"backend semantico {sem.get('backend') or 'non dichiarato'} "
                f"contro {config.SEMANTIC_BACKEND}")
    if not isinstance(meta.get("filename"), str) or not _numero(meta.get("duration_s")) \
            or meta["duration_s"] < 0:
        return "metadati senza nome del file o durata"
    if audio_path is not None and meta["filename"] != Path(audio_path).name:
        return f"summary di {meta['filename']}, non di {Path(audio_path).name}"
    # v0.22.0 (passata di Argon sulla 0.22.0, rilievo A08). Con una cartella
    # di uscita condivisa, un omonimo di un'altra cartella: il percorso nel
    # summary, quando c'è, deve essere quello dell'audio.
    if audio_path is not None and isinstance(meta.get("path"), str):
        try:
            if Path(meta["path"]).resolve() != Path(audio_path).resolve():
                return f"summary di {meta['path']}, non di {audio_path}"
        except OSError:
            return "percorso del summary non risolvibile"
    if not isinstance(tech.get("levels"), dict) or not isinstance(tech.get("lufs"), dict):
        return "blocco technical senza levels o lufs"
    bande = spec.get("bands_schafer")
    if not isinstance(bande, dict) or not bande or not all(isinstance(v, dict) for v in bande.values()):
        return "blocco spectral senza bande di Schafer"
    if not isinstance(spec.get("timbre"), dict):
        return "blocco spectral senza timbre"
    # v0.22.0 (passata di Argon sulla 0.22.0, rilievo A07), sotto-blocchi
    # degli indici e vocabolari coi tipi giusti.
    for chiave in ("ndsi", "h_entropy"):
        if chiave in eco and not isinstance(eco[chiave], dict):
            return f"blocco ecoacoustic con {chiave} di tipo errato"
    vocabolari = clap.get("custom_vocabularies")
    if vocabolari is not None and not isinstance(vocabolari, list):
        return "vocabolari CLAP aggiuntivi di tipo errato"
    nel_summary = sorted(
        str((v or {}).get("content_sha256", "")) if isinstance(v, dict) else ""
        for v in (vocabolari or []))
    if nel_summary != sorted(impronte_vocab or []):
        return "vocabolari CLAP aggiuntivi diversi da quelli richiesti"
    return None


def impronte_vocabolari(custom_vocab_paths: list[Path] | None) -> list[str]:
    """Impronte SHA-256 dei vocabolari CLAP richiesti, ordinate (v0.22.0)."""
    if not custom_vocab_paths:
        return []
    from .semantic_clap import load_user_vocabulary
    return sorted(str(load_user_vocabulary(Path(p)).get("content_sha256", ""))
                  for p in custom_vocab_paths)


def _summary_cache_valid(audio_path: Path, summary_path: Path,
                         impronte_vocab: list[str] | None = None) -> bool:
    """Ritorna True se il summary esiste, è più recente del file audio ed è
    stato prodotto da una versione compatibile della skill.

    v0.19.3 (C6 addendum performance): il solo confronto di mtime riusava in
    silenzio summary di versioni precedenti dentro report nuovi. Il check di
    versione confronta major.minor.

    v0.21.1 (revisione di Astra sulla 0.21.1, rilievi N01 e N02). Oltre alla
    minor devono coincidere la revisione del calcolo (`calc_revision`, che
    nei summary precedenti alla 0.21.1 vale la loro versione) e il motore
    ecoacustico, perché la 0.21.1 cambia valori nei casi limite e il report
    analizza col motore predefinito; un summary fatto con l'altro motore
    mescolava due scale del BI nello stesso report.

    v0.22.0 (revisione di Astra sulla 0.21.0, rilievo N12). Il summary deve
    avere i blocchi che il report legge (`BLOCCHI_RICHIESTI`), con semantica
    e CLAP eseguite, e gli stessi vocabolari CLAP aggiuntivi del comando,
    confrontati per impronta SHA-256; fino alla 0.21.1 un JSON recente con la
    sola versione bastava a saltare l'analisi.
    """
    if not summary_path.exists():
        return False
    try:
        if summary_path.stat().st_mtime < audio_path.stat().st_mtime:
            return False
    except OSError:
        return False
    try:
        data = load_json(summary_path)
        motivo = motivo_summary_non_valido(data, audio_path, impronte_vocab)
    except Exception as exc:  # noqa: BLE001 - v0.22.0 (rilievo A07 di Argon)
        motivo = f"summary non controllabile ({type(exc).__name__})"
    if motivo:
        click.echo(click.style(f"  cache invalidata: {motivo}", fg="yellow"))
        return False
    return True


def _require_confirm(n_files: int, total_duration_s: float, yes: bool) -> bool:
    """Conferma interattiva sopra soglia. Ritorna True per continuare."""
    total_minutes = total_duration_s / 60.0
    if yes:
        return True
    if (n_files <= config.CORPUS_CONFIRM_THRESHOLD_FILES
            and total_minutes <= config.CORPUS_CONFIRM_THRESHOLD_MINUTES):
        return True
    # v0.19.3 (C5): stima calibrata sul run reale del 12/07 (la formula
    # storica durata x 1,2 + 2 sovrastimava di ~10 volte).
    est_min = (total_minutes * config.CORPUS_EST_AUDIO_FACTOR
               + n_files * config.CORPUS_EST_PER_FILE_MIN
               + config.CORPUS_EST_SYNTH_MIN)
    click.echo()
    click.echo(click.style(
        f"Trovati {n_files} file audio, durata totale {total_minutes:.1f} min.",
        fg="yellow", bold=True,
    ))
    click.echo(click.style(
        f"Tempo di elaborazione stimato: circa {est_min:.0f} minuti "
        f"(analisi + sintesi claude).",
        fg="yellow",
    ))
    return click.confirm("Procedere con l'elaborazione?", default=False)


def _ferma_su_collisioni(audio_paths: list[Path]) -> None:
    """Ferma `report` e `analyze` quando due file danno lo stesso nome di uscita.

    v0.22.0 (revisione di Astra sulla 0.22.0, rilievo N12-b; passata di
    Argon, rilievo A08). Il confronto ignora maiuscole e minuscole, perché
    sul file system di serie di macOS «Brano» e «brano» sono lo stesso
    file, e avviene prima della stima delle durate e della conferma."""
    per_base: dict[str, list[str]] = {}
    for audio in audio_paths:
        per_base.setdefault(safe_filename(audio.stem).casefold(), []).append(audio.name)
    collisioni = {b: nomi for b, nomi in per_base.items() if len(nomi) > 1}
    if collisioni:
        elenco = "; ".join(f"{', '.join(n)} -> {b}_summary.json" for b, n in collisioni.items())
        raise click.ClickException(
            "File con lo stesso nome di uscita, da rinominare prima dell'analisi: " + elenco)


def _run_or_reuse_analyze(
    audio_paths: list[Path],
    output_dir: Path,
    rerun: bool,
    custom_vocab_paths: list[Path] | None = None,
) -> tuple[list[tuple[Path, Path]], list[dict]]:
    """Per ogni file: riusa summary se cache valida, altrimenti lancia
    _analyze_single.

    v0.22.0 (revisione di Astra sulla 0.21.0, rilievo N12). Ritorna le
    coppie (audio, summary) riuscite e l'elenco dei file falliti con
    l'errore, così il report conta i soli file che rappresenta."""
    import time
    from .cli import _analyze_single

    riusciti: list[tuple[Path, Path]] = []
    falliti: list[dict] = []
    impronte = impronte_vocabolari(custom_vocab_paths)
    # v0.22.0 (revisione di Astra sulla 0.22.0, rilievo N12-b). Due file con
    # lo stesso nome di uscita (brano.wav e brano.mp3, «a b.wav» e
    # «a_b.wav») scrivevano lo stesso summary; il report si ferma prima
    # dell'analisi e li elenca.
    _ferma_su_collisioni(audio_paths)
    for i, audio in enumerate(audio_paths, 1):
        base = safe_filename(audio.stem)
        expected_summary = output_dir / f"{base}_summary.json"

        if not rerun and _summary_cache_valid(audio, expected_summary, impronte):
            click.echo(click.style(
                f"[{i}/{len(audio_paths)}] {audio.name}: cache valida, skippo",
                fg="green",
            ))
            riusciti.append((audio, expected_summary))
            continue

        click.echo(click.style(
            f"[{i}/{len(audio_paths)}] Analisi di {audio.name}",
            fg="cyan", bold=True,
        ))
        t_file = time.perf_counter()
        try:
            r = _analyze_single(
                audio_path=audio,
                output_dir=output_dir,
                do_semantic=True,
                ecoacoustic_mode="basic",
                do_agent=False,  # agente invocato una sola volta sul corpus
                multichannel_mode="auto",
                report_format="json",  # niente PDF per singolo file
                compare_mode="none",
                semantic_backend=None,
                do_clap=True,
                narrative_mode="full",
                custom_vocab_paths=custom_vocab_paths,
            )
            summary_json = r.get("summary_json")
            if not summary_json:
                falliti.append({"file": audio.name,
                                "errore": "analisi senza summary JSON"})
            else:
                # v0.22.0 (rilievo N12-a), anche un summary appena prodotto
                # passa dal controllo della cache prima di entrare nel report.
                try:
                    motivo = motivo_summary_non_valido(
                        load_json(Path(summary_json)), audio, impronte)
                except Exception as exc:  # noqa: BLE001
                    motivo = f"summary illeggibile: {exc}"
                if motivo:
                    falliti.append({"file": audio.name, "errore": motivo})
                else:
                    riusciti.append((audio, Path(summary_json)))
            # v0.19.3 (C4): tempo totale per file nel log del corpus. v0.22.0
            # (passata di Argon sulla 0.22.0, rilievo A07), in rosso quando il
            # summary resta fuori dal report.
            if falliti and falliti[-1]["file"] == audio.name:
                click.echo(click.style(
                    f"  scartato dopo {time.perf_counter() - t_file:.0f}s: "
                    f"{falliti[-1]['errore']}", fg="red"))
            else:
                click.echo(click.style(
                    f"  completato in {time.perf_counter() - t_file:.0f}s",
                    fg="green",
                ))
        except Exception as e:
            click.echo(click.style(
                f"  ERRORE su {audio.name}: {e}", fg="red"
            ))
            falliti.append({"file": audio.name, "errore": str(e)})
            continue

    return riusciti, falliti


def run_corpus_report(
    folder: Path,
    output_dir: Path | None = None,
    corpus_title: str | None = None,
    rerun: bool = False,
    yes: bool = False,
    model: str = "opus",
    no_synth: bool = False,
    golden_path: Path | None = None,
    synth_timeout_s: int | None = None,
    custom_vocab_paths: list[Path] | None = None,
) -> dict:
    """Orchestrazione completa del comando `report`.

    Ritorna dict con path finali dei file prodotti.
    """
    folder = Path(folder).resolve()
    if not folder.is_dir():
        raise click.ClickException(f"La cartella {folder} non esiste.")

    corpus_title = corpus_title or folder.name

    # 1. Scansione
    audio_paths = _iter_audio_paths(folder)
    _ferma_su_collisioni(audio_paths)
    if not audio_paths:
        raise click.ClickException(
            f"Nessun file audio trovato in {folder} (estensioni accettate: {AUDIO_EXT})"
        )
    n_files = len(audio_paths)

    # 2. Stima durata
    click.echo(f"Scansione di {folder} in corso...")
    durations = [_estimate_duration_s(p) for p in audio_paths]
    total_duration_s = sum(durations)

    # 3. Conferma
    if not _require_confirm(n_files, total_duration_s, yes):
        click.echo(click.style("Operazione annullata dall'utente.", fg="yellow"))
        sys.exit(0)

    # 4. Output dir
    if output_dir is None:
        output_dir = folder / "soundscape_report"
    output_dir = ensure_dir(Path(output_dir).resolve())
    click.echo(f"Output in {output_dir}")

    # 5. Analisi dei file
    riusciti, falliti = _run_or_reuse_analyze(
        audio_paths, output_dir, rerun, custom_vocab_paths=custom_vocab_paths
    )
    if not riusciti:
        raise click.ClickException(
            "Nessun summary JSON prodotto. Controllare gli errori di analisi sopra."
        )

    # 6. Carica i summary. v0.22.0 (revisione di Astra sulla 0.21.0, rilievo
    # N12): conteggio e durata valgono per i soli file che il report
    # rappresenta, e i metadati dicono richiesti, analizzati e falliti.
    # v0.22.0 (revisione di Astra sulla 0.22.0, rilievo N12-c), la durata del
    # report è quella scritta nei summary rappresentati; la stima iniziale
    # serve solo alla conferma.
    summaries: list[dict] = []
    summary_paths: list[Path] = []
    durata_analizzati = 0.0
    for audio, p in riusciti:
        try:
            dati = load_json(p)
        except Exception as e:
            click.echo(click.style(
                f"Avviso: impossibile caricare {p.name}: {e}", fg="yellow"
            ))
            falliti.append({"file": audio.name, "errore": f"summary illeggibile: {e}"})
            continue
        summaries.append(dati)
        summary_paths.append(p)
        durata_analizzati += float(dati["metadata"]["duration_s"])
    if not summaries:
        raise click.ClickException(
            "Nessun summary JSON leggibile. Controllare gli errori di analisi sopra."
        )
    n_richiesti = n_files
    n_files = len(summaries)
    total_duration_s = durata_analizzati
    if falliti:
        click.echo(click.style(
            f"Nel report {n_files} file su {n_richiesti}; fuori "
            + ", ".join(f["file"] for f in falliti),
            fg="yellow",
        ))

    # 7. Grafici comparativi
    plots_dir = output_dir / "comparison"
    click.echo("Generazione grafici comparativi...")
    plot_paths = cp.generate_all_comparison_plots(summaries, plots_dir)
    for name, path in plot_paths.items():
        click.echo(f"  {name}: {path}")

    # 8. Payload per l'agente
    payloads_dir = output_dir / "agent_payloads"
    ensure_dir(payloads_dir)
    file_payload_paths: list[Path] = []
    for summary in summaries:
        meta = summary.get("metadata", {})
        stem = safe_filename(Path(meta.get("filename", "file")).stem)
        narrative_md = (summary.get("narrative") or {}).get("markdown", "")
        payload_path = payloads_dir / f"{stem}_agent_payload.json"
        write_agent_payload(summary, narrative_md, payload_path)
        file_payload_paths.append(payload_path)

    # 9. Prompt di sintesi
    # v0.22.1 (rilievi R15 e R16). Un riferimento dell'utente si copia accanto
    # ai payload, così Claude legge una cartella sola e `report-resynth` lo
    # ritrova da qualunque posizione.
    golden = config.GOLDEN_VILLA_FICANA
    if golden_path:
        golden = payloads_dir / "riferimento_di_stile.md"
        golden.write_text(Path(golden_path).read_text(encoding="utf-8"), encoding="utf-8")
    template_path = config.TEMPLATES_DIR / "report_synth_prompt.md"
    prompt_text = rs.build_synth_prompt(
        template_path=template_path,
        golden_path=golden,
        corpus_title=corpus_title,
        n_files=n_files,
        total_duration_s=total_duration_s,
        payloads_dir=payloads_dir,
        plots_dir=plots_dir,
        file_payload_paths=file_payload_paths,
        plot_paths=plot_paths,
    )
    prompt_saved_path = output_dir / "corpus_synth_prompt.md"
    prompt_saved_path.write_text(prompt_text, encoding="utf-8")
    click.echo(f"Prompt salvato in {prompt_saved_path}")

    # 10. Sintesi via claude -p (se abilitata e disponibile)
    synth_result = {
        "text": "",
        "fallback_used": True,
        "error": "synthesis skipped (--no-synth)",
        "model": model,
        "elapsed_s": 0.0,
    }
    synth_md_path: Path | None = None
    if not no_synth:
        timeout_s = synth_timeout_s or config.CORPUS_REPORT_TIMEOUT_S
        click.echo(f"Invocazione sintesi via claude (model {model}, timeout "
                   f"{timeout_s}s, riserva {config.CORPUS_REPORT_FALLBACK_MODEL})...")
        synth_result = rs.invoke_corpus_synthesizer(
            prompt_text,
            model=model,
            timeout_s=timeout_s,
            fallback_model=config.CORPUS_REPORT_FALLBACK_MODEL,
            cartella=output_dir,
        )
        if synth_result["fallback_used"]:
            click.echo(click.style(
                f"  Sintesi non completata: {synth_result['error']}",
                fg="yellow",
            ))
        else:
            corpus_slug = safe_filename(corpus_title).replace(" ", "_")
            synth_md_path = output_dir / f"REPORT_ANALISI_{corpus_slug}.md"
            synth_md_path.write_text(synth_result["text"], encoding="utf-8")
            used = synth_result.get("model", model)
            note_model = "" if used == model else f", modello effettivo {used}"
            click.echo(click.style(
                f"  Sintesi markdown: {synth_md_path} "
                f"({synth_result['elapsed_s']}s{note_model})",
                fg="green",
            ))
    else:
        click.echo("Sintesi saltata (--no-synth attivo)")

    # 11. PDF finale
    corpus_slug = safe_filename(corpus_title).replace(" ", "_")
    pdf_path = output_dir / f"{corpus_slug}_corpus_report.pdf"
    corpus_metadata = {
        "n_files": n_files,
        "n_files_requested": n_richiesti,
        "n_files_failed": len(falliti),
        "failed_files": [f["file"] for f in falliti],
        "duration_total_s": total_duration_s,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
    }
    synth_note = None
    if synth_result["fallback_used"]:
        synth_note = (
            f"Prompt salvato in: {prompt_saved_path}. "
            f"Errore sintesi: {synth_result['error']}."
        )
    report_pdf.build_corpus_report(
        corpus_title=corpus_title,
        corpus_metadata=corpus_metadata,
        summaries=summaries,
        comparison_plots=plot_paths,
        synth_markdown=synth_result["text"] if not synth_result["fallback_used"] else "",
        output_path=pdf_path,
        synth_available=not synth_result["fallback_used"],
        synth_note=synth_note,
    )
    click.echo(click.style(f"PDF finale: {pdf_path}", fg="green", bold=True))

    # 12. Metadata di run
    run_meta = {
        "version": skill_version(),
        "corpus_title": corpus_title,
        "n_files": n_files,
        "n_files_requested": n_richiesti,
        "n_files_failed": len(falliti),
        "failed_files": falliti,
        "duration_total_s": total_duration_s,
        "output_dir": str(output_dir),
        "summary_paths": [str(p) for p in summary_paths],
        "plot_paths": {k: str(v) for k, v in plot_paths.items()},
        "prompt_path": str(prompt_saved_path),
        "synth_md_path": str(synth_md_path) if synth_md_path else None,
        "pdf_path": str(pdf_path),
        "synth_fallback": synth_result["fallback_used"],
        "synth_error": synth_result.get("error"),
        "synth_model": synth_result.get("model"),
        "synth_attempts": synth_result.get("attempts"),
        "generated_at": datetime.now().isoformat(timespec="seconds"),
    }
    run_meta_path = output_dir / "corpus_run_metadata.json"
    dump_json(run_meta, run_meta_path)

    return run_meta


def resynth_corpus(
    report_dir: Path,
    model: str | None = None,
    timeout_s: int | None = None,
) -> dict:
    """v0.19.3 (C2 addendum performance): rilancia SOLO la sintesi claude di
    un report corpus esistente e la integra nel PDF, in un comando.

    Prima il recupero di una sintesi fallita richiedeva due passi manuali
    (claude -p sul prompt salvato + report-merge). Qui: legge
    `corpus_run_metadata.json`, rilancia la sintesi dal prompt salvato,
    scrive `REPORT_ANALISI_<slug>.md` e rigenera il PDF via
    `merge_markdown_into_pdf`. Idempotente: si può rilanciare più volte.
    """
    from . import report_synthesizer as rs2

    report_dir = Path(report_dir).resolve()
    meta_path = report_dir / "corpus_run_metadata.json"
    if not meta_path.exists():
        raise click.ClickException(
            f"Metadata di run non trovati in {meta_path}. "
            "Serve la cartella di output di un comando `report` precedente."
        )
    run_meta = load_json(meta_path)

    prompt_path = Path(run_meta.get("prompt_path", report_dir / "corpus_synth_prompt.md"))
    if not prompt_path.exists():
        raise click.ClickException(f"Prompt di sintesi non trovato: {prompt_path}")
    prompt_text = prompt_path.read_text(encoding="utf-8")

    model = model or run_meta.get("synth_model") or config.CORPUS_REPORT_MODEL
    timeout_s = timeout_s or config.CORPUS_REPORT_TIMEOUT_S
    click.echo(f"Invocazione sintesi via claude (model {model}, timeout "
               f"{timeout_s}s, riserva {config.CORPUS_REPORT_FALLBACK_MODEL})...")
    synth_result = rs2.invoke_corpus_synthesizer(
        prompt_text,
        model=model,
        timeout_s=timeout_s,
        fallback_model=config.CORPUS_REPORT_FALLBACK_MODEL,
        cartella=report_dir,
    )
    if synth_result["fallback_used"]:
        raise click.ClickException(
            f"Sintesi non completata: {synth_result['error']}"
        )

    corpus_slug = safe_filename(run_meta["corpus_title"]).replace(" ", "_")
    synth_md_path = report_dir / f"REPORT_ANALISI_{corpus_slug}.md"
    synth_md_path.write_text(synth_result["text"], encoding="utf-8")
    click.echo(click.style(
        f"Sintesi markdown: {synth_md_path} ({synth_result['elapsed_s']}s, "
        f"model {synth_result.get('model')})", fg="green",
    ))

    pdf_path = Path(run_meta["pdf_path"])
    merge_markdown_into_pdf(pdf_path, synth_md_path)

    # Aggiorna i metadata con l'esito della nuova sintesi
    run_meta = load_json(meta_path)
    run_meta["synth_model"] = synth_result.get("model")
    run_meta["synth_attempts"] = synth_result.get("attempts")
    dump_json(run_meta, meta_path)

    click.echo(click.style(f"PDF aggiornato: {pdf_path}", fg="green", bold=True))
    return run_meta


def merge_markdown_into_pdf(
    pdf_path: Path,
    markdown_path: Path,
) -> Path:
    """Ricostruisce un PDF parziale iniettando una sintesi markdown esterna.

    Usa il file `corpus_run_metadata.json` accanto al PDF per ritrovare
    i summary e i grafici originali.
    """
    pdf_path = Path(pdf_path).resolve()
    markdown_path = Path(markdown_path).resolve()
    output_dir = pdf_path.parent
    meta_path = output_dir / "corpus_run_metadata.json"
    if not meta_path.exists():
        raise click.ClickException(
            f"Metadata di run non trovati in {meta_path}. "
            "Per il merge servono i file generati dal comando `report` originale."
        )
    run_meta = load_json(meta_path)

    summaries = [load_json(Path(p)) for p in run_meta["summary_paths"]]
    plot_paths = {k: Path(v) for k, v in run_meta["plot_paths"].items()}

    synth_markdown = markdown_path.read_text(encoding="utf-8")

    # Il nuovo PDF sovrascrive il precedente
    corpus_metadata = {
        "n_files": run_meta["n_files"],
        # v0.22.0, i metadati delle esecuzioni precedenti non hanno i campi
        # dei file richiesti e falliti.
        "n_files_requested": run_meta.get("n_files_requested"),
        "failed_files": [str((f or {}).get("file", "")) if isinstance(f, dict) else str(f)
                         for f in (run_meta.get("failed_files") or [])],
        "duration_total_s": run_meta["duration_total_s"],
        "generated_at": datetime.now().isoformat(timespec="seconds"),
    }
    report_pdf.build_corpus_report(
        corpus_title=run_meta["corpus_title"],
        corpus_metadata=corpus_metadata,
        summaries=summaries,
        comparison_plots=plot_paths,
        synth_markdown=synth_markdown,
        output_path=pdf_path,
        synth_available=True,
    )

    # Aggiorna metadata
    run_meta["synth_md_path"] = str(markdown_path)
    run_meta["synth_fallback"] = False
    run_meta["synth_error"] = None
    run_meta["merged_at"] = datetime.now().isoformat(timespec="seconds")
    dump_json(run_meta, meta_path)

    return pdf_path
