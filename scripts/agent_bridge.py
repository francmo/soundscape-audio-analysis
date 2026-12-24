"""Bridge verso l'agente soundscape-composer-analyst.

Invoca `claude -p "..."` in modalità non interattiva, con timeout e retry.
Fallback pulito se `claude` non è nel PATH.

v0.5.1: diagnostica arricchita su stderr per visibilita' dei failure mode
(returncode, stderr completo, dimensione prompt, durata, n. tentativi).
Il dict ritornato include anche prompt_size_bytes e last_returncode, che
restano in memoria per il PDF (il summary JSON è già scritto).

v0.12.5: sanificazione payload per l'agent (Patch 1 anti-filename/path
leakage). Prima dell'invocazione una copia temporanea del summary viene
scritta con `metadata.path` e `metadata.filename` mascherati. L'agent
non puo' piu' dedurre toponimi, itinerari o scene dal nome del file o
dal path della cartella parent. Il summary originale su disco resta
invariato ed e' ancora quello usato dal PDF e dalla catena di analisi.

v0.22.1: l'agente si sceglie con `--agent <nome>`. Claude Code legge ora il
valore di `--agents` come JSON o come file, e la lettura compositiva mancava
da ogni PDF. La copia mascherata sta in una cartella temporanea tutta sua,
che è anche la cartella di lavoro di Claude, perché coi permessi di serie
`claude -p` legge solo lì dentro. Senza la definizione dell'agente parte il
solo prompt, che contiene già le istruzioni.
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from . import config
from . import contextual_hints
from .agent_payload import motivo_senza_percorsi
from .locale_it import MESSAGGI_SISTEMA


AGENT_NAME = "soundscape-composer-analyst"
PROMPT_TEMPLATE_PATH = config.TEMPLATES_DIR / "agent_prompt.md"
AGENT_PAYLOAD_MASK = "<mascherato per agent>"
# Gli stessi strumenti della definizione dell'agente, sola lettura.
AGENT_TOOLS = "Read,Grep,Glob"
# Le sette sezioni chieste da `templates/agent_prompt.md`.
SEZIONI_LETTURA = (
    "Lettura drammaturgica", "Scene sonore", "Forma e processi",
    "Binomi concettuali", "Parentele stilistiche", "Criticità tecniche",
    "Suggerimenti compositivi",
)
# Rinvio del prompt al file dell'agente, tolto quando la definizione manca.
RINVIO_ALLA_DEFINIZIONE = (
    "Segui scrupolosamente le istruzioni in `~/.claude/agents/soundscape-composer-analyst.md`\n"
    "che contengono il contratto di formato completo.\n"
)


def _load_summary_safe(summary_path: Path) -> dict | None:
    try:
        return json.loads(summary_path.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001 — robustezza: se il summary non si legge, skip hints
        print(
            f"[agent_bridge] impossibile leggere summary per hints contestuali: {e}",
            file=sys.stderr, flush=True,
        )
        return None


class MascheramentoNonRiuscito(RuntimeError):
    """La copia mascherata non si è potuta scrivere (v0.22.1)."""


def _senza_diagnostica(nodo: Any) -> Any:
    """Riduce i motivi tecnici a quelli noti, senza le righe di FFmpeg e i
    testi delle eccezioni, che riportano il percorso del file (v0.22.1)."""
    if isinstance(nodo, dict):
        return {k: (motivo_senza_percorsi(v)
                    if k.endswith("fallback_reason") and isinstance(v, str)
                    else "hints error" if k == "reason" and str(v).startswith("hints error")
                    else _senza_diagnostica(v))
                for k, v in nodo.items()}
    if isinstance(nodo, list):
        return [_senza_diagnostica(v) for v in nodo]
    return nodo


def _sanitize_summary_for_agent(summary_path: Path) -> Path:
    """v0.12.5: crea una copia sanificata del summary per l'invocazione agent.

    Maschera `metadata.path` e `metadata.filename` con il placeholder
    `AGENT_PAYLOAD_MASK`. Evita che il nome del file o della cartella parent
    inneschino inferenze di scena, luogo, itinerario non supportate dal
    contenuto audio (Patch 1 anti-filename/path leakage, v0.12.5).

    Il summary originale su disco resta invariato. Il file ritornato sta in
    una cartella temporanea tutta sua (v0.22.1), da rimuovere a cura del
    chiamante.

    Se la copia non si può scrivere alza `MascheramentoNonRiuscito` (v0.22.1,
    revisione di Astra sulla vetrina, rilievo C02). Fino alla 0.22.0 partiva
    l'originale, col nome del file dentro.
    """
    try:
        summary = _senza_diagnostica(
            json.loads(summary_path.read_text(encoding="utf-8")))
    except (OSError, ValueError) as e:
        raise MascheramentoNonRiuscito(f"payload illeggibile ({e})") from e

    meta = summary.get("metadata") or {}
    if isinstance(meta, dict):
        if "path" in meta:
            meta["path"] = AGENT_PAYLOAD_MASK
        if "filename" in meta:
            meta["filename"] = AGENT_PAYLOAD_MASK
        summary["metadata"] = meta
    # v0.22.0 (revisione di Astra sulla 0.22.0, rilievo N08). La CLI passa il
    # payload ridotto, dove il nome del file sta in `file.name`, che fino alla
    # 0.21.1 restava leggibile dall'agente.
    file_blocco = summary.get("file")
    if isinstance(file_blocco, dict):
        for chiave in ("name", "path", "filename"):
            if chiave in file_blocco:
                file_blocco[chiave] = AGENT_PAYLOAD_MASK

    cartella: Path | None = None
    try:
        # v0.22.0 (rilievo R12 di Argon sulla 0.21.0). JSON standard, con i
        # valori non finiti dei summary precedenti scritti come null.
        from .serialization import dumps
        cartella = Path(tempfile.mkdtemp(prefix="soundscape_agent_"))
        copia = cartella / "payload.json"
        copia.write_text(dumps(summary), encoding="utf-8")
    except (OSError, ValueError, TypeError) as e:
        if cartella is not None:
            shutil.rmtree(cartella, ignore_errors=True)
        raise MascheramentoNonRiuscito(f"copia non scritta ({e})") from e

    return copia


def _comando_claude(prompt: str, con_definizione: bool = True) -> list[str]:
    """Riga di comando di `claude -p` per la lettura compositiva (v0.22.1).

    `con_definizione` sceglie l'agente per nome; senza, la sessione riceve il
    solo prompt. In tutti e due i casi gli strumenti sono di sola lettura.
    """
    if con_definizione:
        return ["claude", "-p", prompt, "--agent", AGENT_NAME, "--tools", AGENT_TOOLS]
    return ["claude", "-p", prompt.replace(RINVIO_ALLA_DEFINIZIONE, ""),
            "--tools", AGENT_TOOLS]


def _definizione_assente(returncode: int, stderr: str) -> bool:
    """True se Claude Code non trova la definizione dell'agente, che sta fuori
    dal repository in `~/.claude/agents/`. Il messaggio della 2.1.358 è
    «--agent '<nome>' not found. Available agents: ...»."""
    return returncode != 0 and re.search(
        rf"--agent\s+['\"]?{re.escape(AGENT_NAME)}['\"]?\s+not found", stderr) is not None


def _e_una_lettura(testo: str) -> bool:
    """Una lettura ha almeno tre delle sette sezioni chieste. Un «non riesco a
    leggere il file» esce con codice 0 e finiva nel PDF, anche sotto un titolo."""
    titoli = {riga.lstrip("#").strip(" *").casefold()
              for riga in testo.splitlines() if riga.startswith("#")}
    return sum(s.casefold() in titoli for s in SEZIONI_LETTURA) >= 3


def _build_prompt(summary_path: Path, narrative_md: str | None = None) -> str:
    """Costruisce il prompt da inviare a claude -p.

    v0.2.2: se `narrative_md` è presente viene iniettato direttamente nel
    prompt come materiale empirico già tradotto in italiano, evitando
    all'agente di leggere la timeline completa.

    v0.7.3: inietta un blocco di "Suggerimenti contestuali di parentela"
    selezionati condizionalmente dal payload (vedi `contextual_hints.py`).
    Attivi solo le regole i cui marker acustici sono realmente presenti,
    evitando di caricare il prompt con tutte le scuole possibili (pattern
    di regressione documentato in v0.7.2 e v0.6.9). Se il summary non è
    leggibile, il blocco viene omesso e il comportamento è identico a v0.7.1.
    """
    template = PROMPT_TEMPLATE_PATH.read_text(encoding="utf-8")
    instructions = template.replace("{SUMMARY_PATH}", str(summary_path))
    narrative_block = ""
    if narrative_md:
        narrative_block = (
            "\n## Descrizione segmentata (da usare come spina dorsale dell'interpretazione)\n\n"
            + narrative_md
            + "\n"
        )
    summary_dict = _load_summary_safe(summary_path)
    hints_block = ""
    if summary_dict is not None:
        hints_block = contextual_hints.build_hints(summary_dict)
    body = f"""Sei l'agente {AGENT_NAME}. Segui esattamente le istruzioni seguenti.

{instructions}
{hints_block}{narrative_block}
Leggi il file JSON payload (summary ridotto) all'inizio del tuo ragionamento,
poi integra la descrizione segmentata soprastante come materiale empirico
già tradotto. Non ripeterla letteralmente: usala come evidenza. Produci il
testo markdown richiesto senza commenti extra, senza introduzioni.
"""
    return body


def invoke_composer_analyst(summary_path: Path,
                             narrative_md: str | None = None,
                             timeout_s: int = config.AGENT_TIMEOUT_S,
                             retries: int = config.AGENT_RETRIES) -> dict:
    """Invoca l'agente in modalità non interattiva e ritorna {text, error, fallback_used}.

    v0.2.2: accetta `narrative_md` opzionale (descrizione segmentata italiana)
    che viene iniettato direttamente nel prompt come materiale empirico.

    Se `claude` non è disponibile, ritorna un messaggio italiano come placeholder.
    """
    if shutil.which("claude") is None:
        print(
            "[agent_bridge] claude non trovato nel PATH: lettura compositiva saltata",
            file=sys.stderr, flush=True,
        )
        return {
            "text": MESSAGGI_SISTEMA["claude_cli_mancante"],
            "fallback_used": True,
            "error": "claude_not_in_path",
            "prompt_size_bytes": 0,
            "attempts": 0,
            "last_returncode": None,
            "last_stderr_excerpt": "",
        }

    # v0.12.5: payload sanificato per evitare filename/path leakage.
    try:
        sanitized_path = _sanitize_summary_for_agent(summary_path)
    except MascheramentoNonRiuscito as e:
        print(f"[agent_bridge] lettura compositiva saltata: {e}",
              file=sys.stderr, flush=True)
        return {
            "text": (
                f"{MESSAGGI_SISTEMA['lettura_non_generata']} La copia del "
                "payload col nome del file mascherato non si è potuta "
                "scrivere, e l'originale resta sul computer."
            ),
            "fallback_used": True,
            "error": f"mascheramento non riuscito: {e}",
            "prompt_size_bytes": 0,
            "attempts": 0,
            "last_returncode": None,
            "last_stderr_excerpt": "",
        }

    try:
        prompt = _build_prompt(sanitized_path, narrative_md=narrative_md)
        prompt_size = len(prompt.encode("utf-8"))
        print(
            f"[agent_bridge] invoco claude -p --agent {AGENT_NAME}, prompt "
            f"{prompt_size} byte, timeout {timeout_s} s, retries={retries}",
            file=sys.stderr, flush=True,
        )

        last_error: str | None = None
        last_returncode: int | None = None
        last_stderr: str = ""
        attempts = 0
        con_definizione = True

        def _chiama() -> subprocess.CompletedProcess:
            return subprocess.run(
                _comando_claude(prompt, con_definizione),
                # Una cartella col solo payload mascherato. Da quella della
                # skill si leggevano anche gli originali scritti lì dentro.
                cwd=sanitized_path.parent,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=timeout_s,
            )

        for attempt in range(retries + 1):
            attempts = attempt + 1
            t0 = time.perf_counter()
            try:
                result = _chiama()
                if con_definizione and _definizione_assente(
                        result.returncode, result.stderr or ""):
                    # Rifiuto immediato, prima di ogni lavoro del modello, che
                    # non consuma un tentativo.
                    print(
                        f"[agent_bridge] definizione di {AGENT_NAME} assente, "
                        "invio il solo prompt",
                        file=sys.stderr, flush=True,
                    )
                    con_definizione = False
                    result = _chiama()
                elapsed = time.perf_counter() - t0
                last_returncode = result.returncode
                last_stderr = (result.stderr or "").strip()
                stdout_clean = (result.stdout or "").strip()
                if result.returncode == 0 and _e_una_lettura(stdout_clean):
                    print(
                        f"[agent_bridge] OK tentativo {attempts}/{retries + 1} "
                        f"in {elapsed:.1f} s, output {len(stdout_clean)} char",
                        file=sys.stderr, flush=True,
                    )
                    return {
                        "text": stdout_clean,
                        "fallback_used": False,
                        "error": None,
                        "prompt_size_bytes": prompt_size,
                        "attempts": attempts,
                        "last_returncode": result.returncode,
                        "last_stderr_excerpt": last_stderr[:500],
                        "elapsed_s": round(elapsed, 1),
                        "agent_definition": con_definizione,
                    }
                # returncode 0 senza una lettura, oppure returncode != 0
                if result.returncode == 0 and stdout_clean:
                    last_error = "risposta senza le sezioni della lettura"
                    last_stderr = last_stderr or stdout_clean
                elif result.returncode == 0:
                    last_error = "output vuoto (returncode 0 ma stdout vuoto)"
                else:
                    last_error = f"returncode {result.returncode}"
                print(
                    f"[agent_bridge] tentativo {attempts}/{retries + 1} fallito "
                    f"in {elapsed:.1f} s: {last_error}. stderr "
                    f"({len(last_stderr)} char): {last_stderr[:300]}",
                    file=sys.stderr, flush=True,
                )
            except subprocess.TimeoutExpired as te:
                elapsed = time.perf_counter() - t0
                last_error = f"timeout dopo {timeout_s} s"
                last_returncode = None
                # v0.6.2: subprocess.TimeoutExpired espone stdout/stderr catturati
                # fino al kill quando capture_output=True. Senza leggerli perdiamo
                # ogni diagnostica sul failure (PDF audio7 mostrava "Stderr: .").
                def _decode(x):
                    if x is None:
                        return ""
                    if isinstance(x, bytes):
                        return x.decode("utf-8", errors="replace")
                    return x
                last_stderr = _decode(te.stderr).strip()
                partial_stdout = _decode(te.stdout).strip()
                print(
                    f"[agent_bridge] tentativo {attempts}/{retries + 1} TIMEOUT "
                    f"a {elapsed:.1f} s. stderr ({len(last_stderr)} char): "
                    f"{last_stderr[:300] or '<vuoto>'}. stdout parziale: "
                    f"{len(partial_stdout)} char",
                    file=sys.stderr, flush=True,
                )
            except Exception as e:
                last_error = f"{type(e).__name__}: {e}"
                last_returncode = None
                print(
                    f"[agent_bridge] tentativo {attempts}/{retries + 1} "
                    f"eccezione: {last_error}",
                    file=sys.stderr, flush=True,
                )

        return {
            "text": (
                f"{MESSAGGI_SISTEMA['lettura_non_generata']} "
                f"Errore: {last_error}. "
                f"Tentativi: {attempts}. Stderr: {last_stderr[:200]}. "
                "Puoi invocare manualmente l'agente con: "
                f"claude -p '...' --agent {AGENT_NAME}"
            ),
            "fallback_used": True,
            "error": last_error,
            "prompt_size_bytes": prompt_size,
            "attempts": attempts,
            "last_returncode": last_returncode,
            "last_stderr_excerpt": last_stderr[:500],
        }
    finally:
        # v0.12.5: pulizia payload temporaneo sanificato.
        shutil.rmtree(sanitized_path.parent, ignore_errors=True)
