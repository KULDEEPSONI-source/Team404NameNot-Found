import React from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const SEV_COLORS: Record<string, string> = {
  Critical: "#EF4444",
  High: "#DB6D31",
  Medium: "#C58A2A",
  Low: "#245BFF",
  Informational: "#8591A3",
};

const CustomTooltip: React.FC<{
  active?: boolean;
  payload?: { name: string; value: number; color?: string }[];
  label?: string;
}> = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null;
  return (
    <div className="chart-tooltip rounded-xl border border-white/15 px-3.5 py-2.5 text-xs shadow-xl backdrop-blur-xl">
      {label && <div className="mb-1.5 font-medium text-[#F5F7FF]">{label}</div>}
      <div className="space-y-1">
        {payload.map((entry, idx) => (
          <div key={idx} className="flex items-center justify-between gap-4">
            <span className="flex items-center gap-1.5 text-[#8792A8]">
              <span
                className="h-2 w-2 rounded-full"
                style={{ backgroundColor: entry.color || "#00E5FF" }}
              />
              {entry.name}
            </span>
            <span className="font-mono font-semibold text-[#F5F7FF]">
              {entry.name === "Security Score" ? `${entry.value}%` : entry.value}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
};

export const VulnerabilityDistributionChart: React.FC<{ data: { name: string; value: number }[] }> = ({ data }) => {
  if (!data.length) {
    return (
      <div className="flex h-64 items-center justify-center rounded-xl border border-dashed border-white/10 bg-white/[0.015] px-6 text-center text-sm text-[#8792A8]">
        Findings by severity will appear here after your first scan.
      </div>
    );
  }

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 12, right: 12, left: -18, bottom: 0 }}>
          <CartesianGrid stroke="rgba(100,116,139,0.16)" strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="name" stroke="#8792A8" fontSize={11} tickLine={false} axisLine={false} />
          <YAxis stroke="#8792A8" fontSize={11} tickLine={false} axisLine={false} allowDecimals={false} />
          <Tooltip cursor={{ fill: "rgba(113,133,173,0.07)" }} content={<CustomTooltip />} />
          <Bar dataKey="value" name="Findings" radius={[8, 8, 2, 2]} maxBarSize={44} isAnimationActive>
            {data.map((entry) => (
              <Cell key={entry.name} fill={SEV_COLORS[entry.name] || "#00E5FF"} fillOpacity={0.88} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
};

export const ScanActivityChart: React.FC<{
  data: { id: string; label: string; findings: number; score: number }[];
}> = ({ data }) => (
  <div className="h-64 w-full">
    <ResponsiveContainer width="100%" height="100%">
      <AreaChart data={data} margin={{ top: 12, right: 0, left: -12, bottom: 0 }}>
        <defs>
          <linearGradient id="scoreGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="#245BFF" stopOpacity={0.2} />
            <stop offset="95%" stopColor="#245BFF" stopOpacity={0} />
          </linearGradient>
          <linearGradient id="findGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="#43AFC8" stopOpacity={0.16} />
            <stop offset="95%" stopColor="#43AFC8" stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid stroke="rgba(100,116,139,0.16)" strokeDasharray="3 3" vertical={false} />
        <XAxis dataKey="label" stroke="#8792A8" fontSize={11} tickLine={false} axisLine={false} />
        <YAxis
          yAxisId="score"
          domain={[0, 100]}
          tickFormatter={(value: number) => `${value}%`}
          stroke="#8792A8"
          fontSize={10}
          tickLine={false}
          axisLine={false}
          width={42}
        />
        <YAxis
          yAxisId="findings"
          orientation="right"
          allowDecimals={false}
          stroke="#8792A8"
          fontSize={10}
          tickLine={false}
          axisLine={false}
          width={28}
        />
        <Tooltip content={<CustomTooltip />} />
        <Area
          yAxisId="score"
          type="monotone"
          dataKey="score"
          name="Security Score"
          stroke="#245BFF"
          strokeWidth={2}
          fill="url(#scoreGrad)"
          animationDuration={750}
          activeDot={{ r: 4, fill: "#245BFF", stroke: "#FFFFFF", strokeWidth: 2 }}
        />
        <Area
          yAxisId="findings"
          type="monotone"
          dataKey="findings"
          name="Findings"
          stroke="#43AFC8"
          strokeWidth={2}
          fill="url(#findGrad)"
          animationDuration={750}
          activeDot={{ r: 4, fill: "#43AFC8", stroke: "#FFFFFF", strokeWidth: 2 }}
        />
      </AreaChart>
    </ResponsiveContainer>
  </div>
);
