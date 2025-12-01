# Create a unified diff patch of uncommitted changes
# Requires Git to be installed and run from the repo root.
# Usage: Open PowerShell, cd to repo root and run: .\create_patch.ps1

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Error "Git is not installed or not on PATH. Install Git first: https://git-scm.com/download/win"
    exit 1
}

# Save staged+unstaged diff to changes.patch
git diff > changes.patch
if ($LASTEXITCODE -eq 0) {
    Write-Host "Patch written to changes.patch"
} else {
    Write-Error "Failed to create patch"
}
