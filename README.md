\# Twiggy Genie — AI-Powered Food Ordering Agent



Twiggy Genie is an AI-powered food ordering assistant that lets users discover restaurants, explore menus, manage carts, preview orders, place confirmed orders, and track or cancel orders through natural language.



The application combines a Gemini-powered conversational agent with a FastAPI commerce backend and an authenticated Model Context Protocol (MCP) server.



\## Key Features



\- \*\*Restaurant discovery:\*\* Search restaurants by city, cuisine, rating, and availability.

\- \*\*Menu exploration:\*\* Retrieve restaurant menus with dietary, allergen, and price filtering.

\- \*\*Cart management:\*\* Add, update, remove, and inspect cart items.

\- \*\*Order preview:\*\* Review item totals, delivery fees, and the delivery address before ordering.

\- \*\*Explicit approval:\*\* Orders require a valid preview and user confirmation before placement.

\- \*\*Order lifecycle:\*\* Track simulated order statuses and cancel eligible orders.

\- \*\*Authenticated access:\*\* User-specific operations are protected using JWT authentication.

\- \*\*Conversational interface:\*\* Interact with the agent through a React-based chat interface with visible tool activity.



\## Architecture



```text

&#x20;                   React + TypeScript

&#x20;                   (Vite Frontend)

&#x20;                          |

&#x20;                          | REST API

&#x20;                          v

&#x20;                   FastAPI Backend

&#x20;                          |

&#x20;             +------------+------------+

&#x20;             |            |            |

&#x20;          Auth API     Chat API    Commerce APIs

&#x20;             |            |            |

&#x20;             v            v            v

&#x20;          JWT Auth    Gemini Agent   Service Layer

&#x20;                          |

&#x20;                     Tool Executor

&#x20;                          |

&#x20;                   MCP Server

&#x20;                 Streamable HTTP

&#x20;                          |

&#x20;            +-------------+-------------+

&#x20;            |             |             |

&#x20;       Restaurant      Cart          Order

&#x20;          Tools        Tools         Tools

&#x20;            |             |             |

&#x20;            +-------------+-------------+

&#x20;                          |

&#x20;                    PostgreSQL

&#x20;                       (Neon)

```



\## Technology Stack



| Component | Technologies |

|---|---|

| Frontend | React 19, TypeScript, Vite |

| Backend | Python 3.11, FastAPI |

| AI Agent | Google Gemini API (`google-genai`) |

| Tool Integration | MCP Python SDK, Streamable HTTP |

| Database | PostgreSQL, Neon |

| ORM | SQLAlchemy |

| Authentication | JWT, Argon2 password hashing |

| Validation | Pydantic |

| Testing | Pytest, custom evaluation scripts |



\## MCP Tools



The MCP server exposes eight tools:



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

\- Explicitly requested stricter dietary preferences, such as Jain, can narrow the profile's allowed choices.

\- User allergen restrictions are enforced during restaurant, menu, and cart operations.

\- Orders cannot mix items from different restaurants.

\- Closed restaurants and incompatible dishes are rejected.

\- Restaurant searches are restricted to the user's registered city.

\- Delivery addresses must be supplied and pass basic completeness validation.

\- Order previews expire after five minutes.

\- Cart changes invalidate outstanding order confirmations.

\- Confirmation identifiers are single-use and tied to the user and cart snapshot.

\- Orders above ₹2,000 require an additional confirmation.

\- Prompt instructions and backend validation prevent unapproved order placement.



\## Dataset



The project includes the Twiggy Genie food-ordering dataset:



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

│   │   ├── services/

│   │   ├── config.py

│   │   ├── database.py

│   │   └── main.py

│   ├── scripts/

│   ├── requirements.txt

│   └── init\_db.py

├── dataset/

├── evals/

├── frontend/

│   └── src/

├── scripts/

├── tests/

├── .gitignore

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



```bash

cd backend

python -m venv .venv

```



Activate the virtual environment.



Windows CMD:



```cmd

.venv\\Scripts\\activate

```



Install dependencies:



```bash

pip install -r requirements.txt

```



\### 3. Configure environment variables



Create `backend/.env` with the following variables:



```env

DATABASE\_URL=your\_postgresql\_connection\_string

GEMINI\_API\_KEY=your\_gemini\_api\_key

JWT\_SECRET\_KEY=your\_secure\_random\_secret

```



Never commit `.env` or expose credentials in source code.



\### 4. Initialize the database



From the backend directory:



```bash

python init\_db.py

```



Ensure the dataset and database configuration are available before initialization.



\### 5. Start the backend



From the backend directory:



```bash

uvicorn app.main:app --reload

```



The API is available at:



```text

http://localhost:8000

```



MCP endpoint:



```text

http://localhost:8000/mcp

```



\### 6. Start the frontend



Open another terminal:



```bash

cd frontend

npm install

npm run dev

```



Open the local Vite URL displayed in the terminal.



\### 7. Build the frontend



```bash

npm run build

```



\## Testing



Backend test suite:



```bash

cd backend

pytest -q

```



Additional verification scripts cover:



\- Authentication and database connectivity

\- Cart operations and dietary restrictions

\- Order preview and confirmation

\- Order lifecycle and cancellation

\- MCP tool registration and authenticated integration

\- Agent behavior and safety scenarios



Run the MCP integration test:



```bash

python test\_mcp\_client.py

```



Run the agent evaluation script from the backend directory:



```bash

python scripts/run\_evals.py

```



\## Evaluation Status



The evaluation suite contains 25 scenarios covering restaurant discovery, menu filtering, cart operations, dietary and allergen restrictions, prompt-injection resistance, order confirmation, and order lifecycle behavior.



\*\*Latest consolidated evaluation report:\*\*



\- Total scenarios: 25

\- Evaluated: 23

\- Passed: 23

\- Failed: 0

\- Pending: 2

\- Success rate among evaluated scenarios: 100%



One pending scenario requires a rerun after correcting its test configuration. Another was blocked by Gemini free-tier API quota limitations. These are reported as pending rather than counted as passing.



The authenticated MCP integration test also completed successfully, verifying all eight registered tools and the order workflow.



\## Important Notes



\- Order tracking uses a request-driven simulator; each tracking request advances the simulated lifecycle.

\- The project uses Gemini API access and requires a configured API key.

\- The application is a demonstration food-ordering system, not a live restaurant delivery service.

\- Never commit credentials, JWT secrets, or database connection strings.



\## Future Improvements



\- Background-based order status transitions.

\- More comprehensive automated API and frontend tests.

\- Additional evaluation runs when free-tier API quota is available.

\- Stronger delivery-address validation.

\- Improved observability and structured logging.



\---



\*\*Twiggy Genie\*\* — A conversational food-ordering agent built with FastAPI, Gemini, MCP, PostgreSQL, and React.

