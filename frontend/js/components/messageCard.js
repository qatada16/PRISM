/* messageCard.js — renders the input message card inside the result panel */
const MessageCard = {
  render(content) {
    return `
      <div class="card rise" style="margin-bottom:20px">
        <span class="eyebrow">Submitted message</span>
        <p style="margin-top:10px;color:var(--text-secondary);white-space:pre-wrap">${esc(content)}</p>
      </div>`;
  },
};

function esc(s) {
  return String(s == null ? "" : s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
