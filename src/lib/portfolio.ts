import manifestJson from "../data/manifest.json";
import type { Manifest, PortfolioDocument, PortfolioSection } from "../types";

export const manifest = manifestJson as unknown as Manifest;
export const sections: PortfolioSection[] = manifest.sections;

export function asset(path: string): string {
  return `${import.meta.env.BASE_URL}${path.replace(/^\//, "")}`;
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function sectionBySlug(slug: string | undefined): PortfolioSection | undefined {
  return sections.find((section) => section.slug === slug);
}

export function documentInSection(
  section: PortfolioSection,
  docId: string | undefined,
): PortfolioDocument {
  return section.documents.find((doc) => doc.id === docId) ?? section.documents[0];
}

export function neighbor(section: PortfolioSection, direction: -1 | 1): PortfolioSection | undefined {
  const index = sections.findIndex((item) => item.slug === section.slug);
  return sections[index + direction];
}
