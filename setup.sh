#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

check_python() {
  local cmd="$1"
  command -v "$cmd" >/dev/null 2>&1 || return 1
  "$cmd" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' >/dev/null 2>&1
}

PY_CMD=""
if check_python python; then
  PY_CMD="python"
elif check_python python3; then
  PY_CMD="python3"
fi

if [[ -z "$PY_CMD" ]]; then
  echo "[!] Python 3.10+ not found. Attempting installation..."
  OS="$(uname -s)"
  if [[ "$OS" == "Darwin" ]]; then
    if command -v brew >/dev/null 2>&1; then
      brew install python@3.12
    else
      echo "[ERROR] Homebrew not found. Install Python 3.10+ from https://www.python.org/downloads/ or install Homebrew first."
      exit 1
    fi
  elif [[ "$OS" == "Linux" ]]; then
    if command -v apt-get >/dev/null 2>&1; then
      sudo apt-get update && sudo apt-get install -y python3 python-is-python3
    elif command -v dnf >/dev/null 2>&1; then
      sudo dnf install -y python3
    elif command -v pacman >/dev/null 2>&1; then
      sudo pacman -Sy --noconfirm python
    elif command -v zypper >/dev/null 2>&1; then
      sudo zypper install -y python3
    elif command -v apk >/dev/null 2>&1; then
      sudo apk add --no-cache python3
    else
      echo "[ERROR] Unsupported package manager. Please install Python 3.10+ manually."
      exit 1
    fi
  else
    echo "[ERROR] Unsupported OS '$OS'. Install Python 3.10+ manually from https://www.python.org/downloads/."
    exit 1
  fi

  if check_python python; then
    PY_CMD="python"
  elif check_python python3; then
    PY_CMD="python3"
  else
    echo "[ERROR] Python 3.10+ still not detected after install. Restart your shell or check PATH."
    exit 1
  fi
fi

PY_VER="$("$PY_CMD" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")')"
echo "[OK] Python $PY_VER found ($PY_CMD)."

if ! check_python python; then
  echo "[WARN] 'python' command is not mapped to Python 3.10+ (only '$PY_CMD' was found)."
  echo "       Antigravity hooks run 'python ../engine/gm.py'; symlink or install python-is-python3 so 'python' works."
fi

"$PY_CMD" -m py_compile engine/gm.py

# Bootstrap blank local override files from templates if missing
if [[ ! -f "generic-character.md" && -f "templates/overrides/generic-character.md" ]]; then
  cp "templates/overrides/generic-character.md" "generic-character.md"
fi
if [[ ! -f "generic-world.md" && -f "templates/overrides/generic-world.md" ]]; then
  cp "templates/overrides/generic-world.md" "generic-world.md"
fi
if [[ ! -f "seed-overrides.json" && -f "templates/overrides/seed-overrides.json" ]]; then
  cp "templates/overrides/seed-overrides.json" "seed-overrides.json"
fi

echo "[OK] GM Engine ready."
echo ""
"$PY_CMD" engine/gm.py guide
