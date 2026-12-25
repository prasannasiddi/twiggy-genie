\# Twiggy Genie — System Architecture



\## 1. Overview



Twiggy Genie is an AI-powered food-ordering application built with React, FastAPI, Google Gemini, PostgreSQL, and the Model Context Protocol (MCP).



Users interact with a conversational agent to discover restaurants, explore menus, manage carts, preview orders, confirm purchases, and track or cancel orders.



\## 2. High-Level Architecture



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

&#x20;   |     |                |

&#x20;   |  Gemini Agent    Service Layer

&#x20;   |     |                |

&#x20;   |  Tool Executor       |

&#x20;   |     |                |

&#x20;   |  MCP Client          |

&#x20;   |     |                |

&#x20;   |  Authenticated MCP Server

&#x20;   |     |

&#x20;   |  +--+-------------------+

&#x20;   |  |          |           |

&#x20;   | Restaurant  Cart       Order

&#x20;   | Tools       Tools      Tools

&#x20;   |  |          |           |

&#x20;   +--+----------+-----------+

&#x20;              |

&#x20;          PostgreSQL

```



\## 3. Technology Stack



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



\## 4. Main Components



\### Frontend



The React application provides:

\- Conversational chat interface.

\- Restaurant and menu discovery.

\- Cart visibility and management.

\- Order preview and explicit approval.

\- Visible tool execution traces.



The backend URL can be configured using `VITE\_API\_BASE\_URL`.



\### FastAPI Backend



The backend exposes authentication, chat, restaurant, cart, and order APIs.



It coordinates requests between the frontend, AI agent, MCP client, and database services.



\### AI Agent



The Gemini-powered agent:

\- Interprets natural-language requests.

\- Selects appropriate tools.

\- Maintains conversation context.

\- Requests clarification when necessary.

\- Presents order previews.

\- Requires explicit user approval before order placement.



\### MCP Integration



The MCP server uses Streamable HTTP and bearer-token authentication.



It exposes eight tools:



1\. `search\_restaurants`

2\. `get\_menu`

3\. `add\_to\_cart`

4\. `view\_cart`

5\. `preview\_order`

6\. `place\_order`

7\. `track\_order`

8\. `cancel\_order`



The tool executor restricts execution to the supported tool set.



\### Database



PostgreSQL stores user profiles, restaurants, dishes, carts, cart items, orders, and related order records.



SQLAlchemy provides database access through the service layer.



\## 5. Order Workflow



1\. The user searches for a restaurant.

2\. The agent retrieves compatible restaurant and menu options.

3\. The user selects dishes.

4\. The agent adds selected dishes to the cart.

5\. The agent requests an order preview.

6\. The backend validates the cart and generates a confirmation identifier.

7\. The user explicitly approves the preview.

8\. The backend validates the confirmation and places the order.

9\. The user can track or cancel the order when eligible.



Order confirmations are tied to the user and cart snapshot. Cart changes invalidate outstanding confirmations, and confirmation identifiers are single-use.



\## 6. Delivery Time Estimation



The order preview includes preparation time and an estimated travel duration when customer and restaurant coordinates are available.



The travel estimate uses straight-line geographic distance and an assumed average speed of 20 km/h.



The total estimate is calculated as:



`Total ETA = Preparation Time + Estimated Travel Time`



If coordinates are unavailable, the application reports that the total ETA cannot be calculated.



This is a distance-based estimate, not a live traffic or road-routing prediction.



\## 7. Safety and Validation



The application enforces:

\- User-specific authentication and authorization.

\- Dietary and allergen restrictions.

\- Restaurant availability checks.

\- Single-restaurant cart restrictions.

\- Cart and order validation.

\- Expiring order previews.

\- Single-use confirmation identifiers.

\- Additional confirmation for orders above ₹2,000.

\- Backend validation against unapproved order placement.



\## 8. Evaluation and Testing



The project includes standalone verification scripts for authentication, cart operations, order workflows, MCP integration, agent behavior, and delivery ETA calculations.



The consolidated evaluation report currently records:

\- Total scenarios: 25

\- Evaluated: 23

\- Passed: 23

\- Failed: 0

\- Pending: 2



The pending scenarios are not counted as passing.



\## 9. Deployment Considerations



The frontend and backend can be deployed separately.



Deployment requires:

\- A PostgreSQL database.

\- Backend environment variables.

\- A valid Gemini API key.

\- A secure JWT secret.

\- Production frontend CORS configuration.

\- A publicly accessible authenticated MCP endpoint.



The current application uses simulated order lifecycle transitions and is a demonstration system, not a live restaurant delivery service.
