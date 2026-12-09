/**
 * The ONLY module that reads ../published (the Python pipeline's output).
 * Components ask this module for charts, datasets and key figures by reference — never import
 * from ../published directly.
 *
 * References are "<investigation-slug>/<id>", e.g. "global-temperature/since-1998".
 */
import type { Manifest } from "./contract/manifest.generated";

type Glob<T> = Record<string, T>;

const manifests = import.meta.glob<Manifest>("../../../published/*/manifest.json", {
  eager: true,
  import: "default",
});
const specs = import.meta.glob<object>("../../../published/*/charts/*.vl.json", {
  eager: true,
  import: "default",
});
const assetUrls: Glob<string> = import.meta.glob(
  ["../../../published/*/charts/*.{png,svg}", "../../../published/*/data/*.csv"],
  { eager: true, query: "?url", import: "default" },
);
const csvText: Glob<string> = import.meta.glob("../../../published/*/data/*.csv", {
  eager: true,
  query: "?raw",
  import: "default",
});

const fileKey = (slug: string, file: string) => `../../../published/${slug}/${file}`;

function required<T>(value: T | undefined, what: string): T {
  if (value === undefined) {
    throw new Error(`Not found in published/: ${what}. Did you run \`uv run enviro run\`?`);
  }
  return value;
}

function parseRef(ref: string): [slug: string, id: string] {
  const [slug, id, ...rest] = ref.split("/");
  if (!slug || !id || rest.length > 0) throw new Error(`Bad reference "${ref}"; want "slug/id"`);
  return [slug, id];
}

export function getManifest(slug: string): Manifest {
  return required(manifests[fileKey(slug, "manifest.json")], `manifest for "${slug}"`);
}

/**
 * A figure: one chart, or every chart in a view group (alternative views shown as tabs).
 * `ref` is "slug/chart-id" or "slug/group-id".
 */
export function getFigure(ref: string) {
  const [slug, id] = parseRef(ref);
  const manifest = getManifest(slug);
  const charts = manifest.charts.filter((c) => c.group === id || c.id === id);
  const first = required(charts[0], `chart or chart group ${ref}`);
  const sourceIds = new Set(charts.flatMap((c) => c.source_ids));
  const datasetIds = [...new Set(charts.flatMap((c) => c.dataset_ids))];
  return {
    id,
    title: first.title,
    views: charts.map((chart) => ({
      id: chart.id,
      label: chart.view_label ?? chart.title,
      subtitle: chart.subtitle,
      altText: chart.alt_text,
      zoomable: chart.zoomable,
      spec: required(specs[fileKey(slug, chart.spec)], `spec ${chart.spec}`),
      pngUrl: required(assetUrls[fileKey(slug, chart.png)], `png ${chart.png}`),
    })),
    sources: manifest.sources.filter((s) => sourceIds.has(s.id)),
    datasets: datasetIds.map((d) => getDataset(`${slug}/${d}`)),
  };
}

export function getDataset(ref: string) {
  const [slug, id] = parseRef(ref);
  const dataset = required(
    getManifest(slug).datasets.find((d) => d.id === id),
    `dataset ${ref}`,
  );
  return {
    dataset,
    csvUrl: required(assetUrls[fileKey(slug, dataset.file)], `csv ${dataset.file}`),
    csvText: required(csvText[fileKey(slug, dataset.file)], `csv ${dataset.file}`),
  };
}

export function getKeyFigure(ref: string) {
  const [slug, id] = parseRef(ref);
  return required(
    getManifest(slug).key_figures.find((f) => f.id === id),
    `key figure ${ref}`,
  );
}
