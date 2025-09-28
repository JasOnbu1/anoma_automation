import asyncio
import aiohttp
import json
import random

# === CONFIG ===
BASE_URL = "https://api.prod.testnet.anoma.net"
CONCURRENCY = 2 # Max concurrent accounts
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


async def get_fitcoins(session, headers):
    async with session.get(f"{BASE_URL}/api/v1/user", headers=headers) as resp:
        data = await resp.json()
        return data.get("fitcoins", 0)


async def buy_garapon(session, headers):
    async with session.post(f"{BASE_URL}/api/v1/garapon/buy", headers=headers, json={"amount": 1}) as resp:
        if resp.status == 200:
            data = await resp.json()
            coupon_id = data["coupons"][0]["id"]
            print(f"✅ Bought 1 ticket → ID: {coupon_id}")
            return coupon_id
        else:
            text = await resp.text()
            print(f"❌ Buy failed: {resp.status} | {text}")
            return None


async def use_ticket(session, headers, ticket_id):
    async with session.put(f"{BASE_URL}/api/v1/garapon/use", headers=headers, json={"id": ticket_id}) as resp:
        if resp.status == 200:
            print(f"🎟️  Used ticket ID: {ticket_id}")
        else:
            text = await resp.text()
            print(f"❌ Failed to use ticket ID: {ticket_id} → {resp.status} | {text}")


async def process_account(account, proxies):
    async with SEM:
        jwt = account["jwt"]
        address = account["address"]
        headers = HEADERS_TEMPLATE.copy()
        headers["Authorization"] = f"Bearer {jwt}"
        proxy = random.choice(proxies)

        timeout = aiohttp.ClientTimeout(total=30)
        connector = aiohttp.TCPConnector(ssl=False)

        async with aiohttp.ClientSession(timeout=timeout, connector=connector) as session:
            try:
                fitcoins = await get_fitcoins(session, headers=headers)
                print(f"[{address[:6]}...] Fitcoins: {fitcoins}")
                ticket_ids = []

                while fitcoins >= 50:
                    ticket_id = await buy_garapon(session, headers=headers)
                    if ticket_id:
                        ticket_ids.append(ticket_id)
                        fitcoins -= 50
                    else:
                        break
                    await asyncio.sleep(1)

                print(f"[{address[:6]}] 🎫 Total tickets bought: {len(ticket_ids)}")

                for tid in ticket_ids:
                    await use_ticket(session, headers=headers, ticket_id=tid)
                    await asyncio.sleep(random.uniform(2, 3))

            except Exception as e:
                print(f"[ERROR] {address[:6]}... - {e}")


async def main():
    accounts = load_tokens()
    proxies = load_proxies()

    tasks = [process_account(acc, proxies) for acc in accounts]
    await asyncio.gather(*tasks)


if __name__ == "__main__":
    asyncio.run(main())
