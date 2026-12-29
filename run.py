"""Setup + execução do snippet stripe-checkout-sandbox em um único comando.

Cria o virtualenv (``.venv``) se ainda não existir, instala as dependências
listadas em ``requirements.txt`` e executa ``checkout_session.py`` usando o
interpretador Python do próprio venv.

Requer ``STRIPE_SECRET_KEY`` no ambiente (veja ``.env.example``).

Uso::

    python run.py
    python run.py -v
"""

from __future__ import annotations

import argparse
import os
import subprocess  # nosec B404 - bootstrap local cria .venv e roda o alvo
import sys
from pathlib import Path

VENV_DIR = Path(".venv")
REQUIREMENTS = Path("requirements.txt")
TARGET_SCRIPT = Path(__file__).resolve().parent / "checkout_session.py"


def _venv_python(venv_dir: Path) -> Path:
    """Retorna o caminho do interpretador Python dentro do venv."""
    if os.name == "nt":
        return venv_dir / "Scripts" / "python.exe"
    return venv_dir / "bin" / "python"


def _ensure_venv(verbose: bool = False) -> Path:
    """Cria o virtualenv se ainda não existir."""
    if VENV_DIR.exists():
        if verbose:
            print(f"[setup] venv já existe em {VENV_DIR}/")
        return VENV_DIR

    if verbose:
        print(f"[setup] criando venv em {VENV_DIR}/ ...")
    subprocess.check_call([sys.executable, "-m", "venv", str(VENV_DIR)])  # nosec B603 - args fixos
    return VENV_DIR


def _install_requirements(py: Path, verbose: bool = False) -> None:
    """Instala ``requirements.txt`` no interpretador do venv."""
    if not REQUIREMENTS.exists():
        if verbose:
            print(f"[setup] aviso: {REQUIREMENTS} não encontrado, pulando pip install")
        return

    if verbose:
        print(f"[setup] instalando dependências de {REQUIREMENTS} ...")

    cmd = [str(py), "-m", "pip", "install", "-q", "-r", str(REQUIREMENTS)]
    subprocess.check_call(cmd)  # nosec B603 - args fixos do bootstrap


def _run_target(py: Path) -> int:
    """Executa ``checkout_session.py`` usando o interpretador do venv."""
    if not TARGET_SCRIPT.exists():
        raise FileNotFoundError(f"{TARGET_SCRIPT} não encontrado no diretório atual")

    print(f"[run] executando {TARGET_SCRIPT.name} ...\n")
    return subprocess.call([str(py), str(TARGET_SCRIPT)])  # nosec B603 - args fixos


def main() -> int:
    """Orquestra o fluxo: garantir venv -> instalar deps -> executar snippet."""
    parser = argparse.ArgumentParser(
        description="Cria venv, instala requirements e roda checkout_session.py."
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Mostra o progresso de cada etapa do setup.",
    )
    args = parser.parse_args()

    venv_dir = _ensure_venv(verbose=args.verbose)
    py = _venv_python(venv_dir)

    if not py.exists():
        raise RuntimeError(f"interpretador do venv não encontrado em {py}")

    _install_requirements(py, verbose=args.verbose)
    return _run_target(py)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except subprocess.CalledProcessError as e:
        sys.exit(f"[erro] comando falhou com código {e.returncode}")
    except Exception as e:  # noqa: BLE001 (handler top-level do CLI)
        sys.exit(f"[erro] {e}")
