import asyncio
import aiohttp
import json
import random

# === CONFIG ===
BASE_URL = "https://api.prod.testnet.anoma.net"
CONCURRENCY = 5
SEM = asyncio.Semaphore(CONCURRENCY)

HEADERS_TEMPLATE = {
    "accept": "*/*",
    "accept-language": "vi-VN,vi;q=0.9,fr-FR;q=0.8,fr;q=0.7,en-US;q=0.6,en;q=0.5",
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


def load_tokens(path="fitcoin_results.json"):
    with open(path, "r") as f:
        return json.load(f)


def load_proxies(path="proxy.txt"):
    with open(path, "r") as f:
        return [line.strip() for line in f if line.strip()]


async def get_claimable_ids(session, headers):
    url = f"{BASE_URL}/api/v1/explorer"
    async with session.get(url, headers=headers) as resp:
        data = await resp.json()
        return [point["id"] for point in data.get("daily_points", []) if not point.get("claimed", True)]


async def claim_id(session, headers, claim_id):
    url = f"{BASE_URL}/api/v1/explorer/claim"
    async with session.post(url, headers=headers, json={"id": claim_id}) as resp:
        if resp.status == 200:
            await asyncio.sleep(random.uniform(1, 2))  # Random delay to avoid rate limits
            print(f"✅ Claimed ID: {claim_id}")
        else:
            text = await resp.text()
            print(f"❌ Failed to claim {claim_id}: {resp.status} | {text}")


async def process_account(account, proxies):
    async with SEM:
        jwt = account["jwt"]
        address = account["address"]
        headers = HEADERS_TEMPLATE.copy()
        headers["authorization"] = f"Bearer {jwt}"
        proxy = random.choice(proxies)

        timeout = aiohttp.ClientTimeout(total=30)
        connector = aiohttp.TCPConnector(ssl=False)

        async with aiohttp.ClientSession(timeout=timeout, connector=connector) as session:
            try:
                claimable = await get_claimable_ids(session, headers=headers)
                print(f"[{address[:6]}...] 🎯 Claimable IDs: {len(claimable)}")

                for claim_id_value in claimable:
                    await claim_id_and_sleep(session, headers, claim_id_value)

            except Exception as e:
                print(f"[ERROR] {address[:6]}... - {e}")


async def claim_id_and_sleep(session, headers, claim_id_value):
    await claim_id(session, headers, claim_id_value)
    await asyncio.sleep(random.uniform(1, 2)) # Optional delay between claims


async def main():
    accounts = load_tokens()
    proxies = load_proxies()

    tasks = [process_account(acc, proxies) for acc in accounts]
    await asyncio.gather(*tasks)


if __name__ == "__main__":
    asyncio.run(main())
