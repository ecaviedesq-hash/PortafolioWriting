import { Link } from "react-router-dom";
import type { PortfolioSection } from "../types";

export function Pager({
  current,
  previous,
  next,
}: {
  current: PortfolioSection;
  previous?: PortfolioSection;
  next?: PortfolioSection;
}) {
  return (
    <nav className="pager" aria-label="Previous and next sections">
      {previous ? (
        <Link className="pager-link prev" to={`/section/${previous.slug}`}>
          <span>Previous</span>
          <strong>
            {String(previous.number).padStart(2, "0")} {previous.shortTitle}
          </strong>
        </Link>
      ) : (
        <span className="pager-link is-empty" />
      )}
      <span className="pager-count" title="Arrow keys move between sections">
        {current.number} / 8
      </span>
      {next ? (
        <Link className="pager-link next" to={`/section/${next.slug}`}>
          <span>Next</span>
          <strong>
            {String(next.number).padStart(2, "0")} {next.shortTitle}
          </strong>
        </Link>
      ) : (
        <Link className="pager-link next" to="/">
          <span>Close</span>
          <strong>All sections</strong>
        </Link>
      )}
    </nav>
  );
}
