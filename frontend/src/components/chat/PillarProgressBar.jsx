const PILLAR_LABELS = [
  "01 Brand",
  "02 Audience",
  "03 Color & Type",
  "04 Screens",
  "05 Features & CTA",
];

export function PillarProgressBar({ progress = [false, false, false, false, false] }) {
  const completedCount = progress.filter(Boolean).length;

  return (
    <div className="chat-pillars-wrap" aria-label="Design discovery progress">
      <div className="discovery-topline">
        <span>
          <span className="live-dot" />
          <span>DISCOVERY PILLARS</span>
        </span>
        <span className="discovery-step">
          {completedCount}
          <i>/5</i>
        </span>
      </div>

      <div className="discovery-progress chat-pillars-bars">
        {PILLAR_LABELS.map((label, idx) => (
          <div key={label} className="chat-pillar-slot">
            <span className={`chat-pillar-bar ${progress[idx] ? "is-filled" : ""}`} />
            <small className={progress[idx] ? "is-done" : ""}>{label}</small>
          </div>
        ))}
      </div>
    </div>
  );
}
