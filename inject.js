// Evaluated in every Steam UI window.
//
// Steam shows its on-screen keyboard when a text field receives a "click" from
// touch or a controller, but deliberately ignores clicks whose
// pointerType === "mouse". After every real mouse click on a text field, this
// replays the same click flagged as "touch": Steam's own handler accepts it
// and shows the keyboard.
(() => {
  if (window.__steamMouseOsk) return "already";
  window.__steamMouseOsk = true;

  const NON_TEXT_INPUTS =
    /^(button|checkbox|radio|range|submit|reset|file|color|image|hidden)$/i;

  const textField = (node) => {
    const el = node && node.closest ? node.closest("input, textarea") : null;
    if (!el || el.disabled || el.readOnly) return null;
    if (el.tagName === "INPUT" && NON_TEXT_INPUTS.test(el.type)) return null;
    return el;
  };

  document.addEventListener(
    "click",
    (ev) => {
      // isTrusted filters out the synthetic click dispatched below (no loop).
      if (!ev.isTrusted || ev.pointerType !== "mouse") return;
      const el = textField(ev.target);
      if (!el) return;
      setTimeout(() => {
        if (!el.isConnected) return;
        el.dispatchEvent(
          new PointerEvent("click", {
            // Does not bubble: it reaches only the field's own listener and
            // never re-triggers onClick handlers on parent elements.
            bubbles: false,
            cancelable: true,
            pointerType: "touch",
            pointerId: 1,
            isPrimary: true,
            clientX: ev.clientX,
            clientY: ev.clientY,
          })
        );
      }, 0);
    },
    true
  );

  return "installed";
})();
