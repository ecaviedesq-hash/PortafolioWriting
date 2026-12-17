import { NavLink, useLocation } from "react-router-dom";
import { sections } from "../lib/portfolio";

export function Header() {
  const { pathname } = useLocation();

  return (
    <header className="site-header">
      <NavLink to="/" end className="wordmark">
        <span className="monogram" aria-hidden="true">
          EC
        </span>
        <span className="wordmark-text">
          <strong>Esteban Caviedes</strong>
          <small>ENG 1001E Final Portfolio</small>
        </span>
      </NavLink>
      <nav aria-label="Sections">
        <ol className="section-jump">
          {sections.map((section) => {
            const active = pathname.startsWith(`/section/${section.slug}`);
            return (
              <li key={section.slug}>
                <NavLink
                  to={`/section/${section.slug}`}
                  aria-label={`${section.number}. ${section.title}`}
                  aria-current={active ? "page" : undefined}
                  title={section.shortTitle}
                  className={active ? "is-active" : undefined}
                >
                  {section.number}
                </NavLink>
              </li>
            );
          })}
        </ol>
      </nav>
    </header>
  );
}
