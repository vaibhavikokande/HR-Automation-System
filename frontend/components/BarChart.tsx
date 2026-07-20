interface BarChartProps {
  data: { label: string; count: number }[];
  emptyLabel?: string;
}

export default function BarChart({ data, emptyLabel = "No data yet." }: BarChartProps) {
  if (data.length === 0) {
    return <p className="text-sm text-gray-500">{emptyLabel}</p>;
  }

  const max = Math.max(1, ...data.map((d) => d.count));

  return (
    <div className="space-y-2">
      {data.map((d) => (
        <div key={d.label} className="flex items-center gap-3" title={`${d.label}: ${d.count}`}>
          <span className="w-32 shrink-0 truncate text-xs text-gray-600">{d.label}</span>
          <div className="h-3 flex-1 rounded-full bg-gray-100">
            <div
              className="h-3 rounded-full bg-indigo-500"
              style={{ width: `${(d.count / max) * 100}%` }}
            />
          </div>
          <span className="w-10 shrink-0 text-right text-xs font-medium text-gray-700">{d.count}</span>
        </div>
      ))}
    </div>
  );
}
