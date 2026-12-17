export type DocumentKind = "docx" | "pdf";
export type DocumentVariant = "cover" | "essay" | "worksheet" | "pdf";

export type PortfolioDocument = {
  id: string;
  label: string;
  originalName: string;
  file: string;
  kind: DocumentKind;
  bytes: number;
  sha256: string;
  reading: string | null;
  pages: number | null;
  variant: DocumentVariant;
};

export type PortfolioSection = {
  number: number;
  slug: string;
  title: string;
  shortTitle: string;
  submit: string;
  documents: PortfolioDocument[];
};

export type Manifest = {
  student: string;
  course: string;
  section: string;
  institution: string;
  instructor: string;
  date: string;
  sections: PortfolioSection[];
};
