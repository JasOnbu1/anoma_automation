import json
import time
import random
import asyncio
import aiohttp

# === CONFIG ===
FARM_URL = "https://api.prod.testnet.anoma.net/api/v1/fitcoin"
CONCURRENCY = 5 # Max number of parallel accounts
HEADERS_TEMPLATE = {
    "accept": "*/*",
    "accept-language": "en-US,en;q=0.9,vi;q=0.8",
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


# === Load JWTs ===
def load_auth_data(path="fitcoin_results.json"):
    with open(path, "r") as f:
        return json.load(f)


# === Farm Function ===
async def farm_fitcoin(session, jwt, address, proxy=None):
    headers = HEADERS_TEMPLATE.copy()
    headers["authorization"] = f"Bearer {jwt}"

    count = 0
    loop = 0

    while count < 2155:
        try:
            async with session.post(FARM_URL, headers=headers, proxy=proxy, json={}) as resp:
                text = await resp.text()
                if resp.status == 429 and "day limit reached" in text:
                    print(f"[🚫] {address} - 429: Day limit reached → stopping")
                    break
                print(f"[{address[:6]}...] ⛏️ {resp.status} | {text}")
        except Exception as e:
            print(f"[⚠️] {address[:6]}... Error: {e}")

        await asyncio.sleep(random.uniform(0.005, 0.015))
        count += 1
        loop += 1

        if loop % 100 == 0:
            sleep_time = random.uniform(1, 3)
            print(f"[{address[:6]}] ✅ 100 loops done. Sleeping {sleep_time:.2f}s")
            await asyncio.sleep(sleep_time)
            loop = 0


# === Wrapper with Semaphore ===
async def process_account(auth_entry, proxies, sem):
    async with sem:
        address = auth_entry["address"]
        jwt = auth_entry["jwt"]
        proxy = random.choice(proxies) if proxies else None

        timeout = aiohttp.ClientTimeout(total=30)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            await farm_fitcoin(session, jwt, address, proxy)


# === Main Runner ===
async def main():
    auth_data = load_auth_data("fitcoin_results.json")
    proxies = load_proxies("proxy.txt")
    sem = asyncio.Semaphore(CONCURRENCY)

    tasks = [process_account(entry, proxies, sem) for entry in auth_data]
    await asyncio.gather(*tasks)

    print(f"\n✅ Done farming Fitcoin for {len(auth_data)} accounts.")


if __name__ == "__main__":
    asyncio.run(main())
