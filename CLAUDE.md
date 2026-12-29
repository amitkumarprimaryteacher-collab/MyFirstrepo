# AI Video Editing Workspace

The user keeps their footage, assets and finished videos here, and Claude edits the videos.

## Where files live

| Folder | What's in it |
| --- | --- |
| `raw-videos/` | Original footage. **Read-only: never edit, rename or delete.** |
| `references/` | Scripts, notes, transcripts and facts for the video's content |
| `inspirations/` | Examples of styles the user likes (style ideas only, not footage to reuse) |
| `brand-kit/` | Logos, colours, intro/outro, watermark, caption style |
| `assets/` | Reusable `music/`, `sfx/`, `images/` and `fonts/` |
| `skills/` | Reusable instructions: `skills/<name>/SKILL.md` |
| `projects/` | Work in progress, one sub-folder per video |
| `exports/` | Finished videos only |

Each folder's `README.md` has its naming rules.

## How to edit a video

1. Find the footage in `raw-videos/` and check its length, resolution and audio (`ffprobe`).
2. Read what applies in `brand-kit/`, `references/` and `inspirations/`, and check `skills/` for a matching `SKILL.md`.
3. Create `projects/YYYY-MM-DD-topic-name/` with a short `brief.md`: goal, platform, length, source files.
4. Edit with `ffmpeg` or scripts saved in the project folder, so the edit can be repeated.
5. Render a draft into the project folder and check it: watch for wrong cuts, audio sync, and caption errors.
6. Once the user approves, put the final in `exports/` as `topic-name_format_v1.mp4`. Never overwrite an older version.

## How I like my videos edited

**My preferences** (blank = not decided yet; ask if it matters for the video, then fill in the answer here):

- Type of videos and audience:
- Main platform (YouTube, Shorts, Reels, WhatsApp...):
- Usual length:
- Language of speech and captions:
- Pace (calm / medium / fast cuts):
- Caption style (font, colour, position):
- Music (mood, or none):
- Intro / outro:
- Never do:

**Starting defaults** (suggested by Claude, not chosen by the user; preferences above win):

- MP4, H.264 video, AAC audio, same frame rate as the source
- 16:9 at 1920x1080 for long videos; 9:16 at 1080x1920 for Shorts and Reels
- Trim long silences and obvious mistakes, but never change the speaker's meaning
- Speech always clearly louder than music
- Simple cuts; no flashy effects unless asked
- Captions easy to read on a phone and clear of the edges

When the user gives feedback that should apply to future videos, update this section.

## Rules

- Use only music, images and clips the user supplied or has the right to use.
- If a needed file is missing, say which one and which folder it belongs in.
- GitHub rejects files over 100 MB. Check sizes before committing video, and ask before committing large files.
