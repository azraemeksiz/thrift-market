# 04 Data model

[Index](README.md) · [01 Overview](01-overview.md) · [02 Architecture](02-architecture.md) · [03 Communication](03-communication.md) · [04 Data model](04-data-model.md) · [05 API](05-api-reference.md) · [06 Running & testing](06-running-and-testing.md)

Each table lives in a **different database**, so there are no foreign keys between them. The dotted lines show
IDs that refer to data in another service. Values such as `seller_name` or `listing_title` are **copied** on
purpose: a service can answer requests without calling other services, and an order keeps the title and price
it had at the time of purchase.

```mermaid
erDiagram
    USERS {
        int id PK
        string username UK
        string password_hash
        datetime created_at
    }
    LISTINGS {
        int id PK
        int seller_id "-> users.id"
        string seller_name "copy"
        string title
        text description
        string category
        string size
        string condition
        decimal price
        string image_url
        string status "active | sold"
        datetime created_at
    }
    ORDERS {
        int id PK
        int listing_id UK "-> listings.id"
        int buyer_id "-> users.id"
        string buyer_name "copy"
        int seller_id "-> users.id"
        string seller_name "copy"
        string listing_title "copy"
        string listing_size "copy"
        string listing_image_url "copy"
        decimal price "copy"
        datetime created_at
    }
    MESSAGES {
        int id PK
        int sender_id "-> users.id"
        string sender_name "copy"
        int receiver_id "-> users.id"
        string receiver_name "copy"
        int listing_id "-> listings.id, optional"
        text content
        datetime created_at
    }

    USERS ||..o{ LISTINGS : "sells"
    USERS ||..o{ ORDERS : "buys"
    LISTINGS ||..o| ORDERS : "sold in"
    USERS ||..o{ MESSAGES : "sends / receives"
    LISTINGS ||..o{ MESSAGES : "is about"
```

| Database | Table | Service |
|---|---|---|
| `users` (user-db) | `users` | User Service |
| `listings` (listing-db) | `listings` | Listing Service |
| `orders` (order-db) | `orders` | Order Service |
| `messages` (message-db) | `messages` | Message Service |

Tables are created by each service at start-up (SQLAlchemy `create_all`).

## Listing status

```mermaid
stateDiagram-v2
    direction LR
    [*] --> active : seller creates listing
    active --> active : seller edits
    active --> [*] : seller deletes
    active --> sold : order placed (atomic)
    sold --> active : order could not be saved (compensation)
```

## Validation rules

| Field | Rule |
|---|---|
| `username` | 3–30 characters, letters, digits, `_` and `.`, unique |
| `password` | 6–72 characters |
| `title` | 3–100 characters |
| `category` | `tops`, `bottoms`, `dresses`, `outerwear`, `shoes`, `accessories` |
| `size` | `XS`, `S`, `M`, `L`, `XL`, `XXL`, `One size` |
| `condition` | `new`, `like_new`, `good`, `fair` |
| `price` | greater than 0, at most 100 000 |
| message `content` | 1–2000 characters, cannot be sent to yourself |

Invalid input returns `422 Unprocessable Entity` with the field that failed.
