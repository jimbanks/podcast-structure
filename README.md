# podcast-structure

A Claude Code skill that breaks down **how a video podcast episode is built**: its segments, run order, timings and the devices that hold it together. It works from a YouTube, Apple Podcasts or Spotify link, or from a pasted transcript.

It works in two steps:

1. **Structure.** Segment headlines with real timestamps and a "format at a glance" line. Then it stops so you can check the segmentation.
2. **Breakdown.** Full detail under each headline, the segment mechanics, the key structural elements, and a reusable run-sheet template you can borrow for your own show.

## Install

```bash
git clone https://github.com/jimbanks/podcast-structure ~/.claude/skills/podcast-structure
```

For a single project, clone it into `<project>/.claude/skills/podcast-structure` instead.

Requirements: Python 3.9+ and [yt-dlp](https://github.com/yt-dlp/yt-dlp) (`brew install yt-dlp` or `pipx install yt-dlp`). Pasting a transcript needs neither.

## Use

```
/podcast-structure https://www.youtube.com/watch?v=...
/podcast-structure https://podcasts.apple.com/...?i=...
/podcast-structure            (then paste the transcript)
```

## How transcripts are found

| Source | Method |
|---|---|
| YouTube | Captions via yt-dlp: uploaded first, auto-generated as fallback. Creator chapters are included as a cross-check. |
| Apple Podcasts / Spotify | Neither exposes transcripts to scripts. The skill reads the episode title, finds the same episode on YouTube (most video podcasts are posted there too), and uses that video if the title, channel and length match. Otherwise it asks you to pick one or paste the text. |
| Anything else | Paste the transcript, or give a file path. |

You can also run the fetcher on its own:

```bash
python3 scripts/fetch_transcript.py "<url>" --out transcript.txt
```

Add `--format md` for a markdown transcript with every timestamp linked to the video.

Exit codes: `0` = transcript written, `2` = no captions, `3` = non-YouTube link (YouTube candidates printed as JSON), `4` = error.

## Best experience: Obsidian + Media Extended

The output is plain markdown, but it is laid out for [Obsidian](https://obsidian.md) with the [Media Extended](https://github.com/aidenlx/media-extended) plugin (Settings → Community plugins → Browse → "Media Extended"). With both installed:

- one click on **▶ Open the video in a split pane** at the top of the note opens the player beside it, so you can watch and read the breakdown side by side
- every segment time and transcript line is a `#t=` link that jumps the player to that moment
- the note is registered as the video's media note (`media:` in the frontmatter), and its timestamp and screenshot commands drop time-linked notes into the **My notes** section while you watch

**Watching while logged in (e.g. YouTube Premium, no ads):** Media Extended can play YouTube inside Obsidian's core Web viewer with your own login.

1. Turn on the core plugin **Settings → Core plugins → Web viewer**.
2. Run **Media Extended: Open web viewer integration setup wizard** from the command palette and follow it (Obsidian needs a restart).
3. In **Settings → Media Extended**, set *Open hosted media in…* to **Web viewer**.
4. Run **Media Extended: Login to media hosting services (YouTube, Bilibili, etc.)** and sign in to YouTube once.

After that, **▶ Open the video in a split pane** plays it logged in. That's why notes link to the video rather than embedding a player: an embedded player plays logged out.

Without Media Extended, every link opens YouTube at the right time. In other markdown viewers you get the links.

## Saving output

By default the output stays in the chat, and the skill offers to save it as a markdown file. To save automatically somewhere else (a notes vault, a folder with frontmatter), add a small companion skill or a project instruction that names the folder and note format. `SKILL.md` follows it when one exists.

## Files

```
SKILL.md                     the workflow Claude follows
references/output-format.md  worked example of both steps
scripts/fetch_transcript.py  transcript fetcher (YouTube + Apple/Spotify → YouTube match);
                             --format md writes a transcript with clickable timestamps
```

## Licence

MIT
