window.createGitGraphViewport = function (canvas, onZoom) {
  "use strict";
  const image = canvas.querySelector("img");
  const world = canvas.querySelector(".git-graph-world");
  const events = new AbortController();
  const pointers = new Map();
  let zoom = 1,
    fit = 1,
    scale = 1,
    offset = { x: 0, y: 0 },
    pinch = null,
    viewport = null;
  const clamp = (n, low, high) => Math.max(low, Math.min(high, n));
  function paint(next, anchor = null) {
    if (!image.naturalWidth || !canvas.clientWidth) return;
    viewport = { width: canvas.clientWidth, height: canvas.clientHeight };
    const point = anchor || {
      x: canvas.clientWidth / 2,
      y: canvas.clientHeight / 2,
    };
    const location = {
      x: (canvas.scrollLeft + point.x - offset.x) / scale,
      y: (canvas.scrollTop + point.y - offset.y) / scale,
    };
    zoom = clamp(next, 0.25, 64);
    fit = Math.min(
      canvas.clientWidth / image.naturalWidth,
      canvas.clientHeight / image.naturalHeight,
      1,
    );
    scale = fit * zoom;
    const width = image.naturalWidth * scale,
      height = image.naturalHeight * scale;
    const worldWidth = Math.max(canvas.clientWidth, width),
      worldHeight = Math.max(canvas.clientHeight, height);
    offset = { x: (worldWidth - width) / 2, y: (worldHeight - height) / 2 };
    world.style.width = worldWidth + "px";
    world.style.height = worldHeight + "px";
    Object.assign(image.style, {
      width: width + "px",
      height: height + "px",
      left: offset.x + "px",
      top: offset.y + "px",
    });
    canvas.scrollLeft =
      zoom === 1 ? 0 : location.x * scale + offset.x - point.x;
    canvas.scrollTop = zoom === 1 ? 0 : location.y * scale + offset.y - point.y;
    onZoom(Math.round(zoom * 100));
  }
  function apply(value, anchor) {
    paint(
      typeof value === "number"
        ? value
        : value === "fit"
          ? 1
          : value === "actual"
            ? 1 / fit
            : zoom * (value === "in" ? 1.25 : 0.8),
      anchor,
    );
  }
  const listen = (type, fn, options = {}) =>
    canvas.addEventListener(type, fn, { ...options, signal: events.signal });
  listen(
    "wheel",
    (event) => {
      if (!event.deltaY) return;
      event.preventDefault();
      event.stopPropagation();
      const rect = canvas.getBoundingClientRect();
      const delta =
        event.deltaY *
        (event.deltaMode === 1
          ? 16
          : event.deltaMode === 2
            ? canvas.clientHeight
            : 1);
      apply(zoom * Math.exp(clamp(-delta * 0.002, -0.5, 0.5)), {
        x: event.clientX - rect.left,
        y: event.clientY - rect.top,
      });
    },
    { passive: false },
  );
  const gesture = () => {
    const points = [...pointers.values()];
    if (points.length < 2) return null;
    return {
      distance: Math.max(
        1,
        Math.hypot(points[0].x - points[1].x, points[0].y - points[1].y),
      ),
      x: (points[0].x + points[1].x) / 2,
      y: (points[0].y + points[1].y) / 2,
    };
  };
  listen("pointerdown", (event) => {
    if (event.button !== 0) return;
    pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
    canvas.setPointerCapture(event.pointerId);
    canvas.classList.add("dragging");
    canvas.focus({ preventScroll: true });
    pinch = gesture();
  });
  listen("pointermove", (event) => {
    const old = pointers.get(event.pointerId);
    if (!old) return;
    pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
    const next = gesture();
    if (next && pinch) {
      const rect = canvas.getBoundingClientRect();
      apply((zoom * next.distance) / pinch.distance, {
        x: next.x - rect.left,
        y: next.y - rect.top,
      });
    } else if (!next) {
      canvas.scrollLeft += old.x - event.clientX;
      canvas.scrollTop += old.y - event.clientY;
    }
    pinch = next;
  });
  const release = (event) => {
    pointers.delete(event.pointerId);
    pinch = gesture();
    if (!pointers.size) canvas.classList.remove("dragging");
  };
  for (const name of ["pointerup", "pointercancel", "lostpointercapture"])
    listen(name, release);
  listen("dblclick", () => apply("fit"));
  listen("keydown", (event) => {
    const move = {
      ArrowLeft: [-80, 0],
      ArrowRight: [80, 0],
      ArrowUp: [0, -80],
      ArrowDown: [0, 80],
    }[event.key];
    if (move) {
      event.preventDefault();
      canvas.scrollBy(...move);
    }
    if (["+", "=", "-", "0"].includes(event.key)) {
      event.preventDefault();
      apply(event.key === "0" ? "fit" : event.key === "-" ? "out" : "in");
    }
  });
  image.addEventListener("load", () => paint(zoom), { signal: events.signal });
  const resize = new ResizeObserver(() => {
    // Content notifications with identical viewport dimensions must not refit
    // the image or reset a user's pan position.
    if (
      viewport?.width === canvas.clientWidth &&
      viewport?.height === canvas.clientHeight
    ) return;
    paint(zoom);
  });
  resize.observe(canvas);
  if (image.complete) paint(1);
  return {
    zoom: apply,
    dispose() {
      events.abort();
      resize.disconnect();
      pointers.clear();
    },
  };
};
