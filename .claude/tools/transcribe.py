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

Output files are named transcript_<input_stem>.md and placed in the same directory as
each input file, or in --output-dir if specified.

Requires ASSEMBLYAI_API_KEY environment variable.
"""

import os
import sys
import time
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from dotenv import load_dotenv

load_dotenv()

ASSEMBLYAI_API_KEY = os.environ.get("ASSEMBLYAI_API_KEY", "")
BASE_URL = "https://api.assemblyai.com/v2"


def get_headers():
    if not ASSEMBLYAI_API_KEY:
        raise RuntimeError("ASSEMBLYAI_API_KEY environment variable not set.")
    return {
        "Authorization": ASSEMBLYAI_API_KEY,
        "Content-Type": "application/json",
    }


def upload_file(file_path: str) -> str:
    label = os.path.basename(file_path)
    print(f"[{label}] Uploading...")
    with open(file_path, "rb") as f:
        response = requests.post(
            f"{BASE_URL}/upload",
            headers=get_headers(),
            data=f.read(),
        )
    if response.status_code != 200:
        raise RuntimeError(f"Upload failed: {response.text}")
    return response.json()["upload_url"]


def start_transcription(audio_url: str, config: dict) -> str:
    payload = {"audio_url": audio_url, **config}
    response = requests.post(
        f"{BASE_URL}/transcript",
        headers=get_headers(),
        json=payload,
    )
    if response.status_code != 200:
        raise RuntimeError(f"Transcription start failed: {response.text}")
    return response.json()["id"]


def poll_for_result(transcript_id: str, label: str, poll_interval: int = 5) -> dict:
    while True:
        response = requests.get(
            f"{BASE_URL}/transcript/{transcript_id}",
            headers=get_headers(),
        )
        if response.status_code != 200:
            raise RuntimeError(f"Polling failed: {response.text}")

        result = response.json()
        status = result["status"]

        if status == "completed":
            print(f"[{label}] Done.")
            return result
        elif status == "error":
            raise RuntimeError(f"Transcription error: {result.get('error')}")

        print(f"[{label}] {status}...")
        time.sleep(poll_interval)


def format_transcript(result: dict, speaker_labels: bool) -> str:
    if speaker_labels and result.get("utterances"):
        lines = []
        for u in result["utterances"]:
            lines.append(f"**Speaker {u['speaker']}:** {u['text']}")
        return "\n\n".join(lines)
    return result.get("text", "")


def load_keyterms(file_path: str) -> list:
    with open(file_path, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]


def transcribe_file(audio_file_path: str, output_path: str, config: dict, speaker_labels: bool):
    if not os.path.exists(audio_file_path):
        raise FileNotFoundError(f"File not found: {audio_file_path}")

    label = os.path.basename(audio_file_path)
    audio_url = upload_file(audio_file_path)
    transcript_id = start_transcription(audio_url, config)
    result = poll_for_result(transcript_id, label)
    text = format_transcript(result, speaker_labels)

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
        "--language", type=str, default=None,
        help="Language code hint for transcription (e.g., 'en', 'fr', 'es')",
    )
    args = parser.parse_args()

    if not ASSEMBLYAI_API_KEY:
        print("Error: ASSEMBLYAI_API_KEY environment variable not set.", file=sys.stderr)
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
            transcribe_file(audio, output, config, speaker_labels)
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(f"Transcribing {len(pairs)} files in parallel...")
        errors = []
        with ThreadPoolExecutor(max_workers=len(pairs)) as executor:
            futures = {
                executor.submit(transcribe_file, f, o, config, speaker_labels): f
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
