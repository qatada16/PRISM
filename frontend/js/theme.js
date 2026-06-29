/* theme.js — dark/light toggle with radial clip-path reveal animation */
const Theme = {
  // Custom prism SVG (dark) and single-beam SVG (light) — no sun/moon.
  PRISM_SVG: `<svg viewBox="0 0 24 24" fill="none">
      <polygon points="12,3 21,19 3,19" stroke-width="1.6" fill="none"/>
      <line x1="3" y1="14" x2="9" y2="12" stroke-width="1.4"/>
      <line x1="14" y1="11" x2="22" y2="8"  stroke-width="1.4"/>
      <line x1="14" y1="13" x2="22" y2="13" stroke-width="1.4"/>
      <line x1="14" y1="15" x2="22" y2="18" stroke-width="1.4"/>
    </svg>`,
  BEAM_SVG: `<svg viewBox="0 0 24 24" fill="none">
      <circle cx="6" cy="12" r="3" stroke-width="1.6"/>
      <line x1="9" y1="12" x2="22" y2="12" stroke-width="1.6"/>
    </svg>`,

  current() {
    return document.documentElement.getAttribute("data-theme") || "dark";
  },

  _renderIcon() {
    const btn = document.getElementById("theme-toggle");
    if (!btn) return;
    const isDark = this.current() === "dark";
    const icon = isDark ? this.PRISM_SVG : this.BEAM_SVG;
    const label = isDark ? "Dark" : "Light";
    btn.innerHTML =
      `<span class="ti-icon">${icon}</span><span class="ti-label">${label}</span>`;
    btn.setAttribute("title", `Theme: ${label} — click to switch`);
  },

  apply(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("prism-theme", theme);
    this._renderIcon();
  },

  toggle(originEvent) {
    const next = this.current() === "dark" ? "light" : "dark";
    const reveal = document.getElementById("theme-reveal");

    // Fall back to instant switch if reveal layer / clip-path unsupported.
    if (!reveal || !CSS.supports("clip-path", "circle(0px at 0 0)")) {
      this.apply(next);
      return;
    }

    const x = originEvent ? originEvent.clientX : window.innerWidth - 40;
    const y = originEvent ? originEvent.clientY : 40;
    const maxR = Math.hypot(
      Math.max(x, window.innerWidth - x),
      Math.max(y, window.innerHeight - y)
    );

    // Paint the reveal layer with the *incoming* background, then apply theme
    // underneath and expand the circle to sweep it across the screen.
    const incomingBg = next === "light" ? "#FBF6F2" : "#14100F";
    reveal.style.background = incomingBg;
    reveal.style.transition = "none";
    reveal.style.clipPath = `circle(0px at ${x}px ${y}px)`;

    requestAnimationFrame(() => {
      this.apply(next);
      reveal.style.transition = "clip-path 480ms cubic-bezier(0.4,0,0.2,1)";
      reveal.style.clipPath = `circle(${maxR}px at ${x}px ${y}px)`;
    });

    const clear = () => {
      reveal.style.transition = "none";
      reveal.style.clipPath = `circle(0px at ${x}px ${y}px)`;
      reveal.removeEventListener("transitionend", clear);
    };
    reveal.addEventListener("transitionend", clear);
  },

  init() {
    const saved = localStorage.getItem("prism-theme") || "dark";
    this.apply(saved);
    const btn = document.getElementById("theme-toggle");
    if (btn) btn.addEventListener("click", (e) => this.toggle(e));
  },
};

document.addEventListener("DOMContentLoaded", () => Theme.init());
