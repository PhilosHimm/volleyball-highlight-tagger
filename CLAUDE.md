# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Local Windows tool that turns full volleyball game videos into per-player highlight clips. See README.md for the user's view and first-time setup.

## Privacy

Videos, tags, player names, screenshots and trained models must never be committed. `.gitignore` is an allowlist: everything is ignored unless listed, so **a new file outside the listed patterns is silently untracked** until you add a `!` line. Don't put real player names in code, comments or commits. `tools/suggest2/truth.py` and `look_out.py` are ignored on purpose.

## Commands

There is no build, linter or test suite. Everything runs with the Python environment of a sibling checkout, `fast-volleyball-tracking-inference/` (pinned commit in README.md), which also supplies the ball and player models.

```powershell
$py = "fast-volleyball-tracking-inference\.venv\Scripts\python.exe"
& $py tagger\prepare.py VIDEO [VIDEO ...] [--redo]   # what "1 - Drop videos here.bat" runs
& $py tagger\server.py [--no-browser]                # http://127.0.0.1:8765, or set TAGGER_PORT
& $py tagger\samples.py [--per-video 30] [SESSION ...]   # pick screenshots for "Label players"
```

Without Windows, the videos or the models:

- `server.py` and `page.html` need only the standard library, so they run on Linux. To try a change, copy `tagger/` to a scratch folder, add `sessions/Demo/state.json` next to it (shape below) and start the server with `--no-browser`. Exports also need `ffmpeg`; the "open folder" button (`os.startfile`) is Windows only.
- `prepare.py` imports `msvcrt` and the sibling checkout at load time, so it can't be imported. Neither can most of `tools/suggest2/`, which imports `frame_times` from it. Use `python -m py_compile` there and say that it was not run.

## Architecture

`prepare.py` (video to session) → `server.py` + `page.html` (tag and export) → optionally `tools/suggest2/` (suggest tags). They share only files in the project root, all untracked:

| Path | Contents |
| --- | --- |
| `sessions/<name>/state.json` | `rev`, `source`, `duration`, `rallies`; the source of truth for tags |
| `sessions/<name>/proxy.mp4`, `ball.csv` | 720p copy for the browser; ball per frame **in 1920x1080 coordinates** |
| `sessions/<name>/suggest.json` | suggestions, `{rally id: {action, players}}`, kept apart from tags |
| `sessions/<name>/clips/`, `exported.json` | cache of cut clips; list of files the last export wrote |
| `players.json` | one roster `[{id, name}]` for all videos |
| `samples/` | labelled screenshots (`samples.json`, `labels.json`, `img/`) and trained `heads.pkl`, `netplay.pkl` |
| `highlights/<name>/<player>/` | exported clips, reel and clip times; `_Single clips/` holds one-off exports |

A rally is `{id, start, end, kind: auto|maybe|manual, status, tags: [{player, action}]}`, with times in seconds of the proxy. Statuses are `todo`, `tagged`, `skipped` (real rally, no highlight) and `notrally`. `state.json` may also hold `offset` (seconds) and `original` for a source that was trimmed from a longer recording. No code writes these, but the server and page read them, so shown times must go through `original_span` / `orig`.

### Rules to keep

- **Saving:** the page sends its `rev`; a mismatch returns 409 so a stale tab can't overwrite newer tags. Any server code that edits `state.json` must hold `LOCK`, raise `rev` and use `write_json` (atomic).
- **Players:** the page never saves players through the state endpoint. `state.json`'s own `players` list is legacy; `merge_players` moves it to `players.json` at startup.
- **Exports:** cut from the original video at 1080p, not the proxy. Only delete files listed in `exported.json`, and leave players who weren't chosen alone. One export runs at a time, tracked in `JOB`.
- **Local only:** keep the bind to 127.0.0.1, the `Host` check and the JSON-only POST check; together they stop other websites from using the server.
- **`media.convert`** tries GPU, then GPU filter with x264, then software. Keep the software path working.
- **Duplicated logic:** time rounding and clip start exist in both `server.py` (`original_span`, `export`) and `page.html` (`orig`, `clipStart`). Change both.
- `page.html` is one file of plain JavaScript with no dependencies. Player keys (`PK`), suggestion keys (`SK`), action keys (`ACTS`) and the shortcut map in the `keydown` handler must not collide.

### tools/suggest2

Guesses the last thing "our" side did (kill, block or ace) and who did it. Scripts import each other by bare name and use relative paths, so **run them from `tools/suggest2/`**. The project root is hardcoded as `D:/volleyball`.

- Shared modules: `ball` (file access), `flights` and `depth` (split the ball path into flights, estimate distance), `look` and `players` (appearance features and the player classifier), `top` (head-and-shirt classifier), `kb` (kill/block/neither classifier), `guess` (`decide` finds the moment and action, `who` the player).
- Importing `players`, directly or through `guess` or `top`, trains on all labelled screenshots' features at import, so it is slow and needs `samples/`.
- Player model: `cache.py` (needs `truth.py`) → `train.py` → `heads.pkl`.
- Kill/block model: `kb_cache.py` → `kb_feat.py`, and `kb_fresh.py` → `kb_feat2.py` → `kb_train.py` → `netplay.pkl` and `checked.json`. These read `out/*.json` from an earlier `suggest_all.py` run, which itself loads `netplay.pkl`.
- Use: `suggest_all.py "Game 1" ...` writes `out/<game>.json`; `publish.py <sessions folder>` previews, and `--write` creates `suggest.json`. Neither may touch tags or rallies.
- **`exp.py` is not disposable:** `train.py` and `final.py` `exec` slices of its source, split on literal strings such as `print('plus` and `def old(d):`. Likewise `kb_test2.py` slices `kb_test.py`.
- Labels in `kb_labels.py` match clips by position, in the seeded shuffle order of `kb_cache.py` and `kb_fresh.py`. Changing the selection or seed there silently misaligns them.
- The remaining scripts are one-off experiments and viewers, and some are out of date.

Three pixel spaces meet here: `ball.csv` is 1920x1080, video frames are 1280x720 (hence `/1.5`), and flight and `decide` positions are percentages of the picture (hence `*12.8` and `*7.2`).

### tools/highlight

In progress: finds where the point ends. `vv_convert.py` turns VolleyVision's YOLOv8 weights into OpenVINO without unpickling untrusted code. VolleyVision is AGPL-3.0, so don't copy its code or weights into this repository.
