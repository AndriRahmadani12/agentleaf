import { AgentComposer } from "@/components/AgentComposer";
import { AgentList } from "@/components/AgentList";
import { SiteHeader } from "@/components/SiteHeader";

export default function HomePage() {
  return (
    <>
      <SiteHeader />
      <main className="home frame">
        <header>
          <h1>Describe an agent. Get a flow you can edit and run.</h1>
          <p className="home-lede">A main agent plans the work, hands it to focused subagents, and calls tools.</p>
        </header>
        <AgentComposer />
        <AgentList />
      </main>
    </>
  );
}
