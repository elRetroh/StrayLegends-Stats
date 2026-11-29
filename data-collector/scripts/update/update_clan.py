from pathlib import Path
import subprocess
import sys

BASE_DIRECTORY = Path(__file__).resolve().parents[2]

FETCHER = BASE_DIRECTORY / "scripts" / "request" / "clan_request_test.py"


def main():
    print("Stray Legends - Clan Automated Updater")
    print("=====================================")

    if not FETCHER.exists():
        raise FileNotFoundError(f"Required script not found: {FETCHER}")

    print(f"\nRunning {FETCHER.name}...")
    print("=" * 40)

    subprocess.run(
        [sys.executable, str(FETCHER)],
        cwd=BASE_DIRECTORY,
        check=True,
    )

    print("\nCLAN UPDATE COMPLETE!")
    print("Latest clan roster data has been saved.")


if __name__ == "__main__":
    main()