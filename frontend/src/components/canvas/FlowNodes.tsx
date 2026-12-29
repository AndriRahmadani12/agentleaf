"use client";

import { Handle, Position, type NodeProps } from "@xyflow/react";

import type { FlowNode } from "@/lib/graph";

const KIND_LABEL = { main: "Main agent", subagent: "Subagent", tool: "Tool" };

function NodeBody({ data }: Pick<NodeProps<FlowNode>, "data">) {
  return (
    <div className={`node ${data.kind}${data.active ? " is-active" : ""}`}>
      <div className="node-kind">
        {KIND_LABEL[data.kind]}
        {data.active && <span className="status busy">Working</span>}
      </div>
      <div className="node-title">{data.title}</div>
      {data.kind !== "tool" && <div className="node-detail">{data.detail}</div>}
      {data.notes?.map((note) => (
        <div key={note} className="node-detail">
          {note}
        </div>
      ))}
    </div>
  );
}

export function MainNode({ data }: NodeProps<FlowNode>) {
  return (
    <>
      <Handle type="target" position={Position.Top} id="tools" />
      <NodeBody data={data} />
      <Handle type="source" position={Position.Bottom} id="delegate" isConnectable={false} />
    </>
  );
}

export function SubagentNode({ data }: NodeProps<FlowNode>) {
  return (
    <>
      <Handle type="target" position={Position.Top} id="delegate" isConnectable={false} />
      <NodeBody data={data} />
      <Handle type="target" position={Position.Bottom} id="tools" />
    </>
  );
}

export function ToolNode({ data }: NodeProps<FlowNode>) {
  return (
    <>
      <Handle type="source" position={Position.Top} id="up" />
      <div title={data.detail}>
        <NodeBody data={data} />
      </div>
      <Handle type="source" position={Position.Bottom} id="down" />
    </>
  );
}

export const nodeTypes = { main: MainNode, subagent: SubagentNode, tool: ToolNode };
