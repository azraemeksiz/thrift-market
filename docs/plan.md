# Implementation Plan

The project was built in the steps below. Each step ends with something that can be run and shown.
The design itself is described in [02 Architecture](02-architecture.md).

| # | Step | Verifiable result |
|---|---|---|
| 1 | Architecture and documentation: services, databases, purchase flow | `docs/` with Mermaid diagrams |
| 2 | Repository skeleton: README files, folder structure, Docker Compose with one database per service | `docker compose up` starts the empty databases |
| 3 | User Service: register, login, bcrypt, JWT | A token is returned over HTTP and accepted by the other services |
| 4 | Listing Service: create, edit, delete, search and filter listings | Listings can be managed over HTTP; only the owner can change them |
| 5 | Order Service: buy a listing, atomic "mark as sold", compensation, order history | Two buyers at the same moment: exactly one gets the item |
| 6 | Message Service: WebSocket chat, chat history, "item sold" notification | Two WebSocket connections receive each other's messages live |
| 7 | API Gateway: Nginx routing for `/api` and `/ws` | The whole system is reachable through one port |
| 8 | React client: browse, listing page, sell, orders, live inbox, toasts, reconnect | Two browser windows chat and see a sale without reloading |
| 9 | End-to-end test and final documentation | `python scripts/e2e_test.py` passes all checks |
