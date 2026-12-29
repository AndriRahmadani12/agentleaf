# agentleaf

Describe an agent in plain language, get a [deepagents](https://github.com/langchain-ai/deepagents) flow drawn on a canvas, edit it by hand or by asking, and run it with a live notebook of what each agent and tool is doing.

```
prompt --> AgentArchitect (LLM, structured output) --> AgentSpec --> Postgres
                                                          |
             canvas (React Flow) <-- edit / ask for changes
                                                          |
             run --> AgentRuntime: AgentSpec -> create_deep_agent() --> SSE events --> notebook + node highlights
```

`AgentSpec` (`backend/app/schemas/agent_spec.py`) is the single contract: the architect produces it, the canvas edits it, the runtime executes it.

## Layout

- `backend/` FastAPI, SQLAlchemy async, Alembic, deepagents 0.7
  - `app/services/builder/architect.py` prompt to `AgentSpec`, and revisions
  - `app/services/builder/runtime.py` `AgentSpec` to a deep agent, streams events
  - `app/services/builder/events.py` LangGraph `updates` chunks to canvas events
  - `app/services/builder/model_registry.py` model refs in a spec to chat models
  - `app/services/builder/tools.py` built in tool catalog
- `frontend/` Next.js 15, React Flow 12

## Run with Docker

Copy `backend/.env.example` to `backend/.env`, then:

```
docker compose up --build
```

This starts Postgres, applies the migrations and serves the app on http://localhost:3753. The `POSTGRES_*` values in `backend/.env` are ignored here, the stack uses its own database. Stop it with ctrl+c; `docker compose down` removes the containers and keeps the data.

The API has no authentication, so the ports are only reachable from this machine. Do not expose them as they are.

## Models

Connect OpenAI, Azure OpenAI, Anthropic, Gemini, OpenRouter, Groq, DeepSeek, Mistral, Ollama or any other service that speaks the OpenAI protocol on the Models page, then pick the models to use. One of them is the default; an agent or subagent can have its own while editing it. A model is tried with a tool call before it is added, since agents cannot work without tools.

For Azure OpenAI, paste the URL of the resource. With an API version the classic `/openai/deployments/...` API is used, without one the versionless `/openai/v1` API. The list shows your deployments.

The `AZURE_OPENAI_*` values in `backend/.env` are optional. When filled in, that model is the default until another one is picked.

Inside Docker, `localhost` is the container. To reach Ollama on the host use `http://host.docker.internal:11434/v1`.

## Run without Docker

Needs Postgres and the values in `backend/.env` (see `backend/.env.example`). From Git Bash or any bash:

```
./run.sh          # set up what is missing, migrate, start backend and frontend, ctrl+c stops both
./run.sh setup    # venv, dependencies and migrations only
./run.sh be       # backend only
./run.sh fe       # frontend only
./run.sh test     # pytest, mypy, tsc and lint
```

Ports default to 8543 (API) and 3753 (app), override with `BE_PORT=8001 FE_PORT=3001 ./run.sh`. The API accepts requests from any localhost port, so changing them needs no other edit.

Or by hand, backend:

```
cd backend
uv venv --python 3.12 .venv
uv pip install --python .venv -e ".[dev]"
.venv/Scripts/python -m alembic upgrade head
.venv/Scripts/python -m uvicorn app.main:app --port 8000 --reload
```

Frontend:

```
cd frontend
npm install
npm run dev
```

With the manual commands the app is on http://localhost:3000; set `NEXT_PUBLIC_API_URL` if the API is not on `http://localhost:8000`.

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/v1/tools` | tool catalog, built in and MCP |
| GET, POST | `/api/v1/mcp-servers` | list, connect an MCP server |
| POST | `/api/v1/mcp-servers/{id}/refresh` | read its tools again |
| DELETE | `/api/v1/mcp-servers/{id}` | remove it |
| GET | `/api/v1/models` | models ready to use, and the default |
| PUT | `/api/v1/models/default` | pick the default model |
| GET, POST | `/api/v1/model-providers` | list, connect a provider |
| DELETE | `/api/v1/model-providers/{id}` | disconnect it |
| GET | `/api/v1/model-providers/{id}/offered-models` | everything the provider has |
| POST | `/api/v1/model-providers/{id}/models` | try a model and add it |
| DELETE | `/api/v1/model-providers/{id}/models/{model}` | remove it |
| GET, POST | `/api/v1/agents` | list, draft from a prompt |
| GET, PUT, DELETE | `/api/v1/agents/{id}` | read, save spec and layout, delete |
| POST | `/api/v1/agents/{id}/revisions` | change the spec by prompt |
| POST | `/api/v1/agents/{id}/runs` | run, streams `text/event-stream` |
| GET | `/api/v1/agents/{id}/documents` | documents the agent saved |
| GET | `/api/v1/documents/{id}` | read a document |
| GET | `/api/v1/documents/{id}/download` | download it as Markdown or Excel |

## Checks

```
cd backend && .venv/Scripts/python -m pytest && .venv/Scripts/python -m mypy app
cd frontend && npx tsc --noEmit && npm run lint
```

## Notes

- The model in `backend/.env` is reached over Azure Foundry `/openai/v1`, which speaks the plain OpenAI protocol, so it is used through `ChatOpenAI(base_url=...)`, not `AzureChatOpenAI`.
- deepagents 0.7 no longer adds a todo list by default; `planning: true` adds `TodoListMiddleware`.
- Conversation threads live in an in-memory checkpointer, so they reset when the API restarts.
- MCP servers are added on the Catalog page by URL (streamable HTTP). Their tool definitions are cached in Postgres and named `server__tool`; each call opens its own connection. Local `stdio` servers are not supported, since they would let anyone who reaches the API run commands on the host.
- MCP access tokens and model API keys are stored unencrypted in Postgres. The API never returns them.
- `web_search` uses the `ddgs` package, which needs no API key but reads public search pages, so it can be rate limited.
- `write_spreadsheet` stores its sheets as JSON in `documents`; the `.xlsx` is built on download and every text cell stays text, never a formula.
- New tools go in `tools.py` and `BUILTIN_TOOLS`; the architect and the canvas pick them up from the catalog.
- `write_document` (`app/services/builder/document_tool.py`) saves Markdown deliverables to Postgres, per agent and conversation; the same title in the same conversation replaces the earlier version. Files from deepagents' own `write_file` stay private to the run, so when a subagent owns `write_document` the main agent does not get `write_file` at all (`HideToolsMiddleware`), otherwise it tends to save a second copy into `/tmp` and point the user at it.
- `run.sh` starts uvicorn with `--timeout-graceful-shutdown 5`: on Windows a reload otherwise hangs while a run is streaming, and the old code keeps serving.
