// Jack and his crew: original characters drawn as inline SVG, so the page needs no images and runs offline.
// Jack is the architect. The crew is one bot per layer of the stack: Dot (data), Link (integration),
// Warden (trust) and Orbit (models). Shared gradients live in one hidden <svg> (CREW_DEFS).
// Animation states are CSS classes on the .jack root: blink, listen, think, talk, happy, oops.

const CREW_DEFS = `
<svg width="0" height="0" style="position:absolute" aria-hidden="true">
  <defs>
    <linearGradient id="g-shell" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#FFFFFF"/><stop offset=".55" stop-color="#EEF0F3"/><stop offset="1" stop-color="#C9CED6"/>
    </linearGradient>
    <linearGradient id="g-shell-side" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#D5D9DF"/><stop offset="1" stop-color="#F7F8FA"/>
    </linearGradient>
    <radialGradient id="g-visor" cx=".5" cy=".35" r=".8">
      <stop offset="0" stop-color="#2B2E35"/><stop offset=".7" stop-color="#14161A"/><stop offset="1" stop-color="#0B0C0E"/>
    </radialGradient>
    <radialGradient id="g-red" cx=".35" cy=".3" r=".8">
      <stop offset="0" stop-color="#FF5A78"/><stop offset=".6" stop-color="#D6002A"/><stop offset="1" stop-color="#8E001C"/>
    </radialGradient>
    <linearGradient id="g-hat" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#FF3B5C"/><stop offset=".6" stop-color="#D6002A"/><stop offset="1" stop-color="#A00020"/>
    </linearGradient>
    <radialGradient id="g-jet" cx=".5" cy=".5" r=".5">
      <stop offset="0" stop-color="#FFFFFF" stop-opacity=".95"/><stop offset=".35" stop-color="#FF6A86" stop-opacity=".7"/><stop offset="1" stop-color="#D6002A" stop-opacity="0"/>
    </radialGradient>
    <filter id="f-glow" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation="2.2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <filter id="f-soft" x="-20%" y="-20%" width="140%" height="160%">
      <feDropShadow dx="0" dy="6" stdDeviation="6" flood-color="#000" flood-opacity=".35"/>
    </filter>
  </defs>
</svg>`;

// Jack's head. viewBox 0 0 200 200. The visor is a screen: his eyes and mouth are light on it.
function jackHead() {
  return `
  <g class="j-head">
    <g class="j-antenna">
      <line x1="100" y1="40" x2="100" y2="16" stroke="#B8BEC7" stroke-width="5" stroke-linecap="round"/>
      <circle class="j-bulb" cx="100" cy="13" r="8" fill="url(#g-red)" filter="url(#f-glow)"/>
    </g>
    <rect x="16" y="86" width="22" height="46" rx="10" fill="url(#g-shell-side)" stroke="#BCC2CB" stroke-width="1.5"/>
    <rect x="162" y="86" width="22" height="46" rx="10" fill="url(#g-shell-side)" stroke="#BCC2CB" stroke-width="1.5"/>
    <circle cx="27" cy="109" r="5" fill="#D6002A"/><circle cx="173" cy="109" r="5" fill="#D6002A"/>
    <!-- drafting pencil tucked behind the right ear: he is an architect -->
    <g class="j-pencil" transform="rotate(-28 176 70)">
      <rect x="170" y="40" width="10" height="50" rx="2" fill="#F2F2F2" stroke="#9AA1AB" stroke-width="1.2"/>
      <rect x="170" y="40" width="10" height="8" rx="2" fill="#D6002A"/>
      <path d="M170 90 L175 102 L180 90 Z" fill="#E8D3B0" stroke="#9AA1AB" stroke-width="1.2"/>
      <path d="M173.6 98.6 L175 102 L176.4 98.6 Z" fill="#1A1A1A"/>
    </g>
    <rect x="30" y="38" width="140" height="130" rx="50" fill="url(#g-shell)" stroke="#BFC5CE" stroke-width="2"/>
    <path d="M58 50 Q100 36 142 50" stroke="#FFFFFF" stroke-width="5" stroke-linecap="round" fill="none" opacity=".9"/>
    <rect class="j-visor" x="44" y="62" width="112" height="86" rx="34" fill="url(#g-visor)"/>
    <path d="M58 72 Q76 64 96 66" stroke="#FFFFFF" stroke-width="4" stroke-linecap="round" fill="none" opacity=".14"/>
    <g class="j-face">
      <ellipse class="j-cheek" cx="62" cy="124" rx="9" ry="5" fill="#D6002A" opacity=".55"/>
      <ellipse class="j-cheek" cx="138" cy="124" rx="9" ry="5" fill="#D6002A" opacity=".55"/>
      <g class="j-eyes" filter="url(#f-glow)">
        <rect class="j-eye" x="68" y="84" width="18" height="28" rx="9" fill="#FFFFFF"/>
        <rect class="j-eye" x="114" y="84" width="18" height="28" rx="9" fill="#FFFFFF"/>
        <path class="j-happy" d="M66 102 Q77 86 88 102" stroke="#FFFFFF" stroke-width="6" stroke-linecap="round" fill="none"/>
        <path class="j-happy" d="M112 102 Q123 86 134 102" stroke="#FFFFFF" stroke-width="6" stroke-linecap="round" fill="none"/>
        <path class="j-oops" d="M70 88 L84 102 M84 88 L70 102 M116 88 L130 102 M130 88 L116 102" stroke="#FFFFFF" stroke-width="5" stroke-linecap="round"/>
      </g>
      <g class="j-mouth" filter="url(#f-glow)">
        <path class="j-smile" d="M88 126 Q100 136 112 126" stroke="#FFFFFF" stroke-width="4.5" stroke-linecap="round" fill="none"/>
        <g class="j-bars">
          <rect x="84" y="122" width="5" height="12" rx="2.5" fill="#FFFFFF"/>
          <rect x="92" y="122" width="5" height="12" rx="2.5" fill="#FFFFFF"/>
          <rect x="100" y="122" width="5" height="12" rx="2.5" fill="#FFFFFF"/>
          <rect x="108" y="122" width="5" height="12" rx="2.5" fill="#FFFFFF"/>
        </g>
        <g class="j-dots">
          <circle cx="88" cy="130" r="3.6" fill="#FFFFFF"/><circle cx="100" cy="130" r="3.6" fill="#FFFFFF"/><circle cx="112" cy="130" r="3.6" fill="#FFFFFF"/>
        </g>
      </g>
    </g>
  </g>`;
}

// Head only (chat, header) or full body (hero, waving and holding a rolled blueprint).
function jackSVG(opts = {}) {
  if (!opts.body) {
    return `<svg class="jack ${opts.cls || ""}" viewBox="0 0 200 200" aria-hidden="true">${jackHead()}</svg>`;
  }
  return `
  <svg class="jack jack-body ${opts.cls || ""}" viewBox="0 0 260 380" aria-hidden="true">
    <ellipse class="j-shadow" cx="130" cy="368" rx="62" ry="9" fill="#000" opacity=".35"/>
    <g class="j-float">
      <ellipse class="j-jet" cx="130" cy="338" rx="34" ry="22" fill="url(#g-jet)"/>
      <!-- left arm holds a rolled blueprint -->
      <g class="j-arm-l">
        <rect x="38" y="214" width="30" height="84" rx="15" fill="url(#g-shell-side)" stroke="#BCC2CB" stroke-width="2"/>
        <g transform="rotate(-18 60 300)">
          <rect x="22" y="286" width="84" height="22" rx="11" fill="#FFFFFF" stroke="#BCC2CB" stroke-width="2"/>
          <rect x="56" y="286" width="10" height="22" fill="#D6002A"/>
          <ellipse cx="22" cy="297" rx="6" ry="11" fill="#E4E7EB" stroke="#BCC2CB" stroke-width="2"/>
        </g>
        <circle cx="53" cy="296" r="13" fill="url(#g-shell)" stroke="#BCC2CB" stroke-width="2"/>
      </g>
      <!-- right arm waves -->
      <g class="j-arm-r">
        <rect x="198" y="140" width="30" height="84" rx="15" fill="url(#g-shell-side)" stroke="#BCC2CB" stroke-width="2" transform="rotate(14 213 214)"/>
        <g transform="rotate(14 213 214)">
          <circle cx="213" cy="136" r="15" fill="url(#g-shell)" stroke="#BCC2CB" stroke-width="2"/>
          <rect x="202" y="116" width="6" height="14" rx="3" fill="#E9ECEF" stroke="#BCC2CB"/>
          <rect x="210" y="112" width="6" height="16" rx="3" fill="#E9ECEF" stroke="#BCC2CB"/>
          <rect x="218" y="116" width="6" height="14" rx="3" fill="#E9ECEF" stroke="#BCC2CB"/>
        </g>
      </g>
      <rect x="112" y="180" width="36" height="20" rx="8" fill="#AEB5BF"/>
      <path d="M64 214 Q64 194 92 194 L168 194 Q196 194 196 214 L190 320 Q188 338 168 338 L92 338 Q72 338 70 320 Z" fill="url(#g-shell)" stroke="#BFC5CE" stroke-width="2"/>
      <!-- chest screen: a tiny architecture that keeps re-drawing itself -->
      <rect x="94" y="226" width="72" height="56" rx="14" fill="url(#g-visor)"/>
      <g class="j-chest" stroke="#FFFFFF" stroke-width="2" fill="none" stroke-linecap="round">
        <path class="j-wire" d="M110 262 L130 242 L150 262"/>
        <circle cx="110" cy="262" r="5" fill="#1DB954" stroke="none"/>
        <circle cx="130" cy="242" r="5" fill="#FFFFFF" stroke="none"/>
        <circle cx="150" cy="262" r="5" fill="#F5A524" stroke="none"/>
      </g>
      <circle cx="130" cy="306" r="7" fill="url(#g-red)" filter="url(#f-glow)" class="j-core"/>
      <g transform="translate(30 0)">${jackHead()}</g>
    </g>
  </svg>`;
}

// The crew. viewBox 0 0 120 120 each, one small face apiece so they can blink too.
const CREW = {
  dot: {
    name: "Dot", role: "Data 360 & identity",
    svg: () => `
    <svg class="crew-bot bot-dot" viewBox="0 0 120 120" aria-hidden="true">
      <g class="c-orbit"><circle cx="60" cy="62" r="50" fill="none" stroke="#FFFFFF" stroke-opacity=".18" stroke-dasharray="3 6"/>
        <circle cx="10" cy="62" r="5" fill="#1DB954"/><circle cx="110" cy="62" r="4" fill="#FFFFFF"/><circle cx="60" cy="12" r="3.5" fill="#F5A524"/></g>
      <circle cx="60" cy="62" r="36" fill="url(#g-shell)" stroke="#BFC5CE" stroke-width="2"/>
      <rect x="36" y="48" width="48" height="30" rx="15" fill="url(#g-visor)"/>
      <g class="c-eyes" filter="url(#f-glow)"><circle class="c-eye" cx="60" cy="63" r="8" fill="#FFFFFF"/><circle cx="60" cy="63" r="3.5" fill="#14161A"/></g>
      <rect x="54" y="20" width="12" height="8" rx="3" fill="#BFC5CE"/>
    </svg>`,
  },
  link: {
    name: "Link", role: "MuleSoft & APIs",
    svg: () => `
    <svg class="crew-bot bot-link" viewBox="0 0 120 120" aria-hidden="true">
      <path d="M8 64 L22 64 M8 56 L16 56 M8 72 L16 72" stroke="#BFC5CE" stroke-width="4" stroke-linecap="round"/>
      <path d="M98 64 L112 64" stroke="#BFC5CE" stroke-width="4" stroke-linecap="round"/>
      <circle cx="112" cy="64" r="5" fill="url(#g-red)"/>
      <rect x="20" y="36" width="80" height="56" rx="28" fill="url(#g-shell)" stroke="#BFC5CE" stroke-width="2"/>
      <rect x="32" y="46" width="56" height="34" rx="17" fill="url(#g-visor)"/>
      <g class="c-eyes" filter="url(#f-glow)">
        <rect class="c-eye" x="45" y="54" width="9" height="16" rx="4.5" fill="#FFFFFF"/>
        <rect class="c-eye" x="66" y="54" width="9" height="16" rx="4.5" fill="#FFFFFF"/>
      </g>
      <path d="M60 36 L60 24" stroke="#BFC5CE" stroke-width="3"/><circle cx="60" cy="21" r="4" fill="#FFFFFF"/>
    </svg>`,
  },
  warden: {
    name: "Warden", role: "Trust Gate",
    svg: () => `
    <svg class="crew-bot bot-warden" viewBox="0 0 120 120" aria-hidden="true">
      <path d="M60 10 L100 24 L100 58 Q100 92 60 110 Q20 92 20 58 L20 24 Z" fill="url(#g-shell)" stroke="#BFC5CE" stroke-width="2"/>
      <rect x="34" y="36" width="52" height="30" rx="15" fill="url(#g-visor)"/>
      <g class="c-eyes" filter="url(#f-glow)">
        <rect class="c-eye" x="46" y="44" width="9" height="14" rx="4.5" fill="#FFFFFF"/>
        <rect class="c-eye" x="65" y="44" width="9" height="14" rx="4.5" fill="#FFFFFF"/>
      </g>
      <circle cx="60" cy="82" r="9" fill="url(#g-red)"/>
      <path d="M57 82 L63 82 L61.5 92 L58.5 92 Z" fill="#FFFFFF"/><circle cx="60" cy="81" r="3" fill="#FFFFFF"/>
    </svg>`,
  },
  orbit: {
    name: "Orbit", role: "Claude & GPT",
    svg: () => `
    <svg class="crew-bot bot-orbit" viewBox="0 0 120 120" aria-hidden="true">
      <ellipse cx="60" cy="62" rx="54" ry="14" fill="none" stroke="#FFFFFF" stroke-opacity=".55" stroke-width="3" transform="rotate(-14 60 62)"/>
      <circle cx="60" cy="60" r="34" fill="url(#g-shell)" stroke="#BFC5CE" stroke-width="2"/>
      <rect x="38" y="46" width="44" height="28" rx="14" fill="url(#g-visor)"/>
      <g class="c-eyes" filter="url(#f-glow)">
        <rect class="c-eye" x="48" y="53" width="8" height="14" rx="4" fill="#FFFFFF"/>
        <rect class="c-eye" x="64" y="53" width="8" height="14" rx="4" fill="#FFFFFF"/>
      </g>
      <path d="M40 76 Q60 90 80 76" fill="none" stroke="#FFFFFF" stroke-opacity=".55" stroke-width="3" transform="rotate(-14 60 62)"/>
      <path class="c-spark" d="M96 22 L99 30 L107 33 L99 36 L96 44 L93 36 L85 33 L93 30 Z" fill="#FFFFFF"/>
    </svg>`,
  },
};

// Drives one big Jack: blinking, following the cursor, and the state classes.
class JackFace {
  constructor(svg) {
    this.svg = svg;
    this.eyes = svg.querySelector(".j-eyes");
    this.state = "idle";
    this.reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
    this._blinkLoop();
    if (!this.reduced) addEventListener("pointermove", (e) => this._look(e.clientX, e.clientY));
  }
  _blinkLoop() {
    const next = 1800 + Math.random() * 3200;
    setTimeout(() => {
      if (this.state !== "happy" && this.state !== "oops") {
        this.svg.classList.add("blink");
        setTimeout(() => this.svg.classList.remove("blink"), 140);
        if (Math.random() < 0.2) setTimeout(() => { this.svg.classList.add("blink"); setTimeout(() => this.svg.classList.remove("blink"), 120); }, 260);
      }
      this._blinkLoop();
    }, next);
  }
  _look(x, y) {
    if (this.state === "think") return;
    const r = this.svg.getBoundingClientRect();
    if (!r.width) return;
    const dx = x - (r.left + r.width / 2), dy = y - (r.top + r.height * 0.45);
    const d = Math.hypot(dx, dy) || 1, k = Math.min(1, d / 400);
    this.eyes.style.transform = `translate(${(dx / d) * 7 * k}px, ${(dy / d) * 5 * k}px)`;
  }
  set(state, ms) {
    this.svg.classList.remove("listen", "think", "talk", "happy", "oops");
    this.state = state;
    if (state === "think") this.eyes.style.transform = "translate(6px,-5px)";
    if (state !== "idle") this.svg.classList.add(state);
    clearTimeout(this._t);
    if (ms) this._t = setTimeout(() => this.set("idle"), ms);
  }
}
