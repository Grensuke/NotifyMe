import { useState } from "react";
import { Paperclip, ArrowRight, X } from "lucide-react";
import { Evidence, icons, MessageText, Stamp, MediaNote } from "./Decision";
import { labels, type Demo, type Row, type Mode } from "./model";

const profiles = ["u_001", "u_002"];
const nameOf = (user: string) => "Recipient " + user.replace("u_", "");

function Results({ rows }: { rows: Row[] }) {
  const first = rows[0];
  return (
    <div className="flow" aria-live="polite">
      <div className="example">
        <Stamp row={first} />
        <div>
          <strong>{first.name}</strong>
          <MessageText row={first} />
          <MediaNote row={first} />
        </div>
      </div>
      <div className="pair">
        {rows.map((r) => {
          const Icon = icons[r.action],
            prefs = r.signal.allows_promotions;
          return (
            <section className="outcome" key={r.user}>
              <div className="id">
                {nameOf(r.user)}
                <span>{r.user}</span>
              </div>
              {r.signal.conversation === "business" && prefs !== null && (
                <div className="metadata">
                  {prefs ? "Accepts promotions" : "Opted out of promotions"}
                </div>
              )}
              <div className={"description " + r.action}>
                <Icon />
                {labels[r.action]}
              </div>
              <p>{r.reason}</p>
              <Evidence row={r} />
            </section>
          );
        })}
      </div>
    </div>
  );
}

function Custom({ mode }: { mode: Mode }) {
  const [rows, setRows] = useState<Row[]>([]),
    [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [file, setFile] = useState<File>(),
    [text, setText] = useState(""),
    [contact, setContact] = useState("u_041"),
    [recipient, setRecipient] = useState(profiles[0]);
  function clear() {
    setRows([]);
    setError("");
  }
  async function run() {
    clear();
    if (file && file.size > 4 * 1024 * 1024) {
      setError("Choose a file up to 4 MB.");
      return;
    }
    setBusy(true);
    try {
      let response: Response;
      if (file) {
        const form = new FormData();
        form.append("file", file);
        form.append("user", recipient);
        form.append("text", text);
        form.append("contact", contact);
        response = await fetch("/api/v1/route/media", {
          method: "POST",
          body: form,
        });
      } else {
        const messages = profiles.map((user) => ({ user, contact, text }));
        response = await fetch("/api/v1/route/batch", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ messages }),
        });
      }
      const json = await response.json();
      if (!response.ok)
        throw new Error(json.detail || "Unable to route this message.");
      setRows(file ? [json] : json);
    } catch (e) {
      setError(
        e instanceof Error &&
          !(e instanceof TypeError || e instanceof SyntaxError)
          ? e.message
          : "Unable to reach the router. Check the server and try again.",
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="flow">
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void run();
        }}
      >
        <fieldset disabled={busy} className="custom" onChange={clear}>
          <label>
            Sender
            <select
              value={contact}
              onChange={(e) => setContact(e.target.value)}
            >
              <option value="u_041">Personal contact</option>
              <option value="business_003">Flipkart</option>
              <option value="group_001">Mehra Family</option>
            </select>
          </label>
          <label>
            Message
            <textarea
              rows={3}
              maxLength={3000}
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder="Please call me now about the release."
            />
          </label>
          {mode === "live" && (
            <>
              <div className="attachment">
                <label className="bare">
                  <Paperclip size={16} />
                  {file?.name || "Add an image or voice note · 4 MB"}
                  <input
                    type="file"
                    className="speak"
                    accept="image/jpeg,image/png,audio/mpeg,audio/wav,audio/x-wav"
                    onChange={(e) => {
                      setFile(e.target.files?.[0]);
                      e.target.value = "";
                    }}
                  />
                </label>
                {file && (
                  <button
                    type="button"
                    className="bare"
                    aria-label="Remove attachment"
                    onClick={() => {
                      setFile(undefined);
                      clear();
                    }}
                  >
                    <X size={16} />
                  </button>
                )}
              </div>
              {file && (
                <label>
                  Media recipient
                  <select
                    value={recipient}
                    onChange={(e) => setRecipient(e.target.value)}
                  >
                    {profiles.map((p) => (
                      <option key={p} value={p}>
                        {nameOf(p)}
                      </option>
                    ))}
                  </select>
                </label>
              )}
            </>
          )}
          <p className="metadata">
            {mode === "live"
              ? "Live mode can send content and relevant history to Groq. Use sample data only."
              : "Local rules compare text for two recipients. Image and voice uploads require live mode."}
          </p>
          <button
            className="primary"
            disabled={busy || (!text.trim() && !file)}
          >
            {busy
              ? "Routing…"
              : file
                ? "Route attachment"
                : "Compare recipients"}
            <ArrowRight size={16} />
          </button>
          {error && <p role="alert">{error}</p>}
        </fieldset>
      </form>
      {rows.length > 0 && <Results rows={rows} />}
    </div>
  );
}

export function Compare({
  demo,
  mode,
  scenario,
  choose,
}: {
  demo: Demo;
  mode: Mode;
  scenario: string;
  choose: (name: string) => void;
}) {
  const examples = demo.examples;
  const active = examples.find((e) => e.name === scenario);
  const names = examples.map((e) => e.name);
  if (mode !== "static") names.push("Custom");
  return (
    <>
      <div className="bar">
        <div className="filters comp">
          {names.map((name) => (
            <button
              key={name}
              aria-pressed={name === scenario}
              onClick={() => choose(name)}
            >
              {name}
            </button>
          ))}
        </div>
      </div>
      {active ? (
        <Results key={active.name} rows={active.results} />
      ) : (
        mode !== "static" && <Custom mode={mode} />
      )}
    </>
  );
}
