# frontend

Reserved for a user interface. **No frontend exists yet**; this project ships a FastAPI service (`backend/`) and the ML library (`app/`).

If a UI is added, keep it self-contained here (its own package manifest and tests), talk to the API only through the documented
OpenAPI contract, and add it to the CI paths, the Dockerfile and the structure rule in `.cursor/rules/repo-structure.mdc`.
