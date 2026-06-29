/* resultCard.js — renders category + sentiment + streaming reply */

const CAT_ABBREV = {
  "Complaint": "CP",
  "Refund / Return": "RF",
  "Sales Inquiry": "SI",
  "Delivery Question": "DQ",
  "Account / Technical Issue": "AT",
  "General Query": "GQ",
  "Spam": "SP",
};

const SENTIMENT_COLOR = {
  Positive: "var(--positive)",
  Neutral: "var(--neutral)",
  Negative: "var(--negative)",
};

const ResultCard = {
  // Loading state: three pulsing dots, no spinner.
  loading() {
    return `
      <div class="card rise" style="display:flex;align-items:center;gap:14px">
        <div class="dots"><span></span><span></span><span></span></div>
        <span style="color:var(--text-secondary)">Refracting message…</span>
      </div>`;
  },

  empty() {
    return `<div class="card"><div class="empty-state">
        Submit a customer message to see its category, sentiment, and auto-reply.
      </div></div>`;
  },

  /* Build the result shell once meta (category+sentiment) arrives.
     The reply body is filled progressively by stream.js. */
  shell({ category, sentiment, model_used }) {
    const abbr = CAT_ABBREV[category] || "GQ";
    const sColor = SENTIMENT_COLOR[sentiment] || "var(--neutral)";
    // Signature element: left gradient bar coral -> sunset amber -> sentiment.
    const gradient = `linear-gradient(to bottom, var(--accent), var(--accent-2) 45%, ${sColor})`;

    return `
      <div class="card rise" style="position:relative;overflow:hidden;padding-left:28px">
        <div style="position:absolute;left:0;top:0;bottom:0;width:5px;background:${gradient}"></div>

        <section>
          <span class="eyebrow">Category</span>
          <div style="display:flex;align-items:center;gap:12px;margin-top:8px">
            <span class="cat-pill">${esc(abbr)}</span>
            <strong style="font-family:var(--font-display)">${esc(category)}</strong>
            <span class="tag" style="margin-left:auto">${esc(model_used || "")}</span>
          </div>
        </section>

        <hr class="hairline" />

        <section>
          <span class="eyebrow">Auto-reply</span>
          <div id="reply-body" class="card mono" style="background:var(--bg-elevated);margin-top:10px;white-space:pre-wrap;line-height:1.6;font-family:var(--font-body)"></div>
          <div id="reply-actions" style="margin-top:10px;min-height:24px"></div>
        </section>

        <hr class="hairline" />

        <section>
          <span class="eyebrow">Sentiment</span>
          <div class="sentiment-bar sentiment-${esc(sentiment)}" style="margin-top:10px">
            <span class="eyebrow">Sentiment</span>
            <span>${esc(sentiment)}</span>
          </div>
        </section>
      </div>`;
  },

  // Static (non-streaming) render — used when clicking a history item.
  full(msg) {
    const mount = document.getElementById("result-mount");
    mount.innerHTML = MessageCard.render(msg.content) + this.shell(msg);
    const body = document.getElementById("reply-body");
    body.textContent = msg.reply || "";
    ResultCard.addCopyButton(msg.reply || "");
  },

  addCopyButton(text) {
    const actions = document.getElementById("reply-actions");
    if (!actions) return;
    actions.innerHTML = `<button class="btn btn-accent" id="copy-reply">Copy Reply</button>`;
    document.getElementById("copy-reply").addEventListener("click", () => {
      navigator.clipboard.writeText(text).then(
        () => Toast.success("Reply copied to clipboard"),
        () => Toast.error("Copy failed")
      );
    });
  },
};
