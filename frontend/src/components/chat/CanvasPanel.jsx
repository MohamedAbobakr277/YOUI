import { useMemo, useState } from "react";
import { ArrowUp, Download, RotateCcw, X } from "lucide-react";
import { getDownloadZipUrl } from "../../api/builds.js";

import { buildPreviewHtml } from "./previewHtml.js";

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
  const [activePage, setActivePage] = useState(() => pageNames[0] || "");
  const [editText, setEditText] = useState("");

  const currentKey = files[activePage] ? activePage : pageNames[0] || "";
  const srcDoc = useMemo(() => buildPreviewHtml(files, currentKey), [files, currentKey]);

  const hasFiles = pageNames.length > 0;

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
          {pageNames.map((name) => (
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
            sandbox="allow-scripts"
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
