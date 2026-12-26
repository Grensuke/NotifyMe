import React, { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  ArrowDownWideNarrow,
  Bell,
  BellOff,
  ChartNoAxesCombined,
  Check,
  Clock3,
  Database,
  FlaskConical,
  Github,
  Image,
  Inbox,
  Layers,
  MessageSquare,
  Mic,
  Paperclip,
  Play,
  Radio,
  Search,
  ShieldCheck,
  SlidersHorizontal,
  Sparkles,
  Users,
  X,
  Zap,
} from "lucide-react";
import "./style.css";

type Action = "notify" | "digest" | "mute";
type Row = {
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
type Demo = {
  messages: Row[];
  examples: { name: string; contact: string; text: string; results: Row[] }[];
};
type Mode = "static" | "offline" | "live";
const labels = { all: "All", notify: "Notify", digest: "Digest", mute: "Mute" };
type Filter = keyof typeof labels;
const keys = Object.keys(labels) as Filter[];
const icons = { all: Layers, notify: Bell, digest: Clock3, mute: BellOff };
const focus = [
  "msg_100",
  "msg_031",
  "msg_044",
  "msg_025",
  "msg_081",
  "msg_099",
  "msg_005",
  "msg_011",
  "msg_103",
];
const tabs = ["Inbox", "Simulator", "Analytics"];
const percent = (n: number | null) =>
  n === null ? "Unknown" : Math.round(n * 100) + "%";
const pretty = (s: string) =>
  s.replaceAll("_", " ").replace(/^./, (c) => c.toUpperCase());
const mediaIcon = (r: Row) =>
  r.media === "image" ? Image : r.media === "voice" ? Mic : MessageSquare;
const textOf = (r: Row) =>
  r.signal.parsed_text ||
  (r.media === "voice" ? "Voice note" : "Image attachment");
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
            <div className="flex items-center gap-2">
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
function Avatar({ row: r }: { row: Row }) {
  const Icon =
    r.signal.conversation === "group"
      ? Users
      : r.signal.conversation === "business"
        ? ShieldCheck
        : null;
  const hue = ((Number(r.message_id.slice(-3)) || 6) * 73) % 360;
  return (
    <span
      className="avatar"
      style={{
        background: "hsl(" + hue + " 39% 21%)",
        color: "hsl(" + hue + " 85% 80%)",
      }}
    >
      {Icon ? <Icon size={20} /> : r.name.slice(-2)}
    </span>
  );
}
function Badge({ action }: { action: Action }) {
  const Icon = icons[action];
  return (
    <span className={"badge " + action}>
      <Icon size={14} />
      {labels[action]}
    </span>
  );
}
function Detail({ row: r, close }: { row: Row; close?: () => void }) {
  const s = r.signal,
    b = s.behavior,
    Media = mediaIcon(r);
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
    <article className="panel inspector">
      <div className="bar">
        <Sparkles size={18} className="accent" />
        <h2>Decision inspector</h2>
        <span className="ml-auto mono">
          {r.message_id.startsWith("msg") ? r.message_id : "Simulation"}
        </span>
        {close && (
          <button
            className="mobileclose"
            onClick={close}
            aria-label="Close inspector"
          >
            <X />
          </button>
        )}
      </div>
      <div className="details">
        <div className="flex items-center gap-3">
          <Avatar row={r} />
          <div>
            <h3>{r.name}</h3>
            <div className="metadata">
              {pretty(s.conversation)} · To {r.user}
            </div>
          </div>
          <span className="ml-auto metadata flex items-center gap-2">
            <Media size={15} />
            {pretty(r.media)}
          </span>
        </div>
        <p className="message">{textOf(r)}</p>
        {r.media_status !== "text" && (
          <p className="notice">
            {r.media_status === "offline"
              ? "Offline preview · Attachment not analyzed"
              : r.media_status === "extracted"
                ? "Includes extracted content"
                : "Extraction unavailable · Check original media"}
          </p>
        )}
        <section className={"verdict " + r.action}>
          <div>
            <div className="flex items-center gap-3">
              <Badge action={r.action} />
              <span className="category">{pretty(r.message_type)}</span>
            </div>
            <p>{r.reason}</p>
          </div>
          <div className="gauge">
            <div
              style={{
                background:
                  "conic-gradient(var(--tone) " +
                  percent(r.confidence) +
                  ", #ffffff14 0)",
              }}
            >
              <strong>{percent(r.confidence)}</strong>
            </div>
            <small>Confidence</small>
          </div>
        </section>
        <div className="subheading">
          <Activity size={16} />
          Context signals
        </div>
        <div className="facts">
          {facts.map(([label, value]) => (
            <div key={label}>
              <span>{label}</span>
              <strong>{value}</strong>
            </div>
          ))}
        </div>
        <div className="subheading">
          <Database size={16} />
          Historical evidence <small>{r.evidence.length}</small>
        </div>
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
        <footer>
          <Zap size={15} />
          {source}
          <span className="ml-auto">{r.latency_ms.toFixed(2)} ms</span>
        </footer>
      </div>
    </article>
  );
}
function InboxView({
  rows,
  filter,
  setFilter,
}: {
  rows: Row[];
  filter: Filter;
  setFilter: (k: Filter) => void;
}) {
  const [query, setQuery] = useState(""),
    [selected, select] = useState("msg_100"),
    [open, show] = useState(false);
  const [latest, sort] = useState(false);
  const priority = (r: Row) =>
    focus.includes(r.message_id) ? focus.indexOf(r.message_id) : 100;
  const filtered = rows.filter(
    (r) =>
      (filter === "all" || r.action === filter) &&
      [r.name, textOf(r), r.message_type, r.user, r.message_id, r.media]
        .join(" ")
        .toLowerCase()
        .includes(query.toLowerCase()),
  );
  if (!latest) filtered.sort((a, b) => priority(a) - priority(b));
  const active = filtered.find((r) => r.message_id === selected) || filtered[0];
  useEffect(() => {
    const esc = (e: KeyboardEvent) => {
      if (e.key === "Escape") show(false);
    };
    window.addEventListener("keydown", esc);
    return () => window.removeEventListener("keydown", esc);
  }, []);
  return (
    <div className={"columns " + (open ? "opened" : "")}>
      <section className="panel feed">
        <div className="bar">
          <h2>Messages</h2>
          <small className="count">{filtered.length}</small>
          <button
            className="ml-auto minor"
            onClick={() => {
              sort(!latest);
              select("");
            }}
          >
            <ArrowDownWideNarrow size={16} />
            {latest ? "Newest" : "Featured"}
          </button>
        </div>
        <div className="filters">
          <label className="search">
            <Search size={17} />
            <input
              aria-label="Search messages"
              placeholder="Search messages..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
            {query && (
              <button aria-label="Clear search" onClick={() => setQuery("")}>
                <X size={16} />
              </button>
            )}
          </label>
          <div className="segments">
            {keys.map((k) => (
              <button
                key={k}
                className={filter === k ? "selected" : ""}
                onClick={() => setFilter(k)}
              >
                {labels[k]}
              </button>
            ))}
          </div>
        </div>
        <div className="list" key={filter + query + latest}>
          {filtered.map((r) => {
            const Media = mediaIcon(r);
            return (
              <button
                key={r.message_id}
                className={"row " + (r === active ? "chosen" : "")}
                onClick={() => {
                  select(r.message_id);
                  show(true);
                }}
              >
                <Avatar row={r} />
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-2">
                    <h3 className="truncate">{r.name}</h3>
                    <small className="ml-auto shrink-0">
                      {r.created.slice(8, 10)} Jul · {r.created.slice(-5)}
                    </small>
                  </div>
                  <div className="preview">
                    <Media size={14} />
                    <span className="truncate">{textOf(r)}</span>
                  </div>
                  <div className="flex items-center gap-3">
                    <Badge action={r.action} />
                    <small>{pretty(r.message_type)}</small>
                  </div>
                </div>
              </button>
            );
          })}
          {!active && <p className="p-6">No matching messages.</p>}
        </div>
      </section>
      {active ? (
        <Detail row={active} close={() => show(false)} />
      ) : (
        <section className="panel p-8">Try another search or filter.</section>
      )}
    </div>
  );
}
function Simulator({ demo, mode }: { demo: Demo; mode: Mode }) {
  const [i, setI] = useState(0),
    [user, setUser] = useState(0),
    [custom, setCustom] = useState(""),
    [contact, setContact] = useState("u_041");
  const [result, setResult] = useState<Row>(),
    [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [file, setFile] = useState<File>();
  const example = demo.examples[i],
    preset = example?.results[user];
  async function run() {
    setBusy(true);
    setError("");
    setResult(undefined);
    const body = { text: custom, user: user ? "u_002" : "u_001", contact };
    try {
      const form = new FormData();
      Object.entries(body).forEach(([k, v]) => form.append(k, v));
      if (file) form.append("file", file);
      const response = await fetch(
        "/api/v1/route" + (file ? "/media" : ""),
        file
          ? { method: "POST", body: form }
          : {
              method: "POST",
              body: JSON.stringify(body),
              headers: { "Content-Type": "application/json" },
            },
      );
      const json = await response.json();
      if (!response.ok) throw Error(json.detail);
      setResult(json);
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="columns">
      <section className="panel controls">
        <div className="bar">
          <SlidersHorizontal size={18} />
          <h2>Test a decision</h2>
        </div>
        <fieldset disabled={busy} className="details">
          <h3>Scenario</h3>
          <div className="chips">
            {[
              ...demo.examples.map((e) => e.name),
              ...(mode === "static" ? [] : ["Custom"]),
            ].map((n, j) => (
              <button
                key={n}
                className={i === j ? "selected" : ""}
                onClick={() => {
                  setI(j);
                  setError("");
                  setResult(undefined);
                  setFile(undefined);
                }}
              >
                {n}
              </button>
            ))}
          </div>
          {example ? (
            <p className="quote">{example.text}</p>
          ) : (
            <>
              <label>
                Sender
                <select
                  value={contact}
                  onChange={(e) => {
                    setContact(e.target.value);
                    setResult(undefined);
                  }}
                >
                  <option value="u_041">Personal contact</option>
                  <option value="business_003">Flipkart</option>
                  <option value="group_001">Family group</option>
                </select>
              </label>
              <textarea
                maxLength={3000}
                value={custom}
                placeholder="Type a message to route..."
                onChange={(e) => {
                  setCustom(e.target.value);
                  setResult(undefined);
                }}
              />
              {mode === "live" && (
                <label className="minor">
                  <Paperclip size={16} />
                  {file?.name || "Add image or voice note · 4 MB"}
                  <input
                    className="sr-only"
                    type="file"
                    accept="image/jpeg,image/png,audio/mpeg,audio/wav"
                    onChange={(e) => {
                      setFile(e.target.files?.[0]);
                      setResult(undefined);
                    }}
                  />
                </label>
              )}
            </>
          )}
          <h3>Recipient profile</h3>
          {["Opted out of promotions", "Accepts promotions"].map((name, j) => (
            <button
              className={"profile " + (user === j ? "active" : "")}
              key={j}
              onClick={() => {
                setUser(j);
                setResult(undefined);
              }}
            >
              <Users size={20} />
              <div>
                Recipient 00{j + 1}
                <small>{name}</small>
              </div>
              {j === user && <Check className="ml-auto" size={18} />}
            </button>
          ))}
          {example ? (
            <p className="metadata">
              Switch recipients to compare the recorded offline decisions.
            </p>
          ) : (
            <>
              <p className="metadata">
                {mode === "live"
                  ? "Live mode sends content and relevant history to Groq. Use sample data only."
                  : "Offline mode uses local text rules. Enable live mode on the server for image and audio uploads."}
              </p>
              <button
                className="primary"
                disabled={busy || (!custom.trim() && !file)}
                onClick={run}
              >
                <Play size={16} />
                {busy ? "Analyzing…" : "Analyze message"}
              </button>
            </>
          )}
          {error && <p role="alert">{error}</p>}
        </fieldset>
      </section>
      {preset || result ? (
        <Detail row={preset || result!} />
      ) : (
        <section className="panel empty">
          <Sparkles size={32} />
          {busy
            ? "Analyzing message…"
            : "Run the simulator to inspect a decision."}
        </section>
      )}
    </div>
  );
}
function Analytics({ rows }: { rows: Row[] }) {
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
              <div className="flex">
                {pretty(k)}
                <span className="ml-auto">{n}</span>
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
    <div className="columns">
      {by("Message categories", (r) => r.message_type)}
      <div className="grid gap-5 content-start">
        {by("Input format", (r) => r.media)}
        {by("Decision source", (r) => r.source)}
        <p className="metadata">
          Recorded offline results. Images use captions only. Voice notes have
          no transcript in this run. Counts describe predictions, not accuracy.
        </p>
      </div>
    </div>
  );
}
function App() {
  const [demo, setDemo] = useState<Demo>(),
    [mode, setMode] = useState<Mode>("static"),
    [page, setPage] = useState(0),
    [filter, setFilter] = useState<Filter>("all"),
    [failed, fail] = useState(false);
  useEffect(() => {
    const embedded = document.getElementById("snapshot");
    if (embedded?.textContent) {
      setDemo(JSON.parse(embedded.textContent));
      return;
    }
    fetch("./demo.json")
      .then((r) => r.json())
      .then(setDemo)
      .catch(() => fail(true));
    fetch("/health")
      .then((r) => r.json())
      .then((h) => {
        if (h.status === "ok" && typeof h.live === "boolean")
          setMode(h.live ? "live" : "offline");
      })
      .catch(() => {});
  }, []);
  return (
    <>
      <header>
        <div className="wrap top">
          <div className="brand">
            <i>
              <Radio size={25} />
            </i>
            NotifyMe
          </div>
          <nav>
            {[Inbox, FlaskConical, ChartNoAxesCombined].map((Icon, i) => (
              <button
                key={i}
                className={page === i ? "current" : ""}
                onClick={() => setPage(i)}
              >
                <Icon size={17} />
                {tabs[i]}
              </button>
            ))}
          </nav>
          <div className="tools">
            <span className="mode">
              <i />
              {mode === "live" ? "Live API" : "Demo mode"}
            </span>
            <a
              href="https://github.com/Grensuke/NotifyMe"
              aria-label="View GitHub repository"
            >
              <Github size={21} />
            </a>
          </div>
        </div>
      </header>
      <main className="wrap">
        <div className="heading">
          <div>
            <h1>
              {
                [
                  "Notification inbox",
                  "Routing simulator",
                  "Routing analytics",
                ][page]
              }
            </h1>
            <p>
              {page === 1
                ? "Explore how sender, context and recipient preferences affect routing."
                : "Offline snapshot · 18–31 July 2026"}
            </p>
          </div>
          {page !== 1 && (
            <button className="primary" onClick={() => setPage(1)}>
              <FlaskConical size={17} />
              Try simulator
            </button>
          )}
        </div>
        {demo ? (
          <>
            {page !== 1 && (
              <Stats
                rows={demo.messages}
                choose={(k) => {
                  setFilter(k);
                  setPage(0);
                }}
              />
            )}
            {page === 0 ? (
              <InboxView
                rows={demo.messages}
                filter={filter}
                setFilter={setFilter}
              />
            ) : page === 1 ? (
              <Simulator demo={demo} mode={mode} />
            ) : (
              <Analytics rows={demo.messages} />
            )}
          </>
        ) : (
          <p>
            {failed
              ? "Unable to load the snapshot. Refresh to try again."
              : "Loading messages…"}
          </p>
        )}
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
