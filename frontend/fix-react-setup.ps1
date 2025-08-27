# Stop on any error
$ErrorActionPreference = "Stop"

param(
  [string]$ProjectDir = "C:\LiverSWEApp\frontend"
)

Write-Host "➡ Setting up React/Vite in $ProjectDir" -ForegroundColor Cyan
Set-Location $ProjectDir

# 0) Ensure package.json exists
if (-not (Test-Path ".\package.json")) {
  Write-Host "package.json not found — running 'npm init -y'..." -ForegroundColor Yellow
  npm init -y
}

# 1) Install runtime deps (react, react-dom)
Write-Host "Installing react + react-dom..." -ForegroundColor Cyan
npm i react react-dom

# 2) Install dev deps (vite + @vitejs/plugin-react)
Write-Host "Installing vite and @vitejs/plugin-react..." -ForegroundColor Cyan
npm i -D vite @vitejs/plugin-react

# 3) Create/replace vite.config.js (use single-quoted here-string)
Write-Host "Writing vite.config.js..." -ForegroundColor Cyan
$viteConfig = @'
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
});
'@
Set-Content -Path ".\vite.config.js" -Value $viteConfig -Encoding UTF8

# 4) Ensure package.json has the right scripts
Write-Host "Updating package.json scripts..." -ForegroundColor Cyan
$pkg = Get-Content ".\package.json" -Raw | ConvertFrom-Json
if (-not $pkg.scripts) {
  $pkg | Add-Member -MemberType NoteProperty -Name scripts -Value ([pscustomobject]@{})
}
$pkg.scripts.dev     = "vite"
$pkg.scripts.build   = "vite build"
$pkg.scripts.preview = "vite preview"
$pkg | ConvertTo-Json -Depth 100 | Set-Content ".\package.json" -Encoding UTF8

Write-Host "`n✅ Done." -ForegroundColor Green
Write-Host "Next:"
Write-Host "  1) npm run dev"
Write-Host "  2) Open http://localhost:5177/"
