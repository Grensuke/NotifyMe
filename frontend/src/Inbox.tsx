import { useState } from "react";
import {
  Bookmark,
  CheckCheck,
  ChevronDown,
  Search,
  X,
  ArrowRightLeft,
  ArrowDownWideNarrow,
} from "lucide-react";
import { Evidence, Stamp, MessageText, MediaNote } from "./Decision";
import {
  actions,
  sections,
  labels,
  matching,
  dateLabel,
  type Filter,
  type Row,
} from "./model";

const reasons = {
  notify: "Why now?",
  digest: "Why later?",
  mute: "Why muted?",
};

type Props = {
  rows: Row[];
  collection: boolean;
  read: string[];
  saved: string[];
  onRead: (ids: string[]) => void;
  onSave: (ids: string[]) => void;
  filter: Filter;
  choose: (f: Filter) => void;
  compare: (name: string) => void;
  back: () => void;
};

export function Inbox({
  rows,
  collection,
  read,
  saved,
  onRead,
  onSave,
  filter,
  choose,
  compare,
  back,
}: Props) {
  const [query, setQuery] = useState(""),
    [searching, setSearching] = useState(false),
    [newest, setNewest] = useState(false),
    [expanded, expand] = useState("");
  const bookmarks = saved
    .map((id) => rows.find((r) => r.message_id === id))
    .filter((r): r is Row => !!r);
  const base = collection ? bookmarks : rows;
  const selected = collection || searching ? "all" : filter;
  const list = matching(base, selected, query, !collection && !newest);
  if (collection && bookmarks.length === 0)
    return (
      <div className="empty flow">
        <Bookmark size={32} />
        <h2>Nothing saved yet</h2>Use the bookmark beside a message to keep it
        here.<button onClick={back}>Back to your briefing</button>
      </div>
    );
  const ids = list.map((r) => r.message_id);
  const complete = ids.every((id) => read.includes(id));
  const mark = complete ? "Mark unread" : "Mark all read";
  function toggleSearch() {
    setSearching(!searching);
    setQuery("");
    expand("");
  }
  return (
    <>
      <div className="bar">
        {searching ? (
          <div className="search">
            <Search size={18} />
            <input
              autoFocus
              type="search"
              value={query}
              placeholder={
                collection
                  ? "Search saved messages"
                  : "Search all messages, IDs or recipients"
              }
              aria-label="Search messages"
              onChange={(e) => {
                setQuery(e.target.value);
                expand("");
              }}
              onKeyDown={(e) => {
                if (e.key === "Escape") toggleSearch();
              }}
            />
            <span className="num" role="status">
              {list.length} {list.length === 1 ? "result" : "results"}
            </span>
            <button
              className="switch"
              aria-label="Close search"
              onClick={toggleSearch}
            >
              <X size={18} />
            </button>
          </div>
        ) : (
          <>
            {collection ? (
              <h2 className="heading">Bookmarks</h2>
            ) : (
              <div className="filters">
                {(filter === "all" ? [filter, ...actions] : actions).map(
                  (k) => (
                    <button
                      key={k}
                      aria-pressed={filter === k}
                      onClick={() => {
                        choose(k);
                        expand("");
                      }}
                    >
                      {sections[k]}
                      <span className="num">
                        {
                          rows.filter((r) => k === "all" || r.action === k)
                            .length
                        }
                      </span>
                    </button>
                  ),
                )}
              </div>
            )}
            <div className="list-tools">
              <button
                className="bare"
                title="Search messages"
                aria-label="Search messages"
                onClick={toggleSearch}
              >
                <Search size={17} />
              </button>
              {!collection && (
                <button
                  className="bare sort"
                  title={newest ? "Show featured first" : "Show newest first"}
                  aria-pressed={newest}
                  aria-label="Newest first"
                  onClick={() => setNewest(!newest)}
                >
                  <ArrowDownWideNarrow size={17} />
                  <span>{newest ? "Newest" : "Featured"}</span>
                </button>
              )}
              <button
                className="bare allread"
                title={mark}
                aria-label={mark}
                disabled={!list.length}
                onClick={() => {
                  expand("");
                  onRead(
                    complete
                      ? read.filter((id) => !ids.includes(id))
                      : [...new Set([...read, ...ids])],
                  );
                }}
              >
                <CheckCheck size={17} />
                <span>{mark}</span>
              </button>
            </div>
          </>
        )}
      </div>
      {list.length === 0 && (
        <div className="empty">
          <Search />
          <h2>No matches</h2>Try a sender, recipient or message ID.
          <button onClick={toggleSearch}>Close search</button>
        </div>
      )}
      <div className="flow" key={selected}>
        {list.map((r) => {
          const id = r.message_id,
            seen = read.includes(id),
            open = expanded === id,
            kept = saved.includes(id),
            why = reasons[r.action];
          const example = r.signal.direct
            ? "Direct mention"
            : r.message_type === "scam"
              ? "Suspicious link"
              : r.signal.conversation === "business"
                ? "Shopping offer"
                : "Team update";
          return (
            <article key={id} className={"entry " + (seen ? "opened" : "")}>
              <Stamp row={r} />
              <div className="content">
                <h3 className="by">
                  {r.name}
                  {!seen && <i aria-label="Unread" role="img" />}
                </h3>
                <MessageText row={r} />
                <div className="reasons">
                  {selected === "all" && (
                    <span className={r.action}>{labels[r.action]}</span>
                  )}
                  <button
                    className="why"
                    aria-expanded={open}
                    aria-label={why + " " + r.name}
                    onClick={() => {
                      expand(open ? "" : id);
                      if (!seen) onRead([...read, id]);
                    }}
                  >
                    {why}
                    <ChevronDown size={14} />
                  </button>
                </div>
              </div>
              <div className="row-actions">
                <time dateTime={r.created.replace(" ", "T")} title={r.created}>
                  <span>{dateLabel(r.created)} · </span>
                  {r.created.slice(11, 16)}
                </time>
                <button
                  className="save"
                  title={kept ? "Remove bookmark" : "Save message"}
                  aria-label={"Save message from " + r.name}
                  aria-pressed={kept}
                  onClick={() =>
                    onSave(
                      kept ? saved.filter((v) => v !== id) : [id, ...saved],
                    )
                  }
                >
                  <Bookmark size={18} />
                </button>
              </div>
              {open && (
                <div className="insight">
                  <div className="metadata">
                    {labels[r.action]} · To {r.user} · {id}
                  </div>
                  <p>{r.reason}</p>
                  <MediaNote row={r} />
                  <Evidence row={r} />
                  <button onClick={() => compare(example)}>
                    <ArrowRightLeft size={16} />
                    Compare recipients · {example} example
                  </button>
                </div>
              )}
            </article>
          );
        })}
      </div>
    </>
  );
}
