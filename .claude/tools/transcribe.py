"""
Audio Transcription Tool

Transcribes one or more audio files using AssemblyAI and saves results as markdown.
Multiple files are uploaded and transcribed in parallel.

Usage:
    python tools/transcribe.py <audio_file> [<audio_file2> ...]
    python tools/transcribe.py <audio_file> [<audio_file2> ...] --output-dir <dir>
    python tools/transcribe.py <audio_file> --no-speakers
    python tools/transcribe.py <audio_file> --speakers-expected 2
    python tools/transcribe.py <audio_file> --keyterms-file terms.txt
    python tools/transcribe.py <audio_file> --prompt "Quarterly planning meeting"
    python tools/transcribe.py <audio_file> --timestamps      # [h:mm:ss] before each turn

Output files are named transcript_<input_stem>.md and placed in the same directory as
each input file, or in --output-dir if specified.

Needs only ASSEMBLYAI_API_KEY: from the environment, else from a .env file in the current
directory or the repo root. Standard library only, so there is nothing to pip install.
"""

from __future__ import annotations

import os
import sys
import time
import ssl
import json
import argparse
import urllib.error
import urllib.request
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE_URL = "https://api.assemblyai.com/v2"
REPO_ROOT = Path(__file__).resolve().parents[2]


def load_key() -> str:
    """The key from the environment first, then KEY=value lines in .env (cwd, then repo root)."""
    key = os.environ.get("ASSEMBLYAI_API_KEY", "").strip()
    for env_file in (Path.cwd() / ".env", REPO_ROOT / ".env"):
        if key:
            break
        try:
            lines = env_file.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        for line in lines:
            name, sep, value = line.strip().removeprefix("export ").partition("=")
            if sep and name.strip() == "ASSEMBLYAI_API_KEY":
                key = value.split(" #")[0].strip().strip("'\"")
                break
    return key


ASSEMBLYAI_API_KEY = load_key()


def tls_context() -> ssl.SSLContext:
    """System trust store, plus certifi or the OS bundle. Python.org builds on macOS ship
    without CA certificates, so the default context alone fails certificate checks there."""
    context = ssl.create_default_context()
    try:
        import certifi
        context.load_verify_locations(certifi.where())
    except ImportError:
        for bundle in ("/etc/ssl/cert.pem", "/etc/ssl/certs/ca-certificates.crt"):
            if os.path.isfile(bundle):
                context.load_verify_locations(bundle)
                break
    return context


TLS = tls_context()


def request(method: str, url: str, body: bytes | None = None, content_type: str | None = None) -> dict:
    if not ASSEMBLYAI_API_KEY:
        raise RuntimeError("ASSEMBLYAI_API_KEY is not set (environment or .env).")
    headers = {"Authorization": ASSEMBLYAI_API_KEY}
    if content_type:
        headers["Content-Type"] = content_type
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=300, context=TLS) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"{method} {url} failed with HTTP {exc.code}: {detail}") from None


def file_chunks(file_path: str, size: int = 1 << 20):
    """Stream the file in 1 MB pieces, so a long recording on a slow uplink doesn't hit the
    socket write timeout that one large send does."""
    with open(file_path, "rb") as f:
        while chunk := f.read(size):
            yield chunk


def upload_file(file_path: str) -> str:
    label = os.path.basename(file_path)
    print(f"[{label}] Uploading ({os.path.getsize(file_path) // (1 << 20)} MB)...")
    req = urllib.request.Request(
        f"{BASE_URL}/upload", data=file_chunks(file_path), method="POST",
        headers={"Authorization": ASSEMBLYAI_API_KEY, "Content-Type": "application/octet-stream",
                 "Transfer-Encoding": "chunked"},
    )
    try:
        with urllib.request.urlopen(req, timeout=300, context=TLS) as resp:
            return json.loads(resp.read().decode("utf-8"))["upload_url"]
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"upload failed with HTTP {exc.code}: {detail}") from None


def start_transcription(audio_url: str, config: dict) -> str:
    payload = json.dumps({"audio_url": audio_url, **config}).encode("utf-8")
    return request("POST", f"{BASE_URL}/transcript", payload, "application/json")["id"]


def poll_for_result(transcript_id: str, label: str, poll_interval: int = 5) -> dict:
    while True:
        result = request("GET", f"{BASE_URL}/transcript/{transcript_id}")
        status = result["status"]

        if status == "completed":
            print(f"[{label}] Done.")
            return result
        elif status == "error":
            raise RuntimeError(f"Transcription error: {result.get('error')}")

        print(f"[{label}] {status}...")
        time.sleep(poll_interval)


def clock(ms: int) -> str:
    s = int(ms) // 1000
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    return f"{h}:{m:02d}:{sec:02d}" if h else f"{m}:{sec:02d}"


def format_transcript(result: dict, speaker_labels: bool, timestamps: bool = False) -> str:
    if speaker_labels and result.get("utterances"):
        lines = []
        for u in result["utterances"]:
            stamp = f"[{clock(u['start'])}] " if timestamps else ""
            lines.append(f"{stamp}**Speaker {u['speaker']}:** {u['text']}")
        return "\n\n".join(lines)
    return result.get("text", "")


def load_keyterms(file_path: str) -> list:
    with open(file_path, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]


def transcribe_file(audio_file_path: str, output_path: str, config: dict, speaker_labels: bool,
                    timestamps: bool = False):
    if not os.path.exists(audio_file_path):
        raise FileNotFoundError(f"File not found: {audio_file_path}")

    label = os.path.basename(audio_file_path)
    audio_url = upload_file(audio_file_path)
    transcript_id = start_transcription(audio_url, config)
    result = poll_for_result(transcript_id, label)
    text = format_transcript(result, speaker_labels, timestamps)

    output_dir = os.path.dirname(output_path)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"# Transcript\n\n{text}\n")
    print(f"[{label}] Saved to {output_path}")


def derive_output_path(audio_file: str, output_dir):
    stem = os.path.splitext(os.path.basename(audio_file))[0]
    base = output_dir if output_dir else os.path.dirname(os.path.abspath(audio_file))
    return os.path.join(base, f"transcript_{stem}.md")


def main():
    parser = argparse.ArgumentParser(
        description="Transcribe audio file(s) using AssemblyAI. Multiple files run in parallel."
    )
    parser.add_argument("audio_files", nargs="+", help="Path(s) to audio file(s)")
    parser.add_argument(
        "--output-dir", default=None,
        help="Directory to save transcripts (default: same directory as each input file)",
    )
    parser.add_argument(
        "--no-speakers", action="store_true",
        help="Disable speaker diarization (enabled by default)",
    )
    parser.add_argument(
        "--speakers-expected", type=int, default=None,
        help="Expected number of speakers (hint for diarization)",
    )
    parser.add_argument(
        "--keyterms-file", type=str, default=None,
        help="Path to a file with domain-specific terms (one per line)",
    )
    parser.add_argument(
        "--prompt", type=str, default=None,
        help="Context prompt for the transcription model (up to 1500 words)",
    )
    parser.add_argument(
        "--timestamps", action="store_true",
        help="Prefix each speaker turn with its start time ([h:mm:ss])",
    )
    parser.add_argument(
        "--language", type=str, default=None,
        help="Language code hint for transcription (e.g., 'en', 'fr', 'es')",
    )
    args = parser.parse_args()

    if not ASSEMBLYAI_API_KEY:
        print("Error: ASSEMBLYAI_API_KEY is not set. Put it in the repo's .env "
              "(see .env.example) or export it.", file=sys.stderr)
        sys.exit(1)

    speaker_labels = not args.no_speakers

    config = {
        "speech_models": ["universal-3-pro", "universal-2"],
        "speaker_labels": speaker_labels,
        "punctuate": True,
        "format_text": True,
        "remove_audio_tags": "all",
    }

    if args.speakers_expected is not None:
        config["speakers_expected"] = args.speakers_expected

    if args.keyterms_file:
        terms = load_keyterms(args.keyterms_file)
        if terms:
            config["keyterms_prompt"] = terms[:1000]
            print(f"Loaded {len(config['keyterms_prompt'])} key terms")

    if args.prompt:
        config["prompt"] = args.prompt

    if args.language:
        config["language_code"] = args.language

    pairs = [(f, derive_output_path(f, args.output_dir)) for f in args.audio_files]

    if len(pairs) == 1:
        audio, output = pairs[0]
        try:
            transcribe_file(audio, output, config, speaker_labels, args.timestamps)
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(f"Transcribing {len(pairs)} files in parallel...")
        errors = []
        with ThreadPoolExecutor(max_workers=len(pairs)) as executor:
            futures = {
                executor.submit(transcribe_file, f, o, config, speaker_labels, args.timestamps): f
                for f, o in pairs
            }
            for future in as_completed(futures):
                f = futures[future]
                try:
                    future.result()
                except Exception as e:
                    errors.append(f)
                    print(f"Error [{os.path.basename(f)}]: {e}", file=sys.stderr)

        if errors:
            print(f"\n{len(errors)} file(s) failed.", file=sys.stderr)
            sys.exit(1)
        else:
            print(f"\nAll {len(pairs)} transcriptions complete.")


if __name__ == "__main__":
    main()
