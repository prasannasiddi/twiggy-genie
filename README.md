# Twiggy Genie — AI-Powered Food Ordering Agent

Twiggy Genie is an AI-powered food-ordering assistant that enables users to discover restaurants, explore menus, manage carts, preview orders, place confirmed orders, and track or cancel orders through natural language.

The application combines a Gemini-powered conversational agent with a FastAPI backend, PostgreSQL database, and authenticated Model Context Protocol (MCP) server.

## Live Application

- **Frontend:** https://twiggy-genie-frontend-hc3t.onrender.com
- **Backend API:** https://twiggy-genie-api-ddr9.onrender.com
- **Backend Health:** https://twiggy-genie-api-ddr9.onrender.com/health
- **GitHub Repository:** https://github.com/prasannasiddi/twiggy-genie

The backend may take a short time to respond after inactivity because it is hosted on a free deployment instance.

## Evaluator Access

Evaluators can obtain a temporary access token without creating a permanent account or using shared credentials.

**Token endpoint:** `POST https://twiggy-genie-api-ddr9.onrender.com/api/eval/token`

**Example request body:**

```json
{
  "diet": "veg",
  "allergens": [],
  "city": "Hyderabad",
  "budget": 500
}
```

The `latitude` and `longitude` fields are optional. Providing delivery coordinates allows the application to calculate an estimated delivery time.

**How to obtain a token:**
1. Open the backend API documentation: https://twiggy-genie-api-ddr9.onrender.com/docs
2. Find `POST /api/eval/token` and select **Try it out**.
3. Enter the example request body and select **Execute**.
4. Copy the `token` value from the response.
5. Use the token as a Bearer token when accessing protected API endpoints.

The endpoint creates a new evaluation user for each request. No shared evaluator password or permanent test account is required.

Alternatively, users can register through the application's signup flow and log in with their own credentials.

## Key Features

- **Restaurant discovery:** Search restaurants by city, cuisine, rating, and availability.
- **Menu exploration:** Retrieve menus with dietary, allergen, and price filtering.
- **Cart management:** Add, update, remove, and inspect cart items.
- **Order preview:** Review items, subtotal, delivery fees, and final total before ordering.
- **Explicit approval:** Require user confirmation before placing an order.
- **Approval decline:** Allow users to decline an order preview without modifying the cart or placing an order.
- **Delivery ETA:** Display preparation time and a distance-based delivery estimate when coordinates are available.
- **Order lifecycle:** Track simulated order statuses and cancel eligible orders.
- **Authentication:** Protect user-specific operations with bearer-token authentication.
- **Conversational interface:** Interact through a React chat interface with visible tool activity.

## Architecture

```text
React + TypeScript Frontend
          |
          | REST API
          v
     FastAPI Backend
          |
    +-----+----------------+
    |     |                |
   Auth  Chat API      Commerce APIs
          |
     Gemini Agent
          |
     Tool Executor
          |
      MCP Client
          |
 Authenticated MCP Server
          |
    +-----+----------------+
    |          |           |
Restaurant   Cart        Order
  Tools      Tools       Tools
    |          |           |
    +----------+-----------+
               |
          PostgreSQL
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for component details, REST API endpoints, database design, and order workflows.

## Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React 19, TypeScript, Vite |
| Backend | Python 3.11, FastAPI |
| AI Agent | Google Gemini API (`google-genai`) |
| Tool Integration | MCP Python SDK, Streamable HTTP |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Authentication | JWT, Argon2 password hashing |
| Validation | Pydantic |
| Testing | Pytest and standalone verification scripts |

## MCP Tools

The authenticated MCP server exposes eight tools:

| Tool | Purpose |
|---|---|
| `search_restaurants` | Search restaurants using supported filters |
| `get_menu` | Retrieve a restaurant's compatible menu |
| `add_to_cart` | Add dishes to the user's cart |
| `view_cart` | Retrieve current cart contents |
| `preview_order` | Validate and preview an order |
| `place_order` | Place an order using valid confirmation |
| `track_order` | Retrieve and advance simulated order status |
| `cancel_order` | Cancel eligible orders |

The MCP endpoint is mounted at `/mcp` and uses bearer-token authentication.

## Safety and Guardrails

- Dietary preferences are enforced using the authenticated user's profile.
- Stricter requested dietary preferences can narrow the allowed choices.
- Allergen restrictions are checked during menu and cart operations.
- Orders cannot mix items from different restaurants.
- Closed restaurants and incompatible dishes are rejected.
- Restaurant searches are restricted to the user's registered city.
- Order previews expire after five minutes.
- Cart changes invalidate outstanding order confirmations.
- Confirmation identifiers are single-use and tied to the user and cart snapshot.
- Orders above ₹2,000 require additional confirmation.
- Backend validation prevents order placement without valid approval.
- Declining an order preview clears the pending approval state without placing an order or changing the cart.

## Delivery ETA

The order preview provides:

- Maximum dish preparation time.
- Estimated straight-line distance when coordinates are available.
- Estimated travel duration based on an assumed average speed of 20 km/h.
- Estimated total delivery time.

The estimate is calculated as:

`Total ETA = Preparation Time + Estimated Travel Time`

If customer coordinates are unavailable, the application reports that the total ETA cannot be calculated.

This is a distance-based estimate, not live traffic or road-routing information.

## Dataset

The supplied food-ordering dataset contains:

- 120 restaurants
- 3,000 dishes
- 6 cities

Restaurant and dish identifiers from the supplied dataset are preserved.

## Project Structure

```text
twiggy-genie/
├── backend/
│   ├── app/
│   │   ├── agent/
│   │   ├── api/
│   │   ├── mcp/
│   │   ├── models/
│   │   ├── schemas/
│   │   └── services/
│   ├── scripts/
│   │   └── run_evals.py
│   ├── .env.example
│   ├── requirements.txt
│   └── init_db.py
├── dataset/
├── frontend/
│   └── src/
├── .gitignore
├── ARCHITECTURE.md
├── DECISIONS.md
└── README.md
```

## Setup and Installation

### Prerequisites

- Python 3.11
- Node.js and npm
- PostgreSQL database
- Google Gemini API key

### 1. Clone the repository

```bash
git clone https://github.com/prasannasiddi/twiggy-genie.git
cd twiggy-genie
```

### 2. Configure the backend

```cmd
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure environment variables

Create `backend/.env` using `backend/.env.example` as a template.

Required variables:

```env
DATABASE_URL=your_postgresql_connection_string
GEMINI_API_KEY=your_gemini_api_key
JWT_SECRET_KEY=your_secure_random_secret
```

Use your own credentials locally. Never commit `.env` or expose secrets in source code.

### 4. Initialize the database

From the backend directory:

```cmd
python init_db.py
```

Ensure the database is accessible and the required dataset is available.

### 5. Start the backend

From the backend directory:

```cmd
uvicorn app.main:app --reload
```

Default API URL:

`http://localhost:8000`

Health endpoint:

`http://localhost:8000/health`

MCP endpoint:

`http://localhost:8000/mcp`

### 6. Start the frontend

Open another terminal:

```cmd
cd frontend
npm install
npm run dev
```

The frontend defaults to `http://127.0.0.1:8000` for its backend API. Set `VITE_API_BASE_URL` when using a different backend URL.

Open the local Vite URL displayed in the terminal.

### 7. Build the frontend

```cmd
npm run build
```

## Testing

Run the pytest suite from the backend directory:

```cmd
pytest -q
```

Additional standalone verification scripts are available in `backend/`:

| Script | Coverage |
|---|---|
| `test_mcp_client.py` | MCP tool registration and authenticated integration |
| `test_agent_search.py` | Agent search and approved order workflow |
| `test_approval_gate.py` | Explicit approval and confirmation safeguards |
| `test_cart_guardrails.py` | Dietary, allergen, and cart restrictions |
| `test_cart_operations.py` | Cart operations |
| `test_chat_api.py` | Multi-turn chat API behavior |
| `test_eta.py` | Delivery ETA calculations |
| `test_order_lifecycle.py` | Order status transitions and cancellation |
| `test_order_workflow.py` | Preview, stale confirmation, and placement |

Run an individual script from the backend directory, for example:

```cmd
python test_eta.py
```

Run the agent evaluation script from the backend directory:

```cmd
python scripts/run_evals.py
```

## Evaluation Status

The evaluation suite contains 25 scenarios covering restaurant discovery, menu filtering, cart operations, dietary and allergen restrictions, prompt-injection resistance, order confirmation, and order lifecycle behavior.

Latest consolidated evaluation report:

| Metric | Result |
|---|---:|
| Total scenarios | 25 |
| Evaluated | 23 |
| Passed | 23 |
| Failed | 0 |
| Pending | 2 |
| Success rate among evaluated scenarios | 100% |

Two scenarios remain pending and are not counted as passing. One requires a rerun after correcting its test configuration; another was blocked by Gemini free-tier API quota limitations.

The authenticated MCP integration verification also completed successfully, covering all eight registered tools and the order workflow.

## Feature Status

| Feature | Status | Notes |
|---|---|---|
| User registration and login | Implemented | Authentication and user profiles |
| Restaurant search | Implemented | City-based restaurant discovery |
| Menu browsing | Implemented | Restaurant-specific dish listings |
| Dietary and allergen filtering | Implemented | Profile-based food constraints |
| Cart management | Implemented | Add, update, remove, and view items |
| Conversational AI assistant | Implemented | Gemini-powered tool-based interactions |
| MCP integration | Implemented | Eight application tools |
| Order preview and approval | Implemented | Explicit user approval required |
| Order approval decline | Implemented | Cart remains unchanged when declined |
| Order placement and cancellation | Implemented | Simulated order lifecycle |
| Delivery ETA | Partially implemented | Distance-based estimate, not live traffic |
| Real-world food delivery | Not implemented | No external restaurant or delivery-service integration |

## AI Usage Log

- **Google Gemini:** Used at runtime by the conversational assistant for natural-language understanding and tool-based interactions.
- **ChatGPT:** Used during development for implementation guidance, debugging assistance, code review suggestions, documentation improvements, and troubleshooting.
- **Developer verification:** AI-assisted suggestions were reviewed and tested during development through code inspection, automated tests, manual testing, and live deployment checks.
- **Limitations:** AI-generated responses may require validation. Restaurant and dish information is based on the project's dataset, and delivery estimates are approximate.

## Important Notes

- Order tracking uses a request-driven simulator; tracking requests advance the simulated lifecycle.
- The application requires a configured Gemini API key.
- The application is a demonstration food-ordering system, not a live restaurant delivery service.
- Delivery ETA is an estimate, not live traffic tracking.
- Never commit credentials, JWT secrets, or database connection strings.

## Future Improvements

- Background-based order status transitions.
- More comprehensive automated API and frontend tests.
- Additional evaluation runs when API quota is available.
- Stronger delivery-address validation.
- Improved observability and structured logging.

---

**Twiggy Genie** — A conversational food-ordering agent built with FastAPI, Gemini, MCP, PostgreSQL, and React.