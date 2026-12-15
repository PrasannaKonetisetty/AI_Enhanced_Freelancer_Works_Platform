# Generative AI module

`Backend/app/services/genai_service.py` provides the generation service and `Backend/app/routes/genai.py` exposes the authenticated API.

Supported generation types: `proposal`, `profile_summary`, `project_description`, `client_message`, and `portfolio_description`.

The service calls an OpenAI-compatible `/chat/completions` endpoint only when `OPENAI_API_KEY` is configured. It uses structured context, and the system instruction explicitly prohibits fabricated experience, skills, clients, achievements or guarantees. When no key is configured, a transparent contextual-template fallback keeps the application usable without paid API access. Responses include `provider` so the UI and API consumer can distinguish the source. Generated content always requires user review.
