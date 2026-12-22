# Reel Bench

A small Windows desktop app for making short videos (Reels, Shorts, TikTok) with Claude Code.
It runs a local server on `127.0.0.1` and opens a window in Edge or Chrome. It renders the quick animation
styles itself, and opens Claude Code for the bigger styles, the idea generator and the weekly planner.

**It uses the Claude account signed in on the PC it runs on.** The app has no API key inside. It calls
the `claude` command, so all usage goes to whoever ran `claude` → `/login` on that computer.

## Setup (instructions for Claude Code)

If you are Claude Code setting this up for someone, do these steps on their Windows PC:

1. **Python 3.11+** (3.13 recommended). Check with `python --version`. Then install the time-zone data
   the weekly planner needs: `python -m pip install tzdata`.
2. **Claude Code** must be installed, and the user must be signed in with **their own** account:
   run `claude` in a terminal and type `/login`.
3. **Node.js** (LTS) for the render scripts: `winget install OpenJS.NodeJS.LTS`.
4. **Clone this repo** into the user's home folder:
   `git clone <this repo's URL> "$HOME\ReelBench"`
5. **Install the animation skills.** The quick styles come from a public skills repo that must sit in
   the home folder:
   `git clone https://github.com/artemnovitckii/claude-animation-skills "$HOME\claude-animation-skills"`
   Then follow that repo's README (its `install.sh` / docs) to install its dependencies.
6. **Make a desktop shortcut** that runs
   `pythonw.exe "%USERPROFILE%\ReelBench\ReelBench.pyw"` with "Start in" set to `%USERPROFILE%\ReelBench`
   and the icon `icon.ico`. Or just double-click `ReelBench.pyw`.

## What shows up

The app only lists styles whose skills it finds on the PC:

- `~/claude-animation-skills/skills/<name>/build.py`: quick styles (graph, map route, exploded view,
  low-poly, block build, flat space and others).
- `~/.claude/skills/<name>/SKILL.md`: the longer styles (stick-figure, short-story, documentary,
  motivation and others). These are separate Claude Code skills and are **not** in this repo; a style
  whose skill is missing is simply hidden.
- `~/claude-video-skills/finish/tools/finish.py`: the optional finishing pass after a render.

## Your data

These are created on first run and stay on your PC (they are in `.gitignore`):
`settings.json` (output folder, saved ideas), `channels.json` (your channels), `app.log`, `.window/`
(the app window's browser profile). Videos go to `~/Videos/Reel Bench` by default.
