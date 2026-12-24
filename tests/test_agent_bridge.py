"""Invocazione dell'agente compositivo (v0.22.1).

Un `claude` finto nel PATH riproduce le regole della riga di comando di Claude
Code 2.1.358 che contano qui: `--agents` vuole un JSON o un file, `--agent`
vuole un nome che esiste, e un file fuori dalla cartella di lavoro si legge
solo se la sua cartella arriva con `--add-dir`.
"""
import json
import os
import stat
import sys
from pathlib import Path

import pytest

from scripts import agent_bridge as ab

LETTURA = "## Lettura drammaturgica\n\nUn minuto costruito come un'attesa."

CLAUDE_FINTO = '''#!{python}
import json, os, re, sys
from pathlib import Path
base = Path(os.environ["CLAUDE_FINTO_DIR"])
arg = sys.argv[1:]
def valore(nome):
    return arg[arg.index(nome) + 1] if nome in arg else None
payload = re.search(r"`(/[^`]+[.]json)`", valore("-p")).group(1)
with open(base / "chiamate.jsonl", "a", encoding="utf-8") as f:
    f.write(json.dumps({{"arg": arg, "stdin": sys.stdin.read(), "payload": payload,
                        "contenuto": Path(payload).read_text(encoding="utf-8")}}) + "\\n")
if "--agents" in arg:
    sys.exit("Error: --agents file not found: " + valore("--agents"))
modo = os.environ.get("CLAUDE_FINTO_MODO", "")
if "--agent" in arg and modo == "senza-definizione":
    sys.exit("--agent '" + valore("--agent") + "' not found. Available agents: claude")
if modo == "errore":
    sys.exit("API Error")
if valore("--add-dir") != str(Path(payload).parent) or modo == "avviso":
    print("Non riesco a leggere il file.")
    sys.exit(0)
print({lettura!r})
'''


@pytest.fixture
def claude_finto(tmp_path, monkeypatch):
    cartella = tmp_path / "bin"
    cartella.mkdir()
    eseguibile = cartella / "claude"
    eseguibile.write_text(
        CLAUDE_FINTO.format(python=sys.executable, lettura=LETTURA), encoding="utf-8")
    eseguibile.chmod(eseguibile.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setenv("PATH", f"{cartella}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("CLAUDE_FINTO_DIR", str(tmp_path))
    monkeypatch.delenv("CLAUDE_FINTO_MODO", raising=False)

    def chiamate():
        f = tmp_path / "chiamate.jsonl"
        if not f.exists():
            return []
        return [json.loads(r) for r in f.read_text(encoding="utf-8").splitlines()]
    return chiamate


@pytest.fixture
def payload(tmp_path):
    p = tmp_path / "x_agent_payload.json"
    p.write_text(json.dumps({"file": {"name": "x.wav"}}), encoding="utf-8")
    return p


def test_la_lettura_arriva_con_l_agente_scelto_per_nome(claude_finto, payload):
    esito = ab.invoke_composer_analyst(payload)
    assert esito["text"] == LETTURA
    assert esito["fallback_used"] is False and esito["attempts"] == 1
    assert esito["agent_definition"] is True
    (chiamata,) = claude_finto()
    arg = chiamata["arg"]
    assert arg[arg.index("--agent") + 1] == ab.AGENT_NAME
    assert arg[arg.index("--tools") + 1] == "Read,Grep,Glob"
    assert chiamata["stdin"] == ""


def test_la_cartella_aperta_a_claude_tiene_il_solo_payload_mascherato(claude_finto, payload):
    ab.invoke_composer_analyst(payload)
    (chiamata,) = claude_finto()
    aperta = Path(chiamata["arg"][chiamata["arg"].index("--add-dir") + 1])
    assert aperta != payload.parent
    assert "x.wav" not in chiamata["contenuto"]
    assert not aperta.exists(), "la cartella temporanea resta sul disco"


def test_senza_definizione_dell_agente_parte_il_solo_prompt(claude_finto, payload, monkeypatch):
    monkeypatch.setenv("CLAUDE_FINTO_MODO", "senza-definizione")
    esito = ab.invoke_composer_analyst(payload, retries=0)
    assert esito["text"] == LETTURA and esito["fallback_used"] is False
    assert esito["agent_definition"] is False
    assert ["--agent" in c["arg"] for c in claude_finto()] == [True, False]


@pytest.mark.parametrize("modo,errore", [
    ("errore", "returncode 1"),
    ("avviso", "risposta senza i titoli della lettura"),
])
def test_un_fallimento_resta_un_fallimento(claude_finto, payload, monkeypatch, modo, errore):
    monkeypatch.setenv("CLAUDE_FINTO_MODO", modo)
    esito = ab.invoke_composer_analyst(payload, retries=1)
    assert esito["fallback_used"] is True and esito["error"] == errore
    assert esito["attempts"] == 2 and len(claude_finto()) == 2
