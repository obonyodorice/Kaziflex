import { Children, useState } from "react";

// Shows the first `limit` items and hides the rest behind a "Show N more" button, so a page does not keep growing
// every time a notification, job or category is added.
//   <ShowMore limit={3} noun="notifications">{items.map(...)}</ShowMore>
// Use  row  when the items are grid columns inside a Bootstrap .row (the button then gets its own full-width column).
export default function ShowMore({ limit = 3, noun = "", row = false, children }) {
  const items = Children.toArray(children);
  const [open, setOpen] = useState(false);
  const hidden = items.length - limit;
  const shown = open || hidden <= 0 ? items : items.slice(0, limit);
  const button = hidden > 0 && (
    <button type="button" className="btn btn-outline-primary btn-sm show-more" aria-expanded={open} onClick={() => setOpen(!open)}>
      {open ? "Show less" : `Show ${hidden} more${noun ? " " + noun : ""}`} <i className={`bi ${open ? "bi-chevron-up" : "bi-chevron-down"} ms-1`} />
    </button>
  );
  return (
    <>
      {shown}
      {button && (row ? <div className="col-12 text-center" style={{ flex: "0 0 100%", width: "100%", maxWidth: "100%" }}>{button}</div> : <div className="text-center mt-2">{button}</div>)}
    </>
  );
}
