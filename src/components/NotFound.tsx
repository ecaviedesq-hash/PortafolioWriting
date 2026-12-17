import { useEffect } from "react";
import { Link } from "react-router-dom";

export function NotFound() {
  useEffect(() => {
    document.title = "Section not found · Esteban Caviedes";
  }, []);

  return (
    <div className="not-found">
      <p className="eyebrow">ENG 1001E</p>
      <h1>That section is not in this portfolio.</h1>
      <p>
        <Link to="/">Return to the eight sections</Link>
      </p>
    </div>
  );
}
