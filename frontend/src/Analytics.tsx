import React from "react";
import { ChartNoAxesCombined } from "lucide-react";
import { icons } from "./Decision";
import { type Row, type Filter, keys, percent, pretty, labels } from "./model";
function Spark({ rows }: { rows: Row[] }) {
  const days = Array.from(
    { length: 14 },
    (_, i) =>
      rows.filter((r) => Number(r.created.slice(8, 10)) === 18 + i).length,
  );
  const points = days.map((n, i) => [
    i * 10,
    36 - (32 * n) / Math.max(...days, 1),
  ]);
  let d = "M" + points[0].join(",");
  for (let i = 1; i < points.length; i++)
    d +=
      " C" +
      (i * 10 - 5) +
      "," +
      points[i - 1][1] +
      " " +
      (i * 10 - 5) +
      "," +
      points[i][1] +
      " " +
      points[i].join(",");
  const id = React.useId();
  return (
    <svg
      viewBox="0 0 130 42"
      className="spark"
      aria-label={"Daily counts " + days.join(", ")}
    >
      <defs>
        <linearGradient id={id} x2="0" y2="1">
          <stop stopColor="currentColor" stopOpacity=".25" />
          <stop offset="1" stopColor="currentColor" stopOpacity="0" />
        </linearGradient>
      </defs>
      <path d={d + " L130,42 L0,42Z"} fill={"url(#" + id + ")"} />
      <path d={d} fill="none" stroke="currentColor" strokeWidth="2" />
    </svg>
  );
}
function Stats({ rows, choose }: { rows: Row[]; choose: (k: Filter) => void }) {
  return (
    <section className="stats">
      {keys.map((k) => {
        const Icon = icons[k],
          subset = rows.filter((r) => k === "all" || r.action === k);
        return (
          <button key={k} className={"metric " + k} onClick={() => choose(k)}>
            <div className="metric-title">
              <Icon size={17} />
              <span>{k === "all" ? "Messages" : labels[k]}</span>
            </div>
            <div className="numbers">
              <strong>{subset.length}</strong>
              {k !== "all" && (
                <small>{percent(subset.length / rows.length)}</small>
              )}
            </div>
            <Spark rows={subset} />
          </button>
        );
      })}
    </section>
  );
}

export function Analytics({
  rows,
  choose,
  fictional,
}: {
  rows: Row[];
  choose: (key: Filter) => void;
  fictional?: boolean;
}) {
  const by = (label: string, field: (r: Row) => string) => (
    <section className="panel" key={label}>
      <div className="bar">
        <ChartNoAxesCombined size={18} />
        <h2>{label}</h2>
      </div>
      <div className="details">
        {Array.from(new Set(rows.map(field)))
          .map((k) => [k, rows.filter((r) => field(r) === k).length] as const)
          .sort((a, b) => b[1] - a[1])
          .map(([k, n]) => (
            <div key={k} className="breakdown">
              <div className="legend">
                {pretty(k)}
                <span>{n}</span>
              </div>
              <div>
                <div style={{ width: percent(n / rows.length) }} />
              </div>
            </div>
          ))}
      </div>
    </section>
  );
  return (
    <div className="analytics flow">
      <Stats rows={rows} choose={choose} />
      <div className="columns">
        {by("Message categories", (r) => r.message_type)}
        <div className="totals">
          {by("Input format", (r) => r.media)}
          {by("Decision source", (r) => r.source)}
          <p className="metadata">
            {fictional
              ? "The offline router processed eight fictional text messages. These counts describe the demo inbox."
              : "Recorded offline results. Images use captions only. Voice notes have no transcript in this run. Counts describe predictions, not accuracy."}
          </p>
        </div>
      </div>
    </div>
  );
}
