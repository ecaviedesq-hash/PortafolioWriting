import { readFileSync, existsSync } from "node:fs";
import { resolve } from "node:path";

const root = resolve(import.meta.dirname, "..");
const manifest = JSON.parse(readFileSync(resolve(root, "src/data/manifest.json"), "utf8"));
const plaintext = JSON.parse(readFileSync(resolve(root, "src/data/plaintext.json"), "utf8"));

const expected = [
  "cover-page",
  "personal-literacy-narrative",
  "literacy-in-career-interview",
  "should-i",
  "whats-so-funny",
  "service-learning-reflection",
  "rhetorical-analysis",
  "who-are-you-now",
];

const slugs = manifest.sections.map((section) => section.slug);
if (JSON.stringify(slugs) !== JSON.stringify(expected)) {
  throw new Error(`Section order mismatch:\n${slugs.join("\n")}`);
}
if (manifest.sections.at(-1).title.includes("Who Are You Now") === false) {
  throw new Error("Who Are You Now is not last");
}
if (manifest.sections.map((section) => section.number).join() !== "1,2,3,4,5,6,7,8") {
  throw new Error("Section numbers are not 1 through 8");
}

const files = [];
for (const section of manifest.sections) {
  if (section.documents.length < 1) throw new Error(`${section.slug} has no documents`);
  for (const doc of section.documents) {
    const path = resolve(root, "public", doc.file);
    if (!existsSync(path)) throw new Error(`Missing original file ${doc.file}`);
    files.push(doc.file);
  }
}
if (files.length !== 12) throw new Error(`Expected 12 original files, found ${files.length}`);

const pdfIds = new Set(
  manifest.sections
    .flatMap((section) => section.documents)
    .filter((doc) => doc.kind === "pdf")
    .map((doc) => doc.id),
);

function visibleText(html) {
  return html
    .replace(/<script[\s\S]*?<\/script>/gi, "")
    .replace(/<style[\s\S]*?<\/style>/gi, "")
    .replace(/<[^>]+>/g, "")
    .replace(/&#x([0-9a-fA-F]+);/g, (_, hex) => String.fromCodePoint(parseInt(hex, 16)))
    .replace(/&#([0-9]+);/g, (_, num) => String.fromCodePoint(parseInt(num, 10)))
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'")
    .replace(/&apos;/g, "'")
    .replace(/&nbsp;/g, "\u00a0")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&amp;/g, "&");
}

for (const record of plaintext) {
  if (pdfIds.has(record.id)) continue;
  const reading = resolve(root, "public/reading", `${record.id}.html`);
  if (!existsSync(reading)) throw new Error(`Missing reading view for ${record.id}`);
  const html = readFileSync(reading, "utf8");
  if (html.includes('style="font-family:"')) {
    throw new Error(`${record.id} has a broken font-family attribute`);
  }
  const visible = visibleText(html);
  let cursor = 0;
  for (const paragraph of record.paragraphs) {
    const index = visible.indexOf(paragraph, cursor);
    if (index < 0) {
      throw new Error(`${record.id} is missing paragraph:\n${paragraph.slice(0, 180)}`);
    }
    cursor = index + paragraph.length;
  }
  for (const note of record.footnotes) {
    if (!visible.includes(note)) {
      throw new Error(`${record.id} is missing footer:\n${note.slice(0, 180)}`);
    }
  }
  for (const match of html.matchAll(/src="__ASSET__([^"]+)"/g)) {
    const asset = resolve(root, "public", match[1]);
    if (!existsSync(asset)) throw new Error(`Missing image ${match[1]} referenced by ${record.id}`);
  }
}

const requiredPhrases = [
  ["cover-page", "Final Portfolio"],
  ["cover-page", "Jennifer Pilpe"],
  ["personal-literacy-narrative-revision", "My Writing Experience"],
  ["literacy-in-career-interview-prewriting", "Writing in the WorkPlace"],
  ["should-i-revision", "Experience in Rucu Pichincha"],
  ["whats-so-funny", "What’s So Funny?"],
  ["whats-so-funny", "Class Exercise"],
  ["whats-so-funny-prewriting", "I found this magazine cover funny"],
  ["service-learning-reflection", "Reflection- Service Learning"],
  ["rhetorical-analysis", "The Elements of Reasoning"],
  ["rhetorical-analysis", "The Logic of an Article"],
  ["who-are-you-now-revision", "The Writer I Am Today"],
  ["who-are-you-now-prewriting", "Writhing and Rhetoric 4914"],
];

for (const [id, phrase] of requiredPhrases) {
  const html = readFileSync(resolve(root, "public/reading", `${id}.html`), "utf8");
  if (!visibleText(html).includes(phrase)) {
    throw new Error(`${id} does not contain ${phrase}`);
  }
}

const wsf = readFileSync(resolve(root, "public/reading/whats-so-funny.html"), "utf8");
const pre = readFileSync(resolve(root, "public/reading/whats-so-funny-prewriting.html"), "utf8");
if (!wsf.includes("media/whats-so-funny/image1.png")) throw new Error("Revision image missing");
if (!pre.includes("media/whats-so-funny-prewriting/image1.png")) throw new Error("Prewriting image missing");
if (pre.includes("Class Exercise")) throw new Error("Prewriting should not contain the class exercise");
const analysis = readFileSync(resolve(root, "public/reading/rhetorical-analysis.html"), "utf8");
if (!analysis.includes("image1.jpeg") || !analysis.includes("image2.jpeg")) {
  throw new Error("Rhetorical analysis images missing");
}

console.log(`Verified ${files.length} original files, ${plaintext.length} reading views, order 1–8.`);
