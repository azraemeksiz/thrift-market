# Thrift Market – Documentation

A microservice-based second-hand clothing marketplace with live chat (Programming 5 project).

| Page | Contents |
|---|---|
| [01 Overview](01-overview.md) | What the system does, course requirements, use cases, services, technology |
| [02 Architecture](02-architecture.md) | System overview, services, deployment, security model, code organization |
| [03 Communication](03-communication.md) | Login, purchase flow (two buyers at once), live chat, WebSocket events, failure behaviour |
| [04 Data model](04-data-model.md) | Tables of each service, listing status, validation rules |
| [05 API reference](05-api-reference.md) | Gateway routing, every endpoint with access rules, curl examples |
| [06 Running and testing](06-running-and-testing.md) | Start/stop, end-to-end test and results, demo script |
| [Implementation plan](plan.md) | The steps the project was built in |

All diagrams are written in **Mermaid** and rendered directly by GitHub.

```mermaid
flowchart LR
    Browser["React client"] -->|"REST (HTTP, sync)"| Gateway["Nginx API Gateway"]
    Browser <-.->|"WebSocket (async)"| Gateway
    Gateway -->|"HTTP, sync"| User["User Service"]
    Gateway -->|"HTTP, sync"| Listing["Listing Service"]
    Gateway -->|"HTTP, sync"| Order["Order Service"]
    Gateway <-.->|"WebSocket, async"| Message["Message Service"]
    Order -->|"HTTP, sync"| Listing
    Order -.->|"HTTP, fire and forget"| Message
    Listing -->|"HTTP, sync"| User
    Message -->|"HTTP, sync"| User
```
