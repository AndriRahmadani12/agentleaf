"use client";

import {
  Background,
  Controls,
  ReactFlow,
  type Connection,
  type Edge,
  type EdgeChange,
  type IsValidConnection,
  type NodeChange,
  useReactFlow,
} from "@xyflow/react";
import { useEffect, useState } from "react";

import { useTheme } from "@/hooks/useTheme";
import type { FlowNode, Measured } from "@/lib/graph";
import { groupTools, toolLabel } from "@/lib/tools";
import type { Position, ToolInfo } from "@/lib/types";

import { edgeTypes } from "./BranchEdges";
import { nodeTypes } from "./FlowNodes";

interface FlowCanvasProps {
  /** Only shows the flow: no toolbar, moving, selecting or connecting. */
  readOnly: boolean;
  nodes: FlowNode[];
  edges: Edge[];
  catalog: ToolInfo[];
  onMove: (id: string, position: Position) => void;
  onMeasure: (id: string, size: Measured) => void;
  onSelect: (id: string | null) => void;
  onRemoveNode: (id: string) => void;
  onRemoveEdge: (edge: Edge) => void;
  onConnectTool: (toolNodeId: string, agentNodeId: string) => void;
  onAddSubagent: () => void;
  onAddTool: (name: string) => void;
  onTidy: () => void;
}

const FIT = { padding: 0.1, maxZoom: 1.1 };

export function FlowCanvas(props: FlowCanvasProps) {
  const { nodes, edges, catalog, readOnly } = props;
  const [toolChoice, setToolChoice] = useState("");
  const { fitView } = useReactFlow();
  const theme = useTheme();
  const [tidied, setTidied] = useState(0);

  useEffect(() => {
    const timer = setTimeout(() => fitView({ ...FIT, duration: 200 }), 60);
    return () => clearTimeout(timer);
  }, [nodes.length, tidied, fitView]);
  const onCanvas = new Set(nodes.map((n) => n.id));
  const addable = catalog.filter((t) => !onCanvas.has(`tool:${t.name}`));

  function onNodesChange(changes: NodeChange<FlowNode>[]) {
    for (const change of changes) {
      if (change.type === "position" && change.position) props.onMove(change.id, change.position);
      if (change.type === "dimensions" && change.dimensions) props.onMeasure(change.id, change.dimensions);
      if (change.type === "select" && change.selected) props.onSelect(change.id);
      if (change.type === "remove") props.onRemoveNode(change.id);
    }
  }

  function onEdgesChange(changes: EdgeChange[]) {
    for (const change of changes) {
      const edge = change.type === "remove" ? edges.find((e) => e.id === change.id) : undefined;
      if (edge) props.onRemoveEdge(edge);
    }
  }

  const isValidConnection: IsValidConnection = (c) =>
    c.source.startsWith("tool:") && c.targetHandle === "tools" && !c.target.startsWith("tool:");

  function tidy() {
    props.onTidy();
    setTidied((count) => count + 1);
  }

  function addTool(name: string) {
    if (!name) return;
    props.onAddTool(name);
    setToolChoice("");
  }

  return (
    <div className={`canvas-wrap ${readOnly ? "read-only" : ""}`}>
      {!readOnly && (
        <div className="canvas-toolbar">
          <button className="button quiet" type="button" onClick={props.onAddSubagent}>
            Add subagent
          </button>
          <select
            className="select"
            aria-label="Add a tool"
            value={toolChoice}
            onChange={(e) => addTool(e.target.value)}
            disabled={!addable.length}
          >
            <option value="">Add tool</option>
            {groupTools(addable).map((group) => (
              <optgroup key={group.title} label={group.title}>
                {group.tools.map((t) => (
                  <option key={t.name} value={t.name}>
                    {toolLabel(t.name)}
                  </option>
                ))}
              </optgroup>
            ))}
          </select>
          <button className="button quiet" type="button" onClick={tidy}>
            Tidy up
          </button>
        </div>
      )}
      <div className="canvas-flow">
        <ReactFlow
          nodes={nodes}
          edges={edges}
          nodeTypes={nodeTypes}
          edgeTypes={edgeTypes}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onConnect={(c: Connection) => props.onConnectTool(c.source, c.target)}
          isValidConnection={isValidConnection}
          onPaneClick={() => props.onSelect(null)}
          nodesDraggable={!readOnly}
          nodesConnectable={!readOnly}
          nodesFocusable={!readOnly}
          edgesFocusable={!readOnly}
          elementsSelectable={!readOnly}
          deleteKeyCode={readOnly ? null : ["Backspace", "Delete"]}
          colorMode={theme}
          fitView
          fitViewOptions={FIT}
          minZoom={0.3}
          proOptions={{ hideAttribution: true }}
        >
          <Background gap={24} size={1} />
          <Controls showInteractive={false} />
        </ReactFlow>
      </div>
    </div>
  );
}
