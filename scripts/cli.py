"""Entry point CLI unificato: `soundscape`.

Orchestrazione della pipeline completa: io -> technical -> hum -> spectral ->
ecoacoustic -> semantic (con pre-check) -> multichannel -> comparison GRM ->
plotting -> agente compositivo -> PDF ReportLab.
"""
import os
import sys
import traceback
from datetime import datetime
from pathlib import Path

import click

from . import config
from . import profiles as profiles_mod
from .utils import ensure_dir, check_binary, format_duration, safe_filename
from .version import skill_version


# Estensioni accettate per scansione di cartelle
AUDIO_EXT = (".wav", ".mp3", ".flac", ".aiff", ".aif", ".ogg", ".m4a")


def _iter_audio_paths(path: Path):
    if path.is_file():
        yield path
        return
    if path.is_dir():
        for p in sorted(path.iterdir()):
            if p.is_file() and p.suffix.lower() in AUDIO_EXT:
                yield p


def _sottocartelle_con_audio(path: Path) -> list[str]:
    """Sottocartelle dirette con file audio, che `analyze` lascia fuori (v0.22.1)."""
    if not path.is_dir():
        return []
    trovate = []
    for d in sorted(path.iterdir()):
        try:
            if (d.is_dir() and not d.name.startswith(".")
                    and next(_iter_audio_paths(d), None) is not None):
                trovate.append(d.name)
        except OSError:  # cartella che non si apre, fuori comunque dall'analisi
            continue
    return trovate


def _resolve_user_path(p: Path | str | None) -> Path | None:
    """Risolve un path utente relativo contro la cwd del chiamante (v0.20.0,
    lezione 6 addendum heritage).

    Il wrapper `bin/soundscape` fa `cd` nella cartella della skill prima di
    invocare il CLI ed esporta SOUNDSCAPE_CALLER_CWD. Dalla v0.22.1 `main`
    torna in quella cartella prima di leggere gli argomenti. Qui il path di un
    file che esiste diventa assoluto, come nella 0.22.0, perché finisce in
    `metadata.path` e la cache di `report` lo confronta anche da altre cartelle.
    """
    if p is None:
        return None
    p = Path(p)
    if p.is_absolute():
        return p
    caller = os.environ.get("SOUNDSCAPE_CALLER_CWD", "")
    if caller:
        candidate = Path(caller) / p
        if candidate.exists():
            return candidate
    return p


def _analyze_single(
    audio_path: Path,
    output_dir: Path,
    do_semantic: bool,
    ecoacoustic_mode: str,
    do_agent: bool,
    multichannel_mode: str,
    report_format: str,
    compare_mode: str,
    semantic_backend: str | None = None,
    do_clap: bool = True,
    narrative_mode: str = "full",
    do_transcribe_speech: bool | None = False,
    known_piece: str = "",
    ecoacoustic_backend: str | None = None,
    narrative_profile: str = "auto",
    custom_vocab_paths: list[Path] | None = None,
    no_graphics: bool = False,
) -> dict:
    """Pipeline analitica su un singolo file audio."""
    import time
    from . import io_loader, technical, hum, spectral, ecoacoustic, semantic
    from . import multichannel, comparison, plotting, report_pdf, agent_bridge
    from . import serialization

    missing = [b for b in ("ffprobe", "ffmpeg") if not check_binary(b)]
    if missing:
        raise RuntimeError(
            f"Binari mancanti: {', '.join(missing)}. Installa con: brew install ffmpeg"
        )

    # v0.19.3 (C4 addendum performance): telemetria dei tempi per stadio.
    # Finisce nel summary (`timings`, secondi) e in una riga di log compatta;
    # è la base empirica per ottimizzare e per citare i costi computazionali.
    timings: dict[str, float] = {}
    _t_stage = time.perf_counter()

    def _lap(stage: str) -> None:
        nonlocal _t_stage
        now = time.perf_counter()
        timings[stage] = round(now - _t_stage, 2)
        _t_stage = now

    click.echo(f"\n[1/10] Metadati e caricamento audio: {audio_path.name}")
    meta = io_loader.load_metadata(audio_path)

    # v0.19.2 (A4b addendum performance): una sola decodifica da disco per i
    # formati lossless; hum/PANNs/CLAP derivati in memoria a parità esatta
    # coi load storici. Per i formati fuori perimetro (lossy) bundle=None e
    # ogni stadio ricade sul proprio load legacy.
    want_multi = meta.get("channels", 1) > 1 and multichannel_mode != "downmix-only"
    bundle = io_loader.load_audio_bundle(
        audio_path, channels_meta=meta.get("channels", 1) if want_multi else 1,
        want_panns=do_semantic, want_clap=do_clap,
    )

    if bundle is not None:
        mc = bundle["mc"]
        y = bundle["y"]
        sr = bundle["sr"]
        is_multi = mc is not None
    else:
        is_multi = want_multi
        if is_multi:
            mc = io_loader.load_audio_multichannel(audio_path)
            y = mc["downmix_mono"]
            sr = mc["sr"]
        else:
            y, sr = io_loader.load_audio_mono(audio_path)
            mc = None

    duration_s = len(y) / sr
    _lap("load")

    click.echo(f"[2/10] Livelli, dinamica, LUFS")
    # v0.22.0, clipping, DC offset e picco del file sul segnale nativo.
    tech = technical.technical_summary(
        audio_path, y,
        nativi=bundle.get("nativi") if bundle is not None else None,
        canali=meta.get("channels"), sr_nativo=meta.get("sr"),
    )
    _lap("levels_lufs")

    click.echo(f"[3/10] Hum check (baseline locale)")
    hum_res = hum.hum_check(
        audio_path, y=bundle.get("y_hum") if bundle else None
    )
    if bundle is not None:
        bundle.pop("y_hum", None)
    _lap("hum")

    click.echo(f"[4/10] Spettrale (bande Schafer, feature, onset)")
    # v0.19.2 (A4c): la STFT 4096 si calcola una volta; spectrum/freqs
    # vengono riusati anche dai grafici dello stadio 10.
    _S4096, spectrum_mean, freqs_mean = spectral.compute_stft_mean(y, sr)
    del _S4096
    spec = spectral.spectral_summary(
        y, sr, duration_s, spectrum=spectrum_mean, freqs=freqs_mean
    )
    from .spectral import hifi_lofi_score
    spec["hifi_lofi"] = hifi_lofi_score(
        tech["levels"]["dynamic_range_db"],
        spec["timbre"]["spectral_flatness"],
    )
    _lap("spectral")

    eco_backend_used = ecoacoustic_backend or config.ECO_BACKEND
    click.echo(f"[5/10] Indici ecoacustici ({ecoacoustic_mode}, backend={eco_backend_used})")
    extended = ecoacoustic_mode == "extended"
    eco = ecoacoustic.ecoacoustic_summary(y, sr, extended=extended, backend=eco_backend_used)
    eco["backend_used"] = eco_backend_used
    _lap("ecoacoustic")

    semantic_res = {"enabled": False}
    if do_semantic:
        backend_name = semantic_backend or config.SEMANTIC_BACKEND
        click.echo(f"[6/10] Semantica {backend_name.upper()} (con pre-check LUFS)")
        # v0.19.2 (A4a+A4b): riusa il LUFS dello stadio 2 (prima un secondo
        # ffmpeg identico) e la waveform 32 kHz del bundle (prima un load).
        semantic_res = semantic.semantic_summary(
            audio_path, backend=backend_name, enable=True,
            lufs_data=tech.get("lufs"),
            waveform=bundle.get("y_panns") if bundle else None,
            waveform_sr=config.PANNS_SR if bundle else None,
        )
        if bundle is not None:
            bundle.pop("y_panns", None)
        _lap("semantic")

    # Contestualizza hum sulla base di flatness + top PANNs (v0.5.1):
    # evita falsi positivi su materiale musicale tonale (es. 150 Hz su flauto)
    hum_res = hum.interpret_in_context(
        hum_res, spec, semantic_res.get("classifier") if do_semantic else None
    )

    clap_res = {"enabled": False}
    if do_clap:
        from . import semantic_clap
        click.echo(f"[7/10] CLAP auto-tagging italiano")
        # Waveform a 48 kHz per CLAP: dal bundle se disponibile (v0.19.2),
        # altrimenti load legacy.
        if bundle is not None and bundle.get("y_clap") is not None:
            clap_waveform = bundle.pop("y_clap")
        else:
            from .semantic import prepare_waveform
            clap_waveform = prepare_waveform(audio_path, sr=48000)
        # v0.6.6: passa classifier (PANNs) per calcolare krause_cross_check
        # dentro academic_hints.
        clap_res = semantic_clap.clap_summary(
            clap_waveform, 48000, enable=True,
            classifier=semantic_res.get("classifier") if do_semantic else None,
            custom_vocab_paths=custom_vocab_paths,
        )
        del clap_waveform  # v0.19.2: ~700 MB su file da 60 min, libera subito
        # v0.5.1: marca tag CLAP speech-related che PANNs non supporta
        # come likely_hallucination. Non rimuove, solo annota.
        # v0.5.2: marca anche i tag italo-specifici con flag geo_specific.
        if clap_res.get("enabled") and clap_res.get("top_global"):
            from .clap_mapping import (
                mark_speech_hallucinations,
                mark_geo_specific_tags,
                mark_marked_category_hallucinations,
                mark_plausibility_deterministic,
            )
            classifier_res = semantic_res.get("classifier") if do_semantic else None
            clap_res["top_global"] = mark_speech_hallucinations(
                clap_res["top_global"], classifier_res
            )
            clap_res["top_global"] = mark_geo_specific_tags(clap_res["top_global"])
            # v0.14 (INT-1 dossier P&T): marca come likely_hallucination i prompt
            # di categoria geografica remota/storico-sociale con score basso
            # (Sessantotto, villaggio nordico, porto croato), con flag di
            # sovraconcentrazione tematica per l'auto-rinforzo per accumulo.
            clap_res["top_global"] = mark_marked_category_hallucinations(
                clap_res["top_global"]
            )
            # v0.6.6: pre-filtro deterministico per 5 pattern di falso positivo
            # ricorrenti emersi dal confronto blind corpus Nottoli (acqua del
            # rubinetto, preghiera collettiva, spiaggia mediterranea, biofonia
            # su elettronico, treno su bande basse). Marca plausibility low/
            # medium/high in base al supporto PANNs sulle label correlate.
            clap_res["top_global"] = mark_plausibility_deterministic(
                clap_res["top_global"], classifier_res
            )
        _lap("clap")

    # v0.14 (INT-5 dossier P&T): caveat NDSI se la banda biofonica 2-8 kHz e'
    # dominata dall'acqua (doccia/rubinetto), non da biofonia animale (A).
    if eco.get("ndsi") and do_semantic:
        eco["ndsi"] = ecoacoustic.ndsi_water_caveat(
            eco["ndsi"], semantic_res.get("classifier")
        )

    # v0.20.0 (P2 addendum heritage): gate di dominio interpretativo. Campo
    # additivo eco["domain_gate"]; quando scatta, marca fuori dominio anche
    # la triade Krause negli academic_hints CLAP. I valori non cambiano.
    if eco:
        gate = ecoacoustic.domain_gate(
            semantic_res.get("classifier") if do_semantic else None
        )
        eco["domain_gate"] = gate
        hints = clap_res.get("academic_hints") if isinstance(clap_res, dict) else None
        if gate.get("out_of_domain") and isinstance(hints, dict) \
                and isinstance(hints.get("krause"), dict):
            hints["krause"]["out_of_domain"] = True
            hints["krause"]["out_of_domain_reason"] = gate.get("reason", "")

    # v0.13.0 (Intervento C dossier P&T): risoluzione tri-stato di --speech.
    # do_transcribe_speech in input puo' essere True (forzato ON via --speech),
    # False (forzato OFF via --no-speech), None (auto: decide la skill in base
    # al % di Speech dominante nei frame PANNs). Se >= 80% lo attiviamo.
    from . import speech as _speech
    auto_speech_triggered = False
    auto_speech_pct = None
    if do_transcribe_speech is None:
        if _speech.should_auto_enable_speech(semantic_res):
            do_transcribe_speech = True
            auto_speech_triggered = True
            auto_speech_pct = _speech.speech_dominant_pct(semantic_res)
        else:
            do_transcribe_speech = False
    # Coercion a bool stretto per il resto della pipeline.
    do_transcribe_speech = bool(do_transcribe_speech)

    # Check suggerimento --speech (v0.5.0): se PANNs rileva Speech dominante
    # nel top_dominant_frames oltre soglia (25%) e il flag non e' attivo (e
    # non e' scattato l'auto), raccogliamo un hint da stampare in giallo.
    speech_suggestion_pct = _speech.check_speech_suggestion(
        semantic_res, flag_active=do_transcribe_speech
    )

    if auto_speech_triggered:
        click.echo(click.style(
            f"[soundscape] Auto-attivazione trascrizione: Speech dominante "
            f"{auto_speech_pct:.1f}% dei frame PANNs (soglia {config.SPEECH_AUTO_DOMINANT_PCT:.0f}%). "
            f"Per disabilitare: --no-speech.",
            fg="cyan"
        ), err=True)

    # v0.12.6 (P1 caso A): distinzione parlato diretto vs mediato.
    # Si applica quando PANNs Speech e' dominante (>= 5% dei frame), in
    # modo da non sprecare calcoli su file musicali o silenziosi.
    speech_mediation_res = {"enabled": False}
    if do_semantic:
        from . import speech_mediation as sm_mod
        summary_for_sm = {
            "semantic": semantic_res,
            "spectral": spec,
        }
        speech_mediation_res = sm_mod.speech_mediation_summary(
            waveform=y, sr=sr, summary=summary_for_sm,
        )

    speech_res = {"enabled": False, "reason": "disabled"}
    if do_transcribe_speech:
        from . import speech
        click.echo(f"[8/10] Trascrizione dialoghi (Whisper large-v3 + Silero VAD)")
        speech_res = speech.speech_summary(
            y, sr, enable=True, duration_total_s=duration_s
        )
        if speech_res.get("enabled") and not speech_res.get("skipped_reason"):
            speech_res = speech.translate_transcript(speech_res)
        _lap("speech")

    mc_res = None
    if is_multi:
        click.echo(f"[9/10] Analisi multicanale ({mc['n_channels']} canali, layout {mc['layout']})")
        mc_res = multichannel.multichannel_summary(mc)
        # v0.19.1 (B3 addendum performance): i canali separati non servono
        # più; liberarli prima dei grafici abbassa il picco RAM (su un file
        # stereo da 60 min sono ~1,4 GB, il doppio sui quad).
        mc = None
        _lap("multichannel")

    click.echo(f"[10/10] Grafici e profili")
    base = safe_filename(audio_path.stem)
    graphics_dir = output_dir / "graphics"
    # v0.20.0 (P4 addendum heritage, lezione 5): --no-graphics salta tutti i
    # PNG. Nel caso heritage i grafici costavano 76 s a sessione e il client
    # batch li cancellava subito dopo.
    plot_paths: dict = {}
    if no_graphics:
        click.echo("  Grafici disattivati (--no-graphics)")
    else:
        ensure_dir(graphics_dir)
        # v0.19.2 (A4c): riusa spettro medio e frequenze calcolati allo
        # stadio 4 (prima qui partiva una seconda STFT n_fft=4096 identica).
        plot_paths = plotting.generate_all_plots(
            y, sr, spectrum_mean, freqs_mean, spec["bands_schafer"], hum_res,
            graphics_dir, base
        )
    _lap("plots")

    if known_piece:
        meta = dict(meta)
        meta["user_known_piece"] = known_piece.strip()

    summary = {
        "version": skill_version(),
        "calc_revision": config.REVISIONE_CALCOLO,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "metadata": meta,
        "technical": tech,
        "hum": hum_res,
        "spectral": spec,
        "ecoacoustic": eco,
        "semantic": semantic_res,
        "clap": clap_res,
        "speech": speech_res,
        "speech_mediation": speech_mediation_res,
        "multichannel": mc_res,
    }

    # Segmentazione strutturale (v0.6.0): identifica sezioni significative
    # del brano via changepoint detection deterministico. Output usato dal
    # PDF (timeline grafica + tabella) e dal payload agente.
    from . import structure as structure_mod
    click.echo(f"  Segmentazione strutturale (changepoint detection)")
    structure_res = structure_mod.compute_structure(
        waveform=y, sr=sr, summary=summary,
        window_seconds=config.STRUCTURE_WINDOW_S,
    )
    summary["structure"] = structure_res
    _lap("structure")

    # Aural Sonology (Fase 1): time-fields gerarchici dalla segmentazione e
    # forma dinamica (curva energetica) dall'inviluppo RMS. Additivi: usati dal
    # blocco interchange analysis, dal PDF e dal payload dell'agente.
    from . import aural_form
    summary["time_fields"] = aural_form.build_time_fields(structure_res)
    summary["dynamic_form"] = aural_form.build_dynamic_form(y, sr)
    summary["suggested_layers"] = aural_form.build_suggested_layers(summary)
    # Form-building (Fase 4): relazioni candidate fra time-field e tipizzazione
    # delle fasi energetiche. Baseline deterministica; l'agente le raffina.
    summary["suggested_relations"] = aural_form.build_suggested_relations(
        summary.get("time_fields"), summary.get("dynamic_form")
    )
    if summary.get("dynamic_form"):
        summary["dynamic_form"]["phases"] = aural_form.infer_phases(summary["dynamic_form"])
        if not no_graphics:
            try:
                df_plot = graphics_dir / f"{base}_dynamic_form.png"
                plotting.plot_dynamic_form(summary["dynamic_form"], duration_s, df_plot)
                plot_paths["dynamic_form"] = df_plot
            except Exception as exc:
                click.echo(f"  avviso: plot dynamic_form saltato ({exc})")

    # Timeline grafica strutturale per il PDF
    if not no_graphics and structure_res.get("enabled") and structure_res.get("sections"):
        timeline_path = graphics_dir / f"{base}_structure_timeline.png"
        plotting.plot_structure_timeline(
            structure_res["sections"],
            total_duration_s=duration_s,
            out_path=timeline_path,
        )
        plot_paths["structure_timeline"] = timeline_path

    # Radar ecoacustico (v0.12.3)
    eco_for_radar = summary.get("ecoacoustic") or {}
    if eco_for_radar and not no_graphics:
        try:
            radar_path = graphics_dir / f"{base}_ecoacoustic_radar.png"
            plotting.plot_ecoacoustic_radar(eco_for_radar, out_path=radar_path)
            plot_paths["ecoacoustic_radar"] = radar_path
        except Exception as exc:
            click.echo(f"  avviso: plot ecoacoustic_radar saltato ({exc})")

    # Timeline famiglie semantiche CLAP (v0.12.1)
    clap_timeline = (summary.get("clap") or {}).get("timeline") or []
    if clap_timeline and not no_graphics:
        from . import clap_families
        try:
            dominants = clap_families.dominant_family_per_window(clap_timeline)
            if dominants:
                tags_path = graphics_dir / f"{base}_tags_timeline.png"
                plotting.plot_tags_timeline(
                    dominants,
                    total_duration_s=duration_s,
                    out_path=tags_path,
                )
                plot_paths["tags_timeline"] = tags_path
        except Exception as exc:
            click.echo(f"  avviso: plot tags_timeline saltato ({exc})")

    # Narrativa segmentata (v0.2.2): prosa italiana 30s
    # v0.12.6 (P4 caso A): profilo `acousmatic|didactic|auto` differenzia
    # le soglie PANNs e l'inclusione dei timestamp di onset puntuali.
    narrative_res = {"enabled": False}
    if narrative_mode != "none":
        from . import narrative as narrative_mod
        click.echo(f"  Costruzione narrativa segmentata (mode={narrative_mode}, profile={narrative_profile})")
        narrative_res = narrative_mod.narrative_summary(
            summary, waveform=y, sr=sr, mode=narrative_mode,
            profile=narrative_profile,
        )
    summary["narrative"] = narrative_res
    _lap("narrative")

    rank_grm: list = []
    if compare_mode not in ("none", None):
        # v0.2: i profili GRM letteratura-based sono disattivati di default.
        # Riattivazione esplicita solo via --compare=grm-experimental o <profile_id>.
        all_profiles = profiles_mod.load_all_profiles()
        if all_profiles:
            if compare_mode in ("all", "grm-experimental"):
                rank_grm = comparison.rank_profiles(summary, all_profiles)
            elif compare_mode in all_profiles:
                rank_grm = [comparison.compare_to_profile(summary, all_profiles[compare_mode])]
    summary["comparison_grm"] = rank_grm

    # Scrittura summary JSON (v0.19.3: con telemetria tempi per stadio)
    summary["timings"] = timings
    json_path = output_dir / f"{base}_summary.json"
    serialization.dump(summary, json_path)
    click.echo(f"Summary JSON: {json_path}")
    click.echo("  Tempi (s): " + ", ".join(f"{k} {v}" for k, v in timings.items()))

    # Agente compositivo (v0.2.2: payload ridotto + narrativa markdown)
    agent_text = ""
    errore_lettura = None
    if do_agent and report_format in ("pdf", "all"):
        from . import agent_payload
        click.echo(f"Invocazione agente compositivo soundscape-composer-analyst")
        narrative_md = summary.get("narrative", {}).get("markdown", "")
        payload_path = output_dir / f"{base}_agent_payload.json"
        agent_payload.write_agent_payload(summary, narrative_md, payload_path)
        ag = agent_bridge.invoke_composer_analyst(
            payload_path, narrative_md=narrative_md
        )
        agent_text = ag.get("text", "")
        if ag.get("fallback_used"):
            errore_lettura = ag.get("error") or "claude non disponibile"
            click.echo(f"  (agente non invocato: {errore_lettura})")
        summary["agent"] = ag

    # PDF
    pdf_path = None
    if report_format in ("pdf", "all"):
        pdf_path = output_dir / f"{base}_report.pdf"
        click.echo(f"Generazione PDF: {pdf_path}")
        report_pdf.build_report(
            summary=summary,
            output_path=pdf_path,
            rank_grm=rank_grm,
            agent_text=agent_text,
            plot_paths=plot_paths,
        )

    # Export .txt companion dei trascritti (v0.5.0): accanto al PDF
    transcript_txt = None
    transcript_it_txt = None
    if speech_res.get("enabled") and speech_res.get("transcript"):
        transcript_txt = output_dir / f"{base}_transcript.txt"
        transcript_txt.write_text(speech_res["transcript"], encoding="utf-8")
        click.echo(f"Trascritto: {transcript_txt}")
        if (
            speech_res.get("transcript_it")
            and speech_res.get("language_detected", "") != "it"
            and speech_res.get("transcript_it") != speech_res["transcript"]
        ):
            transcript_it_txt = output_dir / f"{base}_transcript_it.txt"
            transcript_it_txt.write_text(
                speech_res["transcript_it"], encoding="utf-8"
            )
            click.echo(f"Traduzione italiana: {transcript_it_txt}")

    return {
        "audio": str(audio_path),
        "summary_json": str(json_path),
        "pdf": str(pdf_path) if pdf_path else None,
        "transcript_txt": str(transcript_txt) if transcript_txt else None,
        "transcript_it_txt": str(transcript_it_txt) if transcript_it_txt else None,
        "speech_suggestion_pct": speech_suggestion_pct,
        "reading_error": errore_lettura,
        "graphics": {k: str(v) for k, v in plot_paths.items()},
    }


@click.group()
@click.version_option(version=skill_version(), prog_name="soundscape")
def cli():
    """Soundscape Audio Analysis. Analisi tecnica, spettrale, ecoacustica,
    semantica e compositiva per file audio soundscape, field recording e
    composizione elettroacustica.
    """


@cli.command("analyze")
@click.argument("path", type=click.Path(path_type=Path))
@click.option("--semantic/--no-semantic", default=True, help="Classificazione semantica")
@click.option("--semantic-backend", "semantic_backend",
              type=click.Choice(["panns", "yamnet"]), default=None,
              help=f"Backend classificatore (default: {config.SEMANTIC_BACKEND})")
@click.option("--ecoacoustic", "ecoacoustic_mode", type=click.Choice(["basic", "extended"]),
              default="basic", help="Modalità indici ecoacustici")
@click.option("--ecoacoustic-backend", "ecoacoustic_backend",
              type=click.Choice(["legacy", "maad"]), default=None,
              help=f"Backend per calcolo indici ecoacustici (default: {config.ECO_BACKEND}). "
                   "'legacy' = implementazione della skill (v0.2+). 'maad' = "
                   "scikit-maad (Ulloa et al. 2021). I due motori danno valori su "
                   "scale diverse, da tenere in confronti separati.")
@click.option("--compare", "compare_mode", default="none",
              help="all | <profile_id> | grm-experimental | none (default: none)")
@click.option("--report", "report_format", type=click.Choice(["pdf", "json", "all"]),
              default="pdf",
              help="pdf (default) e all scrivono il report PDF con la lettura "
                   "compositiva, json si ferma prima. Il summary JSON esce sempre.")
@click.option("--output", "output_dir", type=click.Path(path_type=Path),
              default=None, help="Directory di output (default: accanto al file audio)")
@click.option("--multichannel", "multichannel_mode",
              type=click.Choice(["auto", "split", "downmix-only"]),
              default="auto", help="Gestione file multicanale")
@click.option("--agent/--no-agent", default=True, help="Invoca agente compositivo")
@click.option("--clap/--no-clap", default=True, help="Auto-tagging CLAP con vocabolario italiano")
@click.option("--narrative", "narrative_mode", type=click.Choice(["full", "summary", "none"]),
              default="full", help="Descrizione segmentata italiana (v0.2.2)")
@click.option("--narrative-profile", "narrative_profile",
              type=click.Choice(["auto", "acousmatic", "didactic"]),
              default="auto",
              help="Profilo soglie/citazioni della narrative (v0.12.6). "
                   "`acousmatic` filtra PANNs >=0.15 (default storico per "
                   "brani gold); `didactic` cita anche tag tenui (>=0.03) e "
                   "timestamp di onset puntuali (utile su file domestici "
                   "didattici); `auto` (default) sceglie didactic se durata "
                   "<=5min, flatness>=0.1 e top PANNs domestico, altrimenti "
                   "acousmatic.")
@click.option("--speech/--no-speech", "speech", default=None,
              help="Trascrizione dialoghi via faster-whisper + Silero VAD. La "
                   "traduzione italiana via claude -p resta spenta senza "
                   "SOUNDSCAPE_TRADUZIONE_CLOUD=1. Tri-stato (v0.13.0): "
                   "omesso -> auto (attiva se Speech >= 80% delle finestre del "
                   "classificatore); "
                   "--speech -> forza attivazione; --no-speech -> forza disattivazione.")
@click.option("--known-piece", "known_piece", type=str, default="",
              help="Attribuzione nota dell'opera nel formato 'Autore, Titolo, anno' "
                   "(es. 'Luc Ferrari, Presque Rien N°1, 1967-70'). Se fornito, l'agente "
                   "compositivo la usa come hint forte e salta la fase di indovinare. "
                   "v0.5.4: utile quando si analizza un brano di repertorio noto e si "
                   "vuole evitare attribuzioni errate del modello.")
@click.option("--low-impact", "low_impact", is_flag=True, default=False,
              help="v0.19.1: modalità a basso impatto. Thread CPU ridotti e "
                   "priorità di processo abbassata, per analisi lunghe che non "
                   "devono saturare la macchina. Più lenta ma convive col "
                   "lavoro interattivo.")
@click.option("--clap-vocab", "clap_vocab_paths", multiple=True,
              type=click.Path(path_type=Path),
              help="v0.20.0: vocabolario CLAP dell'utente (file JSON, opzione "
                   "ripetibile). Ogni vocabolario viene applicato agli stessi "
                   "embedding audio del vocabolario nativo e produce un blocco "
                   "additivo in clap.custom_vocabularies del summary. Schema "
                   "minimo {\"prompts\": [{\"text\": ...}]} (accettato anche "
                   "\"prompt\"), metadati liberi per prompt (id, category, "
                   "vocal), top-level name/version/language. Richiede lo "
                   "stadio CLAP attivo.")
@click.option("--no-graphics", "no_graphics", is_flag=True, default=False,
              help="v0.20.0: salta la generazione di tutti i grafici PNG (nel "
                   "caso heritage costavano 76 s a sessione e il client batch "
                   "li cancellava subito). Solo con --report json.")
# v0.22.1: i testi escono solo in italiano. L'opzione resta per gli script che
# passano `--lang it`; `en` era accettato senza effetto e ora è un errore.
@click.option("--lang", type=click.Choice(["it"]), default="it", hidden=True,
              expose_value=False)
def analyze_cmd(path, semantic, semantic_backend, ecoacoustic_mode,
                ecoacoustic_backend, compare_mode,
                report_format, output_dir, multichannel_mode, agent, clap, narrative_mode,
                narrative_profile, speech, known_piece, low_impact, clap_vocab_paths,
                no_graphics):
    """Analizza un file audio o una cartella di file audio.

    Esegue la pipeline completa: tecnica, hum, spettrale, ecoacustica,
    semantica (con pre-check LUFS), multicanale se applicabile, confronto con
    profili GRM, grafici, invocazione agente compositivo, PDF finale.
    """
    from . import runtime
    if low_impact:
        runtime.set_low_impact()
    else:
        runtime.apply_thread_caps()

    # v0.20.0 (P4 addendum heritage, lezione 6): path utente risolti contro
    # la cwd del chiamante del wrapper.
    path = _resolve_user_path(path)
    output_dir = _resolve_user_path(output_dir)
    if not path.exists():
        raise click.UsageError(f"Path non trovato: {path}")
    if no_graphics and report_format != "json":
        raise click.UsageError(
            "--no-graphics vale solo con --report json: il PDF ha bisogno "
            "dei grafici."
        )

    files = list(_iter_audio_paths(path))
    fuori = _sottocartelle_con_audio(path)
    if fuori:
        click.echo(click.style(
            "Restano fuori i file audio delle sottocartelle "
            + ", ".join(fuori) + ". Per analizzarli lancia analyze su ciascuna.",
            fg="yellow"), err=True)
    if not files:
        click.echo(click.style("Nessun file audio valido trovato.", fg="red"))
        sys.exit(1)
    # v0.22.1 (revisione di Astra sulla vetrina, rilievo A01). «walk.wav» e
    # «walk.flac» scrivevano le stesse uscite, e il secondo cancellava il primo.
    from .report_cmd import _ferma_su_collisioni
    _ferma_su_collisioni(files)

    # v0.20.0 (P1 addendum heritage): vocabolari CLAP dell'utente.
    clap_vocab_paths = [_resolve_user_path(p) for p in clap_vocab_paths]
    if clap_vocab_paths:
        if not clap:
            raise click.UsageError(
                "--clap-vocab richiede lo stadio CLAP attivo: togli --no-clap."
            )
        non_trovati = [str(p) for p in clap_vocab_paths if not p.is_file()]
        if non_trovati:
            raise click.UsageError(
                "Vocabolario CLAP non trovato: " + ", ".join(non_trovati)
            )

    if output_dir is None:
        output_dir = path.parent if path.is_file() else path
    output_dir = ensure_dir(output_dir)

    # Bootstrap profili se non esistono
    created = profiles_mod.write_initial_profiles(overwrite=False)
    if created:
        click.echo(f"Creati profili GRM iniziali: {', '.join(created)}")

    results = []
    for i, audio in enumerate(files, 1):
        click.echo(click.style(f"\n=== File {i}/{len(files)}: {audio.name} ===",
                                fg="cyan", bold=True))
        try:
            r = _analyze_single(
                audio_path=audio,
                output_dir=output_dir,
                do_semantic=semantic,
                ecoacoustic_mode=ecoacoustic_mode,
                do_agent=agent,
                multichannel_mode=multichannel_mode,
                report_format=report_format,
                compare_mode=compare_mode,
                semantic_backend=semantic_backend,
                do_clap=clap,
                narrative_mode=narrative_mode,
                do_transcribe_speech=speech,
                known_piece=known_piece,
                ecoacoustic_backend=ecoacoustic_backend,
                narrative_profile=narrative_profile,
                custom_vocab_paths=clap_vocab_paths or None,
                no_graphics=no_graphics,
            )
            results.append(r)
            click.echo(click.style(f"  OK", fg="green"))
        except Exception as e:
            click.echo(click.style(f"  ERRORE: {e}", fg="red"))
            traceback.print_exc()
            results.append({"audio": str(audio), "error": str(e) or type(e).__name__})

    falliti = [r for r in results if r.get("error")]
    click.echo(click.style(
        f"\n=== Fine analisi: {len(results) - len(falliti)} file riusciti, "
        f"{len(falliti)} falliti ===", fg="cyan", bold=True))
    for r in results:
        if r.get("pdf"):
            click.echo(f"  {r['pdf']}")
    for r in results:
        if r.get("reading_error"):
            click.echo(click.style(
                f"  Senza lettura compositiva: {Path(r['audio']).name} "
                f"({r['reading_error']})", fg="yellow"), err=True)
    for r in falliti:
        click.echo(click.style(
            f"  FALLITO: {Path(r['audio']).name} ({r['error']})", fg="red"), err=True)

    # Suggerimento --speech (v0.5.0): stampato a fine pipeline in giallo su
    # stderr per visibilita' sopra il prompt, solo quando l'utente NON ha
    # passato --speech e PANNs ha rilevato Speech dominante nei frame.
    for r in results:
        pct = r.get("speech_suggestion_pct")
        if pct is not None:
            audio_name = Path(r.get("audio", "")).name
            click.echo(click.style(
                f"[soundscape] {audio_name}: PANNs rileva Speech dominante nel "
                f"{pct:.1f}% dei frame. Per trascrizione: rilancia con --speech",
                fg="yellow"
            ), err=True)

    # v0.22.1 (rilievo A02), un file fallito si vede anche dallo stato di uscita.
    if falliti:
        sys.exit(1)


@cli.group("profile")
def profile_group():
    """Gestione profili GRM di riferimento."""


@profile_group.command("list")
def profile_list():
    """Elenca i profili GRM disponibili."""
    profs = profiles_mod.load_all_profiles()
    if not profs:
        click.echo("Nessun profilo disponibile. Esegui 'soundscape analyze' una volta per crearli.")
        return
    for pid, p in profs.items():
        click.echo(f"  {pid:30s}  {p.get('title', '')}  ({p.get('source_type', '')})")


@profile_group.command("show")
@click.argument("name")
def profile_show(name):
    """Mostra i dettagli di un profilo GRM."""
    try:
        p = profiles_mod.load_profile(name)
    except FileNotFoundError as e:
        click.echo(click.style(str(e), fg="red"))
        sys.exit(1)
    from . import serialization
    click.echo(serialization.dumps(p))


@profile_group.command("build")
@click.argument("name")
@click.argument("audio", type=click.Path(exists=True), nargs=-1, required=True)
@click.option("--title", required=True)
@click.option("--author", required=True)
@click.option("--year", type=int, required=True)
@click.option("--tradition", default="")
@click.option("--notes", default="")
def profile_build(name, audio, title, author, year, tradition, notes):
    """Rifinisce un profilo GRM da file audio reali."""
    meta = {"title": title, "author": author, "year": year,
            "tradition": tradition, "notes": notes}
    click.echo(f"Costruzione profilo {name} da {len(audio)} file...")
    p = profiles_mod.build_profile_from_audio(list(audio), name, meta)
    click.echo(f"Profilo salvato: {config.PROFILES_DIR / f'{name}.json'}")


@cli.command("init-profiles")
@click.option("--overwrite", is_flag=True, help="Sovrascrivi profili esistenti")
def init_profiles(overwrite):
    """Inizializza i 4 profili GRM letteratura-based."""
    created = profiles_mod.write_initial_profiles(overwrite=overwrite)
    if created:
        click.echo(f"Creati: {', '.join(created)}")
    else:
        click.echo("Tutti i profili esistono già. Usa --overwrite per ricreare.")


@cli.command("report")
@click.argument("folder", type=click.Path(path_type=Path))
@click.option("--output", "output_dir", type=click.Path(path_type=Path),
              default=None, help="Directory di output (default: <folder>/soundscape_report/)")
@click.option("--corpus-title", default=None,
              help="Titolo del corpus (default: nome cartella)")
@click.option("--rerun", is_flag=True,
              help="Forza riesecuzione analyze anche con cache valida")
@click.option("--yes", is_flag=True,
              help="Salta la conferma interattiva sopra soglia")
@click.option("--model", default=None,
              help=f"Modello Claude per la sintesi (default: {config.CORPUS_REPORT_MODEL})")
@click.option("--no-synth", is_flag=True,
              help="Salta la sintesi claude, produce PDF parziale + prompt")
@click.option("--golden", "golden_path", type=click.Path(exists=True, path_type=Path),
              default=None, help="Path custom al golden report di riferimento")
@click.option("--low-impact", "low_impact", is_flag=True, default=False,
              help="v0.19.1: modalità a basso impatto (thread ridotti, priorità "
                   "abbassata), per run di corpus lunghi senza saturare la macchina.")
@click.option("--synth-timeout", "synth_timeout", type=int, default=None,
              help=f"v0.19.3: timeout in secondi della sintesi claude (default "
                   f"{config.CORPUS_REPORT_TIMEOUT_S}; il retry lo raddoppia e "
                   f"ricade sul modello {config.CORPUS_REPORT_FALLBACK_MODEL}).")
@click.option("--clap-vocab", "clap_vocab_paths", multiple=True,
              type=click.Path(path_type=Path),
              help="v0.20.0: vocabolario CLAP dell'utente (JSON, ripetibile), "
                   "applicato a ogni file del corpus come in analyze. Dalla "
                   "v0.22.0 la cache confronta i vocabolari per impronta e "
                   "rianalizza da sé i file fatti con vocabolari diversi.")
def report_command(folder, output_dir, corpus_title, rerun, yes, model,
                   no_synth, golden_path, low_impact, synth_timeout,
                   clap_vocab_paths):
    """Report comparativo su un corpus di file audio.

    Lancia analyze su tutti i file della cartella (con cache di freschezza),
    raccoglie i summary, genera grafici comparativi e una sintesi testuale
    prodotta da una sessione Claude Code non interattiva. Infine compone un
    PDF finale in stile ABTEC40.
    """
    from . import runtime
    if low_impact:
        runtime.set_low_impact()
    else:
        runtime.apply_thread_caps()
    # v0.20.0 (P4/lezione 6): path utente risolti contro la cwd del chiamante.
    folder = _resolve_user_path(folder)
    output_dir = _resolve_user_path(output_dir)
    if not Path(folder).is_dir():
        raise click.UsageError(f"Cartella non trovata: {folder}")
    clap_vocab_paths = [_resolve_user_path(p) for p in clap_vocab_paths]
    non_trovati = [str(p) for p in clap_vocab_paths if not p.is_file()]
    if non_trovati:
        raise click.UsageError(
            "Vocabolario CLAP non trovato: " + ", ".join(non_trovati)
        )
    from . import report_cmd as rc
    rc.run_corpus_report(
        folder=folder,
        output_dir=output_dir,
        corpus_title=corpus_title,
        rerun=rerun,
        yes=yes,
        model=model or config.CORPUS_REPORT_MODEL,
        no_synth=no_synth,
        golden_path=golden_path,
        synth_timeout_s=synth_timeout,
        custom_vocab_paths=list(clap_vocab_paths) or None,
    )


@cli.command("vocab-eval")
@click.argument("summaries_dir", type=click.Path(path_type=Path))
@click.option("--vocab", "vocab_path", required=True,
              type=click.Path(path_type=Path),
              help="Vocabolario da valutare (JSON, schema di --clap-vocab).")
@click.option("--vocab-b", "vocab_b_path", default=None,
              type=click.Path(path_type=Path),
              help="Secondo vocabolario per il confronto appaiato "
                   "(McNemar esatto su top-1 e top-3).")
@click.option("--truth", "truth_path", required=True,
              type=click.Path(path_type=Path),
              help="CSV di verità: colonne id/chiave/stazione ed "
                   "etichetta/label/tradizione. La chiave può essere lo stem "
                   "esatto del file o un suo prefisso.")
@click.option("--eval-da", "eval_da", default=None, metavar="AAAAMMGG",
              help="Valuta solo i campioni con data >= AAAAMMGG nel path "
                   "(protocollo antioverfitting). Obbligatorio questo o "
                   "--eval-match.")
@click.option("--eval-match", "eval_match", default=None, metavar="REGEX",
              help="Valuta solo i summary il cui path relativo matcha la "
                   "regex. Alternativa a --eval-da.")
@click.option("--sheet", "sheet_path", default=None,
              type=click.Path(path_type=Path),
              help="Scheda di ascolto compilata (CSV id/stazione + forma) per "
                   "la stratificazione con annotazione umana; senza scheda si "
                   "usa l'indicatore di forma da PANNs (kappa 0,842 sul gold "
                   "della campagna heritage).")
@click.option("--durata-min", "durata_min", type=float, default=None,
              metavar="SEC",
              help="Esclude i campioni sotto questa durata; la quota fuori "
                   "criterio viene riportata comunque, anche senza il flag.")
@click.option("--output", "output_dir", type=click.Path(path_type=Path),
              default=None,
              help="Cartella delle tabelle (default: <summaries_dir>/vocab_eval/)")
def vocab_eval_command(summaries_dir, vocab_path, vocab_b_path, truth_path,
                       eval_da, eval_match, sheet_path, durata_min, output_dir):
    """Valuta uno o due vocabolari CLAP su un corpus di summary (v0.20.0).

    Legge gli embedding audio già presenti nei summary (nessuna ricattura),
    applica il protocollo della campagna heritage: split obbligatorio fra
    sviluppo e valutazione, stratificazione per forma acustica, McNemar
    esatto appaiato fra due vocabolari, misura della concentrazione delle
    predizioni (effetto calamita), quota dei campioni fuori criterio di
    durata, rifiuto di confrontare embedding di checkpoint diversi.
    """
    from .vocab_eval import VocabEvalError, run_vocab_eval
    summaries_dir = _resolve_user_path(summaries_dir)
    vocab_path = _resolve_user_path(vocab_path)
    vocab_b_path = _resolve_user_path(vocab_b_path)
    truth_path = _resolve_user_path(truth_path)
    sheet_path = _resolve_user_path(sheet_path)
    output_dir = _resolve_user_path(output_dir)
    if not Path(summaries_dir).is_dir():
        raise click.UsageError(f"cartella summary non trovata: {summaries_dir}")
    for etichetta, p in (("--vocab", vocab_path), ("--vocab-b", vocab_b_path),
                         ("--truth", truth_path), ("--sheet", sheet_path)):
        if p is not None and not Path(p).is_file():
            raise click.UsageError(f"{etichetta}: file non trovato: {p}")
    try:
        run_vocab_eval(
            summaries_dir=summaries_dir,
            vocab_path=vocab_path,
            truth_path=truth_path,
            vocab_b_path=vocab_b_path,
            eval_da=eval_da,
            eval_match=eval_match,
            sheet_path=sheet_path,
            durata_min=durata_min,
            output_dir=output_dir,
        )
    except VocabEvalError as e:
        raise click.ClickException(str(e))


@cli.command("tabulate")
@click.argument("summaries_dir", type=click.Path(path_type=Path))
@click.option("--output", "output_dir", type=click.Path(path_type=Path),
              default=None,
              help="Cartella dei CSV (default: <summaries_dir>/tabelle/)")
@click.option("--group-by-parent", "group_by_parent", is_flag=True,
              default=False,
              help="Aggrega per cartella madre di ogni summary (es. le "
                   "sessioni di un corpus batch).")
@click.option("--group-map", "group_map_path", default=None,
              type=click.Path(path_type=Path),
              help="CSV chiave -> gruppo (colonne id/chiave/stazione e "
                   "gruppo/etichetta; la chiave può essere un prefisso "
                   "dello stem). Alternativa a --group-by-parent.")
def tabulate_command(summaries_dir, output_dir, group_by_parent,
                     group_map_path):
    """Estrae in CSV un corpus di summary (v0.20.0, P3 addendum heritage).

    Un CSV per campione (livelli, LUFS, timbro, onset, indici ecoacustici
    con gate di dominio, top PANNs e top-5, top CLAP, Krause e ruolo
    Schafer dominanti, versione della skill e impronta del checkpoint) e,
    con un raggruppamento, l'aggregato per gruppo con mediane. I summary
    illeggibili sono contati, mai saltati in silenzio.
    """
    from .corpus_csv import run_tabulate
    from .vocab_eval import VocabEvalError, load_truth
    summaries_dir = _resolve_user_path(summaries_dir)
    output_dir = _resolve_user_path(output_dir)
    group_map_path = _resolve_user_path(group_map_path)
    if not Path(summaries_dir).is_dir():
        raise click.UsageError(f"cartella summary non trovata: {summaries_dir}")
    if group_by_parent and group_map_path:
        raise click.UsageError(
            "--group-by-parent e --group-map sono alternativi, scegline uno."
        )
    group_map = None
    if group_map_path:
        if not Path(group_map_path).is_file():
            raise click.UsageError(f"--group-map: file non trovato: {group_map_path}")
        try:
            group_map = load_truth(group_map_path)
        except VocabEvalError as e:
            raise click.ClickException(str(e))
    try:
        run_tabulate(
            root=summaries_dir,
            output_dir=output_dir,
            group_by_parent=group_by_parent,
            group_map=group_map,
        )
    except ValueError as e:
        raise click.ClickException(str(e))


@cli.command("report-merge")
@click.argument("pdf_path", type=click.Path(exists=True, path_type=Path))
@click.argument("markdown_path", type=click.Path(exists=True, path_type=Path))
def report_merge_command(pdf_path, markdown_path):
    """Integra una sintesi markdown esterna in un PDF di corpus parziale.

    Utile quando la sessione claude è stata lanciata a parte (fuori dal
    comando `report`, ad esempio dopo un `--no-synth`). Richiede la presenza
    di `corpus_run_metadata.json` accanto al PDF.
    """
    from . import report_cmd as rc
    new_pdf = rc.merge_markdown_into_pdf(pdf_path, markdown_path)
    click.echo(click.style(f"PDF aggiornato: {new_pdf}", fg="green", bold=True))


@cli.command("report-resynth")
@click.argument("report_dir", type=click.Path(exists=True, file_okay=False,
                                              path_type=Path))
@click.option("--model", default=None,
              help=f"Modello Claude per la sintesi (default: quello del run "
                   f"originale, altrimenti {config.CORPUS_REPORT_MODEL}).")
@click.option("--synth-timeout", "synth_timeout", type=int, default=None,
              help=f"Timeout in secondi (default {config.CORPUS_REPORT_TIMEOUT_S}).")
def report_resynth_command(report_dir, model, synth_timeout):
    """Rilancia SOLO la sintesi claude di un report corpus e aggiorna il PDF.

    v0.19.3: recupero a un comando quando la sintesi del comando `report` è
    fallita (timeout, claude assente). Usa il prompt salvato in
    `corpus_synth_prompt.md` e i metadata `corpus_run_metadata.json` nella
    cartella del report; non rifà alcuna analisi. Idempotente.
    """
    from . import report_cmd as rc
    rc.resynth_corpus(report_dir, model=model, timeout_s=synth_timeout)


@cli.command("enrich")
@click.argument("annotation_path", type=click.Path(exists=True, path_type=Path))
@click.argument("summary_path", type=click.Path(exists=True, path_type=Path))
@click.option("--output", "out_path", type=click.Path(path_type=Path), default=None,
              help="File di output (default: sovrascrive annotation_path)")
def enrich_cmd(annotation_path: Path, summary_path: Path, out_path: Path | None):
    """Inietta il blocco interchange 'analysis' (v1.2) in un file di annotazione.

    Bridge skill -> Atelier: prende un file *.annotation.json esportato
    dall'Atelier e il *_summary.json prodotto da `analyze`, e scrive nel file di
    annotazione il blocco analysis (levels, spectral, tags, timeFields,
    dynamicForm) preservando tutti gli altri blocchi (round-trip senza perdita).
    """
    import json
    from . import interchange, serialization, load_annotation

    # v0.22.0 (passata di Argon sulla 0.22.0, rilievo A11), anche un summary
    # illeggibile esce con un messaggio e codice 1.
    try:
        summary = serialization.load(summary_path)
    except (OSError, ValueError) as exc:
        click.echo(click.style(f"summary.json illeggibile: {exc}", fg="red"), err=True)
        sys.exit(1)
    if not isinstance(summary, dict):
        click.echo(click.style(f"summary.json malformato: {summary_path}", fg="red"), err=True)
        sys.exit(1)

    # v0.22.0 (revisione di Astra sulla 0.22.0, rilievo R12-a). I controlli
    # stanno in enrich_annotation_file, prima della scrittura; un errore lascia
    # l'originale com'era ed esce con codice 1.
    try:
        out = interchange.enrich_annotation_file(
            annotation_path, summary, out_path=out_path,
            engine_version=summary.get("version"),
            summary_ref=summary_path.name,
        )
    except (load_annotation.AnnotationSchemaError, json.JSONDecodeError, OSError) as exc:
        click.echo(click.style(f"Annotazione non arricchita: {exc}", fg="red"), err=True)
        sys.exit(1)
    click.echo(click.style(f"Annotazione arricchita (analysis v1.2): {out}", fg="green", bold=True))


@cli.command("agent")
@click.argument("summary_path", type=click.Path(exists=True, path_type=Path))
@click.option("--pdf", is_flag=True, default=False,
              help="Rifà anche <base>_report.pdf dal summary, al posto di quello che "
                   "c'è, con i grafici che trova in graphics/ (default: stampa solo il markdown dell'agente su stdout e salva <base>_agent.md)")
@click.option("--output", "output_dir", type=click.Path(path_type=Path),
              default=None,
              help="Directory di output (default: accanto al summary.json)")
@click.option("--known-piece", "known_piece", type=str, default="",
              help="Attribuzione utente esplicita (come in analyze). Sovrascrive "
                   "eventuale valore già presente in summary.metadata.user_known_piece.")
def agent_cmd(summary_path: Path, pdf: bool, output_dir: Path | None,
              known_piece: str):
    """Invoca solo l'agente compositivo su un summary.json esistente (v0.6.1).

    Salta PANNs/CLAP/narrative/structure (già calcolati) e rigenera solo la
    "Lettura compositiva". Utile per iterare sul prompt dell'agente o per
    riprocessare l'analisi dopo aggiornamenti delle istruzioni, senza rifare
    l'intera pipeline (5-10 minuti -> 30-90 secondi).

    Modalità:
    - default: stampa il markdown dell'agente su stdout e salva `<base>_agent.md`
      accanto al summary.
    - `--pdf`: rifà anche `<base>_report.pdf`, al posto di quello che c'è, con i
      grafici che trova in `graphics/` accanto alle uscite. Per tenere il report
      di prima si indica un'altra cartella con `--output`.
    """
    from . import agent_bridge, agent_payload, serialization, report_pdf

    if output_dir is None:
        output_dir = summary_path.parent
    output_dir = ensure_dir(output_dir)

    summary = serialization.load(summary_path)
    if not isinstance(summary, dict):
        click.echo(click.style(
            f"summary.json malformato: {summary_path}", fg="red"
        ), err=True)
        sys.exit(1)

    if known_piece:
        meta = summary.get("metadata") or {}
        meta = dict(meta)
        meta["user_known_piece"] = known_piece.strip()
        summary["metadata"] = meta

    base = summary_path.stem
    if base.endswith("_summary"):
        base = base[: -len("_summary")]

    narrative_md = (summary.get("narrative") or {}).get("markdown", "")
    payload_path = output_dir / f"{base}_agent_payload.json"
    agent_payload.write_agent_payload(summary, narrative_md, payload_path)
    click.echo(f"Payload agente: {payload_path}")

    click.echo(f"Invocazione agente compositivo soundscape-composer-analyst")
    ag = agent_bridge.invoke_composer_analyst(
        payload_path, narrative_md=narrative_md
    )
    agent_text = ag.get("text", "") or ""
    if ag.get("fallback_used"):
        click.echo(click.style(
            f"  (agente non invocato: {ag.get('error') or 'claude non disponibile'})",
            fg="yellow"
        ))
    if not agent_text:
        click.echo(click.style(
            "Agente non ha prodotto output utilizzabile", fg="red"
        ), err=True)
        sys.exit(1)

    md_path = output_dir / f"{base}_agent.md"
    md_path.write_text(agent_text, encoding="utf-8")
    click.echo(click.style(f"Markdown agente: {md_path}", fg="green"))

    summary["agent"] = ag
    if pdf:
        pdf_path = output_dir / f"{base}_report.pdf"
        # Ricostruisce plot_paths scansionando graphics_dir se esiste
        graphics_dir = output_dir / "graphics"
        plot_paths: dict = {}
        if graphics_dir.exists():
            for suffix, key in [
                ("waveform.png", "waveform"),
                ("spettrogramma.png", "spectrogram"),
                ("spettro_medio.png", "spectrum_mean"),
                ("bande.png", "bands_bar"),
                ("hum.png", "hum_zoom"),
                ("structure_timeline.png", "structure_timeline"),
            ]:
                candidate = graphics_dir / f"{base}_{suffix}"
                if candidate.exists():
                    plot_paths[key] = candidate
        click.echo(f"Generazione PDF: {pdf_path}")
        report_pdf.build_report(
            summary=summary,
            output_path=pdf_path,
            rank_grm=[],
            agent_text=agent_text,
            plot_paths=plot_paths,
        )
        click.echo(click.style(f"PDF finale: {pdf_path}", fg="green", bold=True))
    else:
        click.echo("")
        click.echo(agent_text)


@cli.command("benchmark")
@click.argument("audio", type=click.Path(exists=True, path_type=Path))
@click.option(
    "--against",
    "gold_path",
    required=True,
    type=click.Path(exists=True, path_type=Path),
    help="Path al file gold markdown (references/golden_analyses/<id>.md).",
)
@click.option(
    "--agent-source",
    type=click.Path(exists=True, path_type=Path),
    default=None,
    help="PDF del report o testo della lettura (.md, .txt). Se omesso vale il più "
         "recente fra <base>_agent.md e <base>_report.pdf accanto all'audio.",
)
@click.option(
    "--output",
    type=click.Path(path_type=Path),
    default=None,
    help="Path del markdown di report. Default: <audio_stem>_benchmark.md accanto all'audio.",
)
@click.option(
    "--json-out",
    "json_out",
    type=click.Path(path_type=Path),
    default=None,
    help="Path opzionale del JSON con il BenchmarkResult serializzato.",
)
@click.option(
    "--method",
    type=click.Choice(["lexical", "embedding", "hybrid"]),
    default="lexical",
    help="Metodo di copertura: lexical (default), embedding (sinonimia), hybrid (OR).",
)
@click.option(
    "--threshold",
    type=float,
    default=0.45,
    help="Soglia cosine per il match embedding (default 0.45, calibrata per mpnet).",
)
@click.option(
    "--emb-model",
    default=None,
    help="Modello sentence-transformers (default: paraphrase-multilingual-mpnet-base-v2).",
)
def benchmark_cmd(audio: Path, gold_path: Path, agent_source: Path | None, output: Path | None,
                  json_out: Path | None, method: str, threshold: float, emb_model: str | None):
    """Benchmarka la lettura dell'agente contro un'analisi accademica di riferimento.

    Calcola precision/recall terminologici, Jaccard, precision/recall parentele
    stilistiche e score aggregato 0-100. Con --method embedding o hybrid usa la
    similarità semantica per cogliere la sinonimia. Se l'output dell'agente non
    esiste, istruisce a lanciare `soundscape analyze` prima.
    """
    from . import benchmark as bench

    if agent_source is None:
        agent_source = bench.trova_lettura(audio)
        if agent_source is not None:
            click.echo(f"Lettura: {agent_source}")
    try:
        report_md, result = bench.run_benchmark(
            audio, gold_path, agent_source,
            method=method, emb_threshold=threshold, emb_model=emb_model,
        )
    except (FileNotFoundError, bench.LetturaAssente) as e:
        click.echo(click.style(str(e), fg="red"), err=True)
        raise SystemExit(2)

    out_md = output or audio.with_name(audio.stem + "_benchmark.md")
    out_md.write_text(report_md, encoding="utf-8")
    click.echo(click.style(f"Report benchmark: {out_md}", fg="green", bold=True))

    if json_out:
        # v0.22.0 (rilievo R12 di Argon sulla 0.21.0), JSON standard.
        from . import serialization
        json_out.write_text(
            serialization.dumps(bench.result_to_dict(result)),
            encoding="utf-8",
        )
        click.echo(f"JSON: {json_out}")

    click.echo("")
    click.echo(f"Score aggregato: {result.score_aggregate:.1f}/100")
    click.echo(f"  precision term {result.precision_term:.3f}  recall term {result.recall_term:.3f}  jaccard {result.jaccard_term:.3f}")
    click.echo(f"  precision par  {result.precision_parent:.3f}  recall par  {result.recall_parent:.3f}  jaccard {result.jaccard_parent:.3f}")
    for w in result.warnings:
        click.echo(click.style(f"  AVVISO: {w}", fg="yellow"), err=True)


@cli.command("compare")
@click.argument("annotation_path", type=click.Path(exists=True, path_type=Path))
@click.argument("summary_path", type=click.Path(exists=True, path_type=Path))
@click.option("--pdf", "pdf_out", type=click.Path(path_type=Path), default=None,
              help="Scrive anche il PDF compatto del confronto.")
@click.option("--output", "md_out", type=click.Path(path_type=Path), default=None,
              help="Path del report markdown (default: <annotation>_confronto.md).")
@click.option("--json-out", "json_out", type=click.Path(path_type=Path), default=None,
              help="Path opzionale del JSON con le metriche complete.")
@click.option("--bin-size", type=float, default=1.0,
              help="Bin temporale in secondi per l'accordo Krause (default 1.0).")
@click.option("--tolerance", type=float, default=3.0,
              help="Tolleranza in secondi sui confini strutturali (default 3.0).")
@click.option("--min-overlap", type=float, default=0.5,
              help="Soglia di copertura per annotazione (default 0.5).")
def compare_cmd(annotation_path: Path, summary_path: Path, pdf_out: Path | None,
                md_out: Path | None, json_out: Path | None,
                bin_size: float, tolerance: float, min_overlap: float):
    """Confronta un'annotazione umana dell'Atelier con il summary della skill (v0.19.0).

    Tre assi: confini strutturali (precision/recall/F1 con tolleranza),
    famiglia Krause per bin (percent agreement + Cohen's kappa), copertura
    temporale per annotazione. Le tassonomie non-sorgente (Schaeffer,
    Smalley, Chion, ...) restano descrittive: non hanno proiezione onesta
    sulle etichette AudioSet.
    """
    from . import annotation_compare as ac
    from . import load_annotation as la
    from . import serialization

    project = la.load_annotation(str(annotation_path))
    summary = serialization.load(summary_path)
    if not isinstance(summary, dict):
        click.echo(click.style(f"summary.json malformato: {summary_path}", fg="red"), err=True)
        sys.exit(1)

    result = ac.compare(project, summary, bin_size=bin_size,
                        tolerance_s=tolerance, min_overlap=min_overlap)
    report_md = ac.render_markdown(result)

    out_md = md_out or annotation_path.with_name(annotation_path.stem + "_confronto.md")
    Path(out_md).write_text(report_md, encoding="utf-8")
    click.echo(click.style(f"Report confronto: {out_md}", fg="green", bold=True))

    if json_out:
        # v0.22.0 (rilievo R12 di Argon sulla 0.21.0), JSON standard.
        Path(json_out).write_text(serialization.dumps(result), encoding="utf-8")
        click.echo(f"JSON: {json_out}")
    if pdf_out:
        ac.build_compare_pdf(result, Path(pdf_out))
        click.echo(click.style(f"PDF confronto: {pdf_out}", fg="green"))

    def _r(v):
        return "n.d." if v is None else f"{v:.3f}"

    boundary = result.get("boundary")
    kb = result.get("krause_bins")
    cov = result.get("coverage") or {}
    if boundary:
        click.echo(f"  Confini strutturali: precision {_r(boundary['precision'])}"
                   f"  recall {_r(boundary['recall'])}  F1 {_r(boundary['f1'])}")
    if kb:
        click.echo(f"  Krause per bin: agreement {_r(kb['percent_agreement'])}"
                   f"  kappa {_r(kb.get('kappa'))}  ({kb['n_bins_confrontabili']} bin)")
    if cov.get("n_family"):
        click.echo(f"  Copertura Krause: {cov['n_family_covered']}/{cov['n_family']}"
                   f" (recall {_r(cov.get('family_recall'))})")
    for n in result.get("notes") or []:
        click.echo(click.style(f"  NOTA: {n}", fg="yellow"), err=True)


@cli.command("version")
def version_cmd():
    """Versione del toolkit."""
    click.echo(f"soundscape-audio-analysis {skill_version()}")


def main():
    # v0.22.1 (revisione di Astra sulla vetrina, rilievo E04). Il wrapper entra
    # nella cartella della skill per trovare il pacchetto `scripts`. Da qui si
    # torna in quella di chi chiama, così ogni percorso relativo, uscite nuove
    # e controlli di click compresi, vale da lì.
    chiamante = os.environ.get("SOUNDSCAPE_CALLER_CWD", "")
    if chiamante:
        try:
            os.chdir(chiamante)
        except OSError as e:
            sys.exit(f"La cartella da cui lanci il comando non si apre: {e}")
    cli(prog_name="soundscape")


if __name__ == "__main__":
    main()
