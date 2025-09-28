import json
import time
import asyncio
import random
from eth_account import Account
from eth_account.messages import encode_defunct
from aiohttp import ClientSession, TCPConnector, ClientTimeout

# === CONFIG ===
BASE_URL = "https://api.prod.testnet.anoma.net/api/v1/user/metamask-auth"
OUTPUT_FILE = "fitcoin_results.json"
HEADERS_TEMPLATE = {
    "accept": "*/*",
    "accept-language": "en-US,en;q=0.9",
    "content-type": "application/json",
    "origin": "https://testnet.anoma.net",
    "priority": "u=1, i",
    "referer": "https://testnet.anoma.net/",
    "sec-ch-ua": '"Not)A;Brand";v="8", "Chromium";v="138", "Google Chrome";v="138"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "same-site",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36"
}


# === Load Proxies ===
def load_proxies(path="proxy.txt"):
    with open(path, "r") as f:
        return [line.strip() for line in f if line.strip()]


# === Auth Function ===
async def login_with_privatekey(private_key, proxy):
    try:
        acct = Account.from_key(private_key)
        address = acct.address
        nonce = str(int(time.time() * 1000))

        message_text = (
            f"Welcome to the Anoma Testnet!\n\nSign this message to authenticate with your wallet.\n\n"
            f"Address: {address}\nNonce: {nonce}"
        )
        message = encode_defunct(text=message_text)
        signature = Account.sign_message(message, private_key).signature.hex()

        payload = {
            "address": address,
            "message": message_text,
            "signature": signature
        }

        headers = HEADERS_TEMPLATE.copy()

        timeout = ClientTimeout(total=30)
        connector = TCPConnector(ssl=False)
        async with ClientSession(timeout=timeout, connector=connector) as session:
            async with session.post(BASE_URL, headers=headers, json=payload, proxy=proxy) as resp:
                data = await resp.json()
                if data.get("success"):
                    print(f"[✅] Auth success: {address}")
                    return {
                        "address": address,
                        "private_key": private_key,
                        "jwt": data["jwt"]
                    }
                else:
                    print(f"[❌] {address} - response: {data}")
    except Exception as e:
        print(f"[ERROR] {private_key[:10]}... - {e}")
    return None


# === MAIN RUNNER ===
async def main():
    with open("privatekeys.txt", "r") as f:
        private_keys = [line.strip() for line in f if line.strip()]

    proxies = load_proxies()
    if not proxies:
        raise Exception("proxy.txt is empty!")

    tasks = []
    for pk in private_keys:
        proxy = random.choice(proxies)
        tasks.append(login_with_privatekey(pk, proxy))

    results = await asyncio.gather(*tasks)
    valid = [r for r in results if r]

    with open(OUTPUT_FILE, "w") as f:
        json.dump(valid, f, indent=2)
    print(f"\n✅ Saved {len(valid)} accounts to {OUTPUT_FILE}")


if __name__ == "__main__":
    asyncio.run(main())
