# 01 Overview

[Index](README.md) · [01 Overview](01-overview.md) · [02 Architecture](02-architecture.md) · [03 Communication](03-communication.md) · [04 Data model](04-data-model.md) · [05 API](05-api-reference.md) · [06 Running & testing](06-running-and-testing.md)

## What the system does

Thrift Market is a web marketplace for second-hand clothing. Users list clothes they no longer wear (with size,
category, condition and price), browse and search other people's listings, buy an item, and **chat with the
seller live**. When an item is sold, the seller is notified **in real time**.

## Course requirements and how they are met

| Requirement | How the project meets it |
|---|---|
| 3–4 microservices | Four services: User, Listing, Order and Message Service, each with its own database (the Nginx gateway is infrastructure, not counted) |
| Client | React web client (Vite), served by the gateway |
| Any programming language | Python (FastAPI) for the services, JavaScript (React) for the client |
| Real-time communication | WebSocket: live chat between buyer and seller, live "item sold" notification, online status |
| Documentation in `docs/` | This folder |
| Diagrams | All diagrams are Mermaid, rendered directly by GitHub |

## Use cases

```mermaid
flowchart LR
    guest(("Guest"))
    user(("Logged-in user"))

    subgraph system["Thrift Market"]
        uc1["Browse and search listings"]
        uc2["Register / log in"]
        uc3["Create, edit, delete own listing"]
        uc4["Buy a listing"]
        uc5["See purchases and sales"]
        uc6["Chat live with a buyer / seller"]
        uc7["Get notified live when an item is sold"]
    end

    guest --- uc1 & uc2
    user --- uc1 & uc3 & uc4 & uc5 & uc6 & uc7
```

A user is buyer and seller at the same time; there are no separate roles.

## Services

| Service | Responsibility |
|---|---|
| **User Service** | Registration, login, password hashing, issuing JWT tokens |
| **Listing Service** | Listings with size, category, condition, price and status (active / sold), search and filters |
| **Order Service** | Buying a listing safely (only one buyer can win), purchase and sales history |
| **Message Service** | WebSocket hub for live chat and notifications, chat history |
| API Gateway (Nginx) | Single entry point, routing, serving the client |

## Technology

| Concern | Choice | Why |
|---|---|---|
| Services | Python 3.12, FastAPI, Uvicorn | Little boilerplate, automatic validation (Pydantic) and Swagger docs, built-in WebSocket support |
| Database | PostgreSQL 16, one per service, SQLAlchemy 2 | Database-per-service keeps services independent |
| Service-to-service | REST over HTTP (httpx) | Simple and easy to debug |
| Real time | WebSocket (FastAPI / Starlette) | Two-way, low-latency; the server can push events to the browser |
| Auth | JWT (PyJWT), bcrypt | Stateless: every service can check a token without calling the User Service |
| Gateway | Nginx | Routing, WebSocket proxying and static file serving in one small container |
| Client | React 19, React Router, Vite | Component-based UI, fast development build |
| Deployment | Docker Compose | Whole system starts with one command |
