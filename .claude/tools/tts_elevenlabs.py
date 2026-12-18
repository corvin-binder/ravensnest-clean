#!/usr/bin/env python3
"""Spoken replies for the Telegram bots through ElevenLabs.

A message that starts with the word "ElevenLabs" (also "Eleven Labs", as a voice note transcribes it)
gets its answer twice: the text as usual, then the same text as a voice note in that bot's voice.
The word is stripped before the model sees the message, and it holds for that one message only.

Used by `telegram_daily.py` (all three bots) as a module; the CLI is for setup and checks.

    tts_elevenlabs.py voices                         list the account's voices (name, id) to choose from
    tts_elevenlabs.py doctor                         which key and voices are set; never prints a secret
    tts_elevenlabs.py synth --bot argus --out DIR    text on stdin -> audio files in DIR, one path per line
    tts_elevenlabs.py set-voice argus VOICE_ID       write a bot's voice into the droplet's settings file
                                                     (library voice ids work directly, no need to add them)

Configuration, first hit wins: the environment, the repo's `.env`, then
/root/claude-code-telegram/elevenlabs.env on the droplet (mode 600).

    ELEVENLABS_API_KEY        required
    ELEVENLABS_VOICE_ARGUS    voice id per bot; ELEVENLABS_VOICE_DEFAULT stands in for any bot without one
    ELEVENLABS_VOICE_BRUTUS
    ELEVENLABS_VOICE_CRONOS
    ELEVENLABS_MODEL          default eleven_multilingual_v2 (speaks many languages)

Output is MP3 from the API, turned into OGG/Opus with ffmpeg so Telegram shows a voice note; without
ffmpeg the MP3 goes out as an audio file.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib import error, request

ROOT = Path(__file__).resolve().parents[2]
KEY_FILES = (ROOT / ".env", Path("/root/claude-code-telegram/elevenlabs.env"))
API = "https://api.elevenlabs.io/v1"
BOTS = ("argus", "brutus", "cronos")
CHUNK = 4500          # characters per request; the API takes about 5000 on multilingual v2
# ElevenLabs, Eleven Labs, Eleven Lab, 11Labs, and "11 laps" as dictation hears it
SPOKEN = r"(?:eleven\s*-?\s*la[bp]s?|11\s*-?\s*la[bp]s)"
TRIGGER = re.compile(rf"^\s*{SPOKEN}\b[\s.,:;!?-]*", re.I)
ALONE = re.compile(rf"^[\s.,:;!?-]*{SPOKEN}[\s.,:;!?-]*$", re.I)
SPOKEN_ANY = re.compile(rf"\b{SPOKEN}\b", re.I)
# Added to the prompt of a run whose answer is also spoken, so it writes for the ear.
FOR_THE_EAR = (
    '(Your answer will also be read out loud by a speech synthesizer and sent as a voice message, so '
    'write it for the ear. Use plain sentences in short paragraphs, and lead with the answer. No '
    'tables, headings, bold, code, emoji or symbols such as arrows and slashes. No raw links, file '
    'paths or IDs: name the thing instead ("the task in your Today list", "the article you sent this morning"). If you '
    'need a list, say how many items there are and walk through them in sentences: "Three things. '
    'First, ... Second, ... And third, ..."; never more than five. Write numbers, dates, times, money '
    'and units the way they are said ("half past two", "the ninth of December", "about nine thousand '
    'euros"), and spell out an abbreviation the first time unless it is normally spoken as letters. '
    'Keep it short enough to listen to in one go.)'
)


def only_trigger(text):
    """True when the message is the ElevenLabs word and nothing else: a request to read something out."""
    return bool(ALONE.match(text or ""))


def peel_trigger(text):
    """(True, rest) when the message starts with the ElevenLabs word, else (False, text)."""
    match = TRIGGER.match(text or "")
    return (True, text[match.end():]) if match else (False, text)


def _file_values(path):
    values = {}
    try:
        for line in Path(path).read_text().splitlines():
            match = re.match(r"^\s*(?:export\s+)?([A-Z_][A-Z0-9_]*)\s*=\s*(.*?)\s*$", line)
            if match:
                values[match[1]] = match[2].split(" #")[0].strip().strip("\"'")
    except OSError:
        pass
    return values


def set_voice(bot, voice, path=KEY_FILES[1]):
    """Write ELEVENLABS_VOICE_<BOT> into the droplet's settings file; every other line stays as it is."""
    if not re.fullmatch(r"[A-Za-z0-9]{10,40}", voice):
        raise SystemExit(f"Not a voice id: {voice!r}")
    path, name = Path(path), f"ELEVENLABS_VOICE_{bot.upper()}"
    lines = path.read_text().splitlines() if path.exists() else []
    hit = [i for i, line in enumerate(lines) if re.match(rf"^\s*(?:#\s*)?{name}\s*=", line)]
    if hit:
        lines[hit[0]] = f"{name}={voice}"
    else:
        lines.append(f"{name}={voice}")
    path.write_text("\n".join(lines) + "\n")
    path.chmod(0o600)


def setting(name, default=""):
    if os.environ.get(name):
        return os.environ[name].strip()
    for path in KEY_FILES:
        value = _file_values(path).get(name)
        if value:
            return value
    return default


def voice_for(bot):
    return setting(f"ELEVENLABS_VOICE_{bot.upper()}") or setting("ELEVENLABS_VOICE_DEFAULT")


def speakable(text):
    """Markdown and Telegram decoration out, so the voice reads prose, not symbols."""
    text = re.sub(r"```.*?```", " ", text, flags=re.S)                 # code blocks are not read aloud
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)              # [label](url) -> label
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"^\s{0,3}#{1,6}\s*", "", text, flags=re.M)         # headings
    text = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s+", "", text, flags=re.M)  # list markers
    text = re.sub(r"^\s*>\s?", "", text, flags=re.M)                  # quotes
    text = re.sub(r"[*_`~|]+", "", text)
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def chunks(text, size=CHUNK):
    """Split at paragraph, then sentence, boundaries into pieces the API accepts."""
    parts, current = [], ""
    for para in re.split(r"(?<=\n)\n+", text):
        pieces = [para] if len(para) <= size else re.split(r"(?<=[.!?])\s+", para)
        for piece in pieces:
            while len(piece) > size:
                parts.append(piece[:size])
                piece = piece[size:]
            if len(current) + len(piece) + 1 > size and current:
                parts.append(current.strip())
                current = ""
            current += piece + ("\n" if piece is para else " ")
    if current.strip():
        parts.append(current.strip())
    return parts


def _call(path, key, body=None):
    req = request.Request(API + path, data=json.dumps(body).encode() if body is not None else None,
                          headers={"xi-api-key": key, "Content-Type": "application/json",
                                   "Accept": "audio/mpeg" if body is not None else "application/json"})
    try:
        with request.urlopen(req, timeout=180) as response:
            return response.read()
    except error.HTTPError as exc:
        detail = exc.read()[:300].decode("utf-8", "replace")
        raise RuntimeError(f"ElevenLabs HTTP {exc.code}: {detail}") from None
    except (error.URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(f"ElevenLabs unreachable: {type(exc).__name__}") from None


def to_voice_note(mp3, folder, stem):
    """MP3 bytes -> (path, kind): an OGG/Opus voice note when ffmpeg is there, else the MP3 as audio."""
    src = Path(folder) / f"{stem}.mp3"
    src.write_bytes(mp3)
    if shutil.which("ffmpeg"):
        out = Path(folder) / f"{stem}.ogg"
        done = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-c:a", "libopus",
                               "-b:a", "48k", "-ac", "1", str(out)], capture_output=True)
        if done.returncode == 0 and out.exists():
            src.unlink()
            return out, "voice"
    return src, "audio"


def synthesize(text, bot, folder):
    """Speak `text` in `bot`'s voice. Returns [(path, kind)], kind "voice" or "audio". Raises RuntimeError."""
    key = setting("ELEVENLABS_API_KEY")
    if not key:
        raise RuntimeError("No ELEVENLABS_API_KEY set, so no audio.")
    voice = voice_for(bot)
    if not voice:
        raise RuntimeError(f"No voice chosen for {bot.capitalize()} (ELEVENLABS_VOICE_{bot.upper()}), so no audio.")
    model = setting("ELEVENLABS_MODEL", "eleven_multilingual_v2")
    spoken = speakable(text)
    if not spoken:
        raise RuntimeError("Nothing speakable in the reply.")
    files = []
    for n, part in enumerate(chunks(spoken), 1):
        mp3 = _call(f"/text-to-speech/{voice}?output_format=mp3_44100_128", key,
                    {"text": part, "model_id": model})
        files.append(to_voice_note(mp3, folder, f"{bot}_{n:02d}"))
    return files


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("voices")
    sub.add_parser("doctor")
    synth = sub.add_parser("synth")
    synth.add_argument("--bot", choices=BOTS, required=True)
    synth.add_argument("--out", help="folder for the files (default: a new temp folder)")
    pick = sub.add_parser("set-voice")
    pick.add_argument("bot", choices=BOTS)
    pick.add_argument("voice")
    args = parser.parse_args(argv)

    if args.cmd == "doctor":
        print("ELEVENLABS_API_KEY:", "set" if setting("ELEVENLABS_API_KEY") else "MISSING")
        for bot in BOTS:
            own = setting(f"ELEVENLABS_VOICE_{bot.upper()}")
            print(f"voice {bot}: {own or ('default ' + voice_for(bot) if voice_for(bot) else 'MISSING')}")
        print("model:", setting("ELEVENLABS_MODEL", "eleven_multilingual_v2"))
        print("ffmpeg:", shutil.which("ffmpeg") or "missing (audio goes out as MP3 files)")
        return 0
    if args.cmd == "set-voice":
        set_voice(args.bot, args.voice)
        print(f"voice {args.bot}: {args.voice}")
        return 0
    if args.cmd == "voices":
        key = setting("ELEVENLABS_API_KEY")
        if not key:
            sys.exit("No ELEVENLABS_API_KEY set.")
        for v in json.loads(_call("/voices", key)).get("voices", []):
            labels = ", ".join(f"{k} {val}" for k, val in (v.get("labels") or {}).items())
            print(f"{v.get('name')}\t{v.get('voice_id')}\t{v.get('category', '')}\t{labels}")
        return 0
    folder = args.out or tempfile.mkdtemp(prefix=f"tts-{args.bot}-")
    try:
        for path, kind in synthesize(sys.stdin.read(), args.bot, folder):
            print(f"{kind}\t{path}")
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
