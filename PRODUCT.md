# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

(The page is `tagger/page.html`, served on 127.0.0.1 by `tagger/server.py` on a Windows PC and opened in the user's browser.)

## Users

- **Primary:** the team member who records the match, or whoever on the team most wants the clips. (Inferred: often a player, parent or volunteer, working on their own Windows laptop after the match, who knows the players by sight and is not a video editor.)
- **Secondary (inferred):** a club coach who checks cuts and wants each player's reel.
- **Job:** turn one full match into a correct reel for every player, with as little of their own time as possible.

## Product Purpose

Finds the rallies in a match video, cuts each one to the play that ends the point, and lets a person say who made the play. It then exports separate clips and one reel per player from the original video.

Success (proposed, not measured): under 10 minutes of the user's own time for a match of about 100 clips, with almost no wrong players in the reels. A clip lasts at least 7.4 seconds, so watching 100 of them once takes about 12 minutes at normal speed. The target needs faster playback.

## Positioning

The fastest way to get a correct, human-verified reel for every player, cut to the roughly 6 seconds that end the point.

Being free, private, local or on Windows is true but does not set the product apart: VolleySplice is all of these.

## Operating Context

- Installed with `Setup.bat` from the setup package, which adds two desktop icons: "Add volleyball videos" and "Highlight tagger". The `1 - Drop videos here.bat` and `2 - Tag players.bat` files sit behind those icons.
- Preparing a video takes about as long as the video. Other videos can be tagged meanwhile, but the Highlight tagger window must stay open.
- Tagging is keyboard first: one key per player, an optional action, then Enter for the next clip.
- Exports go to `highlights/<video>/<player>/`: numbered clips, one reel and a list of times in the original video. A new export replaces the old one only once it is complete. One-off exports go to `_Single clips/`.
- Filmed from behind the team's end line with a still camera. Other positions are untested.

## Capabilities and Constraints

- **Terms:** the page says "highlight" where the code says "rally". `start`/`end` are the highlight; optional `full` is the whole rally. Statuses are `todo`, `tagged`, `skipped` (a real highlight, but not for these players) and `notrally`. Kinds are `auto`, `maybe` and `manual`.
- **Actions:** kill, ace, block, dig, set, tip.
- **Keys must never collide:** player keys (`PK`: 1-9, 0, q w e j y u i o), suggestion keys (`SK`: g h), action keys (`ACTS`: k a b d s t) and commands (r f x z v m [ ] n Delete Enter Space arrows , . Ctrl+Z).
- One player list is shared by all videos.
- Never upload videos or names. The server listens on 127.0.0.1 only.
- Never ship AGPL models or weights (Ultralytics YOLO), or anything from VolleyVision, whose terms are AGPL-3.0 or CC BY-NC-ND 4.0 depending on where you look.
- No automatic full box score.
- `page.html` stays one file of plain JavaScript with no dependencies.
- Suggestions show only if a `suggest.json` file exists. Only the experimental `tools/suggest2` writes one, and it runs only on the author's PC.
- **Undecided:** whether to change the rally finder; whether most users tag actions as well as players.

## Evidence on Hand

- End of the point placed within 1 second on 21 of 25 clips. Those clips have since been used for training, and all came from one set of games, so accuracy on unseen matches is unknown.
- How many rallies are missed has never been measured.
- No user research, testimonials, download numbers or time-per-match measurements exist. Do not invent them.

## Product Principles

1. **A person confirms every tag.** Suggestions save time but never become tags by themselves.
2. **Count the user's minutes.** Judge a change by whether it gets to correct reels sooner.
3. **Say when the app is unsure.** Point at likely mistakes instead of hiding them.
4. **Never lose work.** Tags, trims and finished reels survive mistakes, errors and stale tabs.
5. **Reels before statistics.** Counts describe tagged highlights, not the whole match.

## Accessibility & Inclusion

No formal standard has been chosen. The whole tagging loop must work from the keyboard. (Inferred: WCAG 2.2 AA as the working target.)
