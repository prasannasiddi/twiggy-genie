# Twiggy Genie — System Architecture

## 1. Overview

Twiggy Genie is an AI-powered food-ordering application built with React, FastAPI, Google Gemini, PostgreSQL, and the Model Context Protocol (MCP).

Users interact with a conversational agent to discover restaurants, explore menus, manage carts, preview orders, confirm purchases, and track or cancel orders.

## 2. High-Level Architecture

```text
React + TypeScript Frontend
          |
          | REST API
          v
FastAPI Backend
          |
   +------+----------------+
   |      |                |
  Auth  Chat API       Commerce APIs
          |                |
      Gemini Agent     Service Layer
          |
      Tool Executor
          |
       MCP Client
          |
  Authenticated MCP Server
          |
   +------+---------+
   |        |       |
Restaurant Cart   Order
 Tools     Tools   Tools
   |        |       |
   +--------+-------+
            |
        PostgreSQL
```

## 3. Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React 19, TypeScript, Vite |
| Backend | Python 3.11, FastAPI |
| AI Agent | Google Gemini API |
| Tool Integration | MCP Python SDK, Streamable HTTP |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Authentication | JWT, Argon2 |
| Validation | Pydantic |
| Testing | Pytest and standalone verification scripts |

## 4. Main Components

### Frontend

The React application provides:

- Conversational chat interface.
- Restaurant and menu discovery.
- Cart visibility and management.
- Order preview and explicit approval.
- Visible tool execution traces.

The backend URL can be configured using `VITE_API_BASE_URL`.

### FastAPI Backend

The backend exposes authentication, chat, restaurant, cart, and order APIs.

It coordinates requests between the frontend, AI agent, MCP client, and database services.

### AI Agent

The Gemini-powered agent:

- Interprets natural-language requests.
- Selects appropriate tools.
- Maintains conversation context.
- Requests clarification when necessary.
- Presents order previews.
- Requires explicit user approval before order placement.

### MCP Integration

The MCP server uses Streamable HTTP and bearer-token authentication.

It exposes eight tools:

1. `search_restaurants`
2. `get_menu`
3. `add_to_cart`
4. `view_cart`
5. `preview_order`
6. `place_order`
7. `track_order`
8. `cancel_order`

The tool executor restricts execution to the supported tool set.

The MCP endpoint is mounted at `/mcp`.

## 5. REST API Endpoints

The FastAPI backend exposes the following routes:

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/eval/token` | Generate evaluation token |
| POST | `/api/auth/signup` | Register a user |
| POST | `/api/auth/login` | Authenticate a user |
| GET | `/api/auth/me` | Retrieve current user |
| GET | `/api/restaurants` | Search restaurants |
| GET | `/api/restaurants/{restaurant_id}/menu` | Retrieve restaurant menu |
| POST | `/api/chat` | Send conversational message |
| POST | `/api/chat/decline` | Decline pending order approval |
| GET | `/api/cart` | Retrieve current cart |
| POST | `/api/cart/items` | Add cart item |
| PATCH | `/api/cart/items/{dish_id}` | Update cart item |
| DELETE | `/api/cart/items/{dish_id}` | Remove cart item |
| POST | `/api/orders/preview` | Generate order preview |
| POST | `/api/orders/place` | Place approved order |
| GET | `/api/orders/{order_id}` | Retrieve order |
| POST | `/api/orders/{order_id}/cancel` | Cancel eligible order |

User-specific operations are protected by authentication and backend validation.

## 6. Database Design and Data Model

PostgreSQL stores application data across eight main tables.

| Model | Table | Purpose |
|---|---|---|
| User | `users` | User profiles, dietary preferences, location and authentication data |
| Restaurant | `restaurants` | Restaurant information, cuisine, availability and location |
| Dish | `dishes` | Menu items, prices, dietary attributes and preparation time |
| Cart | `carts` | User shopping carts and cart status |
| CartItem | `cart_items` | Dishes and quantities associated with carts |
| Order | `orders` | Placed orders, status, restaurant and delivery details |
| OrderItem | `order_items` | Order line items, quantities and stored prices |
| OrderConfirmation | `order_confirmations` | Cart snapshots and order approval state |

### Foreign-Key Relationships

The database uses foreign keys to maintain referential links:

- `dishes.restaurant_id` references `restaurants.id`.
- `carts.user_id` references `users.id`.
- `cart_items.cart_id` references `carts.id`.
- `cart_items.dish_id` references `dishes.id`.
- `orders.user_id` references `users.id`.
- `orders.restaurant_id` references `restaurants.id`.
- `order_items.order_id` references `orders.id`.
- `order_items.dish_id` references `dishes.id`.
- `order_confirmations.user_id` references `users.id`.
- `order_confirmations.cart_id` references `carts.id`.

A cart can contain multiple cart items, while an order can contain multiple order items.

A restaurant can have multiple dishes and orders. A user can have multiple carts, orders, and order confirmations.

The cart item table also enforces a unique constraint on `(cart_id, dish_id)` to prevent duplicate rows for the same dish within one cart.

### Data Integrity

- Primary keys uniquely identify records.
- Foreign keys connect related records.
- Unique constraints prevent duplicate cart-dish entries.
- Pydantic schemas validate API input.
- Backend services enforce business rules before modifying cart or order data.

## 7. Order Workflow

1. The user searches for a restaurant.
2. The agent retrieves compatible restaurant and menu options.
3. The user selects dishes.
4. The agent adds selected dishes to the cart.
5. The agent requests an order preview.
6. The backend validates the cart and generates a confirmation identifier.
7. The user explicitly approves the preview.
8. The backend validates the confirmation and places the order.
9. The user can track or cancel the order when eligible.

Order confirmations are tied to the user and cart snapshot. Cart changes invalidate outstanding confirmations, and confirmation identifiers are single-use.

Declining an order preview clears the pending approval state without changing the cart or placing an order.

## 8. Delivery Time Estimation

The order preview includes preparation time and an estimated travel duration when customer and restaurant coordinates are available.

The travel estimate uses straight-line geographic distance and an assumed average speed of 20 km/h.

The total estimate is calculated as:

`Total ETA = Preparation Time + Estimated Travel Time`

If coordinates are unavailable, the application reports that the total ETA cannot be calculated.

This is a distance-based estimate, not a live traffic or road-routing prediction.

## 9. Safety and Validation

The application enforces:

- User-specific authentication and authorization.
- Dietary and allergen restrictions.
- Restaurant availability checks.
- Single-restaurant cart restrictions.
- Cart and order validation.
- Expiring order previews.
- Single-use confirmation identifiers.
- Additional confirmation for orders above ₹2,000.
- Backend validation against unapproved order placement.

Restaurant and dish descriptions are treated as untrusted input and cannot override application instructions.

## 10. Evaluation and Testing

The project includes standalone verification scripts for authentication, cart operations, order workflows, MCP integration, agent behavior, and delivery ETA calculations.

The consolidated evaluation report currently records:

| Metric | Result |
|---|---:|
| Total scenarios | 25 |
| Evaluated | 23 |
| Passed | 23 |
| Failed | 0 |
| Pending | 2 |

The pending scenarios are not counted as passing.

## 11. Deployment Considerations

The frontend and backend are deployed as separate services.

Deployment requires:

- A PostgreSQL database.
- Backend environment variables.
- A valid Gemini API key.
- A secure JWT secret.
- Production frontend CORS configuration.
- A publicly accessible authenticated MCP endpoint.

The current application uses simulated order lifecycle transitions and is a demonstration system, not a live restaurant delivery service.