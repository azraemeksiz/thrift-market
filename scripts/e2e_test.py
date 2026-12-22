"""End-to-end test of the whole system through the API gateway.

Start the system first (docker compose up --build), then:

    pip install -r scripts/requirements.txt
    python scripts/e2e_test.py                 # default http://localhost:8000
    python scripts/e2e_test.py http://host:port
"""
import asyncio
import json
import sys
import uuid

import httpx
import websockets

BASE = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://localhost:8000"
WS_BASE = BASE.replace("http", "ws", 1)
RUN = uuid.uuid4().hex[:6]  # unique suffix so the test can run many times

passed = 0


def check(condition: bool, name: str, detail: object = "") -> None:
    global passed
    if not condition:
        print(f"  FAIL  {name}  {detail}")
        sys.exit(1)
    passed += 1
    print(f"  ok    {name}")


async def register(client: httpx.AsyncClient, name: str) -> dict:
    r = await client.post("/api/users/register", json={"username": f"{name}_{RUN}", "password": "secret123"})
    check(r.status_code == 201, f"register {name}", r.text)
    data = r.json()
    return {"id": data["user"]["id"], "name": data["user"]["username"], "token": data["access_token"],
            "headers": {"Authorization": f"Bearer {data['access_token']}"}}


async def next_event(ws, timeout: float = 5) -> dict:
    return json.loads(await asyncio.wait_for(ws.recv(), timeout))


async def main() -> None:
    async with httpx.AsyncClient(base_url=BASE, timeout=10) as client:
        print("User Service")
        alice = await register(client, "alice")
        bob = await register(client, "bob")
        carol = await register(client, "carol")
        r = await client.post("/api/users/register", json={"username": alice["name"], "password": "secret123"})
        check(r.status_code == 409, "duplicate username -> 409")
        r = await client.post("/api/users/login", json={"username": alice["name"], "password": "wrong-pass"})
        check(r.status_code == 401, "wrong password -> 401")
        r = await client.post("/api/users/login", json={"username": alice["name"], "password": "secret123"})
        check(r.status_code == 200 and "access_token" in r.json(), "login -> token")
        r = await client.get("/api/users/me", headers=alice["headers"])
        check(r.json()["id"] == alice["id"], "GET /users/me with JWT")

        print("Listing Service")
        new_listing = {"title": f"Denim jacket {RUN}", "description": "Barely worn", "category": "outerwear",
                       "size": "M", "condition": "like_new", "price": 35.5}
        r = await client.post("/api/listings", json=new_listing)
        check(r.status_code == 401, "create without token -> 401")
        r = await client.post("/api/listings", json={**new_listing, "size": "HUGE"}, headers=alice["headers"])
        check(r.status_code == 422, "invalid size -> 422")
        r = await client.post("/api/listings", json=new_listing, headers=alice["headers"])
        check(r.status_code == 201, "create listing", r.text)
        listing = r.json()
        check(listing["seller_name"] == alice["name"], "seller name fetched from User Service")
        r = await client.get("/api/listings", params={"q": RUN, "size": "M"})
        check([l["id"] for l in r.json()] == [listing["id"]], "search + size filter")
        r = await client.patch(f"/api/listings/{listing['id']}", json={"price": 30}, headers=bob["headers"])
        check(r.status_code == 403, "other user cannot edit -> 403")
        r = await client.patch(f"/api/listings/{listing['id']}", json={"price": 30}, headers=alice["headers"])
        check(r.json()["price"] == 30, "owner edits price")

        print("Internal endpoints are not public")
        r = await client.post(f"/internal/listings/{listing['id']}/sell")
        check(r.status_code != 200 or "status" not in r.text, "gateway does not route /internal", r.status_code)
        r = await client.get(f"/api/listings/{listing['id']}")
        check(r.json()["status"] == "active", "listing still active")

        print("Message Service (WebSocket)")
        try:
            async with websockets.connect(f"{WS_BASE}/ws?token=bad") as ws:
                await ws.recv()
            check(False, "bad token rejected")
        except (websockets.InvalidStatus, websockets.ConnectionClosed):
            check(True, "bad token rejected")

        async with websockets.connect(f"{WS_BASE}/ws?token={alice['token']}") as alice_ws, \
                   websockets.connect(f"{WS_BASE}/ws?token={bob['token']}") as bob_ws:
            await bob_ws.send(json.dumps({"type": "message", "to": alice["id"], "content": "Is it available?",
                                          "listing_id": listing["id"]}))
            got = await next_event(alice_ws)
            check(got["type"] == "message" and got["message"]["content"] == "Is it available?",
                  "alice receives bob's message live")
            echo = await next_event(bob_ws)
            check(echo["message"]["id"] == got["message"]["id"], "bob receives his own message back")
            await alice_ws.send(json.dumps({"type": "message", "to": bob["id"], "content": "Yes!"}))
            check((await next_event(bob_ws))["message"]["content"] == "Yes!", "bob receives the reply live")
            await next_event(alice_ws)  # alice's echo
            await alice_ws.send("not json")
            check((await next_event(alice_ws))["type"] == "error", "invalid message -> error event")

            r = await client.get(f"/api/messages/with/{alice['id']}", headers=bob["headers"])
            check([m["content"] for m in r.json()] == ["Is it available?", "Yes!"], "chat history saved")
            r = await client.get("/api/messages/conversations", headers=alice["headers"])
            conv = r.json()[0]
            check(conv["partner_id"] == bob["id"] and conv["online"], "conversation list + online status")

            print("Order Service")
            r = await client.post("/api/orders", json={"listing_id": listing["id"]}, headers=alice["headers"])
            check(r.status_code == 400, "cannot buy own listing -> 400")
            r = await client.post("/api/orders", json={"listing_id": 999999}, headers=bob["headers"])
            check(r.status_code == 404, "unknown listing -> 404")

            # Bob and Carol press "Buy" at the same moment: exactly one may win.
            results = await asyncio.gather(
                client.post("/api/orders", json={"listing_id": listing["id"]}, headers=bob["headers"]),
                client.post("/api/orders", json={"listing_id": listing["id"]}, headers=carol["headers"]),
            )
            codes = sorted(r.status_code for r in results)
            check(codes == [201, 409], "two buyers at once -> one 201, one 409", codes)
            winner = bob if results[0].status_code == 201 else carol

            event = await next_event(alice_ws)
            check(event["type"] == "notification" and event["event"] == "listing_sold"
                  and event["data"]["buyer_name"] == winner["name"], "seller gets 'sold' notification live")

        r = await client.get(f"/api/listings/{listing['id']}")
        check(r.json()["status"] == "sold", "listing is now sold")
        r = await client.patch(f"/api/listings/{listing['id']}", json={"price": 1}, headers=alice["headers"])
        check(r.status_code == 409, "sold listing cannot be edited -> 409")
        r = await client.get("/api/orders/me", headers=winner["headers"])
        check(len(r.json()) == 1 and r.json()[0]["listing_title"] == new_listing["title"], "buyer's order history")
        r = await client.get("/api/orders/sales", headers=alice["headers"])
        check(len(r.json()) == 1 and r.json()[0]["buyer_id"] == winner["id"], "seller's sales history")
        r = await client.get("/api/listings", params={"q": RUN})
        check(r.json() == [], "sold listing hidden from browse")

        print("Client")
        r = await client.get("/orders")
        check(r.status_code == 200 and '<div id="root">' in r.text, "gateway serves React app for client routes")

    print(f"\nAll {passed} checks passed.")


if __name__ == "__main__":
    asyncio.run(main())
