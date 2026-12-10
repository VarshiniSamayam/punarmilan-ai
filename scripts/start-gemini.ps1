param([ValidateRange(1,65535)][int]$Port = 8011, [switch]$CheckOnly, [string]$Model)

$ErrorActionPreference = 'Stop'
$project = Split-Path -Parent $PSScriptRoot
$python = Join-Path $project '.venv/Scripts/python.exe'
if (!(Test-Path -LiteralPath $python)) { throw 'Install local dependencies using the README first.' }

$previousModel = $env:GEMINI_MODEL
if ($Model) { $env:GEMINI_MODEL = $Model }
Push-Location $project
try {
    if (!$env:GEMINI_API_KEY) {
        $secureKey = Read-Host 'Paste your Google AI Studio API key' -AsSecureString
        $env:GEMINI_API_KEY = [System.Net.NetworkCredential]::new('', $secureKey).Password.Trim()
        $enteredHere = $true
    }
    if (!$env:GEMINI_API_KEY) { throw 'A Gemini API key is required.' }
    & $python -m backend.check_gemini
    $checkResult = $LASTEXITCODE
    if ($CheckOnly) { exit $checkResult }
    if ($checkResult -ne 0) {
        Write-Warning 'The Gemini check failed. The app will still open. Milo will use guided prompts and photo clues can be entered manually when Gemini is unavailable.'
    }
    Write-Host "Starting the local app at http://127.0.0.1:$Port"
    & $python -m uvicorn backend.main:app --host 127.0.0.1 --port $Port
} finally {
    if ($enteredHere) { Remove-Item Env:GEMINI_API_KEY -ErrorAction SilentlyContinue }
    if ($Model) { $env:GEMINI_MODEL = $previousModel }
    Pop-Location
}
