import { useEffect, useRef, useState } from "react";

// A small floating "Share KaziFlex" button. Click it and a little panel opens with WhatsApp, Facebook, X, Telegram,
// SMS, e-mail, copy link and the phone's own share sheet. (It replaces the big "Know someone who needs work or
// workers?" section, so pages stay short.)
export default function ShareFab() {
  const link = window.location.origin + "/";
  const short = "Find casual jobs or hire reliable workers in Kenya with KaziFlex";
  const msg = `${short}: ${link}`;
  const enc = (s) => encodeURIComponent(s);
  const [open, setOpen] = useState(false);
  const [copyLabel, setCopyLabel] = useState("Copy link");
  const box = useRef(null);

  // close when you click elsewhere or press Escape
  useEffect(() => {
    if (!open) return undefined;
    const onDown = (e) => { if (box.current && !box.current.contains(e.target)) setOpen(false); };
    const onKey = (e) => { if (e.key === "Escape") setOpen(false); };
    document.addEventListener("mousedown", onDown);
    document.addEventListener("keydown", onKey);
    return () => { document.removeEventListener("mousedown", onDown); document.removeEventListener("keydown", onKey); };
  }, [open]);

  const copy = async () => {
    const done = (text) => { setCopyLabel(text); setTimeout(() => setCopyLabel("Copy link"), 1800); };
    try {
      if (navigator.clipboard && window.isSecureContext) { await navigator.clipboard.writeText(link); done("Copied!"); return; }
      throw new Error("no clipboard");
    } catch {
      const t = document.createElement("textarea");
      t.value = link; document.body.appendChild(t); t.select();
      try { document.execCommand("copy"); done("Copied!"); } catch { done("Press and hold the link"); }
      document.body.removeChild(t);
    }
  };

  const links = [
    ["WhatsApp", "bi-whatsapp", "share-whatsapp", `https://wa.me/?text=${enc(msg)}`],
    ["Facebook", "bi-facebook", "share-facebook", `https://www.facebook.com/sharer/sharer.php?u=${enc(link)}`],
    ["X", "bi-twitter-x", "share-x", `https://twitter.com/intent/tweet?text=${enc(msg)}`],
    ["Telegram", "bi-telegram", "share-telegram", `https://t.me/share/url?url=${enc(link)}&text=${enc(short)}`],
    ["SMS", "bi-chat-dots-fill", "share-sms", `sms:?&body=${enc(msg)}`],
    ["Email", "bi-envelope-fill", "share-email", `mailto:?subject=${enc("Casual jobs and workers in Kenya - KaziFlex")}&body=${enc(msg)}`],
  ];

  return (
    <div className="share-fab" ref={box}>
      {open && (
        <div className="share-fab-panel" role="dialog" aria-label="Share KaziFlex">
          <div className="share-fab-head">
            <strong><i className="bi bi-share-fill me-2 text-warning" />Share KaziFlex</strong>
            <small>Send this website to someone who needs work or workers.</small>
          </div>
          <div className="share-fab-grid">
            {links.map(([name, icon, cls, href]) => (
              <a key={name} className={`share-btn ${cls}`} href={href} target={href.startsWith("http") ? "_blank" : undefined} rel="noopener noreferrer"><i className={`bi ${icon}`} /><span>{name}</span></a>
            ))}
            <button type="button" className="share-btn share-copy" onClick={copy}><i className="bi bi-link-45deg" /><span>{copyLabel}</span></button>
            {navigator.share && (
              <button type="button" className="share-btn share-native" onClick={() => navigator.share({ title: "KaziFlex", text: short, url: link }).catch(() => {})}><i className="bi bi-box-arrow-up" /><span>More...</span></button>
            )}
          </div>
          <div className="share-link-row"><i className="bi bi-link-45deg" /><input type="text" readOnly value={link} aria-label="KaziFlex link" onFocus={(e) => e.target.select()} /></div>
        </div>
      )}
      <button type="button" className="share-fab-btn" onClick={() => setOpen(!open)} aria-expanded={open}
        aria-label="Share KaziFlex with friends" title="Share KaziFlex with friends: WhatsApp, Facebook, copy link and more">
        <i className="bi bi-share-fill" /><span className="share-fab-label">Share KaziFlex</span>
      </button>
    </div>
  );
}
