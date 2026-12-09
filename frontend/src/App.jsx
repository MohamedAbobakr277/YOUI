import { useEffect, useRef, useState } from "react";
import {
  ArrowDown,
  ArrowDownRight,
  ArrowLeft,
  ArrowRight,
  ArrowUpRight,
  Check,
  ChevronDown,
  CircleHelp,
  Command,
  Download,
  Fingerprint,
  Globe2,
  Layers3,
  LockKeyhole,
  Menu,
  MessageCircle,
  MousePointer2,
  RotateCcw,
  ShieldCheck,
  Sparkles,
  X,
} from "lucide-react";
import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { sampleGeneratedUIs } from "./data/sampleGeneratedUIs.js";
import { ChatPage } from "./pages/ChatPage.jsx";

const questions = [
  {
    label: "01 / Brand feeling",
    question: "What should your brand feel like?",
    suggestions: ["Warm & considered", "Bright & playful", "Quietly premium"],
  },
  {
    label: "02 / Color & type",
    question: "Which colors feel like you?",
    suggestions: ["Earthy, with a bright accent", "Soft neutrals", "Deep & dramatic"],
  },
  {
    label: "03 / Your people",
    question: "Who are you making this for?",
    suggestions: ["Thoughtful home-makers", "Busy independent teams", "Curious first-timers"],
  },
  {
    label: "04 / Next step",
    question: "What would you like them to do?",
    suggestions: ["Explore the collection", "Book a conversation", "Start something new"],
  },
  {
    label: "05 / Your pages",
    question: "What should we make together?",
    suggestions: ["A focused one-page story", "Home, about & contact", "A small shop, up to 3 pages"],
  },
];

const team = [
  "Mohamed Abobakr Ahmed",
  "Mohamed Sayed Mohamed",
  "Abdelrahman Mohamed Hassan",
  "Fatma Abdelmotagly",
  "Dina Ebrahem",
];

const stack = [
  { title: "Platform", detail: "React", icon: Layers3 },
  { title: "API", detail: "Python · FastAPI", icon: Command },
  { title: "Agent workflows", detail: "LangChain · LangGraph", icon: Sparkles },
  { title: "Persistence", detail: "MongoDB", icon: Fingerprint },
];

const fadeUp = {
  hidden: { opacity: 0, y: 28 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.65, ease: [0.22, 1, 0.36, 1] } },
};

function Reveal({ children, className = "", delay = 0 }) {
  const reduceMotion = useReducedMotion();
  return (
    <motion.div
      className={className}
      initial="hidden"
      whileInView="visible"
      viewport={{ once: true, amount: 0.16 }}
      variants={reduceMotion ? { hidden: { opacity: 1 }, visible: { opacity: 1 } } : fadeUp}
      transition={{ delay }}
    >
      {children}
    </motion.div>
  );
}

function CustomCursor() {
  const cursorRef = useRef(null);
  const ringRef = useRef(null);

  useEffect(() => {
    const finePointer = window.matchMedia("(pointer: fine)").matches;
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (!finePointer || reduced) return undefined;

    let frame = 0;
    let x = -100;
    let y = -100;
    let ringX = x;
    let ringY = y;
    const move = (event) => {
      x = event.clientX;
      y = event.clientY;
      document.documentElement.style.setProperty("--pointer-x", `${x}px`);
      document.documentElement.style.setProperty("--pointer-y", `${y}px`);
      if (!frame) frame = requestAnimationFrame(render);
    };
    const render = () => {
      ringX += (x - ringX) * 0.16;
      ringY += (y - ringY) * 0.16;
      if (cursorRef.current) cursorRef.current.style.transform = `translate3d(${x}px, ${y}px, 0)`;
      if (ringRef.current) ringRef.current.style.transform = `translate3d(${ringX}px, ${ringY}px, 0)`;
      if (Math.abs(x - ringX) + Math.abs(y - ringY) > 0.5) {
        frame = requestAnimationFrame(render);
      } else {
        frame = 0;
      }
    };
    const setHover = (event) => {
      if (event.target.closest("a, button, iframe, [role='button']")) {
        document.body.classList.add("cursor-hover");
      } else {
        document.body.classList.remove("cursor-hover");
      }
    };
    window.addEventListener("pointermove", move, { passive: true });
    window.addEventListener("pointerover", setHover, { passive: true });
    return () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerover", setHover);
      cancelAnimationFrame(frame);
      document.body.classList.remove("cursor-hover");
    };
  }, []);

  return (
    <>
      <span className="custom-cursor" ref={cursorRef} aria-hidden="true" />
      <span className="custom-cursor-ring" ref={ringRef} aria-hidden="true" />
    </>
  );
}

function Mark() {
  return (
    <a className="brand-mark" href="#top" aria-label="YouI home">
      <span className="brand-word">you i</span>
    </a>
  );
}

function Header({ onAuth }) {
  const [menuOpen, setMenuOpen] = useState(false);
  const closeMenu = () => setMenuOpen(false);
  return (
    <header className="site-header">
      <div className="header-inner">
        <Mark />
        <button className="menu-toggle" onClick={() => setMenuOpen((open) => !open)} aria-label="Toggle navigation" aria-expanded={menuOpen}>
          {menuOpen ? <X size={20} /> : <Menu size={20} />}
        </button>
        <nav className={`main-nav${menuOpen ? " main-nav--open" : ""}`} aria-label="Main navigation">
          <a href="#how" onClick={closeMenu}>The process</a>
          <a href="#showcase" onClick={closeMenu}>Selected work</a>
          <a href="#about" onClick={closeMenu}>About YouI</a>
          <span className="nav-divider" />
          <button className="nav-signin" onClick={() => { closeMenu(); onAuth("signin"); }}>Sign in <ArrowUpRight size={14} /></button>
          <button className="button button--small button--ink" onClick={() => { closeMenu(); onAuth("register"); }}>Start a project <ArrowUpRight size={14} /></button>
        </nav>
      </div>
    </header>
  );
}

function DiscoveryCard() {
  const [questionIndex, setQuestionIndex] = useState(0);
  const [selected, setSelected] = useState("");
  const [custom, setCustom] = useState("");
  const [answers, setAnswers] = useState([]);
  const question = questions[questionIndex];

  const choose = (answer) => {
    setSelected(answer);
    setCustom("");
  };
  const advance = (answer = selected || custom.trim()) => {
    if (!answer) return;
    const nextAnswers = [...answers];
    nextAnswers[questionIndex] = answer;
    setAnswers(nextAnswers);
    setSelected("");
    setCustom("");
    setQuestionIndex((current) => (current + 1) % questions.length);
  };
  const pickForMe = () => {
    const choice = question.suggestions[(questionIndex + 1) % question.suggestions.length];
    advance(choice);
  };
  const goBack = () => {
    if (questionIndex === 0) return;
    const previous = questionIndex - 1;
    setQuestionIndex(previous);
    setSelected(answers[previous] || "");
  };

  return (
    <div className="discovery-card spotlight-card">
      <div className="discovery-topline">
        <span><span className="live-dot" /> LIVE STUDIO PREVIEW</span>
        <span className="discovery-step">0{questionIndex + 1}<i>/ 05</i></span>
      </div>
      <div className="discovery-progress" aria-label={`Question ${questionIndex + 1} of 5`}>
        {questions.map((item, index) => <span key={item.label} className={index <= questionIndex ? "is-filled" : ""} />)}
      </div>
      <AnimatePresence mode="wait">
        <motion.div
          key={questionIndex}
          className="discovery-question"
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -8 }}
          transition={{ duration: 0.22 }}
        >
          <p className="eyebrow">{question.label}</p>
          <h3>{question.question}</h3>
          <div className="suggestion-list">
            {question.suggestions.map((suggestion, index) => (
              <button
                key={suggestion}
                className={`suggestion-chip${selected === suggestion ? " is-selected" : ""}`}
                onClick={() => choose(suggestion)}
              >
                <span>0{index + 1}</span>{suggestion}
                {selected === suggestion && <Check size={14} />}
              </button>
            ))}
          </div>
          <label className="custom-answer">
            <span className="sr-only">Or write a custom answer</span>
            <input
              value={custom}
              onChange={(event) => { setCustom(event.target.value); setSelected(""); }}
              onKeyDown={(event) => { if (event.key === "Enter") advance(); }}
              placeholder="Or put it in your own words…"
            />
            <button type="button" onClick={() => advance()} aria-label="Submit custom answer"><ArrowRight size={16} /></button>
          </label>
        </motion.div>
      </AnimatePresence>
      <div className="discovery-footer">
        <button className="text-button text-button--muted" onClick={goBack} disabled={questionIndex === 0}><ArrowLeft size={14} /> Revise an answer</button>
        <button className="text-button" onClick={pickForMe}>Choose for me <Sparkles size={13} /></button>
      </div>
    </div>
  );
}

function HeroStage() {
  const stageRef = useRef(null);
  const reduceMotion = useReducedMotion();

  const handlePointerMove = (event) => {
    if (reduceMotion || window.matchMedia("(pointer: coarse)").matches) return;
    const bounds = stageRef.current?.getBoundingClientRect();
    if (!bounds) return;
    const x = (event.clientX - bounds.left) / bounds.width - 0.5;
    const y = (event.clientY - bounds.top) / bounds.height - 0.5;
    stageRef.current.style.setProperty("--tilt-x", `${y * -2.5}deg`);
    stageRef.current.style.setProperty("--tilt-y", `${x * 3.5}deg`);
  };
  const resetPointer = () => {
    stageRef.current?.style.setProperty("--tilt-x", "0deg");
    stageRef.current?.style.setProperty("--tilt-y", "0deg");
  };

  return (
    <div className="hero-visual" ref={stageRef} onPointerMove={handlePointerMove} onPointerLeave={resetPointer}>
      <div className="visual-orbit orbit-one" />
      <div className="visual-orbit orbit-two" />
      <motion.div
        className="floating-note note-top"
        animate={reduceMotion ? undefined : { y: [0, -7, 0], rotate: [-2, -1, -2] }}
        transition={{ duration: 5, repeat: Infinity, ease: "easeInOut" }}
      >
        <span className="note-icon"><Fingerprint size={16} /></span>
        <span><b>Original by design</b><small>Every detail has a reason</small></span>
      </motion.div>
      <div className="hero-stage-card">
        <div className="stage-toolbar">
          <div className="window-dots"><i /><i /><i /></div>
          <span>YOUR BRAND, TAKING SHAPE</span>
          <span className="stage-live"><span /> LIVE</span>
        </div>
        <DiscoveryCard />
        <div className="stage-flow">
          <span className="flow-node flow-node--active"><MessageCircle size={13} /> Your answers</span>
          <span className="flow-connector" />
          <span className="flow-node"><Command size={13} /> Approved Spec</span>
          <span className="flow-connector" />
          <span className="flow-node"><Layers3 size={13} /> Your UI</span>
        </div>
      </div>
      <motion.div
        className="floating-note note-bottom"
        animate={reduceMotion ? undefined : { y: [0, 6, 0], rotate: [2, 1, 2] }}
        transition={{ duration: 6, repeat: Infinity, ease: "easeInOut" }}
      >
        <div className="mini-swatch"><span /><span /><span /></div>
        <span><b>Sample / 82% distinct</b><small>Illustrative · 50% initial threshold</small></span>
      </motion.div>
      <div className="visual-index"><span>01</span> A conversation becomes a canvas <ArrowDownRight size={15} /></div>
    </div>
  );
}

function Hero({ onAuth }) {
  return (
    <section className="hero section-shell" id="top">
      <div className="hero-copy">
        <h1>Your brand.<br />In its <em>own</em> shape.</h1>
        <p className="hero-description">
          A few thoughtful questions in. A one-of-one React website out.
          No code, no blank page, no déjà vu.
        </p>
        <div className="hero-actions">
          <button className="button button--lime" onClick={() => onAuth("register")}>Make something yours <ArrowUpRight size={16} /></button>
          <a className="text-link" href="#how">See how it works <ArrowDown size={15} /></a>
        </div>
        <div className="hero-proof">
          <div className="proof-avatars" aria-hidden="true"><span>Y</span><span>O</span><span>I</span></div>
          <p>Made for people with a point of view.<br /><b>Especially if you don't write code.</b></p>
        </div>
      </div>
      <HeroStage />
      <a className="scroll-cue" href="#tension"><span>SCROLL TO EXPLORE</span><ArrowDown size={14} /></a>
      <div className="hero-index">INDEPENDENT BY NATURE <span>·</span> DISTINCT BY DESIGN</div>
    </section>
  );
}

function SectionHeading({ index, kicker, title, description, light = false }) {
  return (
    <div className={`section-heading${light ? " section-heading--light" : ""}`}>
      <div className="section-heading-meta"><span className="section-index">{index}</span><span className="eyebrow">{kicker}</span></div>
      <h2>{title}</h2>
      {description && <p>{description}</p>}
    </div>
  );
}

function TensionSection() {
  return (
    <section className="tension section-shell" id="tension">
      <Reveal><SectionHeading index="01" kicker="A familiar frustration" title={<>Your brand isn't<br />a <em>template.</em></>} /></Reveal>
      <div className="tension-grid">
        <Reveal className="tension-copy" delay={0.1}>
          <p>You've built a feeling, a following, a reason to exist. But turning all that into a website can feel like translating yourself into someone else's language.</p>
          <p>And the quick fixes? The same hero. The same three cards. A different logo on a familiar face.</p>
          <div className="tension-pullquote">“Looking like everyone else<br />was never the plan.”</div>
        </Reveal>
        <Reveal className="tension-contrast" delay={0.2}>
          <div className="contrast-label"><span>THE USUAL OUTPUT</span><span>01 — 03</span></div>
          <div className="template-stack" aria-label="Three repetitive generic wireframe previews">
            {[0, 1, 2].map((item) => (
              <div className={`template-card template-card--${item + 1}`} key={item}>
                <span className="template-brand">BRAND NAME</span>
                <span className="template-hero-line" />
                <span className="template-hero-line template-hero-line--short" />
                <span className="template-button" />
                <div className="template-columns"><i /><i /><i /></div>
                <span className="template-stamp">SAME SHAPE / 0{item + 1}</span>
              </div>
            ))}
            <div className="contrast-note"><X size={13} /> Swap the logo, keep the same old story.</div>
          </div>
        </Reveal>
      </div>
    </section>
  );
}

function SpecPanel({ answers, sample }) {
  const spec = {
    schema_version: "1.0",
    brand: { name: sample.name, vibe: sample.vibe.split(" · ").slice(0, 2) },
    palette: { primary: sample.colors[1], background: sample.colors[0] },
    typography: { heading: sample.headingFont, body: sample.bodyFont },
    audience: answers[2] || "Thoughtful people who value the details",
    cta: { label: sample.cta },
    pages: [{ name: "home", template: sample.template, layout_pattern: sample.layout }],
    assumed_fields: ["pages[0].section_order"],
  };

  return (
    <div className="spec-panel">
      <div className="spec-panel-top"><span><span className="spec-live-dot" /> YOUR SPEC / v1.0</span><span>JSON <ChevronDown size={13} /></span></div>
      <pre>{JSON.stringify(spec, null, 2)}</pre>
      <div className="spec-panel-footer"><span><Check size={13} /> Validated against schema</span><span>JSON <i>·</i> PDF</span></div>
    </div>
  );
}

function HowItWorks() {
  const [activePhase, setActivePhase] = useState(0);
  const [answers] = useState(["warm & considered", "earthy palette", "thoughtful home-makers", "explore the collection", "home + shop"]);
  const phases = [
    { id: "01", name: "Discover", agent: "AGENT 01", title: "Five small questions.\nA surprisingly clear picture.", copy: "Pick a suggestion, type it your way, or let us choose. In the full product, answers are saved as you go, and you can revisit them before the brief is ready.", icon: MessageCircle },
    { id: "02", name: "Shape the Spec", agent: "THE ORCHESTRATOR", title: "Distinct, by design.\nChecked before it ships.", copy: "Your versioned Spec is checked in code against its schema, the team Blocklist, and saved fingerprints across all users. Uniqueness is 100% minus similarity to the closest match, comparing template, layout, color distance, fonts, and section order. Repeats are explained; your explicit choice still matters.", icon: Fingerprint },
    { id: "03", name: "Make it yours", agent: "AGENT 02", title: "A real preview.\nRoom to make it right.", copy: "Only an approved Spec reaches the builder. Review up to three pages in an isolated Canvas, ask for edits in plain language, roll back versions, then download the final UI as a ZIP.", icon: Layers3 },
  ];
  const current = phases[activePhase];
  const CurrentIcon = current.icon;
  const reduceMotion = useReducedMotion();

  return (
    <section className="how section-shell" id="how">
      <Reveal><SectionHeading index="02" kicker="From first thought to frontend" title={<>A clear path from<br />“maybe” to <em>made.</em></>} description="Three phases. One approved Spec. Two agents that never talk directly to each other." /></Reveal>
      <div className="phase-tabs" role="tablist" aria-label="Three phases">
        {phases.map((phase, index) => (
          <button
            role="tab"
            aria-selected={activePhase === index}
            className={`phase-tab${activePhase === index ? " is-active" : ""}`}
            onClick={() => setActivePhase(index)}
            key={phase.id}
          >
            <span>{phase.id}</span>{phase.name}<ArrowUpRight size={14} />
          </button>
        ))}
      </div>
      <div className="phase-content">
        <AnimatePresence mode="wait">
          <motion.div
            key={current.id}
            className="phase-description"
            initial={reduceMotion ? false : { opacity: 0, x: -18 }}
            animate={{ opacity: 1, x: 0 }}
            exit={reduceMotion ? undefined : { opacity: 0, x: 12 }}
            transition={{ duration: 0.3 }}
            role="tabpanel"
          >
            <p className="eyebrow">{current.agent}</p>
            <h3>{current.title}</h3>
            <p>{current.copy}</p>
            {activePhase === 0 && <div className="phase-micro"><span className="micro-count">05</span><span>questions, one at a time<br /><b>plain language only</b></span><span className="micro-arrow"><ArrowRight size={16} /></span></div>}
            {activePhase === 1 && <div className="phase-micro"><span className="micro-count">50%</span><span>initial uniqueness threshold<br /><b>configurable in the system</b></span><span className="micro-arrow"><ShieldCheck size={16} /></span></div>}
            {activePhase === 2 && <div className="phase-micro"><span className="micro-count">03</span><span>pages max · 3 build attempts<br /><b>waiting period T before another</b></span><span className="micro-arrow"><Download size={16} /></span></div>}
          </motion.div>
        </AnimatePresence>
        <div className="phase-visual">
          <div className="phase-visual-bar"><span><CurrentIcon size={14} /> {current.name.toUpperCase()}</span><span className="phase-visual-status"><i /> IN PROGRESS</span></div>
          {activePhase === 0 ? (
            <div className="answer-flow">
              <div className="answer-flow-question"><span>YOUR ANSWERS</span><b>Little details add up to a direction.</b></div>
              <div className="answer-pills">{answers.map((answer, index) => <motion.span key={answer} initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: index * 0.1 }}>{answer}<Check size={12} /></motion.span>)}</div>
              <div className="flow-to-spec"><span /><ArrowDown size={14} /><span /></div>
              <div className="answer-flow-note"><CircleHelp size={15} /> The product saves each answer. Change your mind? Go back.</div>
            </div>
          ) : activePhase === 1 ? (
            <div className="spec-visual-wrap">
              <SpecPanel answers={answers} sample={sampleGeneratedUIs[0]} />
              <div className="uniqueness-meter">
                <div><span>ILLUSTRATIVE SCORE</span><b>82<small>%</small></b></div>
                <div className="meter-track"><span style={{ width: "82%" }} /></div>
                <div className="meter-foot"><span>Closest fingerprint · sample only</span><span>50% initial</span></div>
              </div>
              <div className="fingerprint-tags"><span>LAYOUT</span><span>COLORS · DISTANCE</span><span>FONTS</span><span>SECTION ORDER</span></div>
            </div>
          ) : (
            <div className="orchestrator-visual">
              <div className="orchestrator-rail">
                <div className="agent-node"><span className="agent-node-icon"><MessageCircle size={15} /></span><span><b>Agent 1</b><small>Questions + Spec</small></span></div>
                <div className="rail-line"><i>Spec JSON</i></div>
                <div className="orchestrator-node"><Command size={16} /><span><b>Orchestrator</b><small>Validate · log · retry</small></span></div>
                <div className="rail-line"><i>approved only</i></div>
                <div className="agent-node"><span className="agent-node-icon"><Layers3 size={15} /></span><span><b>Agent 2</b><small>Build + edits</small></span></div>
              </div>
              <div className="canvas-mini">
                <div className="canvas-mini-bar"><span>YOUR CANVAS</span><span>home <ChevronDown size={11} /></span></div>
                <div className="canvas-mini-page">
                  <span className="canvas-mini-mark">M.</span>
                  <p>Objects for the<br /><em>unhurried home.</em></p>
                  <span className="canvas-mini-image" />
                  <span className="canvas-mini-cta">Explore the collection ↗</span>
                </div>
                <div className="canvas-mini-chat"><MessageCircle size={12} /> “Make it feel a little warmer.”</div>
              </div>
              <p className="orchestrator-rule"><LockKeyhole size={13} /> Agents never call each other. The Orchestrator controls each handoff.</p>
            </div>
          )}
        </div>
      </div>
      <div className="process-footnote">
        <span><Check size={14} /> JSON + readable PDF export</span>
        <span><Check size={14} /> Team-owned Blocklist: templates, layouts, colors</span>
        <span><Check size={14} /> User can insist after an explanation</span>
      </div>
    </section>
  );
}

function makePreview(sample) {
  const [background, accent, ink] = sample.colors;
  let content = "";
  if (sample.kind === "morrow") {
    content = `<header><b>MORROW <i>OBJECTS</i></b><nav>OBJECTS&nbsp;&nbsp; JOURNAL&nbsp;&nbsp; STUDIO</nav><span> BAG (0)</span></header><main class="morrow"><div class="tiny">THINGS MADE TO STAY</div><h1>Objects for the<br><i>unhurried home.</i></h1><p>Made slowly, held onto for years.</p><button>EXPLORE THE COLLECTION ↗</button><div class="objects"><div class="object vase"></div><div class="object bowl"></div><div class="object cup"></div></div><footer>FORM, FUNCTION, A LITTLE FEELING&nbsp; · &nbsp;01 / 04</footer></main>`;
  } else if (sample.kind === "orbit") {
    content = `<header><b>◉ ORBIT</b><nav>Product&nbsp;&nbsp; Stories&nbsp;&nbsp; Pricing</nav><span>LOG IN</span></header><main class="orbit"><div class="tiny">A CLEARER WAY TO WORK</div><h1>Make room for<br>your best <i>thinking.</i></h1><p>A calmer place for plans, notes, and next steps.</p><button>FIND YOUR FOCUS ↗</button><div class="workspace"><aside>◉ INBOX<br><br>◷ TODAY<br><br>▤ PROJECTS</aside><section><small>MONDAY / YOUR SPACE</small><h2>Good morning, Alex.</h2><div class="task">✓ &nbsp; Outline the new idea</div><div class="task">○ &nbsp; Send a note to the team</div><div class="task">○ &nbsp; Leave room to think</div></section></div></main>`;
  } else if (sample.kind === "solstice") {
    content = `<header><b>SOLSTICE <i>HOUSE</i></b><nav>OUR RITUAL&nbsp;&nbsp; THE FORMULA&nbsp;&nbsp; NOTES</nav><span>SHOP (0)</span></header><main class="solstice"><div class="tiny">SUN ON YOUR SIDE / EST. 2024</div><h1>Good skin,<br><i>under the sun.</i></h1><p>A little ritual. A lot of living.</p><button>MEET YOUR DAILY RITUAL ↗</button><div class="sun-product"><div class="sun-disc"></div><div class="bottle"><span>SOLSTICE<br>DAYLIGHT<br>OIL</span></div><small>01 / DAYLIGHT OIL</small></div><footer>BOTANICALS WITH A BRIGHTER SIDE&nbsp; · &nbsp;02 / 04</footer></main>`;
  } else {
    content = `<header><b>FORM & FIELD<span>®</span></b><nav>WORK&nbsp;&nbsp; STUDIO&nbsp;&nbsp; NOTES</nav><span>LET'S TALK ↗</span></header><main class="form"><div class="tiny">INDEPENDENT CREATIVE STUDIO / COPENHAGEN</div><h1>Make good things.<br><i>Make them matter.</i></h1><p>A small studio for brands with somewhere to go.</p><button>SEE WHAT WE MAKE ↗</button><div class="field-grid"><div class="field-art"><span>COMMON<br>GROUND</span></div><div class="field-art field-art-two"><span>NEW<br>RITUAL</span></div><div class="field-art field-art-three"><span>FIELD<br>NOTES</span></div></div><footer>INDEPENDENT BY NATURE&nbsp; · &nbsp;03 / 04</footer></main>`;
  }

  return `<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><style>
    html{scrollbar-width:none}html::-webkit-scrollbar,body::-webkit-scrollbar{display:none;width:0;height:0}
    *{box-sizing:border-box}body{margin:0;background:${background};color:${ink};font:11px 'Arial',sans-serif}header{height:48px;display:flex;align-items:center;justify-content:space-between;padding:0 6%;border-bottom:1px solid ${ink}22;font-size:8px;letter-spacing:.08em}header b{font-size:10px}header b i{font-weight:400}nav{opacity:.68}main{padding:42px 8% 18px;position:relative;overflow:hidden}.tiny{font-size:7px;letter-spacing:.18em;opacity:.65}h1{font-size:clamp(28px,6vw,51px);line-height:.96;letter-spacing:-.055em;font-weight:500;margin:16px 0 11px}h1 i{font-family:Georgia,serif;font-weight:400}main p{font-size:10px;opacity:.7;margin:0 0 17px}button{background:${accent};color:${background};border:0;padding:10px 13px;font-size:7px;letter-spacing:.08em}.objects{display:flex;align-items:end;gap:12px;margin:26px 8% 0;height:112px}.object{flex:1;background:linear-gradient(145deg,#fff8 0%,${accent} 100%);box-shadow:inset -10px -8px 18px #0001,0 8px 20px #0001}.vase{height:92px;border-radius:35% 35% 18% 18%;clip-path:polygon(25% 0,75% 0,70% 22%,93% 100%,8% 100%,30% 22%)}.bowl{height:45px;border-radius:10% 10% 50% 50%}.cup{height:62px;border-radius:20% 20% 14% 14%;max-width:60px}.orbit{padding-top:32px}.orbit h1{font-size:clamp(28px,6vw,48px)}.orbit button{border-radius:4px;background:#4f67d7;color:#fff}.workspace{margin:25px -3% 0;background:#fff;border:1px solid #dfe3ef;border-radius:8px;padding:12px;display:grid;grid-template-columns:26% 1fr;gap:14px;box-shadow:0 10px 30px #1c245010}.workspace aside{font-size:7px;line-height:1.2;color:#69718c}.workspace section{border-left:1px solid #edf0f7;padding-left:13px}.workspace h2{font-size:10px}.task{padding:7px;border:1px solid #edf0f7;margin:5px 0;font-size:7px;border-radius:3px}.solstice{padding-top:35px}.solstice h1{font-size:clamp(34px,8vw,60px);text-transform:uppercase;line-height:.85}.solstice h1 i{color:${accent}}.solstice button{background:${accent};color:white}.sun-product{height:128px;position:absolute;right:9%;bottom:21px;width:42%;display:flex;align-items:center;justify-content:center}.sun-disc{position:absolute;width:112px;height:112px;border-radius:50%;background:#eda459;right:0;top:3px}.bottle{z-index:1;width:43px;height:88px;border-radius:10px 10px 8px 8px;background:linear-gradient(90deg,#e7bd77,#f5d795 55%,#d1a96c);box-shadow:8px 9px 16px #35271d33;display:grid;place-items:center;text-align:center;font-size:5px;line-height:1.5;letter-spacing:.1em}.bottle:before{content:'';position:absolute;width:17px;height:12px;background:#76533a;transform:translateY(-49px);border-radius:2px}.sun-product small{position:absolute;bottom:0;right:0;font-size:6px;letter-spacing:.1em}.form{padding-top:34px}.form h1{font-size:clamp(30px,7vw,53px)}.form h1 i{color:${accent}}.form button{background:${accent};color:#fff}.field-grid{display:grid;grid-template-columns:1.2fr 1fr 1fr;gap:8px;margin:24px -2% 0;height:112px}.field-art{background:linear-gradient(145deg,#b8c2ad,#496154);display:flex;align-items:end;padding:10px;color:#f4f3ec;font-weight:bold;font-size:10px;letter-spacing:.08em}.field-art-two{background:linear-gradient(145deg,#d9bc9c,#9c674b);align-items:start}.field-art-three{background:linear-gradient(140deg,#e0dfd5,#999c89)}footer{font-size:6px;letter-spacing:.1em;opacity:.6;margin-top:18px}.morrow footer{position:relative}.solstice footer{position:absolute;bottom:14px;left:8%}.form footer{margin-top:12px}.orbit footer{margin-top:10px}
  </style></head><body>${content}</body></html>`;
}

function Showcase() {
  const [active, setActive] = useState(0);
  const sample = sampleGeneratedUIs[active];
  const previous = () => setActive((current) => (current + sampleGeneratedUIs.length - 1) % sampleGeneratedUIs.length);
  const next = () => setActive((current) => (current + 1) % sampleGeneratedUIs.length);

  return (
    <section className="showcase section-shell" id="showcase">
      <Reveal><SectionHeading index="03" kicker="Different by nature" title={<>Four brands.<br /><em>Four different</em> shapes.</>} description="A set of illustrative concept previews—not customer projects—showing how one brief can lead to very different visual directions." /></Reveal>
      <div className="showcase-layout">
        <div className="showcase-selector">
          <div className="selector-label">CONCEPT DIRECTIONS / 04</div>
          {sampleGeneratedUIs.map((item, index) => (
            <button className={`showcase-option${active === index ? " is-active" : ""}`} onClick={() => setActive(index)} key={item.id}>
              <span className="option-number">{item.number}</span>
              <span className="option-name">{item.name}<small>{item.type}</small></span>
              <span className="option-arrow"><ArrowUpRight size={16} /></span>
            </button>
          ))}
          <div className="showcase-controls">
            <button onClick={previous} aria-label="Previous design"><ArrowLeft size={16} /></button>
            <span>0{active + 1} <i>/</i> 04</span>
            <button onClick={next} aria-label="Next design"><ArrowRight size={16} /></button>
          </div>
          <div className="showcase-note"><MousePointer2 size={15} /> Pick a direction to explore the live preview.</div>
        </div>
        <AnimatePresence mode="wait">
          <motion.div
            className={`showcase-preview showcase-preview--${sample.kind}`}
            key={sample.id}
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -8 }}
            transition={{ duration: 0.25 }}
          >
            <div className="preview-toolbar">
              <div className="preview-browser-dots"><i /><i /><i /></div>
              <span>{sample.name.toLowerCase().replaceAll(" ", "")}.youi.preview</span>
              <span className="sandbox-label"><LockKeyhole size={11} /> SANDBOXED</span>
            </div>
            <iframe
              className="sample-iframe"
              title={`${sample.name} concept preview`}
              sandbox="allow-scripts"
              srcDoc={makePreview(sample)}
            />
            <div className="preview-caption">
              <div>
                <span className="eyebrow">{sample.number} / {sample.type}</span>
                <h3>{sample.name}</h3>
                <p>{sample.vibe}</p>
              </div>
              <div className="preview-score"><span>UNIQUENESS*</span><b>{sample.uniqueness}<small>%</small></b></div>
            </div>
            <div className="preview-spec-row">
              <div className="preview-palette">{sample.colors.map((color) => <span key={color} style={{ backgroundColor: color }} title={color} />)}</div>
              <span>{sample.headingFont} <i>/</i> {sample.bodyFont}</span>
              <span>{sample.sections.join(" · ")}</span>
            </div>
            <div className="preview-spec-footer"><span>SPEC SNAPSHOT</span><code>{sample.template} / {sample.layout}</code><span>*Illustrative score, not a live comparison.</span></div>
          </motion.div>
        </AnimatePresence>
      </div>
    </section>
  );
}

function Guardrails() {
  const guardrails = [
    { icon: LockKeyhole, title: "Your account stays yours", text: "Strong password hashing, JWT or secure-cookie sessions, and user-scoped data." },
    { icon: ShieldCheck, title: "A boundary around every build", text: "Generated UI runs in an isolated sandboxed iframe—not inside the platform." },
    { icon: RotateCcw, title: "Built to recover", text: "Retries, a fallback model, per-user rate limits, and a logged orchestration flow." },
    { icon: Globe2, title: "Language is no barrier", text: "A multilingual experience is part of the product brief from day one." },
  ];
  return (
    <section className="stack-section section-shell" id="stack">
      <Reveal><SectionHeading index="04" kicker="Thoughtful under the surface" title={<>An expressive front.<br /><em>A careful</em> foundation.</>} description="A clear contract between agents. Guardrails that are part of the system, not an afterthought." /></Reveal>
      <div className="stack-grid">
        <div className="stack-technology">
          <p className="eyebrow">THE SYSTEM, AT A GLANCE</p>
          {stack.map(({ title, detail, icon: Icon }, index) => (
            <Reveal delay={index * 0.06} key={title}>
              <div className="stack-row"><span className="stack-icon"><Icon size={17} /></span><span className="stack-name">{title}</span><span className="stack-detail">{detail}</span><ArrowUpRight size={15} /></div>
            </Reveal>
          ))}
          <div className="stack-footnote"><span><Check size={13} /> MongoDB stores users, conversations, messages, Specs, fingerprints & builds.</span><span><Check size={13} /> Versioned Spec JSON is the only agent-to-agent contract.</span><span><Check size={13} /> Orchestrator controls order, validation, retries & logs.</span></div>
        </div>
        <div className="guardrail-panel">
          <div className="guardrail-panel-head"><span className="eyebrow">BUILT WITH BOUNDARIES</span><span className="guardrail-seal"><ShieldCheck size={19} /></span></div>
          {guardrails.map(({ icon: Icon, title, text }) => (
            <div className="guardrail-item" key={title}><span className="guardrail-icon"><Icon size={15} /></span><span><b>{title}</b><small>{text}</small></span></div>
          ))}
          <div className="guardrail-bottom">PROMPT-INJECTION PROTECTION <span /> NO DIRECT AGENT CALLS</div>
        </div>
      </div>
    </section>
  );
}

function About() {
  return (
    <section className="about section-shell" id="about">
      <Reveal><SectionHeading index="05" kicker="Who we are" title={<>Good technology<br />should feel <em>personal.</em></>} description="YouI is a design-minded project exploring a better way for brand owners to make their first digital impression: through a conversation, with room for individuality." /></Reveal>
      <div className="about-lower">
        <Reveal className="about-note">
          <span className="about-stamp">YOU<br />+ I</span>
          <div><p>We believe the web should make space for the people behind the brand—not smooth them into the same old shape.</p><span>AN INDEPENDENT ACADEMIC PROJECT / 2026</span></div>
        </Reveal>
        <Reveal className="team-card" delay={0.14}>
          <div className="team-card-top"><span>THE PEOPLE BEHIND YOUI</span><span>05 MEMBERS</span></div>
          <div className="team-list">{team.map((name, index) => <div className="team-member" key={name}><span>0{index + 1}</span><b>{name}</b><ArrowUpRight size={14} /></div>)}</div>
        </Reveal>
      </div>
    </section>
  );
}

function FinalCta({ onAuth }) {
  return (
    <section className="final-cta section-shell">
      <div className="cta-star" aria-hidden="true">✳</div>
      <Reveal>
        <p className="eyebrow">YOUR BRAND HAS A POINT OF VIEW</p>
        <h2>Let's give it<br /><em>a place to live.</em></h2>
        <div className="cta-actions">
          <button className="button button--lime" onClick={() => onAuth("register")}>Start a project <ArrowUpRight size={16} /></button>
          <button className="cta-signin" onClick={() => onAuth("signin")}>Already have an account? <u>Sign in</u></button>
        </div>
      </Reveal>
      <div className="cta-side-note"><span>01—05 / BRAND</span><span>02—05 / FEELING</span><span>03—05 / PEOPLE</span><span>04—05 / ACTION</span><span>05—05 / PAGES</span></div>
    </section>
  );
}

function Footer({ onAuth }) {
  return (
    <footer className="site-footer">
      <div className="footer-main">
        <div className="footer-brand"><Mark /><p>A more personal way to<br />make a website feel like you.</p><span className="footer-location"><span /> BUILT FOR THE ONE-OF-ONE</span></div>
        <div className="footer-links"><span className="eyebrow">EXPLORE</span><a href="#how">The process</a><a href="#showcase">Selected work</a><a href="#stack">The foundation</a><a href="#about">Who we are</a></div>
        <div className="footer-cta"><span className="eyebrow">YOUR NEXT STEP</span><button onClick={() => onAuth("register")}>Register <ArrowUpRight size={15} /></button><button onClick={() => onAuth("signin")}>Sign in <ArrowUpRight size={15} /></button></div>
      </div>
      <div className="footer-bottom"><span>© 2026 YOUI STUDIO / AN ACADEMIC PROJECT</span><a href="#top">BACK TO THE TOP ↑</a><span>MADE WITH A POINT OF VIEW.</span></div>
    </footer>
  );
}

function AuthDialog({ mode, onClose, onAuthSuccess }) {
  const [submitted, setSubmitted] = useState(false);
  useEffect(() => setSubmitted(false), [mode]);
  useEffect(() => {
    if (!mode) return undefined;
    const onKeyDown = (event) => { if (event.key === "Escape") onClose(); };
    document.addEventListener("keydown", onKeyDown);
    document.body.classList.add("dialog-open");
    return () => {
      document.removeEventListener("keydown", onKeyDown);
      document.body.classList.remove("dialog-open");
    };
  }, [mode, onClose]);
  if (!mode) return null;

  const isRegister = mode === "register";
  return (
    <div className="dialog-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}>
      <motion.div
        className="auth-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="dialog-title"
        initial={{ opacity: 0, y: 16, scale: 0.98 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        exit={{ opacity: 0, y: 10, scale: 0.99 }}
      >
        <button className="dialog-close" onClick={onClose} aria-label="Close dialog"><X size={18} /></button>
        <Mark />
        {!submitted ? (
          <>
            <p className="eyebrow">{isRegister ? "A GOOD PLACE TO BEGIN" : "WELCOME BACK"}</p>
            <h2 id="dialog-title">{isRegister ? "Start with a little about you." : "Good to see you again."}</h2>
            <p className="dialog-copy">{isRegister ? "Create your account and make room for a different kind of website." : "Sign in to pick up where your brand conversation left off."}</p>
            <form
              onSubmit={(event) => {
                event.preventDefault();
                const formData = new FormData(event.currentTarget);
                const email = String(formData.get("email") || "").trim();
                const rawName = String(formData.get("name") || "").trim();
                const fallbackName = email.split("@")[0] || "YouI User";
                const displayName = rawName || fallbackName.charAt(0).toUpperCase() + fallbackName.slice(1);
                const userObj = { name: displayName, email };
                localStorage.setItem("youi_user", JSON.stringify(userObj));
                onAuthSuccess(userObj);
              }}
            >
              {isRegister && <label>Your name<input name="name" autoComplete="name" placeholder="How should we call you?" required /></label>}
              <label>Email address<input name="email" type="email" autoComplete="email" placeholder="you@yourbrand.com" required /></label>
              <label>Password<input name="password" type="password" autoComplete={isRegister ? "new-password" : "current-password"} minLength="8" placeholder="At least 8 characters" required /></label>
              <button className="button button--ink dialog-submit" type="submit">{isRegister ? "Create account" : "Sign in"} <ArrowUpRight size={15} /></button>
            </form>
            <p className="dialog-disclaimer"><LockKeyhole size={12} /> This is a landing-page preview; authentication is not connected yet.</p>
          </>
        ) : (
          <div className="dialog-success">
            <span><Check size={20} /></span>
            <p className="eyebrow">PREVIEW ONLY</p>
            <h2 id="dialog-title">You're in the right place.</h2>
            <p>Account access will be available when YouI's registration and sign-in services are connected. You can jump straight into the discovery studio in the meantime.</p>
            <div className="hero-actions">
              <a className="button button--lime" href="#/chat" onClick={onClose}>Open Chat Studio <ArrowRight size={15} /></a>
              <button className="button button--ink" onClick={onClose}>Back to the page</button>
            </div>
          </div>
        )}
      </motion.div>
    </div>
  );
}

export default function App() {
  const [authMode, setAuthMode] = useState(null);
  const [progress, setProgress] = useState(0);
  const [user, setUser] = useState(() => {
    try {
      const raw = localStorage.getItem("youi_user");
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  });
  const [route, setRoute] = useState(() =>
    window.location.hash === "#/chat" || window.location.pathname === "/chat" ? "chat" : "home"
  );

  useEffect(() => {
    const syncRoute = () => {
      setRoute(
        window.location.hash === "#/chat" || window.location.pathname === "/chat" ? "chat" : "home"
      );
    };
    window.addEventListener("hashchange", syncRoute);
    window.addEventListener("popstate", syncRoute);
    return () => {
      window.removeEventListener("hashchange", syncRoute);
      window.removeEventListener("popstate", syncRoute);
    };
  }, []);

  useEffect(() => {
    const updateProgress = () => {
      const max = document.documentElement.scrollHeight - window.innerHeight;
      setProgress(max > 0 ? window.scrollY / max : 0);
    };
    window.addEventListener("scroll", updateProgress, { passive: true });
    updateProgress();
    return () => window.removeEventListener("scroll", updateProgress);
  }, []);

  if (route === "chat") {
    return (
      <>
        <CustomCursor />
        <ChatPage
          user={user}
          onBack={() => {
            window.location.hash = "";
            setRoute("home");
          }}
        />
      </>
    );
  }

  return (
    <div className="app-shell">
      <div className="scroll-progress" style={{ transform: `scaleX(${progress})` }} aria-hidden="true" />
      <CustomCursor />
      <Header onAuth={setAuthMode} />
      <main>
        <Hero onAuth={setAuthMode} />
        <TensionSection />
        <HowItWorks />
        <Showcase />
        <Guardrails />
        <About />
        <FinalCta onAuth={setAuthMode} />
      </main>
      <Footer onAuth={setAuthMode} />
      <AnimatePresence>
        {authMode && (
          <AuthDialog
            mode={authMode}
            onClose={() => setAuthMode(null)}
            onAuthSuccess={(loggedInUser) => {
              setUser(loggedInUser);
              setAuthMode(null);
              window.location.hash = "#/chat";
              setRoute("chat");
            }}
          />
        )}
      </AnimatePresence>
    </div>
  );
}
