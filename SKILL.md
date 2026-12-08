---
name: podcast-structure
description: Break down how a video podcast episode is put together, its segments, run order and the way the conversation is built, from a YouTube, Apple Podcasts or Spotify link or a pasted transcript. Works in two steps. First comes the structure (headlines only, with timestamps), then a pause for you to check it, then the full breakdown. Use when the user says "/podcast-structure", "break down the structure of this podcast/episode/video", "what's the format of this show", "how is this episode structured", "give me the headlines of this episode", or pastes a podcast transcript and asks how it is laid out.
---

# Podcast Structure

This skill shows how a podcast episode is built: the segments, the order they come in, how long each one runs, and the devices that hold them together. It does not summarise what was said. Use it to study a show's format, compare it with other episodes, or borrow it for your own show.

It works in two steps, with a checkpoint between them:

1. **Structure.** Segment headlines with timestamps. Then stop.
2. **Breakdown.** Only after the user replies: the full detail under each headline, plus the patterns that make the format work.

## Step 0: Get the transcript

Take whatever the user gave you.

| Input | What to do |
|---|---|
| Pasted transcript text | Use it as given. Timestamps are optional. Without them, give each segment's position as a share of the episode (e.g. "first ~10%") instead of inventing times. |
| A transcript file | Read it. |
| YouTube URL | `python3 scripts/fetch_transcript.py "<url>" --out <tmpdir>/transcript.txt`, then read the file. When saving output (see **Saving**), also run it with `--format md --out "<save folder>/<note stem> - Transcript.md"` to keep a transcript whose timestamps link to the video. |
| Apple Podcasts or Spotify URL | Run the same command. It exits **3** and prints JSON: the episode title, the show and some YouTube `candidates`, each with a `title_match` score. If the top candidate scores ≥ 0.85, is on the show's own channel and runs about the same length, re-run with its URL and tell the user which YouTube video you used. Otherwise list the candidates and ask the user to pick one or paste the transcript. |

Exit codes: `0` means it worked. `2` means the video has no captions, so ask the user to paste the transcript. `4` is an error; read stderr, and if yt-dlp is missing, tell the user how to install it (`brew install yt-dlp` or `pipx install yt-dlp`).

The script needs `yt-dlp`. Run it from the skill's own folder, or give the script's full path.

**Creator chapters.** If the transcript header lists published chapters, treat them as the creator's view of the structure, not as the answer. Check them against the transcript. Where the conversation actually changes direction somewhere else, say so.

## Step 1: Structure (headlines only)

Read the whole transcript before you write anything. Segment boundaries are where the *function* of the talk changes (opening banter, guest intro, main teaching, ad read, rapid-fire round, close and CTA), not every time the topic changes.

Output, following `references/output-format.md` § Step 1:

- A one-line header: show, episode title, host(s), guest(s), length, source link.
- One `##` per **top-level segment**, with its start time and approximate length, e.g. `## Opening (00:00, ~5 min)`.
- Under each segment, 2 to 5 **headline bullets**. Each one is a short noun phrase naming a beat, not a summary sentence. The main content segment usually has its sub-themes as headlines.
- One **Format at a glance** line: the segments in order with their share of the runtime, e.g. `Open 9% → Guest story 9% → Core 64% → Lightning 9% → Close 9%`.

Then stop and ask one question: whether the structure looks right, or whether any segment should be split, merged or renamed before the full breakdown. **Do not write the breakdown in the same turn.**

## Step 2: Full breakdown

Once the user confirms (or asks for changes, which you make first), expand the same skeleton. Keep their changes and don't re-segment.

Output, following `references/output-format.md` § Step 2:

- Each segment again with its time range, and under each headline 1 to 3 bullets on **what happens and how it is done**: questions asked, stories, frameworks, examples, specific tools or numbers that were named. Use bold labels for named beats.
- **Segment mechanics:** the transitions, recurring bits, where the ad reads and CTAs fall, and how the host moves the guest from story to teaching.
- **Key structural elements:** 4 to 6 bullets on why the format works or where it sags (pacing, balance between story and instruction, personality, audience focus).
- **Reusable template:** the format turned into a fill-in run sheet someone could use for their own episode (segment, target length, purpose, prompt or question).

## Rules

- **Times come from the transcript.** Never estimate round numbers ("0-5 minutes") when timestamps exist. Without timestamps, use relative positions and say so once.
- **Structure over content.** A breakdown that reads like episode notes has missed the point. Every bullet should say something about how the episode is built.
- **Name the specifics.** Tools, numbers, named examples and sponsors belong in the breakdown, because they show how the show makes its points.
- **Auto-captions are noisy.** Speaker labels are often missing and words get mangled. Work out who is speaking from context, and don't quote garbled lines as exact words.
- **Saving.** If the project or a companion skill names a save location and note format, save there after Step 1 and update the same file after Step 2. Otherwise show the output in chat and offer to save it as `podcast-structure-<show>-<episode>.md` in the current folder. Saved notes follow **Saved note layout** below.
- **Timestamps are links.** In a saved note, write every segment start time as a link to that moment: `[01:40](<video url>#t=100)`. `#t=<seconds>` opens the video at that point in a browser and in Obsidian's Media Extended player.

## Saved note layout

The video is the first thing in the note, so the reader can watch it and take notes in the same place. Laid out for Obsidian with the [Media Extended](https://github.com/aidenlx/media-extended) plugin, it still reads cleanly in any markdown viewer.

1. **Frontmatter `media: <video url>`.** Media Extended treats the note as the media note for that video, so timestamps and screenshots taken while watching go into it.
2. **Watch block**, straight after the H1 title and before any analysis. The video link is the most prominent thing in it:

   ```markdown
   > [!video] Watch: <Episode title>
   > **[▶ Open the video in a split pane](<video url>)** · Transcript: [[<note stem> - Transcript]]
   ```

   Don't embed the player in the note (`![](url)`). With Media Extended set to open hosted media in the Web viewer, clicking the link opens the player in a split pane beside the note, using the reader's own YouTube login (Premium means no ads). An embedded player plays logged out. Without Media Extended, the link opens YouTube.
3. **`## My notes`**, empty, for the reader's own notes. With the cursor there, Media Extended's "take timestamp" and "take screenshot" commands insert time-linked notes while the video plays.
4. **Step 1 structure**, then (after confirmation) **Step 2 breakdown**, with segment times as `#t=` links.
5. **Transcript.** Save it next to the note as `<note stem> - Transcript.md` (`--format md`) and link it from the watch block and from frontmatter (`transcript:`). Pasted transcripts are saved there as given.
