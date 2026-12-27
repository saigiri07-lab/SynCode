import { useMemo, useState, useEffect, useRef } from "react";
import {
  Maximize2,
  Minimize2,
  ZoomIn,
  ZoomOut,
  LocateFixed,
  ChevronDown,
  ChevronRight,
  X,
  Network,
  AlertTriangle,
  FileText,
  Code2,
  Layers,
} from "lucide-react";

const GROUPS = {
  code: {
    title: "Code components",
    color: "#16a085",
    fill: "#e0f5ef",
    text: "#145c4b",
    x: 170,
  },
  dependency: {
    title: "Dependencies & modules",
    color: "#4388d6",
    fill: "#e4efff",
    text: "#214e85",
    x: 490,
  },
  docs: {
    title: "Documentation sections",
    color: "#d18a28",
    fill: "#fff1d9",
    text: "#754b12",
    x: 810,
  },
  unresolved: {
    title: "Unresolved mappings",
    color: "#dc5965",
    fill: "#ffe7e9",
    text: "#842c36",
    x: 1130,
  },
};

const CODE_TYPES = new Set([
  "function",
  "async_function",
  "method",
  "class",
  "changed_component",
]);

const DEPENDENCY_TYPES = new Set(["module", "file", "external"]);

function groupOf(node) {
  const type = String(node?.type || "").toLowerCase();

  if (type === "documentation_section") return "docs";

  if (
    type.startsWith("unresolved") ||
    node?.resolution_status === "unresolved"
  ) {
    return "unresolved";
  }

  if (CODE_TYPES.has(type)) return "code";
  if (DEPENDENCY_TYPES.has(type)) return "dependency";

  return "dependency";
}

function labelOf(node) {
  return (
    node?.label ||
    node?.qualified_name ||
    node?.name ||
    node?.heading ||
    node?.module ||
    node?.file_path ||
    node?.documentation_file ||
    String(node?.id || "Unnamed node")
  );
}

function pathOf(node) {
  return (
    node?.file_path ||
    node?.documentation_file ||
    node?.path ||
    node?.module_path ||
    ""
  );
}

function pretty(value) {
  return String(value ?? "Not available").replaceAll("_", " ");
}

function truncate(value, max = 30) {
  const text = String(value || "");
  return text.length > max ? `${text.slice(0, max - 1)}…` : text;
}

function isUnresolved(node) {
  return (
    String(node?.type || "").startsWith("unresolved") ||
    node?.resolution_status === "unresolved"
  );
}

function StatusPill({ children, warning = false }) {
  return (
    <span
      className={`inline-flex rounded-full px-2.5 py-1 text-[10px] font-semibold ${
        warning
          ? "bg-red-100 text-red-800 dark:bg-red-950 dark:text-red-200"
          : "bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-200"
      }`}
    >
      {children}
    </span>
  );
}

function DetailValue({ value }) {
  if (value === null || value === undefined) return null;

  if (typeof value === "object") {
    return (
      <pre className="graph-code mt-1 max-h-48 overflow-auto whitespace-pre-wrap break-words rounded-lg p-2 text-[10px] leading-5">
        {JSON.stringify(value, null, 2)}
      </pre>
    );
  }

  return (
    <p className="graph-detail mt-1 break-words text-xs leading-5">
      {String(value)}
    </p>
  );
}

export default function DocumentationImpactGraph({ graph }) {
  const nodes = Array.isArray(graph?.nodes) ? graph.nodes : [];
  const edges = Array.isArray(graph?.edges) ? graph.edges : [];
  const summary = graph?.summary || {};

  const [expanded, setExpanded] = useState({
    code: false,
    dependency: false,
    docs: false,
    unresolved: false,
  });

  const [explorerExpanded, setExplorerExpanded] = useState({
    code: false,
    dependency: false,
    docs: false,
    unresolved: false,
  });

  const [selectedId, setSelectedId] = useState(null);
  const [filter, setFilter] = useState("all");
  const [zoom, setZoom] = useState(1);
  const [offset, setOffset] = useState({ x: 0, y: 0 });
  const [fullscreen, setFullscreen] = useState(false);
  const [drag, setDrag] = useState(null);

  const containerRef = useRef(null);
  const detailsRef = useRef(null);

  const grouped = useMemo(() => {
    const result = {
      code: [],
      dependency: [],
      docs: [],
      unresolved: [],
    };

    nodes.forEach((node) => {
      result[groupOf(node)].push(node);
    });

    Object.values(result).forEach((items) => {
      items.sort((a, b) => labelOf(a).localeCompare(labelOf(b)));
    });

    return result;
  }, [nodes]);

  const selected = nodes.find(
    (node) => String(node.id) === String(selectedId)
  );

  const visibleGroups = Object.keys(GROUPS).filter(
    (key) => filter === "all" || filter === key
  );

  const visibleNodes = visibleGroups.flatMap((key) => {
    const items = grouped[key];

    if (!items.length) return [];
    if (expanded[key]) return items;

    return [
      {
        id: `group:${key}`,
        type: "group",
        label: `${GROUPS[key].title} (${items.length})`,
        _group: key,
      },
    ];
  });

  const layout = useMemo(() => {
    const positions = new Map();

    const columns = Object.keys(GROUPS).filter(
      (key) => filter === "all" || filter === key
    );

    const maxRows = Math.max(
      1,
      ...columns.map((key) =>
        expanded[key] ? grouped[key].length : grouped[key].length ? 1 : 0
      )
    );

    const height = Math.max(440, maxRows * 68 + 150);

    columns.forEach((key) => {
      const items = expanded[key]
        ? grouped[key]
        : grouped[key].length
          ? [{ id: `group:${key}`, _group: key }]
          : [];

      items.forEach((node, index) => {
        positions.set(String(node.id), {
          x: GROUPS[key].x,
          y: 105 + index * 68,
          node,
          group: key,
        });
      });
    });

    return { positions, height };
  }, [expanded, grouped, filter]);

  const nodeGroupMap = useMemo(() => {
    const result = new Map();

    nodes.forEach((node) => {
      result.set(String(node.id), groupOf(node));
    });

    return result;
  }, [nodes]);

  const visibleEdges = useMemo(() => {
    const aggregated = new Map();

    edges.forEach((edge) => {
      const sourceGroup = nodeGroupMap.get(String(edge.source));
      const targetGroup = nodeGroupMap.get(String(edge.target));

      if (
        !sourceGroup ||
        !targetGroup ||
        !visibleGroups.includes(sourceGroup) ||
        !visibleGroups.includes(targetGroup)
      ) {
        return;
      }

      const source = expanded[sourceGroup]
        ? String(edge.source)
        : `group:${sourceGroup}`;

      const target = expanded[targetGroup]
        ? String(edge.target)
        : `group:${targetGroup}`;

      if (source === target) return;

      const key = `${source}::${target}`;

      if (!aggregated.has(key)) {
        aggregated.set(key, {
          source,
          target,
          count: 0,
          unresolved: false,
          types: new Set(),
        });
      }

      const item = aggregated.get(key);

      item.count += 1;
      item.types.add(edge.type || "relationship");

      item.unresolved =
        item.unresolved ||
        edge.resolution_status === "unresolved" ||
        String(edge.type || "").includes("unresolved");
    });

    return [...aggregated.values()];
  }, [edges, expanded, nodeGroupMap, visibleGroups]);

  const connectedEdges = useMemo(() => {
    if (!selected) return [];

    return edges.filter(
      (edge) =>
        String(edge.source) === String(selected.id) ||
        String(edge.target) === String(selected.id)
    );
  }, [edges, selected]);

  useEffect(() => {
    if (
      selectedId !== null &&
      !nodes.some((node) => String(node.id) === String(selectedId))
    ) {
      setSelectedId(null);
    }
  }, [nodes, selectedId]);

  // Automatically bring the selected node's details panel into view.
  useEffect(() => {
    if (selectedId === null) return;

    const frame = window.requestAnimationFrame(() => {
      detailsRef.current?.scrollIntoView({
        behavior: "smooth",
        block: "nearest",
        inline: "nearest",
      });
    });

    return () => window.cancelAnimationFrame(frame);
  }, [selectedId]);

  useEffect(() => {
    function handleFullscreenChange() {
      setFullscreen(Boolean(document.fullscreenElement));
    }

    document.addEventListener("fullscreenchange", handleFullscreenChange);

    return () => {
      document.removeEventListener(
        "fullscreenchange",
        handleFullscreenChange
      );
    };
  }, []);

  useEffect(() => {
    if (!fullscreen) return;

    function handleKeyDown(event) {
      if (event.key === "Escape") setFullscreen(false);
    }

    window.addEventListener("keydown", handleKeyDown);

    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [fullscreen]);

  function fitGraph() {
    setZoom(1);
    setOffset({ x: 0, y: 0 });
  }

  async function toggleFullscreen() {
    if (!containerRef.current) return;

    try {
      if (!document.fullscreenElement) {
        await containerRef.current.requestFullscreen?.();
      } else {
        await document.exitFullscreen?.();
      }
    } catch (error) {
      console.error("Fullscreen operation failed:", error);
    }
  }

  function startPan(event) {
    if (event.button !== 0) return;
    if (event.target.closest("[data-graph-node]")) return;

    event.preventDefault();

    setDrag({
      x: event.clientX,
      y: event.clientY,
      offsetX: offset.x,
      offsetY: offset.y,
    });
  }

  function movePan(event) {
    if (!drag) return;

    setOffset({
      x: drag.offsetX + event.clientX - drag.x,
      y: drag.offsetY + event.clientY - drag.y,
    });
  }

  function stopPan() {
    setDrag(null);
  }

  function handleWheel(event) {
    if (!event.ctrlKey && !event.metaKey) return;

    event.preventDefault();

    setZoom((current) =>
      Math.max(
        0.4,
        Math.min(2.5, current + (event.deltaY < 0 ? 0.08 : -0.08))
      )
    );
  }

  function selectNode(node) {
    if (node._group) {
      setExpanded((current) => ({
        ...current,
        [node._group]: true,
      }));
      return;
    }

    setSelectedId(node.id);
  }

  const totalNodes = summary.total_nodes ?? nodes.length;
  const totalEdges = summary.total_edges ?? edges.length;
  const validation = graph?.validation;

  return (
    <section
      ref={containerRef}
      className={`impact-graph rounded-2xl border p-4 shadow-sm sm:p-6 ${
        fullscreen ? "h-screen overflow-auto" : ""
      }`}
    >
      <style>{`
        .impact-graph {
          --ig-surface: #ffffff;
          --ig-panel: #f8fafc;
          --ig-panel-hover: #eef3f8;
          --ig-canvas: #f5f8fc;
          --ig-border: #d8e1eb;
          --ig-heading: #172033;
          --ig-text: #334155;
          --ig-muted: #64748b;
          --ig-code-bg: #edf2f7;
          --ig-code-text: #263548;
          --ig-edge: #8495a9;
          background: var(--ig-surface);
          border-color: var(--ig-border);
          color: var(--ig-text);
          color-scheme: light;
        }

        .impact-graph :is(button, select):focus-visible {
          outline: 2px solid #0ea5e9;
          outline-offset: 3px;
        }

        .impact-graph .graph-panel {
          background: var(--ig-panel);
          border-color: var(--ig-border);
        }

        .impact-graph .graph-heading {
          color: var(--ig-heading);
        }

        .impact-graph .graph-detail {
          color: var(--ig-text);
        }

        .impact-graph .graph-muted {
          color: var(--ig-muted);
        }

        .impact-graph .graph-code {
          background: var(--ig-code-bg);
          color: var(--ig-code-text);
        }

        .impact-graph .graph-divider {
          border-color: var(--ig-border);
        }

        .impact-graph .graph-control {
          background: var(--ig-panel);
          color: var(--ig-heading);
          border-color: var(--ig-border);
        }

        .impact-graph .graph-control:hover {
          background: var(--ig-panel-hover);
        }

        .impact-graph .graph-explorer-toggle {
          background: var(--ig-surface);
          color: var(--ig-heading);
          border: 1px solid var(--ig-border);
        }

        .impact-graph .graph-validation {
          background: #eaf6ff;
          border-color: #7dd3fc;
          color: #164e75;
        }

        .impact-graph .graph-validation-title,
        .impact-graph .graph-validation-copy {
          color: #164e75;
        }

        .impact-graph .graph-validation-status {
          background: #dbeafe;
          color: #1e40af;
        }

        .impact-graph .graph-validation.is-warning {
          background: #fff7e8;
          border-color: #f5bd58;
          color: #854d0e;
        }

        .impact-graph .graph-validation.is-warning .graph-validation-title,
        .impact-graph .graph-validation.is-warning .graph-validation-copy {
          color: #854d0e;
        }

        .impact-graph .graph-validation.is-warning .graph-validation-status {
          background: #ffedd5;
          color: #9a3412;
        }

        .impact-graph .graph-node-rect {
          stroke-width: 1.5;
        }

        .impact-graph .graph-node-label {
          font-weight: 700;
        }

        .impact-graph select {
          background-color: var(--ig-surface);
          color: var(--ig-heading);
          border-color: var(--ig-border);
        }

        .impact-graph svg text {
          pointer-events: none;
        }

        /*
         * Dark mode follows the workspace theme. These selectors support
         * the common html/body .dark and data-theme implementations.
         */
        :is(html.dark, body.dark, .dark, html[data-theme="dark"], body[data-theme="dark"], [data-theme="dark"]) .impact-graph {
          --ig-surface: #182334;
          --ig-panel: #202f43;
          --ig-panel-hover: #2b3d54;
          --ig-canvas: #142033;
          --ig-border: #43566f;
          --ig-heading: #f8fafc;
          --ig-text: #e2e8f0;
          --ig-muted: #bdcadd;
          --ig-code-bg: #111c2c;
          --ig-code-text: #e2e8f0;
          --ig-edge: #9aacc2;
          background: var(--ig-surface);
          border-color: var(--ig-border);
          color: var(--ig-text);
          color-scheme: dark;
        }

        :is(html.dark, body.dark, .dark, html[data-theme="dark"], body[data-theme="dark"], [data-theme="dark"]) .impact-graph .graph-validation {
          background: #17344a;
          border-color: #38bdf8;
          color: #e0f2fe;
        }

        :is(html.dark, body.dark, .dark, html[data-theme="dark"], body[data-theme="dark"], [data-theme="dark"]) .impact-graph .graph-validation-title,
        :is(html.dark, body.dark, .dark, html[data-theme="dark"], body[data-theme="dark"], [data-theme="dark"]) .impact-graph .graph-validation-copy {
          color: #e0f2fe;
        }

        :is(html.dark, body.dark, .dark, html[data-theme="dark"], body[data-theme="dark"], [data-theme="dark"]) .impact-graph .graph-validation-status {
          background: #164e63;
          color: #e0f2fe;
        }

        :is(html.dark, body.dark, .dark, html[data-theme="dark"], body[data-theme="dark"], [data-theme="dark"]) .impact-graph .graph-validation.is-warning {
          background: #422f1c;
          border-color: #f59e0b;
          color: #ffedd5;
        }

        :is(html.dark, body.dark, .dark, html[data-theme="dark"], body[data-theme="dark"], [data-theme="dark"]) .impact-graph .graph-validation.is-warning .graph-validation-title,
        :is(html.dark, body.dark, .dark, html[data-theme="dark"], body[data-theme="dark"], [data-theme="dark"]) .impact-graph .graph-validation.is-warning .graph-validation-copy {
          color: #ffedd5;
        }

        :is(html.dark, body.dark, .dark, html[data-theme="dark"], body[data-theme="dark"], [data-theme="dark"]) .impact-graph .graph-validation.is-warning .graph-validation-status {
          background: #78350f;
          color: #ffedd5;
        }

        :is(html.dark, body.dark, .dark, html[data-theme="dark"], body[data-theme="dark"], [data-theme="dark"]) .impact-graph .graph-node-rect {
          fill: #263a52 !important;
          stroke: #8bcdf5 !important;
        }

        :is(html.dark, body.dark, .dark, html[data-theme="dark"], body[data-theme="dark"], [data-theme="dark"]) .impact-graph .graph-node-label {
          fill: #f8fafc !important;
        }

        :is(html.dark, body.dark, .dark, html[data-theme="dark"], body[data-theme="dark"], [data-theme="dark"]) .impact-graph .graph-control {
          background: var(--ig-panel);
          color: var(--ig-heading);
          border-color: var(--ig-border);
        }

        :is(html.dark, body.dark, .dark, html[data-theme="dark"], body[data-theme="dark"], [data-theme="dark"]) .impact-graph .graph-explorer-toggle {
          background: var(--ig-panel);
          color: var(--ig-heading);
          border-color: var(--ig-border);
        }

        :is(html.dark, body.dark, .dark, html[data-theme="dark"], body[data-theme="dark"], [data-theme="dark"]) .impact-graph .graph-code {
          background: var(--ig-code-bg);
          color: var(--ig-code-text);
        }
      `}</style>

      {/* HEADER */}
      <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-start">
        <div>
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-teal-700 dark:text-teal-300">
            <Network size={16} />
            Repository relationship map
          </div>

          <h2 className="graph-heading mt-2 text-xl font-bold sm:text-2xl">
            Documentation Impact Graph
          </h2>

          <p className="graph-muted mt-2 max-w-3xl text-sm leading-6">
            Trace changes from affected code components through dependencies
            to the documentation sections they influence. Inspect every
            relationship and its supporting evidence.
          </p>
        </div>
      </div>

      {/* GRAPH STATISTICS */}
      <div className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-3 xl:grid-cols-5">
        {[
          ["Total nodes", totalNodes, Network],
          ["Relationships", totalEdges, Layers],
          [
            "Changed components",
            summary.changed_components ??
              nodes.filter((node) => node.changed).length,
            Code2,
          ],
          [
            "Documentation sections",
           grouped.docs.length || summary.documentation_sections || 0,
            FileText,
          ],
          [
            "Unresolved edges",
            summary.unresolved_edges ??
              edges.filter((edge) => edge.resolution_status === "unresolved")
                .length,
            AlertTriangle,
          ],
        ].map(([label, value, Icon]) => (
          <div
            key={label}
            className="graph-panel rounded-xl border p-3"
          >
            <div className="flex items-center justify-between gap-2">
              <p className="graph-muted text-[10px] font-semibold uppercase tracking-wide">
                {label}
              </p>
              <Icon size={15} className="text-sky-500" />
            </div>

            <p className="graph-heading mt-2 text-2xl font-bold">
              {value}
            </p>
          </div>
        ))}
      </div>

      {/* VALIDATION */}
      {validation && (
        <div
          className={`graph-validation mt-5 rounded-xl border p-4 ${
            validation.valid === false ? "is-warning" : "is-passed"
          }`}
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="graph-validation-title text-sm font-bold">
              Graph validation
            </p>

            <span className="graph-validation-status inline-flex rounded-full px-2.5 py-1 text-[10px] font-semibold">
              {validation.valid === false ? "Needs attention" : "Passed"}
            </span>
          </div>

          {Array.isArray(validation.errors) &&
            validation.errors.length > 0 && (
              <div className="mt-3">
                <p className="graph-validation-copy text-xs font-bold">
                  Errors
                </p>
                <ul className="graph-validation-copy mt-2 list-disc space-y-1 pl-5 text-xs">
                  {validation.errors.map((item, index) => (
                    <li key={index}>{String(item)}</li>
                  ))}
                </ul>
              </div>
            )}

          {Array.isArray(validation.warnings) &&
            validation.warnings.length > 0 && (
              <div className="mt-3">
                <p className="graph-validation-copy text-xs font-bold">
                  Warnings
                </p>
                <ul className="graph-validation-copy mt-2 list-disc space-y-1 pl-5 text-xs">
                  {validation.warnings.map((item, index) => (
                    <li key={index}>{String(item)}</li>
                  ))}
                </ul>
              </div>
            )}
        </div>
      )}

      {/* FILTER */}
      <div className="mt-5 flex flex-wrap items-center gap-3">
        <label
          htmlFor="impact-filter"
          className="graph-muted text-xs font-semibold"
        >
          Filter graph
        </label>

        <select
          id="impact-filter"
          value={filter}
          onChange={(event) => {
            setFilter(event.target.value);
            setSelectedId(null);
          }}
          aria-label="Choose graph category filter"
          className="relative z-30 min-w-[190px] cursor-pointer appearance-auto rounded-lg border px-3 py-2.5 text-sm font-semibold shadow-sm focus:outline-none focus:ring-2 focus:ring-sky-400"
          onPointerDown={(event) => event.stopPropagation()}
          onClick={(event) => event.stopPropagation()}
        >
          <option value="all">All categories</option>
          <option value="code">Code components</option>
          <option value="dependency">Dependencies</option>
          <option value="docs">Documentation</option>
          <option value="unresolved">Unresolved mappings</option>
        </select>

        <span className="graph-muted ml-auto text-xs">
          {visibleNodes.length} visible nodes · {visibleEdges.length} connections
          · {Math.round(zoom * 100)}%
        </span>
      </div>

      {/* CATEGORY OPTIONS + GRAPH TOOLS */}
      <div className="mt-5 flex flex-col gap-3 2xl:flex-row 2xl:items-stretch">
        <div className="grid min-w-0 flex-1 grid-cols-2 gap-3 sm:grid-cols-4">
          {Object.entries(GROUPS).map(([key, group]) => {
            const count = grouped[key].length;

            return (
              <button
                type="button"
                key={key}
                aria-expanded={Boolean(expanded[key])}
                onClick={() =>
                  setExpanded((current) => ({
                    ...current,
                    [key]: !current[key],
                  }))
                }
                className="graph-control flex min-w-0 items-center justify-between rounded-xl border p-3 text-left transition"
              >
                <span className="min-w-0">
                  <span className="graph-muted block truncate text-xs font-semibold">
                    {group.title}
                  </span>
                  <span className="graph-heading mt-1 block text-xl font-bold">
                    {count}
                  </span>
                  <span className="graph-muted mt-1 block text-[10px]">
                    {expanded[key]
                      ? "Individual nodes visible"
                      : "Grouped view"}
                  </span>
                </span>

                <span className="shrink-0" style={{ color: group.color }}>
                  {expanded[key] ? (
                    <ChevronDown size={20} />
                  ) : (
                    <ChevronRight size={20} />
                  )}
                </span>
              </button>
            );
          })}
        </div>

        <div className="flex shrink-0 items-center justify-end gap-2 2xl:pl-2">
          <button
            type="button"
            title="Zoom in"
            aria-label="Zoom in"
            onClick={() => setZoom((value) => Math.min(2.5, value + 0.15))}
            className="graph-control rounded-lg border p-2"
          >
            <ZoomIn size={17} />
          </button>

          <button
            type="button"
            title="Zoom out"
            aria-label="Zoom out"
            onClick={() => setZoom((value) => Math.max(0.4, value - 0.15))}
            className="graph-control rounded-lg border p-2"
          >
            <ZoomOut size={17} />
          </button>

          <button
            type="button"
            onClick={fitGraph}
            className="graph-control inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-xs font-semibold"
          >
            <LocateFixed size={15} />
            Fit all
          </button>

          <button
            type="button"
            onClick={toggleFullscreen}
            title="Toggle fullscreen"
            aria-label="Toggle fullscreen"
            className="graph-control rounded-lg border p-2"
          >
            {fullscreen ? (
              <Minimize2 size={17} />
            ) : (
              <Maximize2 size={17} />
            )}
          </button>
        </div>
      </div>

      {/* GRAPH AND DETAILS */}
      <div className="mt-4 grid min-w-0 gap-4 2xl:grid-cols-[minmax(0,1fr)_340px]">
        <div
          className="graph-panel min-w-0 overflow-auto rounded-xl border"
          onPointerDown={startPan}
          onPointerMove={movePan}
          onPointerUp={stopPan}
          onPointerLeave={stopPan}
          onWheel={handleWheel}
          style={{
            cursor: drag ? "grabbing" : "grab",
            background: "var(--ig-canvas)",
          }}
        >
          {!nodes.length ? (
            <div className="flex min-h-[350px] flex-col items-center justify-center p-8 text-center">
              <Network size={38} className="graph-muted" />
              <h3 className="graph-heading mt-4 font-bold">
                No graph nodes available
              </h3>
              <p className="graph-muted mt-2 max-w-md text-sm leading-6">
                The backend did not return any graph nodes. Check the graph
                builder and repository analysis results.
              </p>
            </div>
          ) : (
            <svg
              viewBox={`0 0 1310 ${layout.height}`}
              width="100%"
              style={{
                minWidth: "900px",
                minHeight: "430px",
                height: "auto",
                display: "block",
              }}
              role="img"
              aria-label="Interactive documentation impact relationship graph"
            >
              <defs>
                <marker
                  id="impact-arrowhead"
                  markerWidth="8"
                  markerHeight="8"
                  refX="7"
                  refY="3"
                  orient="auto"
                >
                  <path
                    d="M0,0 L0,6 L7,3 z"
                    fill="var(--ig-edge)"
                  />
                </marker>
              </defs>

              <g transform={`translate(${Math.round(offset.x)} ${Math.round(offset.y)}) scale(${zoom})`}>
                {/* COLUMN HEADINGS */}
                {Object.entries(GROUPS)
                  .filter(([key]) => visibleGroups.includes(key))
                  .map(([key, group]) => (
                    <text
                      key={key}
                      x={group.x}
                      y="38"
                      fontSize="13"
                      fontWeight="700"
                      fill={group.color}
                      textAnchor="middle"
                    >
                      {truncate(group.title, 27)}
                    </text>
                  ))}

                {/* RELATIONSHIPS */}
                {visibleEdges.map((edge, index) => {
                  const a = layout.positions.get(edge.source);
                  const b = layout.positions.get(edge.target);

                  if (!a || !b) return null;

                  const startX = a.x + 105;
                  const endX = b.x - 105;
                  const midX = (startX + endX) / 2;

                  return (
                    <g key={`${edge.source}-${edge.target}-${index}`}>
                      <path
                        d={`M ${startX} ${a.y} C ${midX} ${a.y}, ${midX} ${b.y}, ${endX} ${b.y}`}
                        fill="none"
                        stroke={edge.unresolved ? "#dc5965" : "var(--ig-edge)"}
                        strokeWidth={Math.min(4, 1.5 + edge.count * 0.3)}
                        strokeDasharray={edge.unresolved ? "6 4" : "none"}
                        markerEnd="url(#impact-arrowhead)"
                        opacity="0.85"
                      />

                      {edge.count > 1 && (
                        <text
                          x={midX}
                          y={(a.y + b.y) / 2 - 6}
                          textAnchor="middle"
                          fontSize="10"
                          fontWeight="700"
                          fill="var(--ig-muted)"
                        >
                          {edge.count}
                        </text>
                      )}

                      <title>{Array.from(edge.types).join(", ")}</title>
                    </g>
                  );
                })}

                {/* NODES */}
                {visibleNodes.map((node) => {
                  const position = layout.positions.get(String(node.id));
                  if (!position) return null;

                  const groupKey = position.group;
                  const group = GROUPS[groupKey];
                  const isGroup = Boolean(node._group);
                  const isSelected =
                    String(selectedId) === String(node.id);
                  const changed = node.changed === true;
                  const unresolved = isUnresolved(node);

                  const fill = changed
                    ? "#fff0d7"
                    : unresolved
                      ? GROUPS.unresolved.fill
                      : group.fill;

                  const stroke = changed
                    ? "#d18a28"
                    : unresolved
                      ? GROUPS.unresolved.color
                      : group.color;

                  return (
                    <g
                      key={node.id}
                      data-graph-node
                      role="button"
                      tabIndex={0}
                      aria-label={`Select ${labelOf(node)}`}
                      onClick={() => selectNode(node)}
                      onKeyDown={(event) => {
                        if (
                          event.key === "Enter" ||
                          event.key === " "
                        ) {
                          event.preventDefault();
                          selectNode(node);
                        }
                      }}
                      style={{ cursor: "pointer" }}
                    >
                      <rect
                        x={position.x - 108}
                        y={position.y - 22}
                        width="216"
                        height="44"
                        rx="10"
                        className="graph-node-rect"
                        fill={fill}
                        stroke={isSelected ? "#0ea5e9" : stroke}
                        strokeWidth={isSelected ? 3 : 1.5}
                      />

                      <text
                        x={position.x}
                        y={position.y - 2}
                        textAnchor="middle"
                        fontSize="11"
                        fontWeight="700"
                        className="graph-node-label"
                        fill={group.text}
                      >
                        {truncate(
                          isGroup
                            ? `${group.title} (${grouped[groupKey].length})`
                            : labelOf(node),
                          29
                        )}
                      </text>

                      <text
                        x={position.x}
                        y={position.y + 13}
                        textAnchor="middle"
                        fontSize="9"
                        className="graph-node-label"
                        fill={group.text}
                      >
                        {isGroup
                          ? "Click to expand"
                          : changed
                            ? "Changed"
                            : unresolved
                              ? "Unresolved"
                              : pretty(node.type)}
                      </text>

                      <title>
                        {labelOf(node)}
                        {"\n"}
                        {pathOf(node)}
                        {"\n"}
                        {pretty(node.type)}
                      </title>
                    </g>
                  );
                })}
              </g>
            </svg>
          )}

          {/* LEGEND */}
          <div className="graph-divider flex flex-wrap gap-4 border-t px-4 py-3">
            {Object.entries(GROUPS).map(([key, group]) => (
              <span
                key={key}
                className="graph-muted flex items-center gap-2 text-[10px]"
              >
                <span
                  className="h-2.5 w-2.5 rounded-full"
                  style={{ background: group.color }}
                />
                {group.title}
              </span>
            ))}
          </div>
        </div>

        {/* SELECTED NODE DETAILS */}
        <aside
          ref={detailsRef}
          aria-live="polite"
          className="graph-panel min-w-0 rounded-xl border p-4"
        >
          {selected ? (
            <>
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <p className="text-[10px] font-bold uppercase tracking-wider text-sky-700 dark:text-sky-300">
                    Selected node
                  </p>

                  <h3 className="graph-heading mt-2 break-words text-base font-bold">
                    {labelOf(selected)}
                  </h3>
                </div>

                <button
                  type="button"
                  onClick={() => setSelectedId(null)}
                  title="Clear selection"
                  className="graph-control rounded-lg border p-2"
                >
                  <X size={15} />
                </button>
              </div>

              <div className="mt-3 flex flex-wrap gap-2">
                <StatusPill warning={isUnresolved(selected)}>
                  {isUnresolved(selected)
                    ? "Unresolved"
                    : selected.changed
                      ? "Changed"
                      : "Resolved"}
                </StatusPill>
              </div>

              <div className="graph-divider mt-4 space-y-3 border-t pt-4">
                {[
                  ["Node type", pretty(selected.type)],
                  ["Full path", pathOf(selected) || null],
                  ["Qualified name", selected.qualified_name],
                  ["Module", selected.module],
                  ["Section ID", selected.section_id],
                  ["Heading", selected.heading],
                  ["Parent heading", selected.parent_heading],
                  ["Start line", selected.start_line],
                  ["End line", selected.end_line],
                  ["Change type", selected.change_type],
                  ["Impact status", selected.impact_status],
                  ["Resolution status", selected.resolution_status],
                  ["Resolution reason", selected.resolution_reason],
                  ["Reason", selected.reason],
                  ["Details", selected.details],
                  ["Identifiers", selected.identifiers],
                  ["Changed", selected.changed],
                ].map(([label, value]) =>
                  value !== undefined && value !== null ? (
                    <div key={label}>
                      <p className="graph-muted text-[10px] font-bold uppercase tracking-wide">
                        {label}
                      </p>
                      <DetailValue value={value} />
                    </div>
                  ) : null
                )}
              </div>

              {/* CONNECTED RELATIONSHIPS */}
              <div className="graph-divider mt-5 border-t pt-4">
                <div className="flex items-center justify-between gap-2">
                  <h4 className="graph-heading text-sm font-bold">
                    Connected relationships
                  </h4>

                  <span className="graph-muted text-xs">
                    {connectedEdges.length}
                  </span>
                </div>

                {connectedEdges.length ? (
                  <div className="mt-3 space-y-3">
                    {connectedEdges.map((edge, index) => (
                      <div
                        key={edge.id || index}
                        className="graph-panel rounded-lg border p-3"
                      >
                        <p className="graph-heading text-xs font-bold">
                          {pretty(edge.type || "relationship")}
                        </p>

                        <p className="graph-muted mt-2 break-all text-[10px] leading-5">
                          {edge.source} → {edge.target}
                        </p>

                        {edge.resolution_status && (
                          <p className="graph-detail mt-2 text-[10px] font-semibold">
                            Resolution: {pretty(edge.resolution_status)}
                          </p>
                        )}

                        {edge.evidence && (
                          <div className="mt-3">
                            <p className="graph-muted text-[10px] font-bold uppercase">
                              Evidence
                            </p>
                            <DetailValue value={edge.evidence} />
                          </div>
                        )}

                        {edge.documentation_file && (
                          <div className="mt-2">
                            <p className="graph-muted text-[10px] font-bold">
                              Documentation file
                            </p>
                            <DetailValue value={edge.documentation_file} />
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="graph-muted mt-3 text-xs leading-5">
                    No connected relationships were supplied for this node.
                  </p>
                )}
              </div>
            </>
          ) : (
            <div className="flex min-h-[300px] flex-col items-center justify-center text-center">
              <Network size={34} className="graph-muted" />

              <h3 className="graph-heading mt-4 font-bold">
                Node details
              </h3>

              <p className="graph-muted mt-2 max-w-xs text-xs leading-6">
                Select an individual graph node to inspect its metadata,
                full path, relationships and supporting evidence.
              </p>
            </div>
          )}
        </aside>
      </div>

      {/* NODE EXPLORER */}
      <div className="mt-5">
        <h3 className="graph-heading text-sm font-bold">
          Explore graph nodes
        </h3>

        <p className="graph-muted mt-1 text-xs">
          Expand a category to read its components as a text list. The graph
          above stays unchanged.
        </p>

        <div className="mt-3 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          {Object.entries(GROUPS).map(([key, group]) => (
            <div
              key={key}
              className="graph-panel max-h-72 overflow-y-auto rounded-xl border p-3"
            >
              <button
                type="button"
                aria-expanded={Boolean(explorerExpanded[key])}
                onClick={() =>
                  setExplorerExpanded((current) => ({
                    ...current,
                    [key]: !current[key],
                  }))
                }
                className="graph-explorer-toggle sticky top-0 z-20 -mx-1 flex w-[calc(100%+0.5rem)] items-center justify-between rounded-lg px-2 py-3 text-left shadow-sm backdrop-blur"
              >
                <span className="graph-heading text-xs font-bold">
                  {group.title} ({grouped[key].length})
                </span>

                {explorerExpanded[key] ? (
                  <ChevronDown size={16} />
                ) : (
                  <ChevronRight size={16} />
                )}
              </button>

              {explorerExpanded[key] && (
                <div className="mt-2 space-y-1">
                  {grouped[key].map((node) => {
                    const active =
                      String(selectedId) === String(node.id);

                    return (
                      <button
                        type="button"
                        key={node.id}
                        onClick={() => selectNode(node)}
                        className={`w-full rounded-lg border px-2 py-2 text-left transition ${
                          active
                            ? "border-sky-400 bg-sky-50 dark:bg-sky-950"
                            : "border-transparent hover:bg-slate-100 dark:hover:bg-slate-700"
                        }`}
                      >
                        <span className="graph-heading block break-words text-xs font-semibold">
                          {labelOf(node)}
                        </span>

                        <span className="graph-muted mt-1 block break-all text-[10px]">
                          {pathOf(node) || pretty(node.type)}
                        </span>

                        {active && (
                          <span className="mt-1 block text-[10px] font-semibold text-sky-700 dark:text-sky-300">
                            Currently selected
                          </span>
                        )}
                      </button>
                    );
                  })}

                  {grouped[key].length === 0 && (
                    <p className="graph-muted py-2 text-xs">
                      No nodes in this category.
                    </p>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>

      <p className="graph-muted mt-5 text-[10px] leading-5">
        Graph relationships and evidence are taken from the backend response.
        Grouped edges represent multiple underlying relationships. Hold Ctrl
        or Cmd while scrolling to zoom. Drag the graph background to pan.
      </p>
    </section>
  );
}