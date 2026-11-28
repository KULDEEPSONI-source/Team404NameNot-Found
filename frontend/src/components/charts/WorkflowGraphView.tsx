import React from "react";
import type { WorkflowGraphEdge, WorkflowGraphNode } from "../../types";

export const WorkflowGraphView: React.FC<{
  nodes: WorkflowGraphNode[];
  edges: WorkflowGraphEdge[];
}> = ({ nodes, edges }) => {
  if (nodes.length === 0) {
    return (
      <div className="flex h-64 items-center justify-center rounded-xl border border-dashed border-white/10 text-sm text-[#8792A8]">
        Start a workflow exploration to render the interactive navigation & form graph.
      </div>
    );
  }

  // Deterministic horizontal layered layout
  const width = 820;
  const height = Math.max(300, Math.ceil(nodes.length / 3) * 110 + 60);
  const positions: Record<string, { x: number; y: number }> = {};

  nodes.forEach((node, idx) => {
    const col = idx % 3;
    const row = Math.floor(idx / 3);
    positions[node.id] = {
      x: 130 + col * 265,
      y: 65 + row * 105,
    };
  });

  const nodeColor = (type: string) => {
    if (type === "start") return "#7185AD";
    if (type === "warning") return "#EF4444";
    if (type === "form") return "#9389AD";
    return "#7890AE";
  };

  return (
    <div className="overflow-x-auto rounded-xl border border-white/10 bg-[#05070E]/90 p-3">
      <svg viewBox={`0 0 ${width} ${height}`} className="w-full min-w-[660px]" style={{ height }}>
        <defs>
          <marker id="arrow-normal" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto">
            <path d="M0,0 L0,6 L8,3 z" fill="#7890AE" />
          </marker>
          <marker id="arrow-warn" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto">
            <path d="M0,0 L0,6 L8,3 z" fill="#EF4444" />
          </marker>
        </defs>

        {edges.map((edge, idx) => {
          const from = positions[edge.source];
          const to = positions[edge.target];
          if (!from || !to) return null;
          const midX = (from.x + to.x) / 2;
          const midY = (from.y + to.y) / 2 - 12;
          return (
            <g key={`${edge.source}-${edge.target}-${idx}`}>
              <line
                x1={from.x}
                y1={from.y}
                x2={to.x}
                y2={to.y}
                stroke={edge.suspicious ? "#C66F73" : "rgba(113,133,173,0.42)"}
                strokeWidth={edge.suspicious ? 2.2 : 1.5}
                strokeDasharray={edge.suspicious ? "5 4" : undefined}
                markerEnd={edge.suspicious ? "url(#arrow-warn)" : "url(#arrow-normal)"}
              />
              <text x={midX} y={midY} fill={edge.suspicious ? "#A5525A" : "#707B8C"} fontSize="10" textAnchor="middle">
                {edge.label}
              </text>
            </g>
          );
        })}

        {nodes.map((node) => {
          const pos = positions[node.id];
          const stroke = nodeColor(node.node_type);
          return (
            <g key={node.id} transform={`translate(${pos.x - 95}, ${pos.y - 24})`}>
              <rect
                width="190"
                height="48"
                rx="10"
                fill="#FFFFFF"
                stroke={stroke}
                strokeWidth="1.6"
              />
              <text x="12" y="20" fill="#202633" fontSize="11.5" fontWeight="600">
                {node.label.slice(0, 24)}
              </text>
              <text x="12" y="36" fill="#707B8C" fontSize="10">
                {node.node_type.toUpperCase()} {node.status_code ? `· HTTP ${node.status_code}` : ""}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
};
