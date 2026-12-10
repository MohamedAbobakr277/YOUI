import { useMemo, useState } from "react";
import { ArrowUp, Download, RotateCcw, X } from "lucide-react";
import { getDownloadZipUrl } from "../../api/builds.js";

function buildPreviewHtml(files, activePage) {
  const code = files?.[activePage] || Object.values(files || {})[0] || "";
  const css = files?.["src/index.css"] || "";
  if (!code) {
    return "<html><body style='font-family:sans-serif;padding:24px;color:#555;text-align:center'><p>No previewable page generated yet.</p><p style='font-size:12px;color:#999'>Click \"Build UI (Agent 2)\" in the Specification panel to generate the design.</p></body></html>";
  }
  if (code.trim().toLowerCase().startsWith("<!doctype") || code.trim().toLowerCase().startsWith("<html")) {
    return code;
  }
  const codeWithoutImports = code
    .replace(/import\s+[\s\S]*?from\s+['"][^'"]+['"];?/g, "")
    .replace(/import\s+['"][^'"]+['"];?/g, "")
    .replace(/export\s+default\s+/g, "")
    .replace(/export\s+/g, "");
  // Simple HTML for debugging - just show the code first
  return `<!doctype html>
<html>
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <script src="https://cdn.tailwindcss.com"></script>
    <script crossorigin src="https://unpkg.com/react@18/umd/react.development.js"></script>
    <script crossorigin src="https://unpkg.com/react-dom@18/umd/react-dom.development.js"></script>
    <script src="https://unpkg.com/@babel/standalone/babel.min.js"></script>
    <style>
      body { margin: 0; }
      #root { min-height: 100vh; }
    </style>
    <style>${css}</style>
  </head>
  <body class="bg-white text-slate-900">
    <div id="root"></div>
    <script>
      window.addEventListener('error', function(e) {
        document.getElementById("root").innerHTML = 
          "<p style='padding:24px;color:#d32f2f;font-family:monospace'><strong>Preview Error:</strong><br>" + 
          e.message + "<br><small>Line " + (e.lineno || '?') + "</small></p>";
      });
    </script>
    <textarea id="youi-code" hidden>${codeWithoutImports.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")}</textarea>
    <script>
      window.addEventListener("load", function() {
        try {
          const raw = document.getElementById("youi-code").value;
          const { useState, useEffect, useRef, useMemo, useCallback, Fragment } = React;
          const transformed = Babel.transform(raw, {
            presets: ["react", "typescript"],
            filename: "page.tsx",
          }).code;
          const fn = new Function("React", "ReactDOM", "useState", "useEffect", "useRef", "useMemo", "useCallback", "Fragment", transformed + "\n;return typeof LandingPage !== 'undefined' ? LandingPage : (typeof App !== 'undefined' ? App : (typeof Page !== 'undefined' ? Page : null));");
          const Comp = fn(React, ReactDOM, useState, useEffect, useRef, useMemo, useCallback, Fragment);
          const rootEl = document.getElementById("root");
          if (Comp) {
            ReactDOM.createRoot(rootEl).render(React.createElement(Comp));
          } else {
            rootEl.innerHTML = "<p style='padding:24px;color:#666;font-family:sans-serif'>Preview loaded, but no root component was found.</p>";
          }
        } catch (err) {
          document.getElementById("root").innerHTML =
            "<p style='padding:24px;color:#d32f2f;font-family:monospace'><strong>Preview Error:</strong><br>" +
            (err && err.message ? err.message : String(err)) + "</p>";
        }
      });
    </script>
  </body>
</html>`;
}

export function CanvasPanel({
  conversationId,
  buildData,
  isBuilding,
  onEdit,
  onRevert,
  onClose,
}) {
  const files = buildData?.files || {};
  const pageNames = useMemo(
    () => Object.keys(files).filter((k) => k.endsWith(".jsx") || k.endsWith(".tsx") || k.endsWith(".html")),
    [files]
  );
  const [activePage, setActivePage] = useState(() => pageNames[0] || Object.keys(files)[0] || "");
  const [editText, setEditText] = useState("");

  const currentKey = files[activePage] ? activePage : pageNames[0] || Object.keys(files)[0] || "";
  const srcDoc = useMemo(() => buildPreviewHtml(files, currentKey), [files, currentKey]);

  const hasFiles = Object.keys(files).length > 0;

  return (
    <section className="chat-spec-card chat-canvas-card" aria-label="Agent 2 Canvas Preview">
      <div className="stage-toolbar">
        <div className="window-dots" aria-hidden="true">
          <i />
          <i />
          <i />
        </div>
        <span>CANVAS · v{buildData?.version || 1}</span>
        <div className="stage-live">
          <span />
          <span>{isBuilding ? "BUILDING..." : "LIVE PREVIEW"}</span>
          {onClose && (
            <button
              type="button"
              className="chat-icon-btn"
              onClick={onClose}
              aria-label="Close canvas panel"
            >
              <X size={13} />
            </button>
          )}
        </div>
      </div>

      <div className="chat-spec-actions">
        <div className="chat-canvas-tabs">
          {(pageNames.length > 0 ? pageNames : Object.keys(files)).map((name) => (
            <button
              key={name}
              type="button"
              className={`suggestion-chip ${currentKey === name ? "is-selected" : ""}`}
              onClick={() => setActivePage(name)}
            >
              <span>{name.split("/").pop()}</span>
            </button>
          ))}
        </div>

        <button
          type="button"
          className="suggestion-chip chat-export-chip"
          onClick={onRevert}
          disabled={isBuilding}
        >
          <RotateCcw size={12} />
          <span>Revert</span>
        </button>

        {conversationId && (
          <a
            className="button button--small button--lime"
            href={getDownloadZipUrl(conversationId)}
            download="youi-project.zip"
          >
            <Download size={13} />
            <span>Download ZIP</span>
          </a>
        )}
      </div>

      <div className="chat-canvas-frame-wrap">
        {hasFiles ? (
          <iframe
            title="YouI Generated UI Preview"
            className="chat-canvas-iframe"
            srcDoc={srcDoc}
          />
        ) : (
          <div className="chat-canvas-empty">
            <p>No design generated yet.</p>
            <p style={{ fontSize: "12px", color: "#767971", marginTop: "8px" }}>
              Go to the Specification panel and click <strong>Build UI (Agent 2)</strong> to generate the design.
            </p>
          </div>
        )}
      </div>

      <form
        className="chat-canvas-edit-bar"
        onSubmit={(e) => {
          e.preventDefault();
          const trimmed = editText.trim();
          if (!trimmed || isBuilding) return;
          onEdit(trimmed);
          setEditText("");
        }}
      >
        <input
          type="text"
          placeholder="Ask Agent 2 to edit the UI (e.g., Make the hero button larger)..."
          value={editText}
          onChange={(e) => setEditText(e.target.value)}
          disabled={isBuilding}
        />
        <button
          type="submit"
          className="button button--ink button--small chat-send-btn"
          disabled={isBuilding || !editText.trim()}
          aria-label="Apply edit"
        >
          <ArrowUp size={14} />
        </button>
      </form>
    </section>
  );
}
