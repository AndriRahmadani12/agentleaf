export function ToolList({ tools }: { tools: { name: string; description: string }[] }) {
  return (
    <dl className="tool-list">
      {tools.map((tool) => (
        <div key={tool.name}>
          <dt>{tool.name}</dt>
          <dd>{tool.description}</dd>
        </div>
      ))}
    </dl>
  );
}
