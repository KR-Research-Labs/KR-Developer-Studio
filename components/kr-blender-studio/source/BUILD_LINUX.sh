#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p bin
g++ -std=c++20 -O2 -Wall -Wextra -Werror native/bridge.cpp -o bin/kr_bridge
python3 -B - <<'PY'
import json,pathlib,shutil
r=pathlib.Path.cwd()
b=shutil.which("blender")
if not b: raise SystemExit("Blender not found")
(r/"runtime.json").write_text(json.dumps(dict(blender=b,bridge=str(r/"bin/kr_bridge"),workspace=str(r/"test-projects"),timeout=600)))
PY
