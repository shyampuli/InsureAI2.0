# Security Model

- JWT authentication protects customer data endpoints.
- Customer identity comes from the verified JWT, never from the prompt.
- Every database query is scoped to `current_customer.id`.
- LLMs never execute SQL.
- Prompt injection and unsafe requests are blocked before intent routing.
- API keys remain backend-only environment variables.
- `/api/query` returns a safe presentation model instead of raw database dictionaries.
- Password hashes are never returned.
- Logs use request IDs and avoid credentials/tokens/API keys.
- `.env`, databases, logs, virtual environments and generated audio are ignored.
