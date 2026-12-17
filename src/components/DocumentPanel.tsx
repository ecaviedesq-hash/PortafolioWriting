import { useEffect, useState } from "react";
import { asset, formatBytes } from "../lib/portfolio";
import type { PortfolioDocument } from "../types";

function useReading(path: string | null) {
  const [html, setHtml] = useState<string | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    if (!path) {
      setHtml(null);
      setError(false);
      return;
    }
    let cancelled = false;
    setHtml(null);
    setError(false);
    fetch(asset(path))
      .then((response) => {
        if (!response.ok) throw new Error(String(response.status));
        return response.text();
      })
      .then((text) => {
        if (!cancelled) setHtml(text.replaceAll("__ASSET__", import.meta.env.BASE_URL));
      })
      .catch(() => {
        if (!cancelled) setError(true);
      });
    return () => {
      cancelled = true;
    };
  }, [path]);

  return { html, error };
}

export function DocumentPanel({ doc }: { doc: PortfolioDocument }) {
  const { html, error } = useReading(doc.reading);
  const fileHref = asset(doc.file);
  const kindLabel = doc.kind === "pdf" ? "PDF" : "DOCX";
  const pageLabel = doc.pages ? ` · ${doc.pages} ${doc.pages === 1 ? "page" : "pages"}` : "";

  return (
    <div id="document-panel" className="document-panel">
      <div className="file-bar">
        <p className="file-name">
          <span>{doc.label}</span>
          <span className="file-original">{doc.originalName}</span>
          <span className="file-size">
            {kindLabel}
            {pageLabel} · {formatBytes(doc.bytes)}
          </span>
        </p>
        <div className="file-actions">
          <a className="primary" href={fileHref} target="_blank" rel="noopener">
            Open {kindLabel}
          </a>
          <a className="secondary" href={fileHref} download={doc.originalName}>
            Download
          </a>
        </div>
      </div>

      {doc.kind === "pdf" ? (
        <div className="pdf-view">
          <p className="reading-note">
            Prewriting PDF, shown in the viewer. If it does not appear, use Open PDF.
          </p>
          <iframe title={`${doc.originalName} preview`} src={fileHref} />
        </div>
      ) : (
        <>
          <p className="reading-note">Reading view of the submitted file.</p>
          <div
            className={`doc-sheet variant-${doc.variant}`}
            aria-busy={html === null && !error}
            aria-live="polite"
          >
            {error ? (
              <p className="doc-status">
                The reading view could not be loaded. Open the original file above.
              </p>
            ) : null}
            {html === null && !error ? <p className="doc-status">Opening the document…</p> : null}
            {html ? <div dangerouslySetInnerHTML={{ __html: html }} /> : null}
          </div>
        </>
      )}
    </div>
  );
}
