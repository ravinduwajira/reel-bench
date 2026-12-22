# Reel Bench installer: puts the skills where Reel Bench and Claude Code look for them.
# Run from the repo folder:  powershell -ExecutionPolicy Bypass -File .\install.ps1
# Safe to run again; it updates the skills and keeps the sound library.

$ErrorActionPreference = 'Stop'
$repo   = $PSScriptRoot
$home_  = $env:USERPROFILE
$video  = Join-Path $home_ 'claude-video-skills'
$anim   = Join-Path $home_ 'claude-animation-skills'
$claude = Join-Path $home_ '.claude\skills'
New-Item -ItemType Directory -Force $video, $claude, (Join-Path $video 'stories') | Out-Null

function Link-Skill($name, $target) {
    $link = Join-Path $claude $name
    if (Test-Path $link) {
        $item = Get-Item $link -Force
        if ($item.LinkType) { $item.Delete() } else { Write-Host "  skip $name (a real folder is already there)"; return }
    }
    New-Item -ItemType Junction -Path $link -Target $target | Out-Null
    Write-Host "  linked /$name"
}

function Clone($url, $dest) {
    if (Test-Path (Join-Path $dest '.git')) { git -C $dest pull --ff-only --quiet }
    else { git clone --quiet $url $dest }
}

Write-Host 'Animation skills (artemnovitckii/claude-animation-skills, MIT)'
Clone 'https://github.com/artemnovitckii/claude-animation-skills' $anim
# Reel Bench ships an improved stick-figure: copy it over the upstream one.
Copy-Item -Recurse -Force (Join-Path $repo 'skills\stick-figure\*') (Join-Path $anim 'skills\stick-figure')
foreach ($s in Get-ChildItem (Join-Path $anim 'skills') -Directory) {
    if (Test-Path (Join-Path $s.FullName 'SKILL.md')) { Link-Skill $s.Name $s.FullName }
}

Write-Host 'Reel Bench skills'
foreach ($s in 'documentary', 'finish', 'motivation', 'short-story', 'sinhala', 'upload') {
    $dest = Join-Path $video $s
    New-Item -ItemType Directory -Force $dest | Out-Null
    Copy-Item -Recurse -Force (Join-Path $repo "skills\$s\*") $dest
    Link-Skill $s $dest
}

Write-Host 'Story skills from their own repos'
Clone 'https://github.com/fahniazz/claude-shorts-skills.git' (Join-Path $video 'stories\claude-shorts-skills')
foreach ($s in Get-ChildItem (Join-Path $video 'stories\claude-shorts-skills\skills') -Directory) { Link-Skill $s.Name $s.FullName }
Clone 'https://github.com/zakariaf/cinecode.git' (Join-Path $video 'stories\cinecode')

Write-Host ''
Write-Host 'Done. Still to install from their official sources (see README):'
Write-Host '  explainroo, hyperframes (incl. style-sampling), remotion skills, manim skills.'
