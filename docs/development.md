# Development

`AgentSpec` (`backend/app/schemas/agent_spec.py`) is the single contract: the architect produces it, the canvas edits it, the runtime executes it.

## Layout

- `backend/` FastAPI, SQLAlchemy async, Alembic, deepagents 0.7
  - `app/services/builder/architect.py` prompt to `AgentSpec`, and revisions
  - `app/services/builder/runtime.py` `AgentSpec` to a deep agent, streams events
  - `app/services/builder/events.py` LangGraph `updates` chunks to canvas events
  - `app/services/builder/model_registry.py` model refs in a spec to chat models
  - `app/services/builder/tools.py` built in tool catalog
- `frontend/` Next.js 15, React Flow 12

## Run by hand

`./run.sh` does all of this for you. It needs Postgres and the values in `backend/.env` (see `backend/.env.example`).

Backend:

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

## Connecting models

For Azure OpenAI, paste the URL of the resource. With an API version the classic `/openai/deployments/...` API is used, without one the versionless `/openai/v1` API. The list shows your deployments.

The `AZURE_OPENAI_*` values in `backend/.env` are optional. When filled in, that model is the default until another one is picked.

Inside Docker, `localhost` is the container. To reach Ollama on the host use `http://host.docker.internal:11434/v1`.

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
| GET | `/api/v1/agents/{id}/conversations` | saved conversations |
| GET, DELETE | `/api/v1/conversations/{id}` | read with its run events, delete |
| GET | `/api/v1/agents/{id}/documents` | documents the agent saved |
| GET | `/api/v1/documents/{id}` | read a document |
| GET | `/api/v1/documents/{id}/download` | download it as Markdown or Excel |

## Checks

```
cd backend && .venv/Scripts/python -m pytest && .venv/Scripts/python -m mypy app
cd frontend && npx tsc --noEmit && npm run lint
```

`./run.sh test` runs all of them.

## Notes

- The model in `backend/.env` is reached over Azure Foundry `/openai/v1`, which speaks the plain OpenAI protocol, so it is used through `ChatOpenAI(base_url=...)`, not `AzureChatOpenAI`.
- deepagents 0.7 no longer adds a todo list by default; `planning: true` adds `TodoListMiddleware`.
- `LoopGuardMiddleware` counts model turns since the last question that repeat a tool call, and only for tools from the spec and delegation. The file tools of deepagents and the todo list are left out, since reading the same notes twice is normal. `RECURSION_LIMIT` in `runtime.py` catches everything else.
- Token counts come from what the provider reports with each model answer. A provider that reports nothing shows no count, and summaries deepagents makes of long conversations are not included.
- Conversations are saved in `conversations` and `conversation_turns`, one row per question with its run events as JSON. The agent's full memory lives in an in-memory checkpointer; after an API restart `RunService` hands it the earlier questions and answers instead, so tool output from before is gone for the agent.
- MCP servers are added on the Catalog page by URL (streamable HTTP). Their tool definitions are cached in Postgres and named `server__tool`; each call opens its own connection. Local `stdio` servers are not supported, since they would let anyone who reaches the API run commands on the host.
- MCP access tokens and model API keys are stored unencrypted in Postgres. The API never returns them.
- `web_search` uses the `ddgs` package, which needs no API key but reads public search pages, so it can be rate limited.
- `write_spreadsheet` stores its sheets as JSON in `documents`; the `.xlsx` is built on download and every text cell stays text, never a formula.
- New tools go in `tools.py` and `BUILTIN_TOOLS`; the architect and the canvas pick them up from the catalog.
- `write_document` (`app/services/builder/document_tool.py`) saves Markdown deliverables to Postgres, per agent and conversation; the same title in the same conversation replaces the earlier version. Files from deepagents' own `write_file` stay private to the run, so when a subagent owns `write_document` the main agent does not get `write_file` at all (`HideToolsMiddleware`), otherwise it tends to save a second copy into `/tmp` and point the user at it.
- `run.sh` starts uvicorn with `--timeout-graceful-shutdown 5`: on Windows a reload otherwise hangs while a run is streaming, and the old code keeps serving.
