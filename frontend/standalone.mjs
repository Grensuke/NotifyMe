// Inline the recorded snapshot and Vite assets for use on file:// with no server.
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
const read = (file) => readFileSync("dist/" + file, "utf8");
const html = read("index.html");
const script = html.match(/<script[^>]*src="\.\/([^"]+)"[^>]*><\/script>/);
const style = html.match(/<link rel="stylesheet"[^>]*href="\.\/([^"]+)"[^>]*>/);
if (!script || !style) throw new Error("Vite entry assets missing");
// The portfolio build receives its own fixture on stdin and never copies dist/.
const portfolio = process.argv[2] === "--portfolio";
const data = (
  portfolio ? readFileSync(0, "utf8") : read("demo.json")
).replaceAll("<", "\\u003c");
if (portfolio) {
  const demo = JSON.parse(data);
  if (
    demo.fictional !== true ||
    !demo.messages.every((r) => r.message_id.startsWith("story_"))
  ) {
    throw new Error("Expected the fictional portfolio fixture");
  }
  mkdirSync("../.runtime/portfolio", { recursive: true });
}
const js = read(script[1]).replace(/<\/script/gi, "<\\/script");
writeFileSync(
  portfolio ? "../.runtime/portfolio/index.html" : "../NotifyMe.html",
  html
    .replace(script[0], "")
    .replace(style[0], () => "<style>" + read(style[1]) + "</style>")
    .replace(
      "</body>",
      () =>
        '<script type="application/json" id="snapshot">' +
        data +
        '</script><script type="module">' +
        js +
        "</script></body>",
    ),
);
