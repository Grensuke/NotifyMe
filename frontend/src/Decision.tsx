import {
  Bell,
  BellOff,
  Clock3,
  ShoppingBag,
  Building2,
  Package,
  Landmark,
  NotebookText,
  HeartPulse,
  Layers,
} from "lucide-react";
import { type Row, percent, pretty, textOf } from "./model";

export const icons = {
  all: Layers,
  notify: Bell,
  digest: Clock3,
  mute: BellOff,
};

export function Stamp({ row }: { row: Row }) {
  const tone = Array.from(row.name).reduce(
    (sum, c) => sum + c.charCodeAt(0),
    0,
  );
  if (row.signal.conversation === "group")
    return (
      <span className="stamp" aria-hidden="true">
        <svg className="scene" viewBox="0 0 48 48" aria-hidden="true">
          <path fill={tone % 2 ? "#f6ce91" : "#ffc1a3"} d="M0 0h48v48H0z" />
          <circle cx="31" cy="14" r="8" fill="#fff1cb" />
          <path fill="#b97e5f" d="M0 31 13 19 19 23 35 15 48 22v26H0Z" />
          <path fill="#537c70" d="M0 22 9 20 36 31 48 24V48H0Z" />
          <path fill="#1b4a48" d="M0 34 23 29 31 30 48 24v24H0Z" />
          <path fill="#b3cabb" d="M9 48q20-6 10-9t5-9q-7 3 0 6t-1 12" />
        </svg>
      </span>
    );
  if (row.signal.conversation === "personal")
    return (
      <span className={"stamp letter tone-" + (tone % 4)} aria-hidden="true">
        {row.name.startsWith("Contact ")
          ? row.name.slice(-2)
          : row.name
              .split(" ")
              .map((word) => word[0])
              .join("")
              .slice(0, 2)}
      </span>
    );
  const Icon = /bank|chase|express|razorpay/i.test(row.name)
    ? Landmark
    : /amazon|fedex/i.test(row.name)
      ? Package
      : /pharmacy|apollo/i.test(row.name)
        ? HeartPulse
        : /school|university|technology/i.test(row.name)
          ? NotebookText
          : /myntra|flipkart|target|nykaa|shopee/i.test(row.name)
            ? ShoppingBag
            : Building2;
  return (
    <span className={"stamp business tone-" + (tone % 4)} aria-hidden="true">
      <Icon size={22} />
    </span>
  );
}

export function MessageText({ row }: { row: Row }) {
  return (
    <p dir="auto">
      {textOf(row)
        .split(/(@u_\d+\b)/g)
        .map((part, i) => (i % 2 ? <em key={i}>{part}</em> : part))}
    </p>
  );
}

export function Evidence({ row: r }: { row: Row }) {
  const s = r.signal,
    b = s.behavior;
  const facts = [
    ["Prior messages", b.count],
    ["Open rate", percent(b.open_rate)],
    ["Reply rate", percent(b.reply_rate)],
    [
      s.conversation === "group"
        ? "Group muted"
        : s.conversation === "business"
          ? "Promotions"
          : "Quiet hours",
      s.conversation === "group"
        ? s.group_muted
          ? "Yes"
          : "No"
        : s.conversation === "business"
          ? s.allows_promotions === null
            ? "Unknown"
            : s.allows_promotions
              ? "Allowed"
              : "Opted out"
          : s.quiet
            ? "Active"
            : "Off",
    ],
  ];
  const source =
    (
      {
        rule: "Safety & priority rules",
        local: "Local policy",
        unavailable: "Manual review",
        fallback: "Local fallback",
      } as Record<string, string>
    )[r.source] || r.source;

  return (
    <details className="evidence">
      <summary>Decision details · {percent(r.confidence)} confidence</summary>
      <div className="metadata">
        {Array.from(
          new Set([
            pretty(r.message_type),
            pretty(s.conversation),
            pretty(r.media),
          ]),
        ).join(" · ")}
      </div>
      <dl className="facts">
        {facts.map(([label, value]) => (
          <div key={label}>
            <dt>{label}</dt>
            <dd>{value}</dd>
          </div>
        ))}
      </dl>
      <strong>Historical evidence</strong>
      {r.evidence.map((e) => (
        <details key={e.message_id}>
          <summary>
            {e.message_id} · {percent(e.similarity)} match{" "}
            {r.evidence_message_ids.split(";").includes(e.message_id)
              ? "· Cited"
              : ""}
          </summary>
          <p>{e.text}</p>
          <small>
            {e.replied
              ? "Replied"
              : e.dismissed
                ? "Dismissed"
                : e.opened
                  ? "Opened"
                  : "Unopened"}
          </small>
        </details>
      ))}
      {!r.evidence.length && (
        <div className="metadata">
          {r.source === "rule"
            ? "A rule resolved this message before retrieval."
            : "No matching messages retrieved."}
        </div>
      )}

      <div className="metadata">
        {source} · {r.latency_ms.toFixed(2)} ms
      </div>
    </details>
  );
}

export function MediaNote({ row }: { row: Row }) {
  if (row.media_status === "text") return null;
  return (
    <div className="metadata">
      {pretty(row.media)} ·{" "}
      {row.media_status === "offline"
        ? "Attachment not analyzed offline"
        : row.media_status === "extracted"
          ? "Includes extracted content"
          : "Extraction unavailable"}
    </div>
  );
}
