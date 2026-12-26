\# Architecture and Engineering Decisions



\## 1. Separate Frontend and Backend

The application uses a React frontend and a FastAPI backend. This keeps the user interface separate from business logic and API operations.



\## 2. PostgreSQL for Persistent Data

PostgreSQL is used to store application data, including restaurants, dishes, and order-related information. Neon provides the hosted database.



\## 3. MCP for Tool Integration

The backend exposes tools through a Streamable HTTP MCP endpoint. Typed tools allow the agent to interact with application capabilities through defined interfaces.



\## 4. Tool-Based Agent Workflow

The AI agent uses backend tools for restaurant search, menu retrieval, cart operations, and order-related workflows. This keeps data operations within application-controlled functions rather than relying on generated text.



\## 5. Explicit Order Approval

An order preview is presented before an order is placed. The user must explicitly approve the order. Declining the preview clears the pending approval state without changing the cart or placing an order.



\## 6. Safety and Validation

Backend validation and guardrails are used for cart and order operations. Restaurant and dish descriptions are treated as untrusted input and should not override application instructions.



\## 7. Evaluation and Testing

The project includes backend test modules and evaluation scripts. Evaluation result files are maintained under the backend directory to track tested agent scenarios and outcomes.



\## 8. Deployment

The frontend and backend are deployed as separate services. The backend provides the API and MCP endpoint consumed by the frontend and supported MCP clients.

