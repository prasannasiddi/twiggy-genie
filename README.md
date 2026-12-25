\# Twiggy Genie — AI-Powered Food Ordering Agent



Twiggy Genie is an AI-powered food-ordering assistant that enables users to discover restaurants, explore menus, manage carts, preview orders, place confirmed orders, and track or cancel orders through natural language.



The application combines a Gemini-powered conversational agent with a FastAPI backend, PostgreSQL database, and authenticated Model Context Protocol (MCP) server.



\## Key Features



\- \*\*Restaurant discovery:\*\* Search restaurants by city, cuisine, rating, and availability.

\- \*\*Menu exploration:\*\* Retrieve menus with dietary, allergen, and price filtering.

\- \*\*Cart management:\*\* Add, update, remove, and inspect cart items.

\- \*\*Order preview:\*\* Review items, subtotal, delivery fees, and final total before ordering.

\- \*\*Explicit approval:\*\* Require user confirmation before placing an order.

\- \*\*Delivery ETA:\*\* Display preparation time and a distance-based delivery estimate when coordinates are available.

\- \*\*Order lifecycle:\*\* Track simulated order statuses and cancel eligible orders.

\- \*\*Authentication:\*\* Protect user-specific operations with bearer-token authentication.

\- \*\*Conversational interface:\*\* Interact through a React chat interface with visible tool activity.



\## Architecture



```text

React + TypeScript Frontend

&#x20;         |

&#x20;         | REST API

&#x20;         v

FastAPI Backend

&#x20;         |

&#x20;   +-----+----------------+

&#x20;   |     |                |

&#x20; Auth  Chat API       Commerce APIs

&#x20;         |

&#x20;     Gemini Agent

&#x20;         |

&#x20;     Tool Executor

&#x20;         |

&#x20;     MCP Client

&#x20;         |

&#x20;  Authenticated MCP Server

&#x20;         |

&#x20;   +-----+----------------+

&#x20;   |          |           |

Restaurant   Cart        Order

&#x20; Tools      Tools       Tools

&#x20;   |          |           |

&#x20;   +----------+-----------+

&#x20;              |

&#x20;         PostgreSQL

```



See \[ARCHITECTURE.md](ARCHITECTURE.md) for component details and order workflows.



\## Technology Stack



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



\## MCP Tools



The authenticated MCP server exposes eight tools:



| Tool | Purpose |

|---|---|

| `search\_restaurants` | Search restaurants using supported filters |

| `get\_menu` | Retrieve a restaurant's compatible menu |

| `add\_to\_cart` | Add dishes to the user's cart |

| `view\_cart` | Retrieve current cart contents |

| `preview\_order` | Validate and preview an order |

| `place\_order` | Place an order using valid confirmation |

| `track\_order` | Retrieve and advance simulated order status |

| `cancel\_order` | Cancel eligible orders |



The MCP endpoint is mounted at `/mcp` and uses bearer-token authentication.



\## Safety and Guardrails



\- Dietary preferences are enforced using the authenticated user's profile.

\- Stricter requested dietary preferences can narrow the allowed choices.

\- Allergen restrictions are checked during menu and cart operations.

\- Orders cannot mix items from different restaurants.

\- Closed restaurants and incompatible dishes are rejected.

\- Restaurant searches are restricted to the user's registered city.

\- Order previews expire after five minutes.

\- Cart changes invalidate outstanding order confirmations.

\- Confirmation identifiers are single-use and tied to the user and cart snapshot.

\- Orders above ₹2,000 require additional confirmation.

\- Backend validation prevents order placement without valid approval.



\## Delivery ETA



The order preview provides:

\- Maximum dish preparation time.

\- Estimated straight-line distance when coordinates are available.

\- Estimated travel duration based on an assumed average speed of 20 km/h.

\- Estimated total delivery time.



The estimate is calculated as:



`Total ETA = Preparation Time + Estimated Travel Time`



If customer coordinates are unavailable, the application reports that the total ETA cannot be calculated.



This is a distance-based estimate, not live traffic or road-routing information.



\## Dataset



The supplied food-ordering dataset contains:



\- 120 restaurants

\- 3,000 dishes

\- 6 cities



Restaurant and dish identifiers from the supplied dataset are preserved.



\## Project Structure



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

│   │   └── run\_evals.py

│   ├── .env.example

│   ├── requirements.txt

│   └── init\_db.py

├── dataset/

├── evals/

├── frontend/

│   └── src/

├── scripts/

├── tests/

├── .gitignore

├── ARCHITECTURE.md

└── README.md

```



\## Setup and Installation



\### Prerequisites



\- Python 3.11

\- Node.js and npm

\- PostgreSQL database

\- Google Gemini API key



\### 1. Clone the repository



```bash

git clone <YOUR\_GITHUB\_REPOSITORY\_URL>

cd twiggy-genie

```



\### 2. Configure the backend



```cmd

cd backend

python -m venv .venv

.venv\\Scripts\\activate

pip install -r requirements.txt

```



\### 3. Configure environment variables



Create `backend/.env` using `backend/.env.example` as a template.



Required variables:



```env

DATABASE\_URL=your\_postgresql\_connection\_string

GEMINI\_API\_KEY=your\_gemini\_api\_key

JWT\_SECRET\_KEY=your\_secure\_random\_secret

```



Use your own credentials locally. Never commit `.env` or expose secrets in source code.



\### 4. Initialize the database



From the backend directory:



```cmd

python init\_db.py

```



Ensure the database is accessible and the required dataset is available.



\### 5. Start the backend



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



\### 6. Start the frontend



Open another terminal:



```cmd

cd frontend

npm install

npm run dev

```



The frontend defaults to `http://127.0.0.1:8000` for its backend API. Set `VITE\_API\_BASE\_URL` when using a different backend URL.



Open the local Vite URL displayed in the terminal.



\### 7. Build the frontend



```cmd

npm run build

```



\## Testing



Run the pytest suite from the backend directory:



```cmd

pytest -q

```



Additional standalone verification scripts are available in `backend/`:



| Script | Coverage |

|---|---|

| `test\_mcp\_client.py` | MCP tool registration and authenticated integration |

| `test\_agent\_search.py` | Agent search and approved order workflow |

| `test\_approval\_gate.py` | Explicit approval and confirmation safeguards |

| `test\_cart\_guardrails.py` | Dietary, allergen, and cart restrictions |

| `test\_cart\_operations.py` | Cart operations |

| `test\_chat\_api.py` | Multi-turn chat API behavior |

| `test\_eta.py` | Delivery ETA calculations |

| `test\_order\_lifecycle.py` | Order status transitions and cancellation |

| `test\_order\_workflow.py` | Preview, stale confirmation, and placement |



Run an individual script from the backend directory, for example:



```cmd

python test\_eta.py

```



Run the agent evaluation script from the backend directory:



```cmd

python scripts/run\_evals.py

```



\## Evaluation Status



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



\## Important Notes



\- Order tracking uses a request-driven simulator; tracking requests advance the simulated lifecycle.

\- The application requires a configured Gemini API key.

\- The application is a demonstration food-ordering system, not a live restaurant delivery service.

\- Delivery ETA is an estimate, not live traffic tracking.

\- Never commit credentials, JWT secrets, or database connection strings.



\## Future Improvements



\- Background-based order status transitions.

\- More comprehensive automated API and frontend tests.

\- Additional evaluation runs when API quota is available.

\- Stronger delivery-address validation.

\- Improved observability and structured logging.



\---



\*\*Twiggy Genie\*\* — A conversational food-ordering agent built with FastAPI, Gemini, MCP, PostgreSQL, and React.

