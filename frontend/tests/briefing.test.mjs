import assert from "node:assert/strict";
import { test } from "node:test";
import { readFileSync } from "node:fs";
import { actions, matching, textOf, dateLabel } from "../src/model.ts";

// Exercise the same generated snapshot used in both web and standalone builds.
const { messages, examples } = JSON.parse(
  readFileSync(new URL("../public/demo.json", import.meta.url), "utf8"),
);

test("priority, digest and muted partition the entire inbox", () => {
  const ids = messages.map((r) => r.message_id);
  const sections = actions.flatMap((action) =>
    matching(messages, action, "", true),
  );
  assert.equal(new Set(ids).size, ids.length);
  assert.deepEqual(sections.map((r) => r.message_id).sort(), ids.sort());
  assert.ok(sections.every((r) => textOf(r).length > 0));
});

test("search can cross categories and match a recipient, ID or media format", () => {
  const [message] = matching(messages, "all", " MSG_103 ", true);
  assert.equal(message.message_id, "msg_103");
  assert.ok(
    message.evidence.some((e) =>
      message.evidence_message_ids.split(";").includes(e.message_id),
    ),
  );
  assert.ok(matching(messages, "all", message.user, false).includes(message));
  assert.ok(
    matching(messages, "all", "voice", false).some((r) => r.media === "voice"),
  );
  assert.deepEqual(matching(messages, "all", "no-such-record", false), []);
});

test("featured order never changes newest or saved ordering", () => {
  const initial = messages.map((r) => r.message_id);
  matching(messages, "all", "", true);
  assert.deepEqual(
    matching(messages, "all", "", false).map((r) => r.message_id),
    initial,
  );
  const saved = [messages.at(-1), messages[0]];
  assert.deepEqual(matching(saved, "all", "", false), saved);
  assert.equal(dateLabel("2026-07-31 23:59"), "31 Jul");
});

test("each comparison provides decisions for the same two recipients", () => {
  assert.ok(examples.length);
  for (const example of examples) {
    assert.deepEqual(
      example.results.map((r) => r.user),
      ["u_001", "u_002"],
    );
    assert.ok(
      example.results.every((r) => actions.includes(r.action) && r.reason),
    );
  }
  const offer = examples.find((e) => e.name === "Shopping offer");
  assert.deepEqual(
    offer.results.map((r) => r.action),
    ["mute", "digest"],
  );
});
