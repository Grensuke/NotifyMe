export type Action = "notify" | "digest" | "mute";
export type Row = {
  message_id: string;
  name: string;
  action: Action;
  message_type: string;
  confidence: number;
  reason: string;
  media: string;
  user: string;
  created: string;
  source: string;
  latency_ms: number;
  media_status: string;
  signal: {
    conversation: string;
    parsed_text: string;
    quiet: boolean;
    direct: boolean;
    group_muted: boolean;
    verified: boolean;
    allows_promotions: boolean | null;
    behavior: {
      open_rate: number | null;
      reply_rate: number | null;
      count: number;
    };
  };
  evidence: {
    message_id: string;
    text: string;
    similarity: number;
    replied: boolean;
    dismissed: boolean;
    opened: boolean;
  }[];
  evidence_message_ids: string;
};
export type Demo = {
  fictional?: boolean;
  messages: Row[];
  examples: { name: string; contact: string; text: string; results: Row[] }[];
};
export type Mode = "static" | "offline" | "live";
export const labels = {
  all: "All",
  notify: "Notify",
  digest: "Digest",
  mute: "Mute",
};
export type Filter = keyof typeof labels;
export const keys = Object.keys(labels) as Filter[];
export const percent = (n: number | null) =>
  n === null ? "Unknown" : Math.round(n * 100) + "%";
export const pretty = (s: string) =>
  s.replaceAll("_", " ").replace(/^./, (c) => c.toUpperCase());
export const textOf = (r: Row) =>
  r.signal.parsed_text ||
  (r.media === "voice" ? "Voice note" : "Image attachment");

export const sections = {
  notify: "Priority",
  digest: "Digest",
  mute: "Muted",
  all: "All",
};
export const actions: Action[] = ["notify", "digest", "mute"];
export const pages = ["Briefing", "Compare", "Saved", "Analytics"] as const;
export type Page = (typeof pages)[number];

export const dateLabel = (value: string, weekday = false) =>
  new Date(value.slice(0, 10) + "T12:00:00").toLocaleDateString("en-GB", {
    weekday: weekday ? "long" : undefined,
    day: "numeric",
    month: weekday ? "long" : "short",
  });

export function matching(
  rows: Row[],
  filter: Filter,
  query: string,
  featured: boolean,
) {
  const term = query.trim().toLowerCase();
  const filtered = rows.filter(
    (r) =>
      (filter === "all" || filter === r.action) &&
      [
        r.name,
        textOf(r),
        r.message_type,
        r.user,
        r.message_id,
        r.media,
        r.action,
      ]
        .join(" ")
        .toLowerCase()
        .includes(term),
  );
  if (featured) {
    const rank = (r: Row) => {
      const i = highlights.indexOf(r.message_id);
      return i < 0 ? highlights.length : i;
    };
    filtered.sort((a, b) => rank(a) - rank(b));
  }
  return filtered;
}
// Showcase a range of routing decisions without altering their predictions.
const highlights = [
  "msg_056",
  "msg_100",
  "msg_025",
  "msg_031",
  "msg_044",
  "msg_081",
  "msg_099",
  "msg_005",
  "msg_011",
  "msg_103",
];
