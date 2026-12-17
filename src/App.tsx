import { Route, Routes } from "react-router-dom";
import { Header } from "./components/Header";
import { HomePage } from "./components/HomePage";
import { NotFound } from "./components/NotFound";
import { SectionPage } from "./components/SectionPage";

export function App() {
  return (
    <>
      <a className="skip" href="#content">
        Skip to content
      </a>
      <Header />
      <main id="content">
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/section/:slug/:docId" element={<SectionPage />} />
          <Route path="/section/:slug" element={<SectionPage />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </main>
    </>
  );
}
