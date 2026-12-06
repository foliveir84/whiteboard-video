# Windows PowerShell setup for whiteboard-video
$ErrorActionPreference = "Stop"

$CacheDir = Join-Path $env:USERPROFILE ".cache\whiteboard-video"
$VenvDir = Join-Path $CacheDir "venv"
$CfgDir = Join-Path $env:USERPROFILE ".config\whiteboard-video"
New-Item -ItemType Directory -Force -Path $CacheDir, $CfgDir | Out-Null

Write-Host "[1/4] Checking Python, Node.js, and FFmpeg..." -ForegroundColor Cyan
foreach ($cmd in @("python", "node", "npm", "ffmpeg")) {
    if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) {
        throw "Missing required tool '$cmd' in PATH. Please install it first."
    }
}

Write-Host "[2/4] Preparing Python virtual environment at $VenvDir..." -ForegroundColor Cyan
if (-not (Test-Path (Join-Path $VenvDir "Scripts\python.exe"))) {
    python -m venv $VenvDir
}
$VenvPy = Join-Path $VenvDir "Scripts\python.exe"
& $VenvPy -m pip install --upgrade pip -q
& $VenvPy -m pip install numpy -q

Write-Host "[3/4] Installing HyperFrames 0.9.79, headless Chrome, and Parakeet aligner..." -ForegroundColor Cyan
npx -y hyperframes@0.9.79 browser install
npx -y hyperframes@0.9.79 models install parakeet

Write-Host "[4/4] Checking Gemini API key..." -ForegroundColor Cyan
$EnvFile = Join-Path $CfgDir ".env"
if (-not $env:GEMINI_API_KEY -and -not (Test-Path $EnvFile)) {
    Write-Host "No GEMINI_API_KEY detected yet." -ForegroundColor Yellow
    Write-Host "Get a key at https://aistudio.google.com/apikey and save it:" -ForegroundColor Yellow
    Write-Host "  Set-Content -Path `"$EnvFile`" -Value `"GEMINI_API_KEY=your_api_key_here`"" -ForegroundColor White
} else {
    Write-Host "Setup complete! whiteboard-video is ready." -ForegroundColor Green
}
