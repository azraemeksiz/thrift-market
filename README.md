# Thrift Market – Second-hand Clothing Marketplace

A microservice-based web application where people buy and sell second-hand clothes and chat with each other in
real time.

**Problem.** Clothes that are still in good condition are often thrown away, while buyers on general
classified-ad sites have to filter through unrelated items and wait for e-mail replies from sellers.

**Solution.** A marketplace only for clothing, with size, category and condition filters, a safe "Buy" flow
(an item can never be sold twice) and a **live chat** between buyer and seller. Sellers are notified the moment
their item is sold.

**Built with.** Four Python/FastAPI microservices (User, Listing, Order, Message), each with its own PostgreSQL
database, behind an Nginx API gateway; a React client; real-time communication over WebSocket.

## Quick start

From this `project/` folder:

```bash
cp .env.example .env
docker compose up --build            # then open http://localhost:8000
python scripts/e2e_test.py           # end-to-end test (pip install -r scripts/requirements.txt)
```

Details: [06 Running and testing](docs/06-running-and-testing.md).

## Folder structure

| Folder | Contents |
| --- | --- |
| `services/user-service/` | Registration, login, JWT |
| `services/listing-service/` | Listings, search, atomic "mark as sold" |
| `services/order-service/` | Purchases, order history |
| `services/message-service/` | WebSocket live chat and notifications |
| `gateway/` | Nginx config + Dockerfile that also builds the client |
| `client/` | React web client |
| `scripts/` | End-to-end test |
| `docs/` | Documentation with Mermaid diagrams |

## Documentation

| Document | Contents |
| --- | --- |
| [Documentation index](docs/README.md) | Overview of all pages |
| [01 Overview](docs/01-overview.md) | Requirements, use cases, services, technology |
| [02 Architecture](docs/02-architecture.md) | System overview, deployment, security model |
| [03 Communication](docs/03-communication.md) | Login, purchase flow, live chat, failure behaviour |
| [04 Data model](docs/04-data-model.md) | Tables, listing status, validation |
| [05 API reference](docs/05-api-reference.md) | All endpoints and WebSocket events |
| [06 Running and testing](docs/06-running-and-testing.md) | Start, test results, demo script |
| [Implementation plan](docs/plan.md) | The steps the project was built in |
