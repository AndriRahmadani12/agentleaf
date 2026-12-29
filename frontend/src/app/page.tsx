import { AgentComposer } from "@/components/AgentComposer";
import { AgentList } from "@/components/AgentList";
import { ThemeToggle } from "@/components/ThemeToggle";

const STEPS = [
  {
    title: "Describe",
    text: "Say what the agent should do. A main agent, its subagents and their tools are drafted for you.",
  },
  {
    title: "Shape",
    text: "Drag tools onto agents, rewrite instructions, or ask for a change in plain words.",
  },
  {
    title: "Run",
    text: "Every plan, delegation and tool call lands in the run notebook as it happens.",
  },
];

export default function HomePage() {
  return (
    <>
      <header className="site-header">
        <div className="frame">
          <span className="brand">Deepagents builder</span>
          <ThemeToggle />
        </div>
      </header>
      <main className="home frame">
        <section className="home-make">
          <h1>Describe an agent. Get a flow you can edit and run.</h1>
          <p className="home-lede">
            Each agent is a deep agent: a main agent that plans, delegates to focused subagents, and calls tools.
          </p>
          <AgentComposer />
          <ol className="steps">
            {STEPS.map((step, i) => (
              <li key={step.title}>
                <span className="step-number num">{i + 1}</span>
                <div>
                  <h3>{step.title}</h3>
                  <p>{step.text}</p>
                </div>
              </li>
            ))}
          </ol>
        </section>
        <AgentList />
      </main>
    </>
  );
}
