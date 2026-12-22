# 03 Communication

[Index](README.md) · [01 Overview](01-overview.md) · [02 Architecture](02-architecture.md) · [03 Communication](03-communication.md) · [04 Data model](04-data-model.md) · [05 API](05-api-reference.md) · [06 Running & testing](06-running-and-testing.md)

The system uses two kinds of communication:

| Kind | Where | Why |
|---|---|---|
| **Synchronous REST (HTTP/JSON)** | Browser → gateway → services, and service → service | Request/response operations: login, create listing, buy |
| **Real-time WebSocket** | Browser ↔ gateway ↔ Message Service | Server pushes chat messages and notifications the moment they happen, without reloading the page |

## Register and log in

```mermaid
sequenceDiagram
    autonumber
    actor U as User
    participant C as React client
    participant G as API Gateway
    participant US as User Service
    participant S as Any other service

    U->>C: Enter username + password
    C->>G: POST /api/users/login
    G->>US: POST /users/login
    alt correct password
        US->>US: bcrypt check, create JWT (sub, username, exp)
        US-->>G: 200 {access_token, user}
        G-->>C: 200 {access_token, user}
        C->>C: save token in localStorage
    else wrong password
        US-->>G: 401 Wrong username or password
        G-->>C: 401 Wrong username or password
    end
    C->>G: later requests with "Authorization: Bearer <token>"
    G->>S: forward
    S->>S: verify JWT with shared secret (no call to User Service)
```

## Purchase flow

When a buyer presses "Buy", the Order Service checks the JWT locally, asks the Listing Service about the
listing, marks it as sold **atomically**, saves the order and notifies the seller in real time.

```mermaid
sequenceDiagram
    autonumber
    actor Buyer
    participant C as React client
    participant G as API Gateway
    participant O as Order Service
    participant L as Listing Service
    participant ODB as Order DB
    participant M as Message Service
    actor Seller as Seller (browser)

    Buyer->>C: Press "Buy now"
    C->>G: POST /api/orders {listing_id} (JWT)
    G->>O: POST /orders
    O->>O: validate JWT with shared secret
    O->>L: GET /listings/{id}
    L-->>O: listing (seller, price, status)

    alt own listing
        O-->>G: 400 You cannot buy your own listing
        G-->>C: 400
    else listing active
        O->>L: POST /internal/listings/{id}/sell (X-Internal-Key)
        Note over L: UPDATE ... SET status='sold'<br/>WHERE id=? AND status='active'
        alt this buyer won
            L-->>O: 200 OK
            O->>ODB: save order
            O->>M: POST /internal/notifications (listing_sold)
            M-)Seller: listing_sold event (WebSocket, via gateway)
            O-->>G: 201 Created (order)
            G-->>C: 201 Created (order)
            C-->>Buyer: Purchase successful
        else another buyer was faster
            L-->>O: 409 Conflict
            O-->>G: 409 Listing is already sold
            G-->>C: 409 Conflict
        end
    else already sold
        O-->>G: 409 Listing is already sold
        G-->>C: 409 Conflict
    end
```

### Two buyers at the same time

Checking `status == "active"` and then setting it to `sold` in two separate steps is not safe: two buyers could
both see "active" and both buy. Therefore the Listing Service changes the status with **one conditional
UPDATE**. The database executes the two UPDATEs one after another; the first changes 1 row (wins), the second
changes 0 rows and gets `409 Conflict`. As a second safety net, `orders.listing_id` is `UNIQUE`.
This case is covered by the end-to-end test ("two buyers at once → one 201, one 409").

### If saving the order fails

The listing is already marked as sold in another database, so a normal transaction cannot be rolled back. The
Order Service runs a **compensation step**: it calls `POST /internal/listings/{id}/release`, which sets the
listing back to `active`, and returns `500`.

## Live chat (real time)

```mermaid
sequenceDiagram
    autonumber
    actor B as Buyer (browser)
    participant G as API Gateway
    participant M as Message Service
    participant U as User Service
    participant DB as Message DB
    actor S as Seller (browser)

    B->>G: open WebSocket /ws?token=JWT
    G->>M: forward upgrade
    M->>M: verify JWT, register connection for buyer
    S->>G: open WebSocket /ws?token=JWT (same way)

    B->>G: {"type":"message","to":seller_id,"content":"Is it available?","listing_id":3}
    G->>M: forward frame
    M->>U: GET /users/{seller_id} (cached after first call)
    U-->>M: {id, username}
    M->>DB: save message
    par to receiver
        M-)G: message event
        G-)S: message event (WebSocket)
    and back to sender (all tabs)
        M-)G: message event
        G-)B: message event (WebSocket)
    end
    Note over S: Message appears instantly, toast + unread badge if chat is not open
```

When a chat page opens, the client loads the earlier messages over REST (`GET /api/messages/with/{id}`), then
only listens to the WebSocket for new ones.

### WebSocket events

| Direction | Event | Example |
|---|---|---|
| client → server | send a message | `{"type":"message","to":7,"content":"Hi!","listing_id":3}` |
| server → client | new message (to receiver and sender) | `{"type":"message","message":{"id":1,"sender_id":2,...}}` |
| server → client | item sold | `{"type":"notification","event":"listing_sold","data":{"listing_title":"...","buyer_name":"..."}}` |
| server → client | error | `{"type":"error","detail":"Receiver not found"}` |

### Reconnect

If the connection drops (for example the Message Service restarts), the client shows a grey dot in the navbar
and reconnects automatically after 1 s, 2 s, 4 s … (at most 10 s). The chat history is stored in the database,
so nothing is lost.

## When a service is down

| Down | Effect |
|---|---|
| User Service | No new logins. Logged-in users keep working (JWT is checked locally). New listings use the name from the JWT. |
| Listing Service | Browsing and buying fail (`503` from the Order Service). Chat still works. |
| Order Service | Buying fails. Browsing and chat still work. |
| Message Service | No chat and no live notifications. Buying still works (notification is best effort). |
