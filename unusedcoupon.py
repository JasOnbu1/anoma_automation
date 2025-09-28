import asyncio
import aiohttp
import json
import random

# === CONFIG ===
BASE_URL = "https://api.prod.testnet.anoma.net"
CONCURRENCY = 2  # Max concurrent accounts
SEM = asyncio.Semaphore(CONCURRENCY)

HEADERS_TEMPLATE = {
    "Referer": "https://testnet.anoma.net/",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
    "Content-Type": "application/json",
    "sec-ch-ua-platform": "\"Windows\"",
    "sec-ch-ua": "\"Not)A;Brand\";v=\"8\", \"Chromium\";v=\"138\", \"Google Chrome\";v=\"138\"",
    "sec-ch-ua-mobile": "?0"
}

def load_tokens(path="fitcoin_results.json"):
    with open(path, "r") as f:
        return json.load(f)

def load_proxies(path="proxy.txt"):
    with open(path, "r") as f:
        return [line.strip() for line in f if line.strip()]

# === API CALLS ===
async def get_coupons(session, headers):
    async with session.get(f"{BASE_URL}/api/v1/garapon", headers=headers) as resp:
        if resp.status == 200:
            return await resp.json()
        else:
            text = await resp.text()
            print(f"❌ Failed to fetch coupons: {resp.status} | {text}")
            return {"coupons": []}

async def use_ticket(session, headers, ticket_id):
    async with session.put(f"{BASE_URL}/api/v1/garapon/use", headers=headers, json={"id": ticket_id}) as resp:
        if resp.status == 200:
            data = await resp.json()
            prize = data.get("prize")
            amount = data.get("prize_amount")
            print(f"🎟️ Used ticket {ticket_id} → Prize: {prize} {amount}")
        else:
            text = await resp.text()
            print(f"❌ Failed to use ticket {ticket_id} → {resp.status} | {text}")

# === MAIN FLOW PER ACCOUNT ===
async def process_account(account, proxies):
    async with SEM:
        jwt = account["jwt"]
        address = account.get("address", "unknown")
        headers = HEADERS_TEMPLATE.copy()
        headers["Authorization"] = f"Bearer {jwt}"
        proxy = random.choice(proxies) if proxies else None

        timeout = aiohttp.ClientTimeout(total=30)
        connector = aiohttp.TCPConnector(ssl=False)

        async with aiohttp.ClientSession(timeout=timeout, connector=connector) as session:
            try:
                coupons_data = await get_coupons(session, headers=headers)
                coupons = coupons_data.get("coupons", [])

                unused = [c for c in coupons if not c.get("used", True)]
                print(f"[{address[:6]}...] Found {len(unused)} unused coupons")

                for c in unused:
                    await use_ticket(session, headers=headers, ticket_id=c["id"])
                    await asyncio.sleep(random.uniform(1, 2))

            except Exception as e:
                print(f"[ERROR] {address[:6]}... - {e}")

# === ENTRYPOINT ===
async def main():
    accounts = load_tokens()
    proxies = load_proxies()
    tasks = [process_account(acc, proxies) for acc in accounts]
    await asyncio.gather(*tasks)

if __name__ == "__main__":
    asyncio.run(main())
