import { Bar, BarChart, CartesianGrid, Cell, LabelList, ResponsiveContainer, XAxis, YAxis } from "recharts";
import { getPm25Status, hasReading } from "@/lib/airQuality";

export function Pm25Chart({ grounds }) {
  const rows = grounds.filter(hasReading).map((g) => ({ name: g.ground, pm25: g.reading.pm25 }));
  if (rows.length === 0) return null;

  return (
    <section className="rounded-xl border border-border bg-card p-5">
      <h2 className="text-lg font-semibold">PM2.5 comparison</h2>
      <p className="text-xs text-muted-foreground">µg/m³, lower is better</p>
      <div className="mt-4" style={{ height: rows.length * 56 + 30 }}>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={rows} layout="vertical" margin={{ right: 40 }}>
            <CartesianGrid horizontal={false} stroke="rgba(255,255,255,0.08)" />
            <XAxis type="number" stroke="#8fa39a" fontSize={12} />
            <YAxis type="category" dataKey="name" width={110} stroke="#8fa39a" fontSize={12} tickLine={false} />
            <Bar dataKey="pm25" radius={[0, 6, 6, 0]} barSize={22} isAnimationActive={false}>
              {rows.map((row) => (
                <Cell key={row.name} fill={getPm25Status(row.pm25).color} />
              ))}
              <LabelList dataKey="pm25" position="right" fill="#f2f6f4" fontSize={12} />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}
