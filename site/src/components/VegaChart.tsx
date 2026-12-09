/**
 * Client-side renderer for a published Vega-Lite spec. The spec already carries the house theme
 * (embedded by the Python pipeline), so this component adds no styling of its own.
 */
import { useEffect, useRef } from "react";
import embed from "vega-embed";

interface Props {
  spec: object;
  label: string;
  zoomable?: boolean;
}

type Spec = Record<string, unknown> & { layer?: Spec[]; params?: unknown[] };

/** Scroll-to-zoom and drag-to-pan on the x-axis, on the first data layer (one view only). */
function withZoom(spec: Spec): Spec {
  const copy = structuredClone(spec);
  let node = copy;
  while (node.layer?.[0]) node = node.layer[0];
  node.params = [
    ...(node.params ?? []),
    { name: "zoom_x", select: { type: "interval", encodings: ["x"] }, bind: "scales" },
  ];
  return copy;
}

export default function VegaChart({ spec, label, zoomable = false }: Props) {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!ref.current) return;
    const base = zoomable ? withZoom(spec as Spec) : (spec as Spec);
    // On the site the chart fills its container; the static (Substack) export keeps fixed width.
    const responsive = {
      ...base,
      width: "container",
      autosize: { type: "fit-x", contains: "padding" },
    };
    const result = embed(ref.current, responsive as Parameters<typeof embed>[1], {
      actions: false,
      renderer: "svg",
    });
    return () => {
      void result.then((r) => r.finalize());
    };
  }, [spec, zoomable]);

  return <div ref={ref} role="img" aria-label={label} className="vega-chart" />;
}
