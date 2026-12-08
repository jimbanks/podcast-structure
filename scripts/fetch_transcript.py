#!/usr/bin/env python3
"""Fetch a timestamped transcript for a video podcast episode.

Usage:
    fetch_transcript.py <url> [--out FILE] [--format txt|md] [--lang en] [--chunk 30]

YouTube URLs: pulls the episode's captions (uploaded first, auto-generated
as fallback) with yt-dlp and writes a plain-text transcript, one line per
~30 seconds, each prefixed [HH:MM:SS]. A metadata header (title, channel,
duration, upload date, chapters) goes at the top.

--format md writes a markdown transcript instead: every timestamp is a link
to that moment in the video (<url>#t=<seconds>), so it opens at the right
point in a browser, or in Obsidian's Media Extended player.

Apple Podcasts / Spotify / other URLs: these platforms do not expose a
transcript to scripts. The script reads the episode title and show name,
then searches YouTube for the same episode (most video podcasts are posted
there too) and prints the candidates as JSON so the caller can pick one and
re-run with its URL.

Exit codes:
    0  transcript written
    2  YouTube video found but it has no captions in the requested language
    3  non-YouTube URL: YouTube candidates printed as JSON on stdout
    4  error (yt-dlp missing, bad URL, network)

Requires: yt-dlp on PATH (https://github.com/yt-dlp/yt-dlp).
"""
import argparse
import difflib
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

YOUTUBE_RE = re.compile(r"(youtube\.com|youtu\.be)", re.I)


def run(cmd, timeout=300):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def hms(seconds):
    seconds = int(seconds)
    return f"{seconds // 3600:02d}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}"


def yt_metadata(url):
    r = run(["yt-dlp", "-J", "--skip-download", "--no-playlist", url])
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip().splitlines()[-1] if r.stderr else "yt-dlp failed")
    return json.loads(r.stdout)


def pick_track(meta, lang):
    """Return (kind, lang_code) for the best caption track, or None."""
    for kind in ("subtitles", "automatic_captions"):
        tracks = meta.get(kind) or {}
        # exact, then regional variants (en-GB, en-US), then -orig
        for code in [lang, f"{lang}-orig"] + sorted(k for k in tracks if k.startswith(lang + "-")):
            if code in tracks:
                return kind, code
    return None


def download_json3(url, kind, code, workdir):
    flag = "--write-subs" if kind == "subtitles" else "--write-auto-subs"
    r = run(["yt-dlp", "--skip-download", "--no-playlist", flag, "--sub-langs", code,
             "--sub-format", "json3", "-o", str(Path(workdir) / "sub"), url])
    files = list(Path(workdir).glob("sub*.json3"))
    if not files:
        raise RuntimeError("caption download failed: " + (r.stderr.strip()[-300:] or "no file"))
    return json.loads(files[0].read_text())


def json3_to_lines(data, chunk):
    """Merge caption events into ~chunk-second lines: [(start_seconds, text)]."""
    lines, cur_start, cur_text = [], None, []
    for ev in data.get("events", []):
        segs = ev.get("segs")
        if not segs:
            continue
        text = "".join(s.get("utf8", "") for s in segs).replace("\n", " ").strip()
        if not text:
            continue
        start = ev.get("tStartMs", 0) / 1000
        if cur_start is None:
            cur_start = start
        cur_text.append(text)
        if start - cur_start >= chunk:
            lines.append((cur_start, " ".join(cur_text)))
            cur_start, cur_text = None, []
    if cur_text:
        lines.append((cur_start or 0, " ".join(cur_text)))
    # auto-captions repeat words across rolling events; collapse whitespace
    return [(s, re.sub(r"\s+", " ", html.unescape(t))) for s, t in lines]


def ts_link(url, seconds):
    # "#t=<seconds>" is the W3C media fragment Media Extended seeks with; YouTube honours it too.
    return f"[{hms(seconds)}]({url.split('#')[0]}#t={int(seconds)})"


def markdown(meta, lines, source):
    url = meta.get("webpage_url", "")
    out = [f"# Transcript: {meta.get('title', '')}", "",
           f"- **Video:** [{meta.get('title', '')}]({url})",
           f"- **Channel:** {meta.get('channel') or meta.get('uploader', '')}",
           f"- **Duration:** {hms(meta.get('duration') or 0)}",
           f"- **Source:** {source}", ""]
    chapters = meta.get("chapters") or []
    if chapters:
        out += ["## Chapters", ""] + [f"- {ts_link(url, c['start_time'])} {c.get('title', '')}" for c in chapters] + [""]
    out += ["## Transcript", ""] + [f"{ts_link(url, st)} {t}\n" for st, t in lines]
    return "\n".join(out) + "\n"


def header(meta):
    out = [
        f"Title: {meta.get('title', '')}",
        f"Channel: {meta.get('channel') or meta.get('uploader', '')}",
        f"URL: {meta.get('webpage_url', '')}",
        f"Upload date: {meta.get('upload_date', '')}",
        f"Duration: {hms(meta.get('duration') or 0)}",
    ]
    chapters = meta.get("chapters") or []
    if chapters:
        out.append("Chapters (creator-published):")
        out += [f"  [{hms(c['start_time'])}] {c.get('title', '')}" for c in chapters]
    else:
        out.append("Chapters: none published")
    desc = (meta.get("description") or "").strip()
    if desc:
        out.append("Description (first 1500 chars):")
        out.append(desc[:1500])
    return "\n".join(out)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")


def og(raw, prop):
    m = re.search(rf'<meta[^>]+property="og:{prop}"[^>]+content="([^"]*)"', raw)
    return html.unescape(m.group(1)).strip() if m else ""


def page_title(url):
    """Return (episode_title, show_name) for an Apple Podcasts / Spotify / other episode page."""
    if "open.spotify.com" in url:
        # Spotify pages render client-side; oEmbed carries the episode title.
        try:
            title = json.loads(fetch("https://open.spotify.com/oembed?url=" + urllib.request.quote(url, safe="")))["title"]
        except Exception:
            title = ""
        raw = fetch(url)
        desc = og(raw, "description")
        m = re.search(r"Listen to this episode from (.+?) on Spotify", desc)
        return title or og(raw, "title"), m.group(1) if m else ""
    raw = fetch(url)
    title, desc = og(raw, "title"), og(raw, "description")
    show = ""
    if "podcasts.apple.com" in url:
        # og:description = "Podcast Episode · <Show> · <date> · <length>"
        parts = [p.strip() for p in desc.split("·")]
        show = parts[1] if len(parts) > 1 and parts[0].startswith("Podcast Episode") else ""
    if not title:
        m = re.search(r"<title>([^<]+)</title>", raw)
        title = html.unescape(m.group(1)).strip() if m else ""
    return title, show


def youtube_candidates(query, n=5):
    r = run(["yt-dlp", "-J", "--flat-playlist", f"ytsearch{n}:{query}"])
    if r.returncode != 0:
        return []
    entries = json.loads(r.stdout).get("entries") or []
    return [{"title": e.get("title"), "channel": e.get("channel") or e.get("uploader"),
             "duration": hms(e.get("duration") or 0), "url": e.get("url") or e.get("webpage_url")}
            for e in entries]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url")
    ap.add_argument("--out", help="write transcript here (default: stdout)")
    ap.add_argument("--format", choices=["txt", "md"], default="txt")
    ap.add_argument("--lang", default="en")
    ap.add_argument("--chunk", type=int, default=30, help="seconds per transcript line")
    a = ap.parse_args()

    if not shutil.which("yt-dlp"):
        print("yt-dlp not found on PATH. Install: brew install yt-dlp (or pipx install yt-dlp)", file=sys.stderr)
        return 4

    try:
        if not YOUTUBE_RE.search(a.url):
            title, show = page_title(a.url)
            if not title:
                print("Could not read an episode title from that page.", file=sys.stderr)
                return 4
            seen, cands = set(), []
            for q in (title, f"{show} {title.split('|')[0]}".strip()):
                for c in youtube_candidates(q):
                    if c["url"] not in seen:
                        seen.add(c["url"])
                        c["title_match"] = round(difflib.SequenceMatcher(
                            None, title.lower(), (c["title"] or "").lower()).ratio(), 2)
                        cands.append(c)
            cands.sort(key=lambda c: c["title_match"], reverse=True)
            print(json.dumps({"source_url": a.url, "episode_title": title, "show": show,
                              "candidates": cands[:6]}, indent=2))
            return 3

        meta = yt_metadata(a.url)
        track = pick_track(meta, a.lang)
        if not track:
            print(f"No '{a.lang}' captions on this video.", file=sys.stderr)
            print(header(meta))
            return 2
        with tempfile.TemporaryDirectory() as tmp:
            data = download_json3(a.url, *track, tmp)
        lines = json3_to_lines(data, a.chunk)
        source = "uploaded captions" if track[0] == "subtitles" else "auto-generated captions"
        if a.format == "md":
            text = markdown(meta, lines, f"{source} ({track[1]})")
        else:
            text = header(meta) + f"\nTranscript source: {source} ({track[1]})\n\n" + \
                "\n".join(f"[{hms(s)}] {t}" for s, t in lines) + "\n"
    except Exception as e:  # noqa: BLE001
        print(f"Error: {e}", file=sys.stderr)
        return 4

    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(text)
        print(f"Wrote {a.out} ({len(lines)} lines, {len(text):,} chars)")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
