import { useState } from "react";
import { Check, Copy, Download, ExternalLink, FileText, MessageSquarePlus, Sparkles, X } from "lucide-react";
import { getSpecExportUrl } from "../../api/conversations.js";

export function SpecViewerCard({
  specId,
  specStatus,
  formattedDocText,
  googleDocUrl,
  erpnextProjectName,
  isBuilding,
  onBuildUI,
  onSaveGoogleDocs,
  onAskChanges,
  onClose,
}) {
  const [copied, setCopied] = useState(false);
  const [savingDoc, setSavingDoc] = useState(false);
  const [docError, setDocError] = useState("");

  if (!formattedDocText) return null;

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(formattedDocText);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(false);
    }
  };

  const handleGoogleDocs = async () => {
    setSavingDoc(true);
    setDocError("");
    try {
      await onSaveGoogleDocs();
    } catch (err) {
      setDocError(err.message || "Google Docs export failed");
    } finally {
      setSavingDoc(false);
    }
  };

  return (
    <section className="chat-spec-card" aria-label="Generated UI Design Specification">
      <div className="stage-toolbar">
        <div className="window-dots" aria-hidden="true">
          <i />
          <i />
          <i />
        </div>
        <span>SPECIFICATION · {specId || "READY"}</span>
        <div className="stage-live">
          <span />
          <span>{specStatus === "needs_review" ? "NEEDS REVIEW" : "APPROVED"}</span>
        </div>
      </div>

      <div className="chat-spec-actions">
        <button type="button" className="button button--small button--ink" onClick={handleCopy}>
          {copied ? <Check size={13} /> : <Copy size={13} />}
          <span>{copied ? "Copied" : "Copy"}</span>
        </button>

        {specId && (
          <>
            <a
              className="suggestion-chip chat-export-chip"
              href={getSpecExportUrl(specId, "md")}
              download={`${specId}.md`}
            >
              <Download size={12} />
              <span>Markdown</span>
            </a>
            <a
              className="suggestion-chip chat-export-chip"
              href={getSpecExportUrl(specId, "pdf")}
              download={`${specId}.pdf`}
            >
              <FileText size={12} />
              <span>PDF</span>
            </a>
          </>
        )}

        {googleDocUrl ? (
          <a
            className="button button--small button--lime"
            href={googleDocUrl}
            target="_blank"
            rel="noreferrer"
          >
            <ExternalLink size={13} />
            <span>Open Google Doc</span>
          </a>
        ) : (
          <button
            type="button"
            className="button button--small button--lime"
            onClick={handleGoogleDocs}
            disabled={savingDoc}
          >
            <ExternalLink size={13} />
            <span>{savingDoc ? "Saving..." : "Save to Google Docs"}</span>
          </button>
        )}

        <button
          type="button"
          className="button button--small button--lime"
          onClick={onBuildUI}
          disabled={isBuilding}
        >
          <Sparkles size={13} />
          <span>{isBuilding ? "Building UI..." : "Build UI (Agent 2)"}</span>
        </button>

        <button type="button" className="text-button" onClick={onAskChanges}>
          <MessageSquarePlus size={13} />
          <span>Ask for changes</span>
        </button>
      </div>

      {docError && <p className="chat-spec-error">{docError}</p>}
      {erpnextProjectName && (
        <p className="chat-spec-meta eyebrow">ERPNext Project: {erpnextProjectName}</p>
      )}

      <pre className="chat-spec-body">{formattedDocText}</pre>
    </section>
  );
}
