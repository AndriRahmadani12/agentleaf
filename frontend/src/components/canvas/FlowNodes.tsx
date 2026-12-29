"use client";

import { Handle, Position, useUpdateNodeInternals, type NodeProps } from "@xyflow/react";
import { useEffect } from "react";

import { AgentLeaf } from "@/components/AgentLeaf";
import { ToolIcon } from "@/components/catalog/ToolIcon";
import type { FlowNode, FlowNodeData } from "@/lib/graph";
import { toolLook } from "@/lib/toolProfiles";

const KIND_LABEL = { main: "Main agent", subagent: "Subagent", tool: "Tool" };

function NodeHead({ data }: { data: FlowNodeData }) {
  return (
    <div>
      <div className="node-kind">
        {KIND_LABEL[data.kind]}
        {data.active && <span className="status busy">Working</span>}
      </div>
      <div className="node-title">{data.title}</div>
    </div>
  );
}

function NodeNotes({ data }: { data: FlowNodeData }) {
  return [...(data.notes ?? []), ...(data.tokens ? [data.tokens] : [])].map((note) => (
    <div key={note} className="node-detail num">
      {note}
    </div>
  ));
}

const nodeClass = (data: FlowNodeData, extra = "") =>
  `node ${data.kind}${extra && ` ${extra}`}${data.active ? " is-active" : ""}`;

export function MainNode({ data }: NodeProps<FlowNode>) {
  return (
    <>
      <Handle type="target" position={Position.Top} id="tools" />
      <div className={nodeClass(data)}>
        <div className="node-lead">
          {data.leaf && <AgentLeaf {...data.leaf} />}
          <NodeHead data={data} />
        </div>
        <div className="node-detail">{data.detail}</div>
        <NodeNotes data={data} />
      </div>
      <Handle className="joint" type="source" position={Position.Bottom} id="delegate" isConnectable={false} />
      <Handle className="joint" type="target" position={Position.Bottom} id="tools-below" isConnectable={false} />
    </>
  );
}

export function SubagentNode({ id, data }: NodeProps<FlowNode>) {
  const updateInternals = useUpdateNodeInternals();
  const stem = data.stem ?? "left";
  // the stem corner carries the handle, react flow only sees it move when told
  useEffect(() => updateInternals(id), [id, stem, updateInternals]);
  return (
    <>
      <Handle
        className={`joint stem-${stem}`}
        type="target"
        position={Position.Top}
        id="delegate"
        isConnectable={false}
      />
      <div className={nodeClass(data, `stem-${stem}`)}>
        <NodeHead data={data} />
        <div className="node-detail">{data.detail}</div>
        <NodeNotes data={data} />
      </div>
      <Handle type="target" position={Position.Bottom} id="tools" />
    </>
  );
}

export function ToolNode({ data }: NodeProps<FlowNode>) {
  const look = toolLook(data.tool ?? data.title);
  return (
    <>
      <Handle type="source" position={Position.Top} id="up" />
      <div className={nodeClass(data)} title={data.detail}>
        <span className={`tool-icon ${look.purpose}`}>
          <ToolIcon name={look.icon} size={20} />
        </span>
        <div>
          <NodeHead data={data} />
          <NodeNotes data={data} />
        </div>
      </div>
      <Handle type="source" position={Position.Bottom} id="down" />
    </>
  );
}

export const nodeTypes = { main: MainNode, subagent: SubagentNode, tool: ToolNode };
