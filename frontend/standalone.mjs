// Inline the recorded snapshot and Vite assets for use on file:// with no server.
import { readFileSync, writeFileSync } from "node:fs";
const read = (file) => readFileSync("dist/" + file, "utf8");
const html = read("index.html");
const script = html.match(/<script[^>]*src="\.\/([^"]+)"[^>]*><\/script>/);
const style = html.match(/<link rel="stylesheet"[^>]*href="\.\/([^"]+)"[^>]*>/);
if (!script || !style) throw new Error("Vite entry assets missing");
const data = read("demo.json").replaceAll("<", "\\u003c");
const js = read(script[1]).replace(/<\/script/gi, "<\\/script");
writeFileSync(
  "../NotifyMe.html",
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
