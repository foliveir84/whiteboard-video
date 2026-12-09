import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, "..");
const STAGE_JS_PATH = path.join(ROOT, "assets", "stage.js");
const TEMPLATE_HTML_PATH = path.join(ROOT, "assets", "whiteboard-template.html");

function loadStageSandbox(sandboxOpts = {}) {
  const setCalls = [];
  const toCalls = [];

  const gsapStub = {
    timeline() {
      return {
        to(target, vars, position) {
          toCalls.push({ target, vars, position });
          return this;
        },
        set(target, vars, position) {
          setCalls.push({ target, vars, position });
          return this;
        },
        fromTo() {
          return this;
        },
        eventCallback() {
          return this;
        },
        seek() {
          return this;
        },
        time() {
          return 0;
        },
      };
    },
    set(target, vars) {
      setCalls.push({ target, vars });
    },
    getProperty() {
      return 0;
    },
    utils: {
      toArray(sel) {
        if (!sel) return [];
        return Array.isArray(sel) ? sel : [sel];
      },
    },
  };

  const windowObj = {
    gsap: gsapStub,
    addEventListener() {},
  };
  if (!sandboxOpts.omitGetComputedStyle) {
    windowObj.getComputedStyle =
      sandboxOpts.getComputedStyle ||
      function (el) {
        return {
          stroke: (el && el.getAttribute && el.getAttribute("stroke")) || "none",
          fill: (el && el.getAttribute && el.getAttribute("fill")) || "none",
        };
      };
  }

  const documentObj = {
    querySelector() {
      return null;
    },
    querySelectorAll() {
      return [];
    },
  };

  const sandbox = {
    window: windowObj,
    document: documentObj,
    Math,
    Number,
    String,
    Array,
    Object,
    Boolean,
    parseFloat,
    isFinite,
  };

  const code = fs.readFileSync(STAGE_JS_PATH, "utf-8");
  vm.runInNewContext(code, sandbox, { filename: "stage.js" });

  const stage = windowObj.ExplainerStage.create("test-comp", {
    width: 1080,
    height: 1920,
    duration: 30,
  });

  return { stage, setCalls, toCalls };
}

function makeFakeElement(tagName, initialAttrs = {}, totalLength = 250) {
  const attrs = { ...initialAttrs };
  return {
    tagName,
    getAttribute(name) {
      return Object.prototype.hasOwnProperty.call(attrs, name) ? attrs[name] : null;
    },
    setAttribute(name, value) {
      attrs[name] = String(value);
    },
    getTotalLength() {
      return totalLength;
    },
  };
}

test("stage.hollowArrow returns a closed SVG path", () => {
  const { stage } = loadStageSandbox();
  assert.equal(typeof stage.hollowArrow, "function");
  const d = stage.hollowArrow(0, 0, 200, 0);
  assert.equal(typeof d, "string");
  assert.ok(d.startsWith("M"), `expected path to start with M, got: ${d}`);
  assert.ok(d.endsWith("Z"), `expected path to end with Z, got: ${d}`);
});

test("stage.curvedArrow returns an SVG path containing Q and arrowhead segments", () => {
  const { stage } = loadStageSandbox();
  assert.equal(typeof stage.curvedArrow, "function");
  const d = stage.curvedArrow(0, 0, 200, 0, { bend: -50 });
  assert.equal(typeof d, "string");
  assert.ok(d.startsWith("M"), `expected path to start with M, got: ${d}`);
  assert.ok(d.includes("Q"), `expected curvedArrow path to include Q, got: ${d}`);
  // Arrowhead is drawn as a second M ... L ... L ... subpath
  const moveMatches = d.match(/M/g) || [];
  const lineMatches = d.match(/L/g) || [];
  assert.ok(moveMatches.length >= 2, `expected arrowhead M subpath, got: ${d}`);
  assert.ok(lineMatches.length >= 2, `expected arrowhead L segments, got: ${d}`);
});

test("stage.lightningArrow returns an SVG path with zig-zag segments and arrowhead", () => {
  const { stage } = loadStageSandbox();
  assert.equal(typeof stage.lightningArrow, "function");
  const d = stage.lightningArrow(0, 0, 200, 0);
  assert.equal(typeof d, "string");
  assert.ok(d.startsWith("M"), `expected path to start with M, got: ${d}`);
  const moveMatches = d.match(/M/g) || [];
  const lineMatches = d.match(/L/g) || [];
  assert.ok(moveMatches.length >= 2, `expected arrowhead M subpath, got: ${d}`);
  assert.ok(lineMatches.length >= 5, `expected zig-zag + arrowhead L segments (>=5), got: ${d}`);
});

test("stage.boardDivider is deterministic for a given seed and has M + multiple L segments", () => {
  const { stage } = loadStageSandbox();
  assert.equal(typeof stage.boardDivider, "function");
  const d1 = stage.boardDivider(0, 0, 0, 400, { seed: 7 });
  const d2 = stage.boardDivider(0, 0, 0, 400, { seed: 7 });
  assert.equal(d1, d2, "boardDivider with the same seed must be deterministic");
  assert.ok(d1.startsWith("M"), `expected path to start with M, got: ${d1}`);
  const lineMatches = d1.match(/L/g) || [];
  assert.ok(lineMatches.length >= 2, `expected multiple L segments, got: ${d1}`);
});

test("stage.drawIcon animates stroke-only path at t=1.0 and fades fill-only path after fillDelay", () => {
  const { stage, setCalls, toCalls } = loadStageSandbox();
  assert.equal(typeof stage.drawIcon, "function");

  const strokePath = makeFakeElement("path", { stroke: "#000", fill: "none" }, 240);
  const fillPath = makeFakeElement("path", { fill: "#059669", stroke: "none" }, 180);
  const fakeSvgRoot = {
    querySelectorAll() {
      return [strokePath, fillPath];
    },
  };

  stage.drawIcon(fakeSvgRoot, 1.0, { strokeDur: 0.6 });

  const strokeSet = setCalls.find(
    (c) => c.target === strokePath && c.vars.strokeDasharray !== undefined && c.vars.strokeDashoffset !== undefined
  );
  assert.ok(strokeSet, "stroke element must get strokeDasharray and strokeDashoffset via gsap.set");
  assert.equal(strokeSet.vars.strokeDasharray, 240);
  assert.equal(strokeSet.vars.strokeDashoffset, 240);

  const strokeAnim = toCalls.find(
    (c) => c.target === strokePath && c.vars.strokeDashoffset === 0
  );
  assert.ok(strokeAnim, "stroke element must animate strokeDashoffset to 0");
  assert.equal(strokeAnim.position, 1.0);
  assert.equal(strokeAnim.vars.duration, 0.6);

  const fillAnim = toCalls.find(
    (c) =>
      (c.target === fillPath || (Array.isArray(c.target) && c.target.includes(fillPath))) &&
      c.vars.autoAlpha === 1
  );
  assert.ok(fillAnim, "fill-only element must fade in with autoAlpha: 1");
  assert.ok(
    fillAnim.position > 1.0,
    `fill-only element must fade in after fillDelay (> 1.0), got ${fillAnim.position}`
  );
  assert.ok(
    Math.abs(fillAnim.position - (1.0 + 0.6 * 0.55)) < 1e-6,
    `expected fill fade at t + strokeDur * 0.55 (1.33), got ${fillAnim.position}`
  );
});

test("whiteboard-template.html includes #wb-sketch filter and Whiteboard v2 CSS classes", () => {
  const html = fs.readFileSync(TEMPLATE_HTML_PATH, "utf-8");
  assert.ok(html.includes('id="wb-sketch"'), "template must include id=\"wb-sketch\"");
  assert.ok(html.includes("feTurbulence"), "template must include feTurbulence");
  assert.ok(html.includes("feDisplacementMap"), "template must include feDisplacementMap");
  assert.ok(html.includes(".wb-hand"), "template must include .wb-hand");
  assert.ok(html.includes(".wb-note"), "template must include .wb-note");
  assert.ok(html.includes(".wb-sketch"), "template must include .wb-sketch");
  assert.ok(html.includes(".wb-icon"), "template must include .wb-icon");
  assert.match(
    html,
    /\.wb-illustration\s*\{[^}]*mix-blend-mode:\s*multiply/s,
    "template must include .wb-illustration with mix-blend-mode: multiply"
  );
});

test("stage.drawIcon treats rgba(0, 0, 0, 0) stroke from getComputedStyle as empty and falls back to popIn", () => {
  const { stage, setCalls, toCalls } = loadStageSandbox({
    getComputedStyle(el) {
      return {
        stroke: "rgba(0, 0, 0, 0)",
        fill: (el && el.getAttribute && el.getAttribute("fill")) || "rgba(0, 0, 0, 0)",
      };
    },
  });

  const fillOnlyPath = makeFakeElement("path", { fill: "#059669" }, 180);
  const fakeSvgRoot = {
    querySelectorAll() {
      return [fillOnlyPath];
    },
  };

  stage.drawIcon(fakeSvgRoot, 2.0, { strokeDur: 0.6 });

  const strokeSet = setCalls.find(
    (c) => c.target === fillOnlyPath && c.vars.strokeDasharray !== undefined
  );
  assert.equal(
    strokeSet,
    undefined,
    "fill-only path with rgba(0, 0, 0, 0) computed stroke must not be classified as stroke"
  );

  const popSet = setCalls.find(
    (c) => c.target === fakeSvgRoot && c.vars.autoAlpha === 0 && c.vars.scale === 0.82
  );
  assert.ok(popSet, "fill-only icon must fall back to popIn (gsap.set scale: 0.82)");

  const popAnim = toCalls.find(
    (c) => c.target === fakeSvgRoot && c.vars.autoAlpha === 1 && c.vars.scale === 1 && c.position === 2.0
  );
  assert.ok(popAnim, "fill-only icon must animate popIn to scale: 1 at t=2.0");
});

test("stage.drawIcon works when global.getComputedStyle is undefined", () => {
  const { stage, setCalls, toCalls } = loadStageSandbox({ omitGetComputedStyle: true });

  const strokePath = makeFakeElement("path", { stroke: "#18181B" }, 200);
  const fillPath = makeFakeElement("path", { fill: "#059669" }, 150);
  const fakeSvgRoot = {
    querySelectorAll() {
      return [strokePath, fillPath];
    },
  };

  assert.doesNotThrow(() => {
    stage.drawIcon(fakeSvgRoot, 1.0, { strokeDur: 0.5 });
  });

  const strokeSet = setCalls.find(
    (c) => c.target === strokePath && c.vars.strokeDasharray === 200
  );
  assert.ok(strokeSet, "stroke path must still be animated when getComputedStyle is undefined");

  const fillAnim = toCalls.find(
    (c) =>
      (c.target === fillPath || (Array.isArray(c.target) && c.target.includes(fillPath))) &&
      c.vars.autoAlpha === 1
  );
  assert.ok(fillAnim, "fill-only path must still fade in when getComputedStyle is undefined");
});

test("stage.boardDivider with seed: 0 differs from default seed (42)", () => {
  const { stage } = loadStageSandbox();
  const d0 = stage.boardDivider(0, 0, 0, 400, { seed: 0 });
  const dDefault = stage.boardDivider(0, 0, 0, 400);
  const d42 = stage.boardDivider(0, 0, 0, 400, { seed: 42 });

  assert.equal(dDefault, d42, "default seed should remain 42");
  assert.notEqual(d0, dDefault, "seed: 0 must not fall back to default seed 42");
});
