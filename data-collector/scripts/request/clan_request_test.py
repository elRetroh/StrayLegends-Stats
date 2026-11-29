from pathlib import Path
import subprocess
import sys
import requests

# Files are located beside this script.
BASE_DIRECTORY = Path(__file__).resolve().parents[2]

REQUEST_FILE = BASE_DIRECTORY / "captures" / "requests" / "clan_request.data"
RESPONSE_FILE = BASE_DIRECTORY / "responses" / "clan_response.data"
DECODER_FILE = BASE_DIRECTORY / "scripts" / "decoder" / "clan_decoder.py"
JSON_FILE = BASE_DIRECTORY.parent / "Data" / "clan" / "clan_roster.json"

URL = "https://prod-game.survivorio.com/"

# Insert a currently valid DxxCheck value locally.
DXX_CHECK = "8007454DACE88755E3D0A9201398BE59DDD1FA78DB4105842F7B40597D5BDAFA"


def main():
    if DXX_CHECK == "REPLACE_WITH_CURRENT_DXXCHECK":
        raise ValueError("Set DXX_CHECK before running the script.")

    for file_path in (REQUEST_FILE, DECODER_FILE):
        if not file_path.exists():
            raise FileNotFoundError(f"Required file not found: {file_path}")

    request_body = REQUEST_FILE.read_bytes()
    print(f"Request body size: {len(request_body)} bytes")

    headers = {
        "User-Agent": "UnityPlayer/2022.3.62f2 (UnityWebRequest/1.0, libcurl/8.10.1-DEV)",
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "DxxVersion": "5410",
        "DxxHotVersion": "5400",
        "DxxTime": "0",
        "DxxCheck": DXX_CHECK,
        "DxxType": "30107",
        "DxxREQ": "oy7c",
        "GAME_PLATFORM": "Android",
        "Content-Type": "application/octet-stream",
        "X-Unity-Version": "2022.3.62f2",
    }

    print("Sending Clan request...")
    response = requests.put(
        URL,
        headers=headers,
        data=request_body,
        timeout=30,
    )

    print(f"HTTP status: {response.status_code}")
    response.raise_for_status()

    response_data = response.content
    print(f"Response size: {len(response_data)} bytes")

    if len(response_data) < 6:
        raise ValueError("Response is too small to contain the packet header.")

    packet_type = int.from_bytes(response_data[0:2], "little")
    body_length = int.from_bytes(response_data[2:6], "little")
    actual_length = len(response_data) - 6

    print(f"Packet type: {packet_type}")
    print(f"Declared body length: {body_length}")
    print(f"Actual body length: {actual_length}")

    if body_length != actual_length:
        raise ValueError("Response frame length does not match its header.")

    RESPONSE_FILE.write_bytes(response_data)
    print(f"Response saved to: {RESPONSE_FILE}")

    print("Running Clan decoder...")
    subprocess.run(
        [
            sys.executable,
            str(DECODER_FILE),
            str(RESPONSE_FILE),
            "--output",
            str(JSON_FILE),
        ],
        check=True,
    )


if __name__ == "__main__":
    main()