# ENG 1001E Final Portfolio

Digital portfolio for Esteban Caviedes, Writing and Rhetoric (ENG 1001E), NRC 4914, Universidad San Francisco de Quito. Instructor: Jennifer Pilpe. December 16, 2026.

The eight sections stay in the required order. “Who Are You Now (as a Writer)?” is last.

1. Cover Page
2. Personal Literacy Narrative (Revised)
3. Literacy in Career Interview (Revised)
4. Student-Choice Essay #1: “Should I?” (Revised)
5. Student-Choice Essay #2: “What’s So Funny?” (Revised)
6. Service-Learning Reflection (Revised)
7. Rhetorical Analysis
8. Reflective Essay: “Who Are You Now (as a Writer)?”

Each section opens the submitted document in the browser. Revisions and prewriting use separate tabs when both were submitted. The original `.docx` and `.pdf` files can be opened or downloaded from the same page. Reading views keep Esteban’s wording as it appears in the Word files, including embedded images.

## Develop

```bash
npm install
npm run dev
```

```bash
npm run verify
npm run build
npm run preview
```

## Deploy

The site is a static Vite build (`dist/`). Hash routing and relative asset paths work on Vercel and on GitHub Pages.

- **Vercel:** import this repository. The framework preset is Vite. Output directory: `dist`.
- **GitHub Pages:** run `npm run build` and publish the `dist` folder. Project sites such as `https://ecaviedesq-hash.github.io/PortafolioWriting/` work without changing `base`.

Original files live in `public/documents/`. Reading views live in `public/reading/`. To regenerate them from the Word files:

```bash
python3 scripts/extract_documents.py "/path/to/Caviedes_Final_Portfolio Final"
```

The extractor copies the twelve originals and checks that every paragraph still appears, in order, in the reading view.
