# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Local Windows tool that turns full volleyball game videos into per-player highlight clips. Each rally is cut down to the seconds around the end of the point. See README.md for the user's view and first-time setup, and PRODUCT.md for who it is for and what to put first.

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
- `prepare.py` imports `msvcrt` and the sibling checkout at load time, so it can't be imported. Neither can `tools/highlight/touch.py` (so `highlights.py find` and `make` fail too) or most of `tools/suggest2/`, which import `frame_times` from it. Use `python -m py_compile` there and say that it was not run.

## Architecture

`prepare.py` (video to session, running `tools/highlight/highlights.py make` as its last step) → `server.py` + `page.html` (tag and export) → optionally `tools/suggest2/` (suggest tags). `prepare.py` works on `state.new.json` and renames it to `state.json` last, so the page never lists a video that is still being cut. They share only files in the project root, all untracked:

| Path | Contents |
| --- | --- |
| `sessions/<name>/state.json` | `rev`, `source`, `duration`, `rallies`; the source of truth for tags |
| `sessions/<name>/proxy.mp4`, `ball.csv` | 720p copy for the browser; ball per frame **in 1920x1080 coordinates** |
| `sessions/<name>/highlights.json` | what the highlight finder chose, `{rally id: [start, end, point over, how sure]}`; the server doesn't read it |
| `sessions/<name>/suggest.json` | suggestions, `{rally id: {action, players}}`, kept apart from tags |
| `sessions/<name>/thumb.jpg` | picture for the home screen, made by the server on first use |
| `sessions/<name>/clips/`, `exported.json` | cache of cut clips; list of files the last export wrote |
| `sessions/<name>/new/`, `old/` | an export being made; the previous one while it is swapped. Both are gone when an export ends |
| `state.bak`, `players.bak` | the version before the last save, used by `repair` at startup; `.damaged` is the file it replaced |
| `players.json` | one roster `[{id, name}]` for all videos |
| `samples/` | labelled screenshots (`samples.json`, `labels.json`, `img/`) and trained `heads.pkl`, `netplay.pkl` |
| `highlights/<name>/<player>/` | exported clips, reel and clip times; `_Single clips/` holds one-off exports |

A rally is `{id, start, end, full, kind: auto|maybe|manual, status, tags: [{player, action}]}`, with times in seconds of the proxy. `start`/`end` are the **highlight**; optional `full: [start, end]` is the whole rally around it, missing on rallies that were added by hand or never cut. The page says "highlight" where the code says "rally". Statuses are `todo`, `tagged`, `skipped` (real highlight, but not for these players) and `notrally`. `state.json` may also hold `offset` (seconds) and `original` for a source that was trimmed from a longer recording. No code writes these, but the server and page read them, so shown times must go through `original_span` / `orig`.

### Rules to keep

- **Saving:** the page sends its `rev`; a mismatch returns 409 so a stale tab can't overwrite newer tags. Any server code that edits `state.json` must hold `LOCK`, raise `rev` and use `write_kept` (atomic, and keeps the previous version as `.bak`). After a 409 the page allows no more edits, only a reload.
- **Damaged files:** read a video with `read` (raises `Damaged`) and loop over all of them with `readable`, which passes over damaged ones, so one bad file never stops the home screen or startup. Never overwrite or delete a damaged file; `repair` renames it.
- **Errors:** `handle_any` must always answer. A dropped connection makes the page think the tagger was closed.
- **Players:** the page never saves players through the state endpoint. `state.json`'s own `players` list is legacy; `merge_players` moves it to `players.json` at startup.
- **Highlight or full rally:** get clip times from `span` (server) or `whole` / `hSpan` (page), not from `full` directly. They handle a missing `full` and a highlight dragged past its edges. The export `mode` is `highlight` or `full`.
- **Exports:** cut from the original video at 1080p, not the proxy. Make everything in `new/` first; `swap_in` then replaces the last export in one go and puts it back if any file can't be replaced. Only delete files listed in `exported.json`, and leave players who weren't chosen alone. One export runs at a time, tracked in `JOB`.
- **Local only:** keep the bind to 127.0.0.1, the `Host` check and the JSON-only POST check; together they stop other websites from using the server.
- **No usage reports:** importing `openvino` sends a ping to Google Analytics. Any file that imports it, or a tracker module that does, must first set `sys.modules['openvino_telemetry'] = None`.
- **`media.convert`** tries GPU, then GPU filter with x264, then software. Keep the software path working.
- **Undo:** `changed()` finds what changed by comparing with `kept`, so call it once after every edit to `S.rallies` and never save an edit another way. Pass it a key to join quick repeats into one step.
- **Focus:** a button clicked with the mouse is blurred, or Enter and Space would press it again on the next highlight and wipe its tags. Keep Enter and Space working on buttons reached with Tab.
- **Playing on:** past the end of a highlight, `onward` stops the video before the next one, so a late key can't tag the wrong clip. Set `stopAt` through `play`, `pick` or `onward`.
- **Messages:** `say` is for what just happened in the editor, `note` for the save status and the home screen.
- **Duplicated logic:** time rounding and full-rally times exist in both `server.py` (`original_span`, `span`) and `page.html` (`orig`, `whole`). `full` is also read by `highlights.py` (`full`) and `tools/suggest2/ball.py` (`state`). Change them together.
- **Home screen:** `#` in the address is home and `#<name>` is an open video (`route`, `go`). At home `S` is the empty `NONE`, never null, and `atHome` switches the editor's keys off. `GET /api/home` returns everything it shows; keep it cheap, it is polled every second while a video is being prepared.
- **Add video:** the server opens a Windows file window (`choose`) because a browser won't reveal a file's path. It runs `prepare.py` one video at a time and reads its printed progress (`prepare_one`), so keep the `n/4`, `time=` and `N frames` texts in step with that. Closing the server stops it; a half-made session has no `state.json` and isn't listed.
- `page.html` is one file of plain JavaScript with no dependencies. Player keys (`PK`), suggestion keys (`SK`), action keys (`ACTS`) and the other keys in the `keydown` handler must not collide. `c`, `l` and `p` are free.

### setup

`python setup/build.py` makes `Highlight tagger setup.zip` (untracked) for another Windows PC. It packs **committed** files only (not `CLAUDE.md` or `PRODUCT.md`), plus the parts of the ball tracker listed in `PARTS`; if the code starts using another tracker file, add it there. On the other PC, `Setup.bat` runs `setup.ps1`, which downloads pinned, checksummed `uv` and `ffmpeg` into `bin/`, installs Python and the locked packages, runs `check.py` and adds the desktop icons (`shortcut.ps1`). Running it over an existing install must keep `sessions/`, `highlights/` and `players.json`. The two `.bat` files put `bin/` first on `PATH`; on the original PC it doesn't exist and the installed `ffmpeg` is used.

### tools/suggest2

Experimental, and tied to the author's PC, game names and labels.

Guesses the last thing "our" side did (kill, block or ace) and who did it. Scripts import each other by bare name and use relative paths, so **run them from `tools/suggest2/`**. `ball.py` finds the project root from its own location, but several scripts still hardcode `D:/volleyball` (`grep -rl "D:/" tools`).

- Shared modules: `ball` (file access; `state()` returns **full rally** times as `start`/`end`, so never write its result back to `state.json`), `flights` and `depth` (split the ball path into flights, estimate distance), `look` and `players` (appearance features and the player classifier), `top` (head-and-shirt classifier), `kb` (kill/block/neither classifier), `guess` (`decide` finds the moment and action, `who` the player).
- Importing `players`, directly or through `guess` or `top`, trains on all labelled screenshots' features at import, so it is slow and needs `samples/`.
- Player model: `cache.py` (needs `truth.py`) → `train.py` → `heads.pkl`.
- Kill/block model: `kb_cache.py` → `kb_feat.py`, and `kb_fresh.py` → `kb_feat2.py` → `kb_train.py` → `netplay.pkl` and `checked.json`. These read `out/*.json` from an earlier `suggest_all.py` run, which itself loads `netplay.pkl`.
- Use: `suggest_all.py "Game 1" ...` writes `out/<game>.json`; `publish.py <sessions folder>` previews, and `--write` creates `suggest.json`. Neither may touch tags or rallies.
- **`exp.py` is not disposable:** `train.py` and `final.py` `exec` slices of its source, split on literal strings such as `print('plus` and `def old(d):`. Likewise `kb_test2.py` slices `kb_test.py`.
- Labels in `kb_labels.py` match clips by position, in the seeded shuffle order of `kb_cache.py` and `kb_fresh.py`. Changing the selection, the seed or a labelled game's list of rallies silently misaligns them.
- The remaining scripts are one-off experiments and viewers, and some are out of date.

Three pixel spaces meet here: `ball.csv` is 1920x1080, video frames are 1280x720 (hence `/1.5`), and flight and `decide` positions are percentages of the picture (hence `*12.8` and `*7.2`).

### tools/highlight

Finds where each point ends and cuts the highlight. If this step fails, `prepare.py` carries on and clips show the full rally.

```powershell
& $py tools\highlight\highlights.py find "GAME" ...   # writes highlights.json only
& $py tools\highlight\highlights.py make "GAME" [FILE]   # also cuts state.json, or FILE next to it; refuses if anything is tagged or marked
& $py tools\highlight\highlights.py learn DIR         # relearns weights.json from marked.py
```

- Flow in `find`: `touch` (ball flights, through `tools/suggest2`'s `depth.chain`) and `whistle` (whistle sounds) → `ending.candidates` (moments play could have stopped) → `see` / `vv` (VolleyVision on the likeliest few) → `section` (scores them with `weights.json`, picks start and end) → `cut` (applies them).
- `cut` also joins a rally that runs on into the next, so rally ids can disappear. It leaves tagged rallies unjoined and never changes `manual` ones.
- VolleyVision is optional. Without `models/volleyvision/actions.xml` it uses the ball and whistles only; keep that path working.
- `ending.KEYS` must match the keys in `weights.json`. After changing a feature, run `learn` again.
- `learn` needs a folder with, per game N, `f<N>.json` (from `touch.py`), `w<N>.json` (`whistle.py`), `v<N>_*.json` and `vm<N>.json` (`see.py`, the last with `--marked`), and `s<N>.json`, a copy of `state.json` from when the clips were marked. Times in `marked.py` are relative to the **full** rally's end.
- `learn` trains on `FRESH` too, so those clips are no longer an unseen test. The accuracy in README.md came from before that; to measure a change, mark new clips.
- `vv_convert.py` turns VolleyVision's YOLOv8 weights into OpenVINO without unpickling untrusted code. VolleyVision's licence file is AGPL-3.0 but its README says CC BY-NC-ND 4.0, so don't copy its code or weights into this repository, which is MIT. The tracked `weights.json` is this project's own.
