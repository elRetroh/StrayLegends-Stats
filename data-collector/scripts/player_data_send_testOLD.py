from pathlib import Path
import requests

# Sends the locally built player request packet and saves the raw response.
# Keep DXX_CHECK private; set it to the value from your own current capture.
URL = "https://prod-game.survivorio.com/"

BASE_DIRECTORY = Path(__file__).resolve().parents[1]
REQUEST_FILE = BASE_DIRECTORY / "generated" / "requests" / "player_data_request.data"
RESPONSE_FILE = BASE_DIRECTORY / "responses" / "player_data_response.data"

DXX_CHECK = "A29830CEDCE14F47508A72790F847FF2DA9A71029C057CD29C630227BB104D03"

#retro - 2B759EF76400A01F890C8DE2C5FBBA1F15C0B015D5AC63D734B7121B8CCDB0E2
#adeebja - A29830CEDCE14F47508A72790F847FF2DA9A71029C057CD29C630227BB104D03

def main():
    if not REQUEST_FILE.exists():
        raise FileNotFoundError(f"Request packet not found: {REQUEST_FILE}")

    request_body = REQUEST_FILE.read_bytes()
    if len(request_body) < 6:
        raise ValueError("Request is too small to contain the 6-byte packet header.")

    print("Player Data Request Send Test")
    print("=============================")
    print(f"Request body size: {len(request_body)} bytes")
    print(f"Message counter: {int.from_bytes(request_body[0:2], 'little')}")
    print(f"Declared payload length: {int.from_bytes(request_body[2:6], 'little')}")
    print(f"Actual payload length: {len(request_body) - 6}")

    if DXX_CHECK == "PASTE_YOUR_DXXCHECK_VALUE_HERE":
        raise ValueError("Set DXX_CHECK locally before sending; do not share it.")

    headers = {
        "User-Agent": "UnityPlayer/2022.3.62f2 (UnityWebRequest/1.0, libcurl/8.10.1-DEV)",
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "DxxVersion": "5410",
        "DxxHotVersion": "5400",
        "DxxTime": "0",
        "DxxCheck": DXX_CHECK,
        "DxxType": "10117",
        "DxxREQ": "oy7c",
        "GAME_PLATFORM": "Android",
        "Content-Type": "application/octet-stream",
        "X-Unity-Version": "2022.3.62f2",
    }

    print("\nSending request to the captured endpoint...")
    response = requests.put(URL, headers=headers, data=request_body, timeout=30)
    print(f"HTTP status: {response.status_code}")
    response.raise_for_status()

    response_data = response.content
    print(f"Response size: {len(response_data)} bytes")
    if len(response_data) >= 6:
        packet_type = int.from_bytes(response_data[0:2], "little")
        body_length = int.from_bytes(response_data[2:6], "little")
        actual_length = len(response_data) - 6
        print(f"Response packet type: {packet_type}")
        print(f"Declared body length: {body_length}")
        print(f"Actual body length: {actual_length}")
        if body_length != actual_length:
            print("WARNING: response header length does not match received body.")
    else:
        print("WARNING: response is shorter than the 6-byte packet header.")

    RESPONSE_FILE.write_bytes(response_data)
    print(f"Raw response saved to: {RESPONSE_FILE.name}")

if __name__ == "__main__":
    main()
