#!/usr/bin/env python3
"""Run the Stray Legends player-data request and decoder in sequence.

The script locates the data-collector directory by finding:
    scripts/player_data_send_test.py
    scripts/decoder/player_data_decoder.py

It can be placed anywhere inside the data-collector directory tree.
"""

from pathlib import Path
import argparse
from datetime import datetime
import json
import subprocess
import sys


def find_data_collector_root() -> Path:
    script_path = Path(__file__).resolve()

    for candidate in (script_path.parent, *script_path.parents):
        fetcher = candidate / "scripts" / "player_data_send_test.py"
        decoder = candidate / "scripts" / "decoder" / "player_data_decoder.py"

        if fetcher.is_file() and decoder.is_file():
            return candidate

    raise FileNotFoundError(
        "Could not locate data-collector root. Expected both "
        "'scripts/player_data_send_test.py' and "
        "'scripts/decoder/player_data_decoder.py' in the same data-collector folder."
    )


def run_script(
    script: Path,
    working_directory: Path,
    *arguments: str,
    capture_output: bool = False,
) -> subprocess.CompletedProcess[str]:
    print(f"\nRunning {script.name}...")
    print("=" * 40)

    result = subprocess.run(
        [sys.executable, str(script), *arguments],
        cwd=working_directory,
        capture_output=capture_output,
        text=True,
        check=False,
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"{script.name} failed with exit code {result.returncode}. "
            "The update was stopped; the decoder was not run if the request step failed."
        )

    print(f"\n{script.name} completed successfully.")
    return result


def decode_player_responses(
    decoder: Path,
    base_directory: Path,
    response_files: list[Path],
) -> int:
    """Decode responses and write the JSON files consumed by the website."""
    arguments = [str(path) for path in response_files] + ["--json"]
    result = run_script(
        decoder,
        base_directory,
        *arguments,
        capture_output=True,
    )

    if result.stderr:
        print(result.stderr, file=sys.stderr, end="")

    try:
        decoded_results = json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise RuntimeError(
            f"The decoder did not return valid JSON: {error}"
        ) from error

    if not isinstance(decoded_results, list):
        raise RuntimeError("The decoder returned JSON, but not a list of results.")

    profiles = [
        result for result in decoded_results
        if isinstance(result, dict) and result.get("type") == "profile"
    ]

    output_directory = base_directory.parent / "Data" / "player"
    output_directory.mkdir(parents=True, exist_ok=True)

    decoded_at = datetime.now().astimezone().isoformat(timespec="seconds")
    for profile in profiles:
        player_id = profile.get("player_id")
        if not isinstance(player_id, int):
            print(
                "Skipping decoded profile without an integer player_id.",
                file=sys.stderr,
            )
            continue

        profile.setdefault("source_file", profile.get("file"))
        profile["decoded_at"] = decoded_at
        profile.pop("file", None)

        output_file = output_directory / f"{player_id}.json"
        output_file.write_text(
            json.dumps(profile, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    print(
        f"Decoded {len(profiles)} profile(s) into {output_directory}.",
    )
    return len(profiles)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Fetch player data and update the website's player JSON files."
    )
    parser.add_argument(
        "--decode-only",
        action="store_true",
        help="Skip network requests and decode existing response captures.",
    )
    args = parser.parse_args()

    try:
        base_directory = find_data_collector_root()
        fetcher = base_directory / "scripts" / "player_data_send_test.py"
        decoder = base_directory / "scripts" / "decoder" / "player_data_decoder.py"

        print("Stray Legends - Player Data Updater")
        print("==================================")

        if not args.decode_only:
            # Step 1: Send requests and save response captures.
            run_script(fetcher, base_directory)
        else:
            print("Skipping player requests (--decode-only).")

        response_directory = base_directory / "responses" / "player data"
        response_files = sorted(response_directory.glob("*_response.data"))
        if not response_files:
            raise FileNotFoundError(
                f"No player response files found in {response_directory}"
            )

        # Step 2: Decode the response captures into website player JSON files.
        decode_player_responses(decoder, base_directory, response_files)

        print("\nPLAYER DATA UPDATE COMPLETE!")
        return 0

    except (FileNotFoundError, RuntimeError) as error:
        print(f"\nPLAYER DATA UPDATE FAILED: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
