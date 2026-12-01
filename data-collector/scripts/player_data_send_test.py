from pathlib import Path
import json
import logging
import re
import requests
import time


URL = "https://prod-game.survivorio.com/"

# Find the data-collector folder by locating clan_requests.json.
SCRIPT_DIRECTORY = Path(__file__).resolve().parent

BASE_DIRECTORY = next(
    (
        folder
        for folder in [SCRIPT_DIRECTORY, *SCRIPT_DIRECTORY.parents]
        if (folder / "clan_requests.json").exists()
    ),
    None,
)

if BASE_DIRECTORY is None:
    raise FileNotFoundError(
        "Could not find clan_requests.json in this folder or any parent folder."
    )

PLAYER_LIST_FILE = BASE_DIRECTORY / "clan_requests.json"
TEMPLATE_DIRECTORY = BASE_DIRECTORY / "captures" / "player requests"
RESPONSE_DIRECTORY = BASE_DIRECTORY / "responses" / "player data"
ERROR_LOG_FILE = BASE_DIRECTORY / "player_data_send_test_errors.log"


# Log errors to a text file in data-collector.
logging.basicConfig(
    filename=ERROR_LOG_FILE,
    level=logging.ERROR,
    format="%(asctime)s | %(levelname)s | %(message)s",
    encoding="utf-8",
)


def safe_filename(player_name):
    """Replace characters that are unsuitable for filenames."""
    cleaned_name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", player_name)
    cleaned_name = cleaned_name.strip(" .")
    return cleaned_name or "unknown_player"


def send_player_request(player):
    """Send one player's request and save the raw response."""
    player_name = player["PlayerName"]
    player_id = player["PlayerID"]
    dxx_check = player["DxxCheck"]
    template_name = player["Template"]

    template_file = TEMPLATE_DIRECTORY / template_name

    if not template_file.exists():
        raise FileNotFoundError(f"Request template not found: {template_file}")

    request_body = template_file.read_bytes()

    if len(request_body) < 6:
        raise ValueError(
            f"Request template is too small to contain the 6-byte packet header "
            f"({len(request_body)} bytes)."
        )

    headers = {
        "User-Agent": "UnityPlayer/2022.3.62f2 (UnityWebRequest/1.0, libcurl/8.10.1-DEV)",
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "DxxVersion": "5410",
        "DxxHotVersion": "5400",
        "DxxTime": "0",
        "DxxCheck": dxx_check,
        "DxxType": "10117",
        "DxxREQ": "oy7c",
        "GAME_PLATFORM": "Android",
        "Content-Type": "application/octet-stream",
        "X-Unity-Version": "2022.3.62f2",
    }

    response = requests.put(
        URL,
        headers=headers,
        data=request_body,
        timeout=30,
    )

    # Raise an error for HTTP failure codes so they are logged.
    response.raise_for_status()

    RESPONSE_DIRECTORY.mkdir(parents=True, exist_ok=True)

    output_name = (
        f"{player_id}_response.data"
    )
    response_file = RESPONSE_DIRECTORY / output_name
    response_file.write_bytes(response.content)

    return response_file, len(response.content)


def main():
    if not PLAYER_LIST_FILE.exists():
        raise FileNotFoundError(f"Player list not found: {PLAYER_LIST_FILE}")

    with PLAYER_LIST_FILE.open("r", encoding="utf-8") as file:
        players = json.load(file)

    if not isinstance(players, list):
        raise ValueError("clan_requests.json must contain a JSON list of players.")

    print("Player Data Request Batch")
    print("========================")
    print(f"Players found: {len(players)}")
    print(f"Templates: {TEMPLATE_DIRECTORY}")
    print(f"Responses: {RESPONSE_DIRECTORY}")
    print()

    succeeded = 0
    failed = 0

    for index, player in enumerate(players, start=1):
        player_name = player.get("PlayerName", "Unknown player")
        player_id = player.get("PlayerID", "Unknown ID")
        template_name = player.get("Template", "Unknown template")

        print(f"[{index}/{len(players)}] {player_name} (ID: {player_id})")

        try:
            response_file, response_size = send_player_request(player)

            print(f"  Success — saved {response_size} bytes to {response_file.name}")
            succeeded += 1

        except Exception as error:
            print(f"  FAILED — {error}")
            failed += 1

            logging.error(
                "Player request failed | Player: %s | ID: %s | Template: %s | Error: %s",
                player_name,
                player_id,
                template_name,
                error,
            )

        # Pause before sending the next player's request
        if index < len(players) - 1:
            print("Waiting 5 seconds before the next request...")
            time.sleep(5)

        if index == 29:
            print("Reached 30 requests. Pausing for 5 minutes...")
            time.sleep(300)

        # if len(response_size) == 17:
        #     print(
        #         f"  STOP — received a 17-byte response for {player_name} "
        #         f"(ID: {player_id}). Ending batch."
        #     )

        #     logging.error(
        #         "Batch stopped: 17-byte response | Player: %s | ID: %s | Template: %s",
        #         player_name,
        #         player_id,
        #         template_name
        #     )
        #     break  

    print()
    print("Batch complete")
    print(f"Successful: {succeeded}")
    print(f"Failed: {failed}")

    if failed:
        print(f"See error log: {ERROR_LOG_FILE}")


if __name__ == "__main__":
    main()