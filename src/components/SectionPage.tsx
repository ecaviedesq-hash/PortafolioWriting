import { useEffect, useRef } from "react";
import { Link, Navigate, useNavigate, useParams } from "react-router-dom";
import { documentInSection, neighbor, sectionBySlug, sections } from "../lib/portfolio";
import { DocumentPanel } from "./DocumentPanel";
import { NotFound } from "./NotFound";
import { Pager } from "./Pager";

export function SectionPage() {
  const { slug, docId } = useParams();
  const navigate = useNavigate();
  const section = sectionBySlug(slug);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const seenKey = useRef<string | null>(null);

  useEffect(() => {
    if (!section) return;
    document.title = `${section.number}. ${section.title} · Esteban Caviedes`;
    const key = `${slug ?? ""}|${docId ?? ""}`;
    const previous = seenKey.current;
    seenKey.current = key;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const behavior: ScrollBehavior = reduce ? "auto" : "smooth";
    const previousSlug = previous?.split("|")[0];
    if (previous === null || previousSlug !== slug) {
      window.scrollTo({ top: 0, behavior: previous === null ? "auto" : behavior });
      headingRef.current?.focus();
      return;
    }
    if (previous !== key) {
      document.getElementById("document-panel")?.scrollIntoView({ behavior, block: "start" });
    }
  }, [section, slug, docId]);

  useEffect(() => {
    if (!section) return;
    const prev = neighbor(section, -1);
    const next = neighbor(section, 1);
    function onKey(event: KeyboardEvent) {
      if (event.altKey || event.metaKey || event.ctrlKey) return;
      if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
      const target = event.target;
      if (target instanceof HTMLElement) {
        const tag = target.tagName;
        if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || target.isContentEditable) {
          return;
        }
      }
      const destination = event.key === "ArrowLeft" ? prev : next;
      if (!destination) return;
      event.preventDefault();
      navigate(`/section/${destination.slug}`);
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [navigate, section]);

  if (!section) return <NotFound />;

  const doc = documentInSection(section, docId);
  if (docId && doc.id !== docId) {
    return <Navigate to={`/section/${section.slug}/${doc.id}`} replace />;
  }

  const previous = neighbor(section, -1);
  const next = neighbor(section, 1);

  return (
    <article className="section-page">
      <p className="section-kicker">
        Section {String(section.number).padStart(2, "0")} of {String(sections.length).padStart(2, "0")}
      </p>
      <h1 id="section-title" tabIndex={-1} ref={headingRef}>
        {section.title}
      </h1>
      <p className="section-submit">{section.submit}</p>
      <p className="section-back">
        {previous ? (
          <Link to={`/section/${previous.slug}`}>← {previous.shortTitle}</Link>
        ) : (
          <span />
        )}
        <Link to="/">All sections</Link>
        {next ? <Link to={`/section/${next.slug}`}>{next.shortTitle} →</Link> : null}
      </p>

      {section.documents.length > 1 ? (
        <div className="tabs" role="tablist" aria-label="Documents in this section">
          {section.documents.map((item) => {
            const selected = item.id === doc.id;
            return (
              <Link
                key={item.id}
                role="tab"
                aria-selected={selected}
                to={`/section/${section.slug}/${item.id}`}
              >
                {item.label}
              </Link>
            );
          })}
        </div>
      ) : null}

      <DocumentPanel doc={doc} />
      <Pager current={section} previous={previous} next={next} />
    </article>
  );
}
