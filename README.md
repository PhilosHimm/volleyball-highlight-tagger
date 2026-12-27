# Volleyball highlight tagger

Turns full volleyball game videos into short highlight clips for each player. It runs on your own Windows PC, and your videos are never uploaded.

It finds the rallies and cuts each one down to about the last 6 seconds before the point ends. You say who made the play, and it makes the clips and a reel for each player.

## Install

You need a 64-bit Windows PC (Intel or AMD), an internet connection and at least 3 GB of free space. Each game you add takes about 2 GB more.

1. **[Download the setup package](https://github.com/PhilosHimm/volleyball-highlight-tagger/releases/latest)**: under "Assets", choose `Highlight-tagger-setup.zip`. The green "Code" button gives you the source code instead, which won't install.
2. Right-click the zip, choose **Extract All**, and open the new folder.
3. Double-click `Setup.bat` and follow it. It takes about 5 to 15 minutes, mostly downloading, and tests itself at the end.

Windows may show "Windows protected your PC", because this small project's files are not signed. If you downloaded the package from the page above, choose **More info**, then **Run anyway**.

You now have two icons on your desktop: **Add volleyball videos** and **Highlight tagger**.

## Use

1. **Open "Highlight tagger"** and choose **Add video** on the home screen. Getting a video ready takes about as long as the video itself. Keep the small Highlight tagger window open until it is done; you can tag other videos meanwhile.
2. **Open the video** from the home screen and add your players' names.
3. **Tag each clip**: press the key next to the player who made the play, then `Enter` for the next clip. Press `F` to see the full rally, `X` to skip a clip, or `V` to play faster. `Ctrl+Z` undoes your last change, and `M` goes to the next clip you haven't tagged.
4. **Choose "Export highlights"** to save separate clips and one reel for each player.

You can also drop videos on "Add volleyball videos" on your desktop instead of using Add video.

Keep your original videos where they are, because clips are cut from them. Each clip also shows its times in the original video, so you can cut it on a phone instead.

**Filming tips:**

- Put the camera behind your team's end line, looking down the court. It has been used with a camera at about head height or lower, so a normal tripod is enough. Other positions haven't been tested.
- Keep it still and sideways (landscape), with the whole court in the picture.
- The ball has to be visible for a rally to be found.

**To update,** close the Highlight tagger, download the newest package and run its `Setup.bat` with the same folder. Your games, tags and clips are kept.

**To remove it,** delete the two desktop icons and the folder it was installed in. That folder also holds your exported clips, so copy those out first.

## If something goes wrong

| What you see | What to do |
| --- | --- |
| "This is the source code, not the setup package" | Use the download link in step 1 of Install |
| "The other setup files are missing" | Extract the zip first, then run `Setup.bat` from the new folder |
| Your video is not on the home screen | It shows up once it is ready. If you closed the Highlight tagger while it was preparing, add the video again. If you used "Add volleyball videos", wait until it says "Next: open the Highlight tagger", then reload the page |
| "The original video is missing" | Put the video back where it was when you added it |
| "Not saved" | Check that the disk isn't full. The page keeps trying, so leave it open until it says "Saved" |
| "Could not be replaced" when exporting | Close the clip or reel in your video player, then export again. Your last export is still there |
| "The file with this video's tags is damaged" | Close the Highlight tagger and open it again. It goes back to the last good copy if there is one |
| A clip ends too early or too late | Drag its yellow edges, or press `[` and `]` where it should start and end. More tools are under "Trim, add or delete" |

Still stuck? [Open an issue](https://github.com/PhilosHimm/volleyball-highlight-tagger/issues) with the message you saw. Issues are public, so leave out names and videos of players.

## How well highlights are cut

Checked by eye on 25 clips the finder had not seen: it placed the end of the point within 1 second on 21 of them, against 12 for always cutting a fixed time before the old clip end. The misses are mostly long scrambles or balls that leave the picture. All of them came from one set of games, so your videos may do better or worse.

Whistles are matched to the ball, because other courts' whistles are in the recording too. Each game's referee pitch is learned from the whistles that follow the ball going dead.

## For developers

| Folder | What it does |
| --- | --- |
| `tagger/` | The page (`page.html`), its local server (`server.py`) and the video preparation (`prepare.py`) |
| `setup/` | The setup package and the desktop icons |
| `tools/highlight/` | Finds where the point ends and cuts the highlight (`highlights.py`), mostly from the ball's path |
| `tools/suggest2/` | **Experimental, not part of normal use.** Suggests the player and action for each clip. It is tied to the author's own games and labels, and some scripts expect the project in `D:\volleyball` |

Videos, clips, tags, player names, labelled screenshots and trained player models are not in this repository. `.gitignore` only lets listed files through. `CLAUDE.md` describes how the parts fit together.

To work on the code you need Windows, `git`, `ffmpeg` and `uv`. From this folder:

```powershell
git clone https://github.com/asigatchov/fast-volleyball-tracking-inference
cd fast-volleyball-tracking-inference
git checkout c3864156a4dfbd5af3f00f427ab0fc4bfe7af5b5
uv sync
```

Then use `1 - Drop videos here.bat` and `2 - Tag players.bat`. `setup/shortcut.ps1` adds the desktop icon.

Make the setup package from the committed code with `python setup/build.py`. It includes the parts of the ball tracker that are used. On the other PC, `setup.ps1` downloads fixed versions of `uv` and `ffmpeg` and checks them against their checksums.

`tools/highlight/marked.py` holds the clips marked by eye. After adding more, run `highlights.py learn DIR` to update `weights.json`.

### Optional: VolleyVision

You don't need this. Highlights are found from the ball and the referee's whistle, and VolleyVision's action model made almost no difference in the test above.

It is a separate project, and it is not included here or in the setup package. It names two licences: its licence file is **AGPL-3.0**, while its README says **CC BY-NC-ND 4.0**, which rules out commercial use and sharing changed versions. Both are stricter than this project's. If you want to try it, download its action model (`Stage II - Players & Actions/actions/yV8_medium/weights/best.pt`) from [VolleyVision](https://github.com/shukkkur/VolleyVision) and convert it from this folder:

```powershell
mkdir models\volleyvision
fast-volleyball-tracking-inference\.venv\Scripts\python.exe tools\highlight\vv_convert.py best.pt models\volleyvision\actions.xml
```

Use the converted model only for yourself. Ask its author before you share it, or anything that includes it.

## Licence

[MIT](LICENSE). Ball tracking and player detection come from [fast-volleyball-tracking-inference](https://github.com/asigatchov/fast-volleyball-tracking-inference) by Alexander Sigatchov, also MIT; the setup package includes parts of it with its licence. `ffmpeg`, `uv`, Python and the Python packages are downloaded during setup and have their own licences.
