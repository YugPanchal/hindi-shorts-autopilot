param(
  [string]$RepoName = "hindi-shorts-autopilot",
  [switch]$Private = $false
)
$ErrorActionPreference = 'Stop'

if (-not (Get-Command gh -ErrorAction SilentlyContinue)) {
  throw "GitHub CLI (gh) not found. Install from https://cli.github.com"
}

gh auth status | Out-Null
if ($LASTEXITCODE -ne 0) {
  Write-Host "Logging into GitHub CLI..."
  gh auth login --web --git-protocol https
}

if (-not (Test-Path ".git")) {
  git init -b main
  git add -A
  git commit -m "Initial Hindi Shorts Autopilot setup"
}

$visFlag = if ($Private) { "--private" } else { "--public" }
$owner = (gh api user --jq ".login").Trim()
$fullRepo = "$owner/$RepoName"

$exists = $true
try { gh repo view $fullRepo | Out-Null } catch { $exists = $false }
if (-not $exists) {
  gh repo create $RepoName $visFlag --source . --remote origin --push
} else {
  if (-not (git remote get-url origin 2>$null)) {
    git remote add origin "https://github.com/$fullRepo.git"
  }
  git push -u origin main
}

Write-Host "Enabling GitHub Pages from main /docs..."
try {
  gh api -X POST "repos/$fullRepo/pages" -f source[branch]=main -f source[path]="/docs" | Out-Null
} catch {
  gh api -X PUT "repos/$fullRepo/pages" -f source[branch]=main -f source[path]="/docs" | Out-Null
}

Write-Host ""
Write-Host "=== DEPLOYED TO GITHUB ==="
Write-Host "Repo URL : https://github.com/$fullRepo"
Write-Host "Phone PWA: https://$owner.github.io/$RepoName/"
Write-Host ""
Write-Host "Next 1-time secrets (Settings -> Secrets and variables -> Actions):"
Write-Host "  1. GEMINI_API_KEY      (free at https://aistudio.google.com)"
Write-Host "  2. YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN  (run: python scripts/setup_youtube_token.py)"
