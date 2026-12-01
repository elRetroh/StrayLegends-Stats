#!/usr/bin/env python3
"""Run the Stray Legends player-data request and decoder in sequence.

The script locates the data-collector directory by finding:
    scripts/request/player_data_sent_test.py
    scripts/decoder/player_data_decoder.py

It can be placed anywhere inside the data-collector directory tree.
"""

from pathlib import Path
import subprocess
import sys


def find_data_collector_root() -> Path:
    script_path = Path(__file__).resolve()

    for candidate in (script_path.parent, *script_path.parents):
        fetcher = candidate / "scripts" / "request" / "player_data_sent_test.py"
        decoder = candidate / "scripts" / "decoder" / "player_data_decoder.py"

        if fetcher.is_file() and decoder.is_file():
            return candidate

    raise FileNotFoundError(
        "Could not locate data-collector root. Expected both "
        "'scripts/request/player_data_sent_test.py' and "
        "'scripts/decoder/player_data_decoder.py' in the same data-collector folder."
    )


def run_script(script: Path, working_directory: Path) -> None:
    print(f"\nRunning {script.name}...")
    print("=" * 40)

    result = subprocess.run(
        [sys.executable, str(script)],
        cwd=working_directory,
        check=False,
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"{script.name} failed with exit code {result.returncode}. "
            "The update was stopped; the decoder was not run if the request step failed."
        )

    print(f"\n{script.name} completed successfully.")


def main() -> int:
    try:
        base_directory = find_data_collector_root()
        fetcher = base_directory / "scripts" / "request" / "player_data_sent_test.py"
        decoder = base_directory / "scripts" / "decoder" / "player_data_decoder.py"

        print("Stray Legends - Player Data Updater")
        print("==================================")

        # Step 1: Send requests and save response captures.
        run_script(fetcher, base_directory)

        # Step 2: Decode the response captures into player JSON files.
        run_script(decoder, base_directory)

        print("\nPLAYER DATA UPDATE COMPLETE!")
        return 0

    except (FileNotFoundError, RuntimeError) as error:
        print(f"\nPLAYER DATA UPDATE FAILED: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
