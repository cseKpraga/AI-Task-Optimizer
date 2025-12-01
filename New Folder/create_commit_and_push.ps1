# Run this script from the repository root after installing Git for Windows
# Usage: Open PowerShell, cd to the repo root and run: .\create_commit_and_push.ps1

# Optional: set your identity if not already configured
if (-not (git config user.name)) {
    git config --global user.name "Your Name"
}
if (-not (git config user.email)) {
    git config --global user.email "you@example.com"
}

# Stage all changes and commit if there are changes
git add -A
if (git status --porcelain) {
    git commit -m "chore: finalize project changes"
    git push origin HEAD
    Write-Host "Committed and pushed to origin"
} else {
    Write-Host "No changes to commit"
}
