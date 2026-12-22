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
5. **Install the skills:** from the repo folder run
   `powershell -ExecutionPolicy Bypass -File .\install.ps1`.
   It clones the public animation skills (`artemnovitckii/claude-animation-skills`) into `~\claude-animation-skills`
   with this repo's improved `stick-figure` on top, copies this repo's `skills\` (documentary, finish,
   motivation, short-story, sinhala, upload) into `~\claude-video-skills\`, clones the story skills
   (`fahniazz/claude-shorts-skills`, `zakariaf/cinecode`), and links them all into `~\.claude\skills\`.
   Then read each skill's SKILL.md / README and install the tools it needs (Node packages, Python packages, ffmpeg).
6. **Install the remaining skills from their official sources** (they are other people's projects, so they
   are not copied here). Put them where Reel Bench and the skills expect them, then link each skill folder
   into `~\.claude\skills\`:
   - explainroo (`vincentsch/explainroo`): `~\claude-video-skills\explainroo\explainroo`
   - HyperFrames skills incl. `style-sampling` (`heygen-com/hyperframes`): `~\claude-video-skills\hyperframes\<skill>`
   - Remotion skills incl. `remotion-create` (`remotion-dev`): `~\claude-video-skills\remotion\<skill>`
   - Manim skills incl. `manim-composer`: `~\claude-video-skills\manim\<skill>`
7. **Make a desktop shortcut** that runs
   `pythonw.exe "%USERPROFILE%\ReelBench\ReelBench.pyw"` with "Start in" set to `%USERPROFILE%\ReelBench`
   and the icon `icon.ico`. Or just double-click `ReelBench.pyw`.

## What shows up

The app only lists styles whose skills it finds on the PC:

- `~/claude-animation-skills/skills/<name>/build.py`: quick styles (graph, map route, exploded view,
  low-poly, block build, flat space and others).
- `~/.claude/skills/<name>/SKILL.md`: the longer styles (stick-figure, short-story, documentary,
  motivation and others). A style whose skill is missing is simply hidden.
- `~/claude-video-skills/finish/tools/finish.py`: the finishing pass after a render.

The sound library (`~/claude-video-skills/library/`) is not in the repo: `/finish` fills it on demand with
CC0 sounds (`audio.py find`) and composes music by code, keeping a licence record for every file.

`skills/stick-figure` is a modified version of the MIT-licensed skill by Artem Novitckii (see its `LICENSE-upstream`).

## Your data

These are created on first run and stay on your PC (they are in `.gitignore`):
`settings.json` (output folder, saved ideas), `channels.json` (your channels), `app.log`, `.window/`
(the app window's browser profile). Videos go to `~/Videos/Reel Bench` by default.
