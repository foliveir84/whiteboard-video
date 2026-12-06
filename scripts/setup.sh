#!/usr/bin/env bash
set -euo pipefail

CACHE_DIR="${HOME}/.cache/whiteboard-video"
VENV_DIR="${CACHE_DIR}/venv"
CFG_DIR="${HOME}/.config/whiteboard-video"
mkdir -p "${CACHE_DIR}" "${CFG_DIR}"

echo "[1/4] Checking Python, Node.js, and FFmpeg..."
for cmd in python3 node npm ffmpeg; do
  command -v "${cmd}" >/dev/null 2>&1 || { echo "error: missing '${cmd}' in PATH"; exit 1; }
done

echo "[2/4] Preparing Python virtual environment at ${VENV_DIR}..."
if [ ! -x "${VENV_DIR}/bin/python" ]; then
  python3 -m venv "${VENV_DIR}"
fi
"${VENV_DIR}/bin/python" -m pip install --upgrade pip -q
"${VENV_DIR}/bin/python" -m pip install numpy -q

echo "[3/4] Installing HyperFrames 0.9.79, headless Chrome, and Parakeet aligner..."
npx -y hyperframes@0.9.79 browser install
npx -y hyperframes@0.9.79 models install parakeet

echo "[4/4] Checking Gemini API key..."
ENV_FILE="${CFG_DIR}/.env"
if [ -z "${GEMINI_API_KEY:-}" ] && [ ! -f "${ENV_FILE}" ]; then
  echo "No GEMINI_API_KEY found yet."
  echo "Get one at https://aistudio.google.com/apikey and save it:"
  echo "  echo 'GEMINI_API_KEY=your_api_key_here' >> '${ENV_FILE}'"
else
  echo "Setup complete! whiteboard-video is ready."
fi
