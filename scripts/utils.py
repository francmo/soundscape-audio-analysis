"""Utility generiche."""
import os
import shutil
import subprocess
from pathlib import Path


def check_binary(name: str) -> bool:
    """Ritorna True se il binario `name` è nel PATH."""
    return shutil.which(name) is not None


def require_binaries(names: list[str]) -> list[str]:
    """Ritorna la lista di binari mancanti dal PATH."""
    return [n for n in names if not check_binary(n)]


def format_duration(seconds: float) -> str:
    """Formatta 4010.4 come 1:06:50."""
    import datetime
    return str(datetime.timedelta(seconds=int(seconds)))


def durata_totale(seconds: float) -> str:
    """Durata di un corpus in secondi, minuti o ore, arrotondata al secondo.

    v0.22.0 (revisione di Astra sulla 0.22.0, rilievo N12-c, e passata di
    Argon, rilievo A09). Una funzione sola per la copertina del PDF e il
    prompt di sintesi; sotto il minuto i secondi, 59,6 s diventa 1 min."""
    secondi = int(round(float(seconds)))
    if secondi < 60:
        return f"{secondi} s"
    m = secondi // 60
    h = m // 60
    if h:
        return f"{h}h {m % 60}min"
    return f"{m} min"


def safe_filename(s: str) -> str:
    """Versione sicura per filesystem."""
    keep = [c if (c.isalnum() or c in "_-. ") else "_" for c in s]
    return "".join(keep).strip().replace(" ", "_")


def run_cmd(cmd: list[str], timeout: int | None = None, input_text: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=timeout,
        input=input_text,
    )


def ensure_dir(path: Path) -> Path:
    Path(path).mkdir(parents=True, exist_ok=True)
    return Path(path)


def scarica_file(url: str, destinazione: Path, byte_attesi: int | None = None) -> None:
    """Scarica `url` in `destinazione` con urllib (v0.22.1).

    Il file prende il suo nome solo a scaricamento finito e con la dimensione
    attesa, così un'interruzione non lascia un modello troncato che le analisi
    successive prenderebbero per buono.
    """
    import urllib.request
    destinazione.parent.mkdir(parents=True, exist_ok=True)
    parziale = destinazione.with_name(f"{destinazione.name}.{os.getpid()}.part")
    try:
        urllib.request.urlretrieve(url, str(parziale))
        letti = parziale.stat().st_size
        if byte_attesi is not None and letti != byte_attesi:
            raise OSError(f"{destinazione.name}, scaricati {letti} byte su {byte_attesi}")
        parziale.replace(destinazione)
    finally:
        parziale.unlink(missing_ok=True)


def autore_report() -> str:
    """Firma dei report PDF, dalla prima riga di `author.txt` (v0.22.1).

    Fino alla 0.22.0 il nome dell'autore del toolkit era scritto nel codice e
    firmava anche i report di chi lo installava.
    """
    from . import config
    try:
        righe = config.AUTHOR_FILE.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return ""
    return righe[0].strip() if righe else ""
