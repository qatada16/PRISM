/* stream.js — SSE streaming handler for /analyze/stream */
const Stream = {
  /* Opens an SSE connection. Callbacks: onMeta, onToken, onDone, onError. */
  run(message, { onMeta, onToken, onDone, onError }) {
    const es = new EventSource(API.streamUrl(message));

    es.addEventListener("meta", (e) => onMeta(JSON.parse(e.data)));
    es.addEventListener("token", (e) => onToken(JSON.parse(e.data).ch));
    es.addEventListener("done", (e) => {
      es.close();
      onDone(JSON.parse(e.data));
    });
    es.addEventListener("error", (e) => {
      es.close();
      let detail = "Streaming connection failed.";
      try { detail = JSON.parse(e.data).detail; } catch (_) {}
      onError(detail);
    });
    return es;
  },
};
