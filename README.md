<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/banner-dark.png">
    <img src="docs/images/banner-light.png" alt="agentleaf. Describe an agent. Get a flow you can edit and run." width="720">
  </picture>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-24603F" alt="MIT license"></a>
  <img src="https://img.shields.io/badge/python-3.12%2B-24603F" alt="Python 3.12 or newer">
  <img src="https://img.shields.io/badge/Next.js-15-24603F" alt="Next.js 15">
  <a href="https://github.com/langchain-ai/deepagents"><img src="https://img.shields.io/badge/built%20on-deepagents-24603F" alt="Built on deepagents"></a>
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> |
  <a href="#what-you-can-do">What you can do</a> |
  <a href="#how-it-works">How it works</a> |
  <a href="docs/development.md">Development</a>
</p>

agentleaf is an open source, self-hosted builder for teams of AI agents. Write what you need in plain language and it drafts a main agent, its subagents and their tools as a tree on a canvas. Change it by hand or by asking, then watch every step while it runs.

[![A prompt is typed, a tree of agents grows from it, and two more subagents sprout when asked](docs/images/promo.gif)](docs/images/promo.mp4)

<p align="center"><sub><a href="docs/images/promo.mp4">Watch the full video</a>, 38 seconds with sound. The agent, its run and its results are real.</sub></p>

## Quick start

You need [Docker](https://docs.docker.com/get-docker/) and an API key for any supported model, or a local [Ollama](https://ollama.com).

```bash
git clone https://github.com/AndriRahmadani12/agentleaf.git
cd agentleaf
cp backend/.env.example backend/.env
docker compose up --build
```

Open http://localhost:3753, connect a model on the **Models** page, and describe your first agent. There is no need to fill in `backend/.env` for this.

For Ollama on the same computer, use `http://host.docker.internal:11434/v1` as its URL.

> [!WARNING]
> agentleaf has no login, and it stores API keys unencrypted in its database. It only listens on your own machine by default. Keep it that way.

## What you can do

### Grow a team of agents on a canvas

The main agent is the trunk, subagents are leaves, and tools hang from the branches. Drag a tool onto an agent to hand it over, or write "add a subagent that checks every claim" and let the flow be redrawn.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/canvas-dark.png">
  <img src="docs/images/canvas-light.png" alt="The canvas with a main agent, five subagents and nine tools">
</picture>

### Watch it think

Edit and Run are separate modes. While an agent works, its branches light up and a notebook records each plan, handover, tool call and result with the time it happened.

- **Token counts.** Each agent shows the tokens it used in the latest run, and every run ends with its total.
- **Loop guard.** An agent that calls the same tool with the same input a third time is stopped before that call runs. A stuck subagent ends alone, tells the main agent why, and the rest of the run goes on.
- **Stop button.** End a run yourself at any moment.
- **History.** Every conversation is saved with its notebook. Open an old one to read it again or carry on.

![A run of the Tech Stack Advisor agent: three subagents research at the same time, one scores the options, one writes the report](docs/images/demo.gif)

<p align="center"><sub>A real run, sped up from about two minutes. Five subagents compare pgvector, Qdrant and Chroma, then save a spreadsheet and a report.</sub></p>

### Keep what it makes

Agents save reports you can read in the app or download as Markdown, and tables you can download as Excel workbooks.

| Report | Spreadsheet |
|---|---|
| ![A report with a recommendation](docs/images/document.png) | ![A spreadsheet with weighted scores](docs/images/spreadsheet.png) |

### Plug in tools and MCP servers

Web search, page reading, Wikipedia, a calculator, documents and spreadsheets are built in. Connect any remote [MCP](https://modelcontextprotocol.io) server by its URL to add more, or start from the suggestions in the catalog.

![Two tools from the Context7 MCP server are ticked and grow on the docs-reviewer subagent](docs/images/mcp.gif)

Pick which agent gets which tool. Agents tend to skip a tool nobody told them about, so agentleaf offers to add it to that agent's instructions for you.

The catalog shows every server you connected and what it offers:

![The catalog with connected MCP servers](docs/images/catalog.png)

### Bring your own model

OpenAI, Azure OpenAI, Anthropic, Gemini, OpenRouter, Groq, DeepSeek, Mistral, Ollama, or any service that speaks the OpenAI protocol. Give each subagent its own model if you like: a small one to search, a strong one to write.

## Try this one

The agent in the pictures began as this prompt, and was then refined by hand:

> Help a team choose between open source technologies. Research them on the web, look inside their repositories, check the official docs, score them in a spreadsheet, and write a recommendation with sources.

It uses three MCP servers from the catalog: DeepWiki, Context7 and code search.

## How it works

```mermaid
flowchart LR
  prompt([Your prompt]) --> architect[Architect]
  architect --> spec[(Agent spec)]
  spec <--> canvas[Canvas]
  spec --> runtime[deepagents runtime]
  runtime --> tools[Built in and MCP tools]
  runtime -- live events --> notebook[Run notebook]
```

One agent spec sits in the middle. The architect writes it, the canvas edits it, and the runtime turns it into a [deepagents](https://github.com/langchain-ai/deepagents) graph and streams what happens. The backend is FastAPI and Postgres, the frontend is Next.js and React Flow.

## Status

agentleaf is young and changes often. Known gaps:

- **Knowledge**, a vector store for your own documents, is coming soon. The page is only a placeholder today.
- MCP servers that need an OAuth login or run as a local command are not supported.

## Contributing

Issues and pull requests are welcome. To work on the code without Docker you need Python 3.12, Node.js and Postgres, with its login in `backend/.env`:

```bash
./run.sh        # sets up what is missing, then starts everything
./run.sh test   # tests, type checks and lint
```

The project layout, the API and the design notes are in [docs/development.md](docs/development.md).

## License

[MIT](LICENSE)
