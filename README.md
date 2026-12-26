# Volleyball highlight tagger

Turns full game videos into short clips for each player. It runs on your own Windows PC; nothing is uploaded.

1. **Open** the Highlight tagger (`2 - Tag players.bat`, or its desktop icon) and choose **Add video** on the home screen, or drop videos on `1 - Drop videos here.bat`. It makes a light copy, follows the ball, finds the rallies and cuts each one down to its highlight: about the last 6 seconds before the point ends.
2. **Open a video** from the home screen, which shows every video with its progress. Tag who made each play with one key, then export clips and a reel for each player. Press `F` to see the full rally around a highlight, or export full rallies instead.

Each clip also shows its times in the original video, so you can cut the original on a phone.

## What is in here

| Folder | What it does |
| --- | --- |
| `tagger/` | The page (`page.html`), its local server (`server.py`) and the video preparation (`prepare.py`) |
| `setup/` | The setup package for other PCs and the desktop icon |
| `tools/suggest2/` | Suggests the player and action for each clip (`train.py`, `kb_train.py`, `suggest_all.py`, `publish.py`), plus earlier experiments |
| `tools/highlight/` | Finds where the point ends and cuts the highlight (`highlights.py`). The ball's path does most of the work; the referee's whistle and VolleyVision's action model help choose between close calls |

Videos, clips, tags, player names, labelled screenshots and trained models are not in this repository. `.gitignore` only lets code through.

## Set up on a new PC

Send the other PC `Highlight tagger setup.zip`, extract it there and run `Setup.bat`. It needs 64-bit Windows, about 2 GB of space and an internet connection. It puts everything in one folder, tests it, and adds two desktop icons: "Highlight tagger" and "Add volleyball videos". Run a newer package's `Setup.bat` on the same folder to update; games, tags and clips are kept.

Make the zip from the committed code with:

```powershell
python setup/build.py
```

`setup/setup.ps1` downloads fixed versions of `uv` and `ffmpeg` and checks them against their checksums. The zip already holds the parts of the ball tracker that are used. `setup/shortcut.ps1` adds just the desktop icon on a PC that is already set up.

To work on the code instead, you need `git`, `ffmpeg` and `uv`. From this folder:

```powershell
git clone https://github.com/asigatchov/fast-volleyball-tracking-inference
cd fast-volleyball-tracking-inference
git checkout c3864156a4dfbd5af3f00f427ab0fc4bfe7af5b5
uv sync
```

Some scripts in `tools/suggest2/` expect the project to be in `D:\volleyball`. The suggestions also need your own labelled screenshots ("Label players" on the page) before `train.py` can learn your team.

VolleyVision is optional: without it, highlights are found from the ball and whistles only. To add it, download the action model (`Stage II - Players & Actions/actions/yV8_medium/weights/best.pt`) from VolleyVision and convert it:

```powershell
python tools/highlight/vv_convert.py best.pt models/volleyvision/actions.xml
```

## How well highlights are cut

Checked by eye on 25 clips the finder had not seen: it placed the end of the point within 1 second on 21 of them, against 12 for always cutting a fixed time before the old clip end. The misses are mostly long scrambles or balls that leave the picture.

Whistles are matched to the ball, because other courts' whistles are in the recording too. Each game's referee pitch is learned from the whistles that follow the ball going dead. VolleyVision made almost no difference in this test: on these far-away, side-on videos it recognises fewer than half of the final hits.

`marked.py` holds the clips marked by eye. After adding more, run `highlights.py learn DIR` to update `weights.json`.

## Built on

- [fast-volleyball-tracking-inference](https://github.com/asigatchov/fast-volleyball-tracking-inference) (MIT): ball tracking and player detection
- [VolleyVision](https://github.com/shukkkur/VolleyVision) (AGPL-3.0): action model, not included here. Check its terms before sharing this project more widely.
