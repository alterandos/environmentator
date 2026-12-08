/**
 * Client-side renderer for a published Vega-Lite spec. The spec already carries the house theme
 * (embedded by the Python pipeline), so this component adds no styling of its own.
 */
import { useEffect, useRef } from "react";
import embed from "vega-embed";

interface Props {
  spec: object;
  label: string;
}

export default function VegaChart({ spec, label }: Props) {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!ref.current) return;
    // On the site the chart fills its container; the static (Substack) export keeps fixed width.
    const responsive = {
      ...spec,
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
  }, [spec]);

  return <div ref={ref} role="img" aria-label={label} className="vega-chart" />;
}
