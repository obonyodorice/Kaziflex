import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { useLocation } from "react-router-dom";

// Django's "messages" framework, for React:   flash("success", "Saved.")
// Shows an alert at the top of the page (same markup as includes/messages.html).
// A message made just before navigating (flash(...); navigate(...)) is shown on the NEXT page, like Django does,
// and disappears when the person moves on.
const FlashContext = createContext(null);
export const useFlash = () => useContext(FlashContext);

export function FlashProvider({ children }) {
  const [messages, setMessages] = useState([]);
  const { pathname } = useLocation();
  const lastPath = useRef(pathname);

  const flash = useCallback((tags, text) =>
    setMessages((m) => [...m, { id: Date.now() + Math.random(), tags, text, createdAt: Date.now(), shownOn: null }]), []);
  const dismiss = useCallback((id) => setMessages((m) => m.filter((x) => x.id !== id)), []);

  useEffect(() => {
    if (lastPath.current === pathname) return;
    lastPath.current = pathname;
    const now = Date.now();
    setMessages((list) => list
      .filter((m) => m.shownOn === pathname || (m.shownOn === null && now - m.createdAt < 1500))
      .map((m) => (m.shownOn === null ? { ...m, shownOn: pathname } : m)));
  }, [pathname]);

  return <FlashContext.Provider value={{ messages, flash, dismiss }}>{children}</FlashContext.Provider>;
}
