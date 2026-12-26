import { useState, useEffect, useLayoutEffect } from "react";
import { createRoot } from "react-dom/client";
import { ChartNoAxesCombined, Github, Moon, Sun } from "lucide-react";
import { Inbox } from "./Inbox";
import { Coast } from "./Coast";
import { Compare } from "./Compare";
import { Analytics } from "./Analytics";
import {
  type Filter,
  type Mode,
  type Page,
  type Demo,
  pages,
  dateLabel,
} from "./model";
import "./style.css";

function usePreference<T>(
  name: string,
  initial: T,
  valid: (value: unknown) => boolean,
) {
  const key = "notifyme.v1." + name;
  const [value, setValue] = useState<T>(() => {
    try {
      const stored = JSON.parse(localStorage.getItem(key) ?? "null");
      if (valid(stored)) return stored;
    } catch {
      /* Storage can be unavailable in private or standalone windows. */
    }
    return initial;
  });
  useEffect(() => {
    try {
      localStorage.setItem(key, JSON.stringify(value));
    } catch {
      /* Retain session state in memory. */
    }
  }, [key, value]);
  return [value, setValue] as const;
}

function Dashboard({ demo, mode }: { demo: Demo; mode: Mode }) {
  const rows = demo.messages;
  const validIds = (v: unknown) =>
    Array.isArray(v) && v.every((id) => rows.some((r) => r.message_id === id));
  const scope = demo.fictional ? "portfolio." : "";
  const [read, setRead] = usePreference<string[]>(scope + "read", [], validIds);
  const [saved, setSaved] = usePreference<string[]>(
    scope + "saved",
    [],
    validIds,
  );
  const [dark, setDark] = usePreference(
    "dark",
    matchMedia("(prefers-color-scheme: dark)").matches,
    (v) => typeof v === "boolean",
  );
  const [page, setPage] = useState<Page>("Briefing"),
    [filter, choose] = useState<Filter>("notify"),
    [scenario, setScenario] = useState(demo.examples[0].name);
  const remaining = rows.filter(
    (r) => r.action === "notify" && !read.includes(r.message_id),
  ).length;
  const mast = {
    Briefing: [
      demo.fictional
        ? "Fictional inbox · 31 July"
        : dateLabel(rows[0].created, true),
      dark ? "Evening brief" : "Morning brief",
      remaining
        ? remaining +
          " priority " +
          (remaining === 1 ? "message" : "messages") +
          " to review"
        : "All priority messages read",
    ],
    Compare: [
      "Routing simulator",
      "Compare",
      scenario === "Custom"
        ? "Try your own message."
        : "One message, two recipients.",
    ],
    Saved: [
      "Your collection",
      "Saved messages",
      saved.length +
        " " +
        (saved.length === 1 ? "message" : "messages") +
        " saved",
    ],
    Analytics: [
      "Recorded decisions",
      "Analytics",
      rows.length + " messages routed offline",
    ],
  }[page];
  useLayoutEffect(() => {
    document.documentElement.style.colorScheme = dark ? "dark" : "light";
    document
      .querySelector('meta[name="theme-color"]')
      ?.setAttribute("content", dark ? "#101f26" : "#fffcf6");
  }, [dark]);
  useEffect(() => {
    document.title = "NotifyMe · " + page;
    window.scrollTo(0, 0);
  }, [page]);

  return (
    <>
      <header>
        <div className="brand">
          <svg viewBox="0 0 48 40" width="37" height="33" aria-hidden="true">
            <path
              fill="currentColor"
              d="M1 6C9 8 17 10 24 19Q33 5 47 1C38 8 34 19 28 25L40 31L26 29L10 40L18 26Q12 14 1 6Z"
            />
            <path fill="var(--clay)" d="M1 6Q13 13 18 26L7 19Z" />
          </svg>
          NotifyMe
        </div>
        <nav aria-label="Main">
          {pages.slice(0, 3).map((tab) => (
            <button
              key={tab}
              aria-pressed={page === tab}
              onClick={() => setPage(tab)}
            >
              {tab}
            </button>
          ))}
        </nav>
        <div className="tools">
          <button
            className="switch"
            aria-label="Toggle night mode"
            title={dark ? "Morning theme" : "Evening theme"}
            aria-pressed={dark}
            onClick={() => setDark(!dark)}
          >
            {dark ? <Sun size={19} /> : <Moon size={19} />}
          </button>
          <button
            className="chart"
            aria-label="Analytics"
            title="Analytics"
            aria-pressed={page === "Analytics"}
            onClick={() => setPage("Analytics")}
          >
            <ChartNoAxesCombined size={18} />
          </button>
        </div>
      </header>
      <div className="shore">
        <Coast dark={dark} />
        <div className="mast">
          <div className="day">{mast[0]}</div>
          <h1>{mast[1]}</h1>
          <div className="sub" role="status">
            {mast[2]}
          </div>
        </div>
      </div>
      <main>
        {page === "Analytics" ? (
          <Analytics
            fictional={demo.fictional}
            rows={rows}
            choose={(k) => {
              choose(k);
              setPage("Briefing");
            }}
          />
        ) : page === "Compare" ? (
          <Compare
            demo={demo}
            mode={mode}
            scenario={scenario}
            choose={setScenario}
          />
        ) : (
          <Inbox
            key={page}
            rows={rows}
            collection={page === "Saved"}
            read={read}
            saved={saved}
            onRead={setRead}
            onSave={setSaved}
            filter={filter}
            choose={choose}
            back={() => setPage("Briefing")}
            compare={(name) => {
              setScenario(name);
              setPage("Compare");
            }}
          />
        )}
      </main>
      <footer className="foot">
        <span>
          {demo.fictional ? "Fictional inbox" : "Sample inbox"} · {rows.length}{" "}
          messages
        </span>
        <span className="footnote" role="status">
          {page === "Compare"
            ? scenario === "Custom"
              ? mode === "live"
                ? "Live routing"
                : "Local routing"
              : "Recorded offline decisions"
            : rows.length -
              read.length +
              " unread · " +
              saved.length +
              " saved"}
        </span>
        <a href="https://github.com/Grensuke/NotifyMe">
          <Github size={15} /> GitHub
        </a>
      </footer>
    </>
  );
}

async function loadDemo(): Promise<Demo> {
  const embedded = document.getElementById("snapshot")?.textContent;
  if (embedded) return JSON.parse(embedded);
  const response = await fetch("./demo.json");
  if (!response.ok) throw Error();
  return response.json();
}

function App() {
  const [demo, setDemo] = useState<Demo>(),
    [mode, setMode] = useState<Mode>("static"),
    [failed, fail] = useState(false);
  useEffect(() => {
    loadDemo()
      .then((data) => {
        if (!data.messages?.length || !data.examples?.length) throw Error();
        setDemo(data);
      })
      .catch(() => fail(true));
    if (!document.getElementById("snapshot")) {
      fetch("/health")
        .then((r) => r.json())
        .then((h) => {
          if (h.status === "ok" && typeof h.live === "boolean")
            setMode(h.live ? "live" : "offline");
        })
        .catch(() => {
          /* The static build works without a routing server. */
        });
    }
  }, []);
  if (!demo)
    return (
      <div className="empty" role="status">
        <h2>NotifyMe</h2>
        {failed ? (
          <>
            Couldn’t load the recorded inbox.
            <button onClick={() => location.reload()}>Try again</button>
          </>
        ) : (
          "Opening your briefing…"
        )}
      </div>
    );
  return <Dashboard demo={demo} mode={mode} />;
}
createRoot(document.getElementById("root")!).render(<App />);
