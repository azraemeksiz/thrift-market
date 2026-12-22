# 02 Architecture

[Index](README.md) · [01 Overview](01-overview.md) · [02 Architecture](02-architecture.md) · [03 Communication](03-communication.md) · [04 Data model](04-data-model.md) · [05 API](05-api-reference.md) · [06 Running & testing](06-running-and-testing.md)

The marketplace is built as **four independent FastAPI microservices**. Each service owns its own PostgreSQL
database, and no service ever reads another service's database: if a service needs data it does not own, it asks
the owning service over REST.

Solid arrows are calls where the caller waits for the answer (sync). Dotted arrows are WebSocket traffic or
notifications that are sent without waiting (async).

## System overview

The browser talks only to the **Nginx API Gateway**. The gateway serves the React client and forwards
`/api/...` requests and the `/ws` WebSocket to the right service. Services talk to each other over REST/HTTP.
Every service checks the JWT by itself with the shared secret key, so no service calls the User Service to
validate a token.

```mermaid
flowchart TB
    Browser["Web client<br/>[container: React, Vite]<br/>browse · sell · buy · inbox"]
    Gateway["API Gateway<br/>[container: Nginx]<br/>serves client · routes /api · proxies /ws"]

    subgraph Services["FastAPI microservices (Python)"]
        direction LR
        User["User Service<br/>[container: FastAPI]<br/>register, login, JWT"]
        Listing["Listing Service<br/>[container: FastAPI]<br/>listings: size, price, status"]
        Order["Order Service<br/>[container: FastAPI]<br/>purchases, order history"]
        Message["Message Service<br/>[container: FastAPI, WebSocket]<br/>live chat, notifications"]
    end

    UserDB[("User DB<br/>PostgreSQL")]
    ListingDB[("Listing DB<br/>PostgreSQL")]
    OrderDB[("Order DB<br/>PostgreSQL")]
    MessageDB[("Message DB<br/>PostgreSQL")]

    Browser -->|"loads the app, sends REST requests with JWT (HTTP, sync)"| Gateway
    Browser <-.->|"chat + notifications (WebSocket, async)"| Gateway
    Gateway -->|"forwards /api/users (HTTP, sync)"| User
    Gateway -->|"forwards /api/listings (HTTP, sync)"| Listing
    Gateway -->|"forwards /api/orders (HTTP, sync)"| Order
    Gateway -->|"forwards /api/messages (HTTP, sync)"| Message
    Gateway <-.->|"forwards /ws (WebSocket, async)"| Message

    Order -->|"reads listing, marks it sold (HTTP, sync)"| Listing
    Order -.->|"item sold notification (HTTP, fire and forget)"| Message
    Listing -->|"reads seller name (HTTP, sync)"| User
    Message -->|"reads receiver name (HTTP, sync)"| User

    User -->|"SQL"| UserDB
    Listing -->|"SQL"| ListingDB
    Order -->|"SQL"| OrderDB
    Message -->|"SQL"| MessageDB
```

## Services

| Service | Responsibility | Owns | Calls |
|---|---|---|---|
| **User Service** | Registration, login, password hashing (bcrypt), issuing JWTs, public user profile | `users` | – |
| **Listing Service** | Create, edit, delete and search listings; atomic "mark as sold" | `listings` | User Service (seller name) |
| **Order Service** | Buying a listing, purchase and sales history | `orders` | Listing Service, Message Service |
| **Message Service** | WebSocket hub: live chat and real-time notifications, chat history | `messages` | User Service (receiver name) |
| API Gateway | Single entry point, routing, serving the client (infrastructure, not counted as a service) | – | all services |

## Deployment

Everything runs in Docker with one `docker compose up --build`. Only the gateway publishes a port; services and
databases are reachable only inside the Docker network.

```mermaid
flowchart LR
    subgraph Host["Host machine"]
        Port[":8000"]
        subgraph Docker["Docker network"]
            GW["gateway<br/>nginx:1.27 + React build"]
            US["user-service"] --- UDB[("user-db")]
            LS["listing-service"] --- LDB[("listing-db")]
            OS["order-service"] --- ODB[("order-db")]
            MS["message-service"] --- MDB[("message-db")]
        end
    end
    Port --> GW
    GW --> US & LS & OS & MS
```

## Security model

| Concern | Solution |
|---|---|
| Passwords | Hashed with bcrypt, never stored or returned in plain text |
| Authentication | JWT (HS256, 24 h) issued by the User Service, sent as `Authorization: Bearer <token>` |
| Token check | Each service verifies the signature and expiry itself with the shared `JWT_SECRET` |
| WebSocket auth | Browsers cannot set headers on a WebSocket, so the token is sent as `/ws?token=...`; invalid token → connection refused |
| Ownership | Only the seller can edit or delete a listing (403 otherwise); a sold listing cannot be changed (409) |
| Service-to-service | `/internal/...` endpoints require the `X-Internal-Key` header and are **not routed** by the gateway |
| Secrets | `JWT_SECRET`, `INTERNAL_API_KEY`, `POSTGRES_PASSWORD` come from `.env` (template: `.env.example`) |

## Code organization

Every service has the same small layout:

```
services/<name>-service/
├── Dockerfile
├── requirements.txt
└── app/
    ├── main.py      # FastAPI app: schemas + endpoints
    ├── models.py    # SQLAlchemy table(s)
    ├── db.py        # connection to this service's own database
    └── auth.py      # JWT check (same file in every service)
```

The Message Service also has `connections.py`, which keeps the open WebSocket connections per user.
