import { useEffect } from "react";
import { Link } from "react-router-dom";
import { asset, formatBytes, manifest, sections } from "../lib/portfolio";

export function HomePage() {
  useEffect(() => {
    document.title = "Esteban Caviedes · ENG 1001E Final Portfolio";
  }, []);

  const files = sections.flatMap((section) =>
    section.documents.map((doc) => ({ section, doc })),
  );

  return (
    <div className="home">
      <section className="hero" aria-labelledby="portfolio-title">
        <p className="eyebrow">{manifest.institution}</p>
        <h1 id="portfolio-title">
          <span className="hero-display">Final Portfolio</span>
          <span className="hero-name">{manifest.student}</span>
        </h1>
        <p className="hero-course">{manifest.course}</p>
        <dl className="hero-meta">
          <div>
            <dt>Section</dt>
            <dd>{manifest.section}</dd>
          </div>
          <div>
            <dt>Instructor</dt>
            <dd>{manifest.instructor}</dd>
          </div>
          <div>
            <dt>Date</dt>
            <dd>{manifest.date}</dd>
          </div>
        </dl>
        <p className="lede">
          Eight sections, in the order required for the final portfolio. The
          reflective essay “Who Are You Now (as a Writer)?” is last. Open a
          section to read the submitted writing, move between a revision and its
          prewriting when both files are included, and open or download the
          original Word or PDF file.
        </p>
      </section>

      <section className="contents" id="contents" aria-labelledby="contents-title">
        <div className="section-heading">
          <h2 id="contents-title">Contents</h2>
          <p>Select a section to open its documents.</p>
        </div>
        <ol>
          {sections.map((section) => (
            <li key={section.slug}>
              <Link to={`/section/${section.slug}`}>
                <span className="contents-number">
                  {String(section.number).padStart(2, "0")}
                </span>
                <span className="contents-copy">
                  <span className="contents-title">{section.title}</span>
                  <span className="contents-submit">{section.submit}</span>
                </span>
                <span className="contents-go">
                  {section.documents.length === 1
                    ? "1 file"
                    : `${section.documents.length} files`}
                  <span aria-hidden="true"> →</span>
                </span>
              </Link>
            </li>
          ))}
        </ol>
      </section>

      <section className="file-index" aria-labelledby="files-title">
        <div className="section-heading">
          <h2 id="files-title">Original files</h2>
          <p>All twelve submitted documents, in portfolio order.</p>
        </div>
        <ul>
          {files.map(({ section, doc }) => (
            <li key={doc.id}>
              <span className="file-index-number">{section.number}</span>
              <span className="file-index-copy">
                <span className="file-index-label">
                  {section.shortTitle}
                  <span> · {doc.label}</span>
                </span>
                <span className="file-index-name">{doc.originalName}</span>
              </span>
              <span className="file-index-meta">
                {doc.kind.toUpperCase()}
                {doc.pages ? ` · ${doc.pages} pages` : ""} · {formatBytes(doc.bytes)}
              </span>
              <span className="file-index-actions">
                <Link to={`/section/${section.slug}/${doc.id}`}>Read</Link>
                <a href={asset(doc.file)} target="_blank" rel="noopener">
                  Open
                </a>
              </span>
            </li>
          ))}
        </ul>
      </section>

      <footer className="colophon">
        <p>
          {manifest.student} · {manifest.course} · {manifest.section}
        </p>
        <p>
          {manifest.institution} · {manifest.instructor} · {manifest.date}
        </p>
      </footer>
    </div>
  );
}
