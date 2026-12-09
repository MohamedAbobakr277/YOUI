import { useMemo, useState } from "react";
import {
  Check,
  ChevronDown,
  ChevronRight,
  FileText,
  Home,
  LogOut,
  MessageSquare,
  PanelLeftClose,
  Pencil,
  Plus,
  Search,
  Sparkles,
  Trash2,
  X,
} from "lucide-react";

export function HistorySidebar({
  conversations,
  activeId,
  isOpen,
  isCollapsed,
  isHoverOpen = false,
  userName = "Abo Bakr",
  planLabel = "Free",
  onClose,
  onHoverLeave,
  onToggleCollapse,
  onSelect,
  onNewChat,
  onRename,
  onDelete,
  onBackHome,
}) {
  const [accountMenuOpen, setAccountMenuOpen] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [draftTitle, setDraftTitle] = useState("");
  const [searchOpen, setSearchOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [filterMode, setFilterMode] = useState("all"); // "all" | "specs"
  const [specsExpanded, setSpecsExpanded] = useState(true);
  const [chatsExpanded, setChatsExpanded] = useState(true);

  const filteredConversations = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return conversations.filter((conv) => {
      if (filterMode === "specs" && !conv.is_spec_complete) return false;
      if (q && !conv.title.toLowerCase().includes(q)) return false;
      return true;
    });
  }, [conversations, searchQuery, filterMode]);

  const completedSpecs = useMemo(
    () => filteredConversations.filter((c) => c.is_spec_complete),
    [filteredConversations]
  );

  const activeChats = useMemo(
    () =>
      filterMode === "specs"
        ? []
        : filteredConversations,
    [filteredConversations, filterMode]
  );

  const startEdit = (conv, event) => {
    event.stopPropagation();
    setEditingId(conv.id);
    setDraftTitle(conv.title);
  };

  const cancelEdit = (event) => {
    event?.stopPropagation();
    setEditingId(null);
    setDraftTitle("");
  };

  const commitEdit = async (convId, event) => {
    event?.stopPropagation();
    const trimmed = draftTitle.trim();
    setEditingId(null);
    if (trimmed) {
      await onRename(convId, trimmed);
    }
  };

  const renderRow = (conv) => {
    const isActive = conv.id === activeId;
    const isEditing = editingId === conv.id;

    return (
      <div
        key={conv.id}
        className={`cs-chat-row ${isActive ? "is-active" : ""}`}
        onClick={() => {
          if (!isEditing) onSelect(conv.id);
        }}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !isEditing) onSelect(conv.id);
        }}
      >
        <span
          className={`cs-row-dot ${conv.is_spec_complete ? "is-complete" : ""}`}
          aria-hidden="true"
        />
        {isEditing ? (
          <input
            type="text"
            className="chat-rename-input"
            value={draftTitle}
            onClick={(e) => e.stopPropagation()}
            onChange={(e) => setDraftTitle(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") commitEdit(conv.id, e);
              if (e.key === "Escape") cancelEdit(e);
            }}
            autoFocus
          />
        ) : (
          <span className="cs-row-title" title={conv.title}>
            {conv.title}
          </span>
        )}

        <div
          className={`cs-row-actions ${isEditing ? "is-editing" : ""}`}
          onClick={(e) => e.stopPropagation()}
        >
          {isEditing ? (
            <>
              <button
                type="button"
                className="chat-icon-btn is-confirm"
                onClick={(e) => commitEdit(conv.id, e)}
                aria-label="Save title"
                title="Save"
              >
                <Check size={12} />
              </button>
              <button
                type="button"
                className="chat-icon-btn"
                onClick={cancelEdit}
                aria-label="Cancel rename"
                title="Cancel"
              >
                <X size={12} />
              </button>
            </>
          ) : (
            <>
              <button
                type="button"
                className="chat-icon-btn"
                onClick={(e) => startEdit(conv, e)}
                aria-label="Rename conversation"
                title="Rename"
              >
                <Pencil size={11} />
              </button>
              <button
                type="button"
                className="chat-icon-btn is-danger"
                onClick={(e) => {
                  e.stopPropagation();
                  onDelete(conv.id);
                }}
                aria-label="Delete conversation"
                title="Delete"
              >
                <Trash2 size={11} />
              </button>
            </>
          )}
        </div>
      </div>
    );
  };

  return (
    <>
      {isOpen && <div className="chat-sidebar-backdrop" onClick={onClose} aria-hidden="true" />}
      <aside
        className={`cs-sidebar ${isOpen ? "is-open" : ""} ${isCollapsed ? "is-collapsed" : ""} ${isCollapsed && isHoverOpen ? "is-hover-open" : ""}`}
        onMouseLeave={onHoverLeave}
        aria-label="Conversation history"
      >
        <div className="cs-brand-bar">
          <div className="cs-brand-left">
            <button
              type="button"
              className="chat-icon-btn"
              onClick={() => {
                if (window.innerWidth <= 900) {
                  onClose();
                } else {
                  onToggleCollapse();
                }
              }}
              aria-label="Close sidebar"
              title="Close sidebar"
            >
              <PanelLeftClose size={16} />
            </button>
            <button
              type="button"
              className="cs-brand-link"
              onClick={onBackHome}
              title="Back to Home"
            >
              <span className="brand-word">YouI</span>
            </button>
          </div>
        </div>

        <nav className="cs-nav">
          <button type="button" className="cs-nav-btn is-primary" onClick={onNewChat}>
            <Plus size={15} />
            <span>New</span>
          </button>

          <button
            type="button"
            className={`cs-nav-btn ${searchOpen ? "is-active" : ""}`}
            onClick={() => {
              setSearchOpen((prev) => !prev);
              if (searchOpen) setSearchQuery("");
            }}
          >
            <Search size={14} />
            <span>Search</span>
          </button>

          {searchOpen && (
            <div className="cs-search-box">
              <input
                type="text"
                placeholder="Filter chats..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                autoFocus
              />
              {searchQuery && (
                <button
                  type="button"
                  className="chat-icon-btn"
                  onClick={() => setSearchQuery("")}
                  aria-label="Clear search"
                >
                  <X size={12} />
                </button>
              )}
            </div>
          )}

          <button
            type="button"
            className={`cs-nav-btn ${filterMode === "all" ? "is-active" : ""}`}
            onClick={() => setFilterMode("all")}
          >
            <MessageSquare size={14} />
            <span>Chats</span>
            <span className="cs-nav-badge">{conversations.length}</span>
          </button>

          <button
            type="button"
            className={`cs-nav-btn ${filterMode === "specs" ? "is-active" : ""}`}
            onClick={() => setFilterMode("specs")}
          >
            <FileText size={14} />
            <span>Specs</span>
            <span className="cs-nav-badge is-lime">
              {conversations.filter((c) => c.is_spec_complete).length}
            </span>
          </button>
        </nav>

        <div className="cs-scroll-area">
          {completedSpecs.length > 0 && (
            <div className="cs-section">
              <button
                type="button"
                className="cs-section-toggle"
                onClick={() => setSpecsExpanded((p) => !p)}
              >
                <span>Completed Specs</span>
                {specsExpanded ? <ChevronDown size={13} /> : <ChevronRight size={13} />}
              </button>
              {specsExpanded && (
                <div className="cs-section-list">{completedSpecs.map(renderRow)}</div>
              )}
            </div>
          )}

          {activeChats.length > 0 ? (
            <div className="cs-section">
              <button
                type="button"
                className="cs-section-toggle"
                onClick={() => setChatsExpanded((p) => !p)}
              >
                <span>Recent Chats</span>
                {chatsExpanded ? <ChevronDown size={13} /> : <ChevronRight size={13} />}
              </button>
              {chatsExpanded && <div className="cs-section-list">{activeChats.map(renderRow)}</div>}
            </div>
          ) : (
            filterMode === "all" && (
              <div className="chat-history-empty">
                <p>{searchQuery ? "No matching chats" : "No sessions yet"}</p>
                <span>
                  {searchQuery
                    ? "Try a different keyword."
                    : "Click + New to start a brand discovery."}
                </span>
              </div>
            )
          )}
        </div>

        <div className="cs-footer">
          {accountMenuOpen && (
            <div className="cs-account-menu" role="menu">
              <button
                type="button"
                className="cs-account-menu-item"
                onClick={() => {
                  setAccountMenuOpen(false);
                  onBackHome();
                }}
              >
                <Home size={13} />
                <span>Back to Home</span>
              </button>
              <button
                type="button"
                className="cs-account-menu-item is-danger"
                onClick={async () => {
                  setAccountMenuOpen(false);
                  localStorage.removeItem("youi_user");
                  try {
                    const apiBase = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
                    await fetch(`${apiBase}/auth/logout`, {
                      method: "POST",
                      credentials: "include",
                    });
                  } catch {
                    // Auth endpoint may not be mounted yet
                  }
                  onBackHome();
                }}
              >
                <LogOut size={13} />
                <span>Sign out</span>
              </button>
            </div>
          )}

          <button
            type="button"
            className="cs-account-trigger"
            onClick={() => setAccountMenuOpen((prev) => !prev)}
            aria-expanded={accountMenuOpen}
          >
            <span className="cs-avatar">{userName.charAt(0).toUpperCase()}</span>
            <span className="cs-account-label">
              <b>{userName}</b>
              <span className="cs-account-dot">·</span>
              <small>{planLabel}</small>
            </span>
            <ChevronDown size={13} className="cs-account-chevron" />
          </button>

          <button
            type="button"
            className="chat-icon-btn"
            onClick={onBackHome}
            aria-label="Back to landing page"
            title="Back to landing page"
          >
            <Home size={14} />
          </button>
        </div>
      </aside>
    </>
  );
}
