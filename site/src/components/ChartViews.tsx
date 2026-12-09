/**
 * One figure with one or more views (e.g. "800,000 years" / "Last 2,000 years"). Shows tabs
 * when there is more than one view, the active view's subtitle, and, if zoomable, a reset
 * button and zoom hint.
 */
import { useState } from "react";
import VegaChart from "./VegaChart";

export interface View {
  id: string;
  label: string;
  subtitle: string | null;
  altText: string;
  zoomable: boolean;
  spec: object;
}

export default function ChartViews({ views, figureId }: { views: View[]; figureId: string }) {
  const [active, setActive] = useState(0);
  const [resets, setResets] = useState(0); // bumping this remounts the chart at its original view
  const view = views[active] ?? views[0];
  if (!view) return null;

  return (
    <div className="chart-views">
      {views.length > 1 && (
        <div className="chart-views__tabs" role="tablist" aria-label="Chart view">
          {views.map((v, i) => (
            <button
              key={v.id}
              type="button"
              role="tab"
              id={`${figureId}-tab-${v.id}`}
              aria-selected={i === active}
              aria-controls={`${figureId}-panel`}
              className="chart-views__tab"
              onClick={() => setActive(i)}
            >
              {v.label}
            </button>
          ))}
        </div>
      )}
      <div
        id={`${figureId}-panel`}
        role={views.length > 1 ? "tabpanel" : undefined}
        aria-labelledby={views.length > 1 ? `${figureId}-tab-${view.id}` : undefined}
      >
        {view.subtitle && <p className="figure__subtitle">{view.subtitle}</p>}
        <VegaChart
          key={`${view.id}-${String(resets)}`}
          spec={view.spec}
          label={view.altText}
          zoomable={view.zoomable}
        />
        {view.zoomable && (
          <div className="chart-views__controls">
            <button
              type="button"
              className="chart-views__reset"
              onClick={() => setResets((n) => n + 1)}
            >
              Reset view
            </button>
            <p className="chart-views__hint">Scroll or pinch to zoom, drag to pan.</p>
          </div>
        )}
      </div>
    </div>
  );
}
