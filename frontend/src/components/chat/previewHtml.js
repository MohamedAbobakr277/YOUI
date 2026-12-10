import launcher from "./previewRuntime.js?raw";

export function buildPreviewHtml(files, path) {
  const source = files[path] || "";
  if (/\.html$/i.test(path) || /^\s*(?:<!doctype\s+html|<html\b)/i.test(source)) return source;

  const api = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
  const runtimeUrl = new URL(api.replace(/\/$/, "") + "/preview-assets/", window.location.href);
  const scripts = ["react.js", "react-dom.js", "babel.js", "tailwind.js"]
    .map(name => `<script src="${new URL(name, runtimeUrl).href}"></script>`).join("\n");
  const payload = JSON.stringify({ path, source, css: files["src/index.css"] || "",
    config: files["tailwind.config.js"] || "" }).replace(/</g, "\\u003c");

  return `<!doctype html><html lang="en"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Page preview</title><style>body{margin:0}#root{min-height:100vh}</style>
    </head><body><div id="root"></div>
    <script type="application/json" id="preview-data">${payload}</script>
    ${scripts}<script>${launcher}</script></body></html>`;
}
