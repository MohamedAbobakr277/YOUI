import { useCallback, useEffect, useRef, useState } from "react";
import { ArrowUp, PanelLeftOpen, RotateCcw } from "lucide-react";
import {
  createConversation,
  deleteConversation,
  getConversation,
  listConversations,
  renameConversation,
  saveConversationToGoogleDocs,
  streamMessage,
} from "../api/conversations.js";
import { approveSpec, editBuild, getBuild, revertBuild, startBuild } from "../api/builds.js";
import { CanvasPanel } from "../components/chat/CanvasPanel.jsx";
import { HistorySidebar } from "../components/chat/HistorySidebar.jsx";
import { MessageList } from "../components/chat/MessageList.jsx";
import { PillarProgressBar } from "../components/chat/PillarProgressBar.jsx";
import { SpecViewerCard } from "../components/chat/SpecViewerCard.jsx";
import CustomCursor from "../components/common/CustomCursor";
import { useAuth } from "../store/AuthContext";

const EMPTY_PILLARS = [false, false, false, false, false];

export function ChatPage({ onBack }) {
  const { user: authUser } = useAuth();
  const [conversations, setConversations] = useState([]);
  const [activeId, setActiveId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [pillars, setPillars] = useState(EMPTY_PILLARS);
  const [suggestions, setSuggestions] = useState([]);
  const [specData, setSpecData] = useState(null);
  const [input, setInput] = useState("");
  const [isStreaming, setIsStreaming] = useState(false);
  const [streamingContent, setStreamingContent] = useState("");
  const [statusLabel, setStatusLabel] = useState("Asking");
  const [errorMsg, setErrorMsg] = useState("");
  const [lastFailedMessage, setLastFailedMessage] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [sidebarHoverOpen, setSidebarHoverOpen] = useState(false);
  const [specPanelOpen, setSpecPanelOpen] = useState(true);
  const [buildData, setBuildData] = useState(null);
  const [isBuilding, setIsBuilding] = useState(false);
  const [rightTab, setRightTab] = useState("spec");

  const inputRef = useRef(null);
  const abortRef = useRef(null);
  const convCacheRef = useRef({});

  const loadHistory = useCallback(async () => {
    try {
      const list = await listConversations();
      setConversations(list);
      return list;
    } catch (err) {
      setErrorMsg(err.message || "Failed to load conversation history.");
      return [];
    }
  }, []);

  const applyDetail = useCallback((detail) => {
    setActiveId(detail.id);
    setMessages(detail.messages || []);
    setPillars(detail.pillars_progress || EMPTY_PILLARS);
    const lastAssistant = [...(detail.messages || [])]
      .reverse()
      .find((m) => m.role === "assistant");
    setSuggestions(detail.is_spec_complete ? [] : lastAssistant?.suggestions || []);
    setSpecData(
      detail.is_spec_complete
        ? {
            specId: detail.spec_id,
            status: detail.spec_status,
            formattedDocText: detail.formatted_doc_text,
            googleDocUrl: detail.google_doc_url,
            erpnextProjectName: detail.erpnext_project_name,
          }
        : null
    );
  }, []);

  const openConversation = useCallback(async (convId) => {
    setErrorMsg("");
    setSidebarOpen(false);
    setActiveId(convId);
    setBuildData(null);
    const cached = convCacheRef.current[convId];
    if (cached) {
      applyDetail(cached);
    }
    try {
      const detail = await getConversation(convId);
      convCacheRef.current[convId] = detail;
      applyDetail(detail);
      if (detail.is_spec_complete) {
        try {
          const existingBuild = await getBuild(convId);
          setBuildData(existingBuild);
        } catch {
          setBuildData(null);
        }
      } else {
        setBuildData(null);
      }
    } catch (err) {
      if (!cached) {
        setErrorMsg(err.message || "Could not open conversation.");
      }
    }
  }, [applyDetail]);

  useEffect(() => {
    (async () => {
      const list = await loadHistory();
      if (list.length > 0) {
        await openConversation(list[0].id);
      }
    })();
  }, [loadHistory, openConversation]);

  useEffect(() => {
    if (activeId && rightTab === "canvas") {
      (async () => {
        try {
          const build = await getBuild(activeId);
          setBuildData(build.build_id ? build : null);
        } catch (err) {
          console.error("Failed to load build:", err);
        }
      })();
    }
  }, [activeId, rightTab]);

  const handleNewChat = async () => {
    setErrorMsg("");
    setSidebarOpen(false);
    try {
      const created = await createConversation("New Design Chat");
      setConversations((prev) => [created, ...prev]);
      setActiveId(created.id);
      setMessages([]);
      setPillars(EMPTY_PILLARS);
      setSuggestions([]);
      setSpecData(null);
      setBuildData(null);
      setRightTab("spec");
      inputRef.current?.focus();
    } catch (err) {
      setErrorMsg(err.message || "Could not create a new chat.");
    }
  };

  const handleRename = async (convId, title) => {
    const previous = conversations;
    setConversations((prev) => prev.map((c) => (c.id === convId ? { ...c, title } : c)));
    try {
      const updated = await renameConversation(convId, title);
      setConversations((prev) => prev.map((c) => (c.id === convId ? { ...c, title: updated.title } : c)));
    } catch (err) {
      setConversations(previous);
      setErrorMsg(err.message || "Could not rename conversation.");
    }
  };

  const handleDelete = async (convId) => {
    try {
      await deleteConversation(convId);
      const remaining = conversations.filter((c) => c.id !== convId);
      setConversations(remaining);
      if (activeId === convId) {
        if (remaining.length > 0) {
          await openConversation(remaining[0].id);
        } else {
          setActiveId(null);
          setMessages([]);
          setPillars(EMPTY_PILLARS);
          setSuggestions([]);
          setSpecData(null);
        }
      }
    } catch (err) {
      setErrorMsg(err.message || "Could not delete conversation.");
    }
  };

  const sendMessage = async (textOverride) => {
    const trimmed = (textOverride ?? input).trim();
    if (!trimmed || isStreaming) return;

    setErrorMsg("");
    setLastFailedMessage("");
    if (!textOverride) {
      setInput("");
      if (inputRef.current) inputRef.current.style.height = "auto";
    }

    let targetId = activeId;
    try {
      if (!targetId) {
        const created = await createConversation(trimmed.slice(0, 42));
        targetId = created.id;
        setActiveId(targetId);
        setConversations((prev) => [created, ...prev]);
      }
    } catch (err) {
      setErrorMsg(err.message || "Failed to start conversation.");
      return;
    }

    const tempUserMsg = {
      id: `local_${Date.now()}`,
      role: "user",
      content: trimmed,
      suggestions: [],
    };
    setMessages((prev) => [...prev, tempUserMsg]);
    setSuggestions([]);
    setIsStreaming(true);
    setStreamingContent("");
    setStatusLabel("Thinking through your brand...");

    abortRef.current = new AbortController();
    let streamedText = "";
    let streamedSuggestions = [];

    try {
      await streamMessage(
        targetId,
        trimmed,
        (event) => {
          if (event.type === "status") {
            setStatusLabel(event.data?.label || "Working...");
          } else if (event.type === "token") {
            streamedText += event.data?.text || "";
            setStreamingContent(streamedText);
          } else if (event.type === "suggestions") {
            streamedSuggestions = event.data?.items || [];
          } else if (event.type === "pillars") {
            setPillars(event.data?.progress || EMPTY_PILLARS);
          } else if (event.type === "spec_ready") {
            setSpecData({
              specId: event.data?.spec_id,
              status: event.data?.status,
              formattedDocText: event.data?.formatted_doc_text,
              googleDocUrl: event.data?.google_doc_url,
              erpnextProjectName: event.data?.erpnext_project_name,
            });
          } else if (event.type === "error") {
            setErrorMsg(event.data?.message || "Something went wrong.");
            setLastFailedMessage(trimmed);
          }
        },
        abortRef.current.signal
      );

      if (streamedText) {
        delete convCacheRef.current[targetId];
        setMessages((prev) => [
          ...prev,
          {
            id: `local_ai_${Date.now()}`,
            role: "assistant",
            content: streamedText,
            suggestions: streamedSuggestions,
          },
        ]);
        setSuggestions(streamedSuggestions);
      }

      await loadHistory();
    } catch (err) {
      if (err.name !== "AbortError") {
        setErrorMsg(err.message || "Connection interrupted.");
        setLastFailedMessage(trimmed);
      }
    } finally {
      setIsStreaming(false);
      setStreamingContent("");
    }
  };

  const handleSaveGoogleDocs = async () => {
    if (!activeId) return;
    const res = await saveConversationToGoogleDocs(activeId);
    setSpecData((prev) => (prev ? { ...prev, googleDocUrl: res.google_doc_url } : prev));
  };

  const handleBuildUI = async () => {
    if (!activeId || !specData?.specId || isBuilding) return;
    setErrorMsg("");
    setIsBuilding(true);
    try {
      await approveSpec(activeId, specData.specId);
      const built = await startBuild(activeId);
      setBuildData(built);
      setRightTab("canvas");
      setSpecPanelOpen(true);
    } catch (err) {
      const message = typeof err === "string" ? err : err?.message || JSON.stringify(err);
      setErrorMsg(message || "Agent 2 build failed.");
    } finally {
      setIsBuilding(false);
    }
  };

  const handleEditBuild = async (instruction) => {
    if (!activeId || isBuilding) return;
    setErrorMsg("");
    setIsBuilding(true);
    try {
      const updated = await editBuild(activeId, instruction);
      setBuildData(updated);
    } catch (err) {
      setErrorMsg(err.message || "Agent 2 edit failed.");
    } finally {
      setIsBuilding(false);
    }
  };

  const handleRevertBuild = async () => {
    if (!activeId || isBuilding) return;
    setErrorMsg("");
    setIsBuilding(true);
    try {
      const reverted = await revertBuild(activeId);
      setBuildData(reverted);
    } catch (err) {
      setErrorMsg(err.message || "Could not revert build.");
    } finally {
      setIsBuilding(false);
    }
  };

  return (
    <>
      <CustomCursor />
      <div className="chat-page-shell">
        <div className={`chat-workspace ${sidebarCollapsed ? "is-sidebar-collapsed" : ""}`}>
        {sidebarCollapsed && !sidebarHoverOpen && (
          <div
            className="cs-edge-hover-zone"
            onMouseEnter={() => setSidebarHoverOpen(true)}
            aria-hidden="true"
          />
        )}
        <HistorySidebar
          conversations={conversations}
          activeId={activeId}
          isOpen={sidebarOpen}
          isCollapsed={sidebarCollapsed}
          isHoverOpen={sidebarHoverOpen}
          onClose={() => setSidebarOpen(false)}
          onHoverLeave={() => {
            if (sidebarCollapsed) setSidebarHoverOpen(false);
          }}
          onToggleCollapse={() => {
            setSidebarCollapsed((p) => !p);
            setSidebarHoverOpen(false);
          }}
          onSelect={openConversation}
          onNewChat={handleNewChat}
          onRename={handleRename}
          onDelete={handleDelete}
          onBackHome={onBack}
        />

        <main className="chat-main-column">
          <header className="chat-main-topbar">
            <div className="chat-header-left">
              <button
                type="button"
                className={`chat-icon-btn ${sidebarCollapsed ? "" : "chat-mobile-only"}`}
                onMouseEnter={() => {
                  if (window.innerWidth > 900 && sidebarCollapsed) {
                    setSidebarHoverOpen(true);
                  }
                }}
                onClick={() => {
                  if (window.innerWidth <= 900) {
                    setSidebarOpen(true);
                  } else {
                    setSidebarCollapsed(false);
                    setSidebarHoverOpen(false);
                  }
                }}
                aria-label="Open sidebar"
                title="Click to pin sidebar"
              >
                <PanelLeftOpen size={16} />
              </button>
              <span className="eyebrow">
                {conversations.find((c) => c.id === activeId)?.title || "New Brand Session"}
              </span>
            </div>

            <div className="chat-topbar-right">
              {specData && !specPanelOpen && (
                <button
                  type="button"
                  className="suggestion-chip chat-open-spec-btn"
                  onClick={() => setSpecPanelOpen(true)}
                >
                  <span>View Spec</span>
                </button>
              )}
              <div className="stage-live">
                <span />
                <span>{isStreaming ? statusLabel : "DISCOVERY STUDIO"}</span>
              </div>
            </div>
          </header>

          <div className={`chat-content-split ${specData && specPanelOpen ? "has-spec" : ""}`}>
            <div className="chat-stage-card">
              <PillarProgressBar progress={pillars} />

              <MessageList
                messages={messages}
                streamingContent={streamingContent}
                isStreaming={isStreaming}
                statusLabel={statusLabel}
                suggestions={suggestions}
                onPickSuggestion={(chip) => sendMessage(chip)}
              />

            {errorMsg && (
              <div className="chat-error-banner" role="alert">
                <span>{errorMsg}</span>
                {lastFailedMessage && (
                  <button
                    type="button"
                    className="button button--small button--ink"
                    onClick={() => sendMessage(lastFailedMessage)}
                  >
                    <RotateCcw size={12} />
                    <span>Retry</span>
                  </button>
                )}
              </div>
            )}

            <form
              className="chat-input-bar"
              onSubmit={(e) => {
                e.preventDefault();
                sendMessage();
              }}
            >
              <textarea
                ref={inputRef}
                rows={1}
                placeholder="Describe your brand, pick a chip above, or ask for changes..."
                value={input}
                onChange={(e) => {
                  setInput(e.target.value);
                  e.target.style.height = "auto";
                  e.target.style.height = `${Math.min(e.target.scrollHeight, 140)}px`;
                }}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    sendMessage();
                  }
                }}
                disabled={isStreaming}
              />
              <button
                type="submit"
                className="button button--ink button--small chat-send-btn"
                disabled={isStreaming || !input.trim()}
                aria-label="Send message"
              >
                <ArrowUp size={15} />
              </button>
            </form>
          </div>

            {specData && specPanelOpen && (
              <aside className="chat-spec-pane" aria-label="Specification and Canvas panel">
                {buildData && (
                  <div className="chat-right-tabs">
                    <button
                      type="button"
                      className={`suggestion-chip ${rightTab === "spec" ? "is-selected" : ""}`}
                      onClick={() => setRightTab("spec")}
                    >
                      Specification
                    </button>
                    <button
                      type="button"
                      className={`suggestion-chip ${rightTab === "canvas" ? "is-selected" : ""}`}
                      onClick={() => setRightTab("canvas")}
                    >
                      Canvas (Agent 2)
                    </button>
                  </div>
                )}
                {rightTab === "canvas" && buildData ? (
                  <CanvasPanel
                    conversationId={activeId}
                    buildData={buildData}
                    isBuilding={isBuilding}
                    onEdit={handleEditBuild}
                    onRevert={handleRevertBuild}
                    onClose={() => setSpecPanelOpen(false)}
                  />
                ) : (
                  <SpecViewerCard
                    specId={specData.specId}
                    specStatus={specData.status}
                    formattedDocText={specData.formattedDocText}
                    googleDocUrl={specData.googleDocUrl}
                    erpnextProjectName={specData.erpnextProjectName}
                    isBuilding={isBuilding}
                    onBuildUI={handleBuildUI}
                    onSaveGoogleDocs={handleSaveGoogleDocs}
                    onClose={() => setSpecPanelOpen(false)}
                    onAskChanges={() => {
                      setInput("Please update the specification: ");
                      inputRef.current?.focus();
                    }}
                  />
                )}
              </aside>
            )}
          </div>
        </main>
      </div>
    </div>
    </>
  );
}
