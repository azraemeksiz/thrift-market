# 06 Running and testing

[Index](README.md) · [01 Overview](01-overview.md) · [02 Architecture](02-architecture.md) · [03 Communication](03-communication.md) · [04 Data model](04-data-model.md) · [05 API](05-api-reference.md) · [06 Running & testing](06-running-and-testing.md)

## Start

Requirements: Docker Desktop.

```bash
cd project
cp .env.example .env          # change the secrets if you want
docker compose up --build     # first start takes a few minutes
```

Open **http://localhost:8000**. If port 8000 is busy, set `GATEWAY_PORT` in `.env` to another port.

```bash
docker compose logs -f order-service   # logs of one service
docker compose down                    # stop
docker compose down -v                 # stop and delete all data
```

## Client development (optional)

With the backend running in Docker, the client can run with hot reload:

```bash
cd client
npm install
npm run dev                    # http://localhost:5173, /api and /ws are proxied to :8000
```

## Automated end-to-end test

`scripts/e2e_test.py` runs against the running system through the gateway, exactly like a client would. It
registers three users and checks every service, the WebSocket chat, the real-time "sold" notification and
two buyers buying the same item at the same moment.

```bash
pip install -r scripts/requirements.txt
python scripts/e2e_test.py
```

Result:

```
User Service
  ok    register alice
  ok    register bob
  ok    register carol
  ok    duplicate username -> 409
  ok    wrong password -> 401
  ok    login -> token
  ok    GET /users/me with JWT
Listing Service
  ok    create without token -> 401
  ok    invalid size -> 422
  ok    create listing
  ok    seller name fetched from User Service
  ok    search + size filter
  ok    other user cannot edit -> 403
  ok    owner edits price
Internal endpoints are not public
  ok    gateway does not route /internal
  ok    listing still active
Message Service (WebSocket)
  ok    bad token rejected
  ok    alice receives bob's message live
  ok    bob receives his own message back
  ok    bob receives the reply live
  ok    invalid message -> error event
  ok    chat history saved
  ok    conversation list + online status
Order Service
  ok    cannot buy own listing -> 400
  ok    unknown listing -> 404
  ok    two buyers at once -> one 201, one 409
  ok    seller gets 'sold' notification live
  ok    listing is now sold
  ok    sold listing cannot be edited -> 409
  ok    buyer's order history
  ok    seller's sales history
  ok    sold listing hidden from browse
Client
  ok    gateway serves React app for client routes

All 33 checks passed.
```

## Manual demo (two browsers)

Use a normal window and a private window, so two users can be logged in at the same time.

1. **Window A:** sign up as `alice`, press **Sell**, create a listing.
2. **Window B:** sign up as `bob`, open alice's listing, press **Message seller**, send a message.
3. **Window A:** a toast and an unread badge appear immediately; open **Messages** and reply. Bob sees the reply
   without reloading.
4. **Window B:** press **Buy now**.
5. **Window A:** a "bob bought …" toast appears; **Orders → Sales** shows the sale.
6. **Window B:** **Orders → Purchases** shows the purchase; the listing shows **SOLD**.
7. Real-time resilience: `docker compose restart message-service`. The green dot in the navbar turns grey and
   back to green when the client reconnects.
