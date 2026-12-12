const { test } = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
function fixture() {
  const listeners = new Map(),
    imageEvents = new Map();
  let label = 0,
    disconnected = false,
    resizeCallback,
    labelUpdates = 0;
  const add = (map, type, fn, options) => {
    map.set(type, fn);
    options.signal?.addEventListener("abort", () => map.delete(type));
  };
  const image = {
    naturalWidth: 2400,
    naturalHeight: 800,
    complete: true,
    style: {},
    addEventListener: (type, fn, options) =>
      add(imageEvents, type, fn, options),
  };
  const world = { style: {} };
  const canvas = {
    clientWidth: 600,
    clientHeight: 300,
    scrollLeft: 0,
    scrollTop: 0,
    style: {},
    querySelector: (selector) => (selector === "img" ? image : world),
    addEventListener: (type, fn, options) => add(listeners, type, fn, options),
    getBoundingClientRect: () => ({ left: 0, top: 0 }),
    setPointerCapture() {},
    focus() {},
    scrollBy(x, y) {
      this.scrollLeft += x;
      this.scrollTop += y;
    },
    classList: { add() {}, remove() {} },
  };
  const context = {
    window: {},
    AbortController,
    ResizeObserver: class {
      constructor(fn) {
        this.fn = fn;
        resizeCallback = fn;
      }
      observe() {
        this.fn();
      }
      disconnect() {
        disconnected = true;
      }
    },
  };
  vm.runInNewContext(
    fs.readFileSync("src/projectbench/web/project-graph.js", "utf8"),
    context,
  );
  const graph = context.window.createGitGraphViewport(
    canvas,
    (n) => { label = n; labelUpdates++; },
  );
  return {
    canvas,
    image,
    world,
    graph,
    listeners,
    fire: (type, event) => listeners.get(type)(event),
    label: () => label,
    labelUpdates: () => labelUpdates,
    resize: () => resizeCallback(),
    disconnected: () => disconnected,
  };
}
test("wheel changes the diagram while its viewport stays fixed and the anchor remains stable", () => {
  const f = fixture();
  let prevented = false,
    stopped = false;
  const anchor = { x: 180, y: 140 };
  const normalized = () => ({
    x:
      (f.canvas.scrollLeft + anchor.x - parseFloat(f.image.style.left)) /
      parseFloat(f.image.style.width),
    y:
      (f.canvas.scrollTop + anchor.y - parseFloat(f.image.style.top)) /
      parseFloat(f.image.style.height),
  });
  const before = normalized();
  f.fire("wheel", {
    deltaY: -250,
    deltaMode: 0,
    clientX: anchor.x,
    clientY: anchor.y,
    preventDefault() {
      prevented = true;
    },
    stopPropagation() {
      stopped = true;
    },
  });
  assert.equal(f.canvas.clientWidth, 600);
  assert.equal(f.canvas.clientHeight, 300);
  assert.deepEqual(f.canvas.style, {});
  assert.ok(parseFloat(f.image.style.width) > 600);
  assert.ok(f.label() > 100);
  assert.ok(prevented && stopped);
  const after = normalized();
  assert.ok(Math.abs(before.x - after.x) < 1e-8);
  assert.ok(Math.abs(before.y - after.y) < 1e-8);
});
test("two touch pointers pinch only the internal diagram and fit restores its size", () => {
  const f = fixture();
  for (const [pointerId, clientX] of [
    [1, 200],
    [2, 400],
  ])
    f.fire("pointerdown", { button: 0, pointerId, clientX, clientY: 120 });
  f.fire("pointermove", { pointerId: 2, clientX: 600, clientY: 120 });
  assert.equal(f.label(), 200);
  assert.equal(parseFloat(f.image.style.width), 1200);
  assert.equal(f.canvas.clientHeight, 300);
  f.fire("pointerup", { pointerId: 2 });
  f.fire("pointerup", { pointerId: 1 });
  f.graph.zoom("fit");
  assert.equal(parseFloat(f.image.style.width), 600);
  assert.equal(f.label(), 100);
});
test("natural size and disposal release observers and input listeners", () => {
  const f = fixture();
  f.graph.zoom("actual");
  assert.equal(parseFloat(f.image.style.width), 2400);
  f.graph.dispose();
  assert.equal(f.listeners.size, 0);
  assert.ok(f.disconnected());
});


test("unchanged resize notifications preserve panning and do not repeatedly repaint", () => {
  const f = fixture();
  // Fit can still be panned slightly at fractional CSS pixels. A redundant
  // observer delivery must not reset that position or repeatedly announce zoom.
  f.canvas.scrollLeft = 1;
  f.canvas.scrollTop = 1;
  const updates = f.labelUpdates();
  for (let frame = 0; frame < 60; frame++) f.resize();
  assert.equal(f.labelUpdates(), updates);
  assert.equal(f.canvas.scrollLeft, 1);
  assert.equal(f.canvas.scrollTop, 1);
  f.canvas.clientWidth = 480;
  f.resize();
  assert.equal(f.labelUpdates(), updates + 1);
  assert.equal(parseFloat(f.image.style.width), 480);
  f.resize();
  assert.equal(f.labelUpdates(), updates + 1);
});
