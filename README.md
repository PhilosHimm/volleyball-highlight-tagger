# Volleyball highlight tagger

Turns full game videos into short clips for each player. It runs on your own Windows PC; nothing is uploaded.

1. **Drop videos** on `1 - Drop videos here.bat`. It makes a light copy, follows the ball and finds the rallies.
2. **Open** `2 - Tag players.bat`. Tag who made each play with one key, then export clips and a reel for each player.

Each clip also shows its times in the original video, so you can cut the original on a phone.

## What is in here

| Folder | What it does |
| --- | --- |
| `tagger/` | The page (`page.html`), its local server (`server.py`) and the video preparation (`prepare.py`) |
| `tools/suggest2/` | Suggests the player and action for each clip (`train.py`, `kb_train.py`, `suggest_all.py`, `publish.py`), plus earlier experiments |
| `tools/highlight/` | Finds where the point ends, using whistles, the ball and VolleyVision's action model. In progress |

Videos, clips, tags, player names, labelled screenshots and trained models are not in this repository. `.gitignore` only lets code through.

## Set up on a new PC

You need Windows, `git`, `ffmpeg` and `uv`. From this folder:

```powershell
git clone https://github.com/asigatchov/fast-volleyball-tracking-inference
cd fast-volleyball-tracking-inference
git checkout c3864156a4dfbd5af3f00f427ab0fc4bfe7af5b5
uv sync
```

The scripts in `tools/` expect the project to be in `D:\volleyball`. The suggestions also need your own labelled screenshots ("Label players" on the page) before `train.py` can learn your team.

For `tools/highlight/`, download the action model (`Stage II - Players & Actions/actions/yV8_medium/weights/best.pt`) from VolleyVision and convert it:

```powershell
python tools/highlight/vv_convert.py best.pt models/volleyvision/actions.xml
```

## Built on

- [fast-volleyball-tracking-inference](https://github.com/asigatchov/fast-volleyball-tracking-inference) (MIT): ball tracking and player detection
- [VolleyVision](https://github.com/shukkkur/VolleyVision) (AGPL-3.0): action model, not included here. Check its terms before sharing this project more widely.
