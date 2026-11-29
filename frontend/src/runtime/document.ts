import JSZip from "jszip";

const W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main";
const M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math";
const MC_NS = "http://schemas.openxmlformats.org/markup-compatibility/2006";
const R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships";
const PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships";
const XML_NS = "http://www.w3.org/XML/1998/namespace";
const DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document";
const TWIPS_PER_MM = 1440 / 25.4;

const PARAGRAPH_PROPERTY_ORDER = [
  "pStyle", "keepNext", "keepLines", "pageBreakBefore", "framePr", "widowControl",
  "numPr", "suppressLineNumbers", "pBdr", "shd", "tabs", "suppressAutoHyphens",
  "kinsoku", "wordWrap", "overflowPunct", "topLinePunct", "autoSpaceDE", "autoSpaceDN",
  "bidi", "adjustRightInd", "snapToGrid", "spacing", "ind", "contextualSpacing",
  "mirrorIndents", "suppressOverlap", "jc", "textDirection", "textAlignment",
  "textboxTightWrap", "outlineLvl", "divId", "cnfStyle", "rPr", "sectPr", "pPrChange",
];

const RUN_PROPERTY_ORDER = [
  "rStyle", "rFonts", "b", "bCs", "i", "iCs", "caps", "smallCaps", "strike",
  "dstrike", "outline", "shadow", "emboss", "imprint", "noProof", "snapToGrid",
  "vanish", "webHidden", "color", "spacing", "w", "kern", "position", "sz", "szCs",
  "highlight", "u", "effect", "bdr", "shd", "fitText", "vertAlign", "rtl", "cs",
  "em", "lang", "eastAsianLayout", "specVanish", "oMath",
];

const SECTION_PROPERTY_ORDER = [
  "headerReference", "footerReference", "footnotePr", "endnotePr", "type", "pgSz",
  "pgMar", "paperSrc", "pgBorders", "lnNumType", "pgNumType", "cols", "formProt",
  "vAlign", "noEndnote", "titlePg", "textDirection", "bidi", "rtlGutter", "docGrid",
  "printerSettings", "sectPrChange",
];

export type DocxAlignment = "left" | "center" | "right" | "justify";

export interface DocxPageMargins {
  topMm?: number;
  rightMm?: number;
  bottomMm?: number;
  leftMm?: number;
  headerMm?: number;
  footerMm?: number;
  gutterMm?: number;
}

export interface DocxFormatRules {
  scope: "body" | "headings" | "all";
  eastAsiaFont?: string;
  latinFont?: string;
  fontSizePt?: number;
  bold?: boolean;
  alignment?: DocxAlignment;
  lineSpacing?: number;
  beforeSpacingPt?: number;
  afterSpacingPt?: number;
  firstLineIndentChars?: number;
  pageMargins?: DocxPageMargins;
}

export interface DocxParagraphInfo {
  index: number;
  text: string;
  headingLevel: number | null;
  kind: "heading" | "body";
  inTable: boolean;
  hasPageBreak: boolean;
  complexObjects: string[];
}

export interface DocxPageSection {
  index: number;
  size: string | null;
  orientation: "portrait" | "landscape" | null;
  widthMm: number | null;
  heightMm: number | null;
  margins: {
    topMm: number | null;
    rightMm: number | null;
    bottomMm: number | null;
    leftMm: number | null;
    headerMm: number | null;
    footerMm: number | null;
    gutterMm: number | null;
  };
}

export interface DocxHeaderFooterReference {
  type: string;
  relationshipId: string;
  file: string | null;
}

export interface DocxInspection {
  fileName: string;
  fileSize: number;
  paragraphCount: number;
  headingCount: number;
  bodyParagraphCount: number;
  tableParagraphCount: number;
  imageCount: number;
  tableCount: number;
  hasBodyText: boolean;
  hasTables: boolean;
  paragraphs: DocxParagraphInfo[];
  sections: DocxPageSection[];
  page: DocxPageSection | null;
  headers: DocxHeaderFooterReference[];
  footers: DocxHeaderFooterReference[];
  warnings: string[];
}

export interface DocxSkippedParagraph {
  paragraphIndex: number;
  textPreview: string;
  reason: string;
  objects: string[];
}

export interface DocxVerification {
  textPreserved: boolean;
  imagesBefore: number;
  imagesAfter: number;
  imagesPreserved: boolean;
  tablesBefore: number;
  tablesAfter: number;
  tablesPreserved: boolean;
  packageEntriesPreserved: boolean;
  mediaAndRelationshipsPreserved: boolean;
  passed: boolean;
}

export interface DocxFormatReport {
  modifiedCount: number;
  pageSectionsModified: number;
  skipped: DocxSkippedParagraph[];
  warnings: string[];
  verification: DocxVerification;
}

export interface DocxFormatResult {
  blob: Blob;
  fileName: string;
  report: DocxFormatReport;
}

export interface DocxTable {
  index: number;
  rows: string[][];
  rowCount: number;
  columnCount: number;
}

export interface ThreeLineTableConfig {
  topBorderPt?: number;
  headerBorderPt?: number;
  bottomBorderPt?: number;
  fontEastAsia?: string;
  fontLatin?: string;
  fontSizePt?: number;
  headerBold?: boolean;
  alignment?: DocxAlignment;
  cellMarginPt?: number;
}

const UNSAFE_OBJECT_LABELS: Record<string, string> = {
  object: "嵌入对象",
  pict: "旧式图片/图形对象",
  oMath: "Office 数学公式",
  fldSimple: "复杂域",
  instrText: "域指令",
  fldChar: "域标记",
  altChunk: "外部内容块",
  AlternateContent: "备用内容块",
  sdt: "内容控件",
  txbxContent: "文本框内容",
};

function localName(element: Element): string {
  return element.localName || element.nodeName.replace(/^.*:/, "");
}

function namespaceOf(element: Element): string {
  return element.namespaceURI || "";
}

function isWordElement(element: Element, name: string): boolean {
  return localName(element) === name && namespaceOf(element) === W_NS;
}

function descendants(root: Element, name: string): Element[] {
  return Array.from(root.getElementsByTagNameNS(W_NS, name));
}

function directChildren(root: Element, name: string): Element[] {
  return Array.from(root.children).filter((child) => isWordElement(child, name));
}

function directChild(root: Element, name: string): Element | undefined {
  return directChildren(root, name)[0];
}

function parseXml(xml: string, label: string): Document {
  const document = new DOMParser().parseFromString(xml, "application/xml");
  if (document.getElementsByTagName("parsererror").length) {
    throw new Error(`${label} 不是有效的 XML，文件可能已损坏或经过特殊加密。`);
  }
  return document;
}

function getWAttribute(element: Element, name: string): string | null {
  return element.getAttributeNS(W_NS, name) ?? element.getAttribute(`w:${name}`);
}

function setWAttribute(element: Element, name: string, value: string | number): void {
  element.setAttributeNS(W_NS, `w:${name}`, String(value));
}

function createWElement(document: Document, name: string): Element {
  return document.createElementNS(W_NS, `w:${name}`);
}

function insertByOrder(parent: Element, child: Element, order: string[]): void {
  const childName = localName(child);
  const childIndex = order.indexOf(childName);
  if (childIndex < 0) {
    parent.appendChild(child);
    return;
  }
  for (const existing of Array.from(parent.children)) {
    const existingIndex = order.indexOf(localName(existing));
    if (existingIndex < 0 || existingIndex > childIndex) {
      parent.insertBefore(child, existing);
      return;
    }
  }
  parent.appendChild(child);
}

function ensureWChild(parent: Element, name: string, order: string[]): Element {
  const existing = directChild(parent, name);
  if (existing) return existing;
  const document = parent.ownerDocument;
  if (!document) throw new Error("XML 节点缺少文档上下文。");
  const child = createWElement(document, name);
  insertByOrder(parent, child, order);
  return child;
}

function paragraphText(paragraph: Element): string {
  let text = "";
  const visit = (node: Node) => {
    if (node.nodeType !== Node.ELEMENT_NODE) return;
    const element = node as Element;
    const name = localName(element);
    if (name === "instrText" || name === "delText") return;
    if (name === "t" && namespaceOf(element) === W_NS) {
      text += element.textContent || "";
      return;
    }
    if (name === "tab" && namespaceOf(element) === W_NS) {
      text += "\t";
      return;
    }
    if ((name === "br" || name === "cr") && namespaceOf(element) === W_NS) {
      text += "\n";
      return;
    }
    node.childNodes.forEach(visit);
  };
  visit(paragraph);
  return text;
}

function tableCellText(cell: Element): string {
  const paragraphs = descendants(cell, "p").filter((paragraph) => {
    let parent = paragraph.parentElement;
    while (parent && parent !== cell) {
      if (isWordElement(parent, "tbl")) return false;
      parent = parent.parentElement;
    }
    return true;
  });
  return paragraphs.map(paragraphText).filter((text, index, all) => text.length > 0 || all.length === 1).join("\n");
}

function headingLevel(paragraph: Element): number | null {
  const paragraphProperties = directChild(paragraph, "pPr");
  const outline = paragraphProperties ? directChild(paragraphProperties, "outlineLvl") : undefined;
  const outlineValue = outline ? Number(getWAttribute(outline, "val")) : NaN;
  if (Number.isInteger(outlineValue) && outlineValue >= 0 && outlineValue <= 8) return outlineValue + 1;

  const style = paragraphProperties ? directChild(paragraphProperties, "pStyle") : undefined;
  const styleValue = style ? getWAttribute(style, "val") || "" : "";
  const match = styleValue.match(/(?:heading|标题|標題)\s*[_ -]?\s*([1-9])/i);
  return match ? Number(match[1]) : null;
}

function hasAncestor(element: Element, ancestorName: string, boundary?: Element): boolean {
  let parent = element.parentElement;
  while (parent) {
    if (parent === boundary) return false;
    if (isWordElement(parent, ancestorName)) return true;
    parent = parent.parentElement;
  }
  return false;
}

function complexObjects(paragraph: Element): string[] {
  const found = new Set<string>();
  const visit = (node: Node) => {
    if (node.nodeType !== Node.ELEMENT_NODE) return;
    const element = node as Element;
    const name = localName(element);
    const namespace = namespaceOf(element);
    const unsafe = (namespace === W_NS && name !== "oMath" && name !== "AlternateContent" && Boolean(UNSAFE_OBJECT_LABELS[name])) ||
      (namespace === M_NS && name === "oMath") ||
      (namespace === MC_NS && name === "AlternateContent");
    if (unsafe) found.add(name);
    node.childNodes.forEach(visit);
  };
  visit(paragraph);
  return Array.from(found);
}

function countImages(root: Element): number {
  let count = 0;
  const visit = (node: Node) => {
    if (node.nodeType !== Node.ELEMENT_NODE) return;
    const element = node as Element;
    const name = localName(element);
    if ((name === "drawing" || name === "pict") && namespaceOf(element) === W_NS) {
      count += 1;
      return;
    }
    if (name === "imagedata" && !hasAncestor(element, "drawing") && !hasAncestor(element, "pict")) {
      count += 1;
    }
    node.childNodes.forEach(visit);
  };
  visit(root);
  return count;
}

function roundMm(twips: number): number {
  return Math.round((twips / TWIPS_PER_MM) * 100) / 100;
}

function optionalMm(value: string | null): number | null {
  if (value === null || value.trim() === "") return null;
  const parsed = Number(value);
  return Number.isFinite(parsed) ? roundMm(parsed) : null;
}

function pageSizeName(widthMm: number | null, heightMm: number | null): string | null {
  if (widthMm === null || heightMm === null) return null;
  const sizes: [string, number, number][] = [
    ["A4", 210, 297],
    ["A5", 148, 210],
    ["Letter", 215.9, 279.4],
    ["Legal", 215.9, 355.6],
  ];
  for (const [name, width, height] of sizes) {
    if ((Math.abs(widthMm - width) < 2 && Math.abs(heightMm - height) < 2) ||
      (Math.abs(widthMm - height) < 2 && Math.abs(heightMm - width) < 2)) return name;
  }
  return "自定义";
}

function extractSections(document: Document): DocxPageSection[] {
  const sectionElements = Array.from(document.getElementsByTagNameNS(W_NS, "sectPr"));
  return sectionElements.map((section, index) => {
    const pageSize = directChild(section, "pgSz");
    const margins = directChild(section, "pgMar");
    const widthTwips = pageSize ? Number(getWAttribute(pageSize, "w")) : NaN;
    const heightTwips = pageSize ? Number(getWAttribute(pageSize, "h")) : NaN;
    const widthMm = Number.isFinite(widthTwips) ? roundMm(widthTwips) : null;
    const heightMm = Number.isFinite(heightTwips) ? roundMm(heightTwips) : null;
    const orientationValue = pageSize ? getWAttribute(pageSize, "orient") : null;
    const orientation = orientationValue === "landscape" || orientationValue === "portrait"
      ? orientationValue
      : widthMm !== null && heightMm !== null
        ? widthMm > heightMm ? "landscape" : "portrait"
        : null;
    return {
      index: index + 1,
      size: pageSizeName(widthMm, heightMm),
      orientation,
      widthMm,
      heightMm,
      margins: {
        topMm: optionalMm(margins ? getWAttribute(margins, "top") : null),
        rightMm: optionalMm(margins ? getWAttribute(margins, "right") : null),
        bottomMm: optionalMm(margins ? getWAttribute(margins, "bottom") : null),
        leftMm: optionalMm(margins ? getWAttribute(margins, "left") : null),
        headerMm: optionalMm(margins ? getWAttribute(margins, "header") : null),
        footerMm: optionalMm(margins ? getWAttribute(margins, "footer") : null),
        gutterMm: optionalMm(margins ? getWAttribute(margins, "gutter") : null),
      },
    };
  });
}

async function relationshipMap(zip: JSZip): Promise<Map<string, string>> {
  const relationshipsFile = zip.file("word/_rels/document.xml.rels");
  if (!relationshipsFile) return new Map();
  const xml = await relationshipsFile.async("string");
  const document = parseXml(xml, "DOCX 关系文件");
  const relationships = new Map<string, string>();
  for (const relationship of Array.from(document.documentElement.children)) {
    if (localName(relationship) !== "Relationship") continue;
    const id = relationship.getAttribute("Id");
    const target = relationship.getAttribute("Target");
    if (id && target) relationships.set(id, target);
  }
  return relationships;
}

function resolveRelationshipFile(target: string): string | null {
  if (/^[a-z]+:/i.test(target) || target.startsWith("/")) return null;
  const parts = target.replace(/\\/g, "/").split("/");
  const stack: string[] = ["word"];
  for (const part of parts) {
    if (!part || part === ".") continue;
    if (part === "..") stack.pop();
    else stack.push(part);
  }
  return stack.join("/");
}

async function headerFooterReferences(document: Document, zip: JSZip) {
  const relationships = await relationshipMap(zip);
  const collect = (kind: "header" | "footer") => {
    const references: DocxHeaderFooterReference[] = [];
    for (const section of Array.from(document.getElementsByTagNameNS(W_NS, "sectPr"))) {
      for (const element of Array.from(section.children)) {
        if (!isWordElement(element, `${kind}Reference`)) continue;
        const type = getWAttribute(element, "type") || "default";
        const relationshipId = element.getAttributeNS(R_NS, "id") || "";
        const target = relationships.get(relationshipId);
        references.push({ type, relationshipId, file: target ? resolveRelationshipFile(target) : null });
      }
    }
    return references;
  };
  const headers = collect("header");
  const footers = collect("footer");
  const packageHeaders = Object.keys(zip.files).filter((name) => /^word\/header[^/]*\.xml$/i.test(name));
  const packageFooters = Object.keys(zip.files).filter((name) => /^word\/footer[^/]*\.xml$/i.test(name));
  const knownHeaderFiles = new Set(headers.map((item) => item.file).filter(Boolean));
  const knownFooterFiles = new Set(footers.map((item) => item.file).filter(Boolean));
  for (const file of packageHeaders) {
    if (!knownHeaderFiles.has(file)) headers.push({ type: "unreferenced", relationshipId: "", file });
  }
  for (const file of packageFooters) {
    if (!knownFooterFiles.has(file)) footers.push({ type: "unreferenced", relationshipId: "", file });
  }
  return { headers, footers };
}

function documentTextSignature(root: Element): string {
  const parts: string[] = [];
  const visit = (node: Node) => {
    if (node.nodeType !== Node.ELEMENT_NODE) return;
    const element = node as Element;
    const name = localName(element);
    if (name === "t" || name === "instrText" || name === "delText") {
      parts.push(`${namespaceOf(element)}:${name}:${element.textContent || ""}`);
      return;
    }
    node.childNodes.forEach(visit);
  };
  visit(root);
  return JSON.stringify(parts);
}

function documentFacts(document: Document) {
  const body = document.getElementsByTagNameNS(W_NS, "body")[0];
  if (!body) throw new Error("DOCX 缺少 word/document.xml 正文。");
  const paragraphs = descendants(body, "p");
  const tables = descendants(body, "tbl");
  return {
    body,
    paragraphs,
    paragraphTexts: paragraphs.map(paragraphText),
    textSignature: documentTextSignature(body),
    tableCount: tables.length,
    imageCount: countImages(body),
  };
}

export async function inspectDocx(file: File): Promise<DocxInspection> {
  const zip = await JSZip.loadAsync(await file.arrayBuffer());
  const documentFile = zip.file("word/document.xml");
  if (!documentFile) throw new Error("该文件不是有效的 DOCX：缺少 word/document.xml。");
  const document = parseXml(await documentFile.async("string"), "DOCX 正文");
  const facts = documentFacts(document);
  const sections = extractSections(document);
  const { headers, footers } = await headerFooterReferences(document, zip);
  const bodyParagraphs = Array.from(facts.body.children).filter((child) => isWordElement(child, "p"));
  const bodyText = bodyParagraphs.map(paragraphText).join("\n").trim();
  const paragraphs: DocxParagraphInfo[] = facts.paragraphs.map((paragraph, index) => {
    const level = headingLevel(paragraph);
    return {
      index: index + 1,
      text: paragraphText(paragraph),
      headingLevel: level,
      kind: level ? "heading" : "body",
      inTable: hasAncestor(paragraph, "tbl", facts.body),
      hasPageBreak: descendants(paragraph, "br").some((br) => getWAttribute(br, "type") === "page") ||
        Boolean(directChild(directChild(paragraph, "pPr") || paragraph, "pageBreakBefore")),
      complexObjects: complexObjects(paragraph),
    };
  });
  const headingCount = paragraphs.filter((paragraph) => paragraph.headingLevel !== null).length;
  const tableParagraphCount = paragraphs.filter((paragraph) => paragraph.inTable).length;
  const complexParagraphCount = paragraphs.filter((paragraph) => paragraph.complexObjects.length > 0).length;
  const warnings: string[] = [];
  if (!sections.length) warnings.push("未找到 sectPr，无法读取真实的页面尺寸与页边距。");
  if (!headingCount) warnings.push("未识别到标题级别；标题识别依据大纲级别或标题样式名称。");
  if (complexParagraphCount) warnings.push(`检测到 ${complexParagraphCount} 个含复杂对象的段落，格式处理会跳过并保留原样。`);
  if (facts.imageCount) warnings.push("图片数量按正文中的图像对象统计，页眉、页脚图片不计入此数值。");
  if (headers.some((item) => item.type === "unreferenced") || footers.some((item) => item.type === "unreferenced")) {
    warnings.push("存在未被 sectPr 引用的页眉或页脚文件，已保留但未计入当前节。");
  }
  return {
    fileName: file.name,
    fileSize: file.size,
    paragraphCount: paragraphs.length,
    headingCount,
    bodyParagraphCount: paragraphs.length - tableParagraphCount,
    tableParagraphCount,
    imageCount: facts.imageCount,
    tableCount: facts.tableCount,
    hasBodyText: Boolean(bodyText),
    hasTables: facts.tableCount > 0,
    paragraphs,
    sections,
    page: sections[0] || null,
    headers,
    footers,
    warnings,
  };
}

function hasRunRules(rules: DocxFormatRules): boolean {
  return Boolean(rules.eastAsiaFont || rules.latinFont || rules.fontSizePt !== undefined || rules.bold !== undefined);
}

function hasParagraphRules(rules: DocxFormatRules): boolean {
  return rules.alignment !== undefined || rules.lineSpacing !== undefined ||
    rules.beforeSpacingPt !== undefined || rules.afterSpacingPt !== undefined ||
    rules.firstLineIndentChars !== undefined;
}

function applyRunProperties(runProperties: Element, rules: DocxFormatRules): boolean {
  let changed = false;
  if (rules.eastAsiaFont || rules.latinFont) {
    const fonts = ensureWChild(runProperties, "rFonts", RUN_PROPERTY_ORDER);
    if (rules.eastAsiaFont) {
      setWAttribute(fonts, "eastAsia", rules.eastAsiaFont);
      changed = true;
    }
    if (rules.latinFont) {
      setWAttribute(fonts, "ascii", rules.latinFont);
      setWAttribute(fonts, "hAnsi", rules.latinFont);
      setWAttribute(fonts, "cs", rules.latinFont);
      changed = true;
    }
  }
  if (rules.bold !== undefined) {
    const bold = ensureWChild(runProperties, "b", RUN_PROPERTY_ORDER);
    setWAttribute(bold, "val", rules.bold ? "1" : "0");
    const boldComplex = ensureWChild(runProperties, "bCs", RUN_PROPERTY_ORDER);
    setWAttribute(boldComplex, "val", rules.bold ? "1" : "0");
    changed = true;
  }
  if (rules.fontSizePt !== undefined && Number.isFinite(rules.fontSizePt) && rules.fontSizePt > 0) {
    const halfPoints = Math.max(1, Math.round(rules.fontSizePt * 2));
    const size = ensureWChild(runProperties, "sz", RUN_PROPERTY_ORDER);
    setWAttribute(size, "val", halfPoints);
    const complexSize = ensureWChild(runProperties, "szCs", RUN_PROPERTY_ORDER);
    setWAttribute(complexSize, "val", halfPoints);
    changed = true;
  }
  return changed;
}

function firstRunSize(paragraph: Element): number {
  const size = descendants(paragraph, "sz")[0];
  const value = size ? Number(getWAttribute(size, "val")) : NaN;
  return Number.isFinite(value) && value > 0 ? value / 2 : 10.5;
}

function applyParagraphProperties(paragraph: Element, rules: DocxFormatRules): boolean {
  const paragraphProperties = ensureWChild(paragraph, "pPr", ["pPr"]);
  let changed = false;
  if (rules.alignment) {
    const alignment = ensureWChild(paragraphProperties, "jc", PARAGRAPH_PROPERTY_ORDER);
    setWAttribute(alignment, "val", rules.alignment === "justify" ? "both" : rules.alignment);
    changed = true;
  }
  if (rules.lineSpacing !== undefined || rules.beforeSpacingPt !== undefined || rules.afterSpacingPt !== undefined) {
    const spacing = ensureWChild(paragraphProperties, "spacing", PARAGRAPH_PROPERTY_ORDER);
    if (rules.lineSpacing !== undefined && Number.isFinite(rules.lineSpacing) && rules.lineSpacing > 0) {
      setWAttribute(spacing, "line", Math.round(rules.lineSpacing * 240));
      setWAttribute(spacing, "lineRule", "auto");
      changed = true;
    }
    if (rules.beforeSpacingPt !== undefined && Number.isFinite(rules.beforeSpacingPt) && rules.beforeSpacingPt >= 0) {
      setWAttribute(spacing, "before", Math.round(rules.beforeSpacingPt * 20));
      changed = true;
    }
    if (rules.afterSpacingPt !== undefined && Number.isFinite(rules.afterSpacingPt) && rules.afterSpacingPt >= 0) {
      setWAttribute(spacing, "after", Math.round(rules.afterSpacingPt * 20));
      changed = true;
    }
  }
  if (rules.firstLineIndentChars !== undefined && Number.isFinite(rules.firstLineIndentChars) && rules.firstLineIndentChars >= 0) {
    const indent = ensureWChild(paragraphProperties, "ind", PARAGRAPH_PROPERTY_ORDER);
    const size = rules.fontSizePt && rules.fontSizePt > 0 ? rules.fontSizePt : firstRunSize(paragraph);
    setWAttribute(indent, "firstLineChars", Math.round(rules.firstLineIndentChars * 100));
    setWAttribute(indent, "firstLine", Math.round(rules.firstLineIndentChars * size * 20));
    changed = true;
  }
  return changed;
}

function paragraphMatchesScope(paragraph: Element, rules: DocxFormatRules): boolean {
  if (rules.scope === "all") return true;
  const isHeading = headingLevel(paragraph) !== null;
  return rules.scope === "headings" ? isHeading : !isHeading;
}

function unsafeReason(objects: string[]): string {
  return objects.map((object) => UNSAFE_OBJECT_LABELS[object] || object).join("、");
}

function applyPageMargins(document: Document, margins: DocxPageMargins | undefined): number {
  if (!margins) return 0;
  const entries: [keyof DocxPageMargins, string][] = [
    ["topMm", "top"], ["rightMm", "right"], ["bottomMm", "bottom"], ["leftMm", "left"],
    ["headerMm", "header"], ["footerMm", "footer"], ["gutterMm", "gutter"],
  ];
  let modifiedSections = 0;
  for (const section of Array.from(document.getElementsByTagNameNS(W_NS, "sectPr"))) {
    let sectionChanged = false;
    for (const [key, attribute] of entries) {
      const value = margins[key];
      if (value === undefined || !Number.isFinite(value) || value < 0) continue;
      const pageMargins = ensureWChild(section, "pgMar", SECTION_PROPERTY_ORDER);
      setWAttribute(pageMargins, attribute, Math.round(value * TWIPS_PER_MM));
      sectionChanged = true;
    }
    if (sectionChanged) modifiedSections += 1;
  }
  return modifiedSections;
}

async function hashBytes(bytes: Uint8Array): Promise<string> {
  if (globalThis.crypto?.subtle) {
    const copy = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength) as ArrayBuffer;
    const digest = await globalThis.crypto.subtle.digest("SHA-256", copy);
    return Array.from(new Uint8Array(digest), (byte) => byte.toString(16).padStart(2, "0")).join("");
  }
  let first = 2166136261;
  let second = 2246822519;
  for (const byte of bytes) {
    first = Math.imul(first ^ byte, 16777619);
    second = Math.imul(second ^ byte, 3266489917);
  }
  return `${(first >>> 0).toString(16)}-${(second >>> 0).toString(16)}-${bytes.length}`;
}

async function packageFingerprint(zip: JSZip, excludedFile: string): Promise<Map<string, string>> {
  const fingerprint = new Map<string, string>();
  const names = Object.keys(zip.files).filter((name) => name !== excludedFile && !zip.files[name].dir).sort();
  for (const name of names) {
    const entry = zip.file(name);
    if (entry) fingerprint.set(name, await hashBytes(await entry.async("uint8array")));
  }
  return fingerprint;
}

function sameFingerprint(before: Map<string, string>, after: Map<string, string>): boolean {
  if (before.size !== after.size) return false;
  for (const [name, hash] of before) {
    if (after.get(name) !== hash) return false;
  }
  return true;
}

function outputFileName(fileName: string): string {
  const stripped = fileName.replace(/\.docx$/i, "");
  return `${stripped || "document"}-已格式化.docx`;
}

export async function formatDocx(file: File, rules: DocxFormatRules): Promise<DocxFormatResult> {
  const zip = await JSZip.loadAsync(await file.arrayBuffer());
  const documentFile = zip.file("word/document.xml");
  if (!documentFile) throw new Error("该文件不是有效的 DOCX：缺少 word/document.xml。");
  const originalXml = await documentFile.async("string");
  const document = parseXml(originalXml, "DOCX 正文");
  const before = documentFacts(document);
  const beforeFingerprint = await packageFingerprint(zip, "word/document.xml");
  const globalParagraphIndexes = new Map<Element, number>();
  before.paragraphs.forEach((paragraph, index) => globalParagraphIndexes.set(paragraph, index + 1));

  const skipped: DocxSkippedParagraph[] = [];
  let modifiedCount = 0;
  const bodyParagraphs = Array.from(before.body.children).filter((child) => isWordElement(child, "p"));
  for (const paragraph of bodyParagraphs) {
    if (!paragraphMatchesScope(paragraph, rules)) continue;
    const objects = complexObjects(paragraph);
    if (objects.length) {
      const text = paragraphText(paragraph);
      skipped.push({
        paragraphIndex: globalParagraphIndexes.get(paragraph) || 0,
        textPreview: text.length > 120 ? `${text.slice(0, 120)}…` : text,
        reason: unsafeReason(objects),
        objects,
      });
      continue;
    }
    if (!hasRunRules(rules) && !hasParagraphRules(rules)) continue;
    let paragraphChanged = false;
    if (hasParagraphRules(rules)) paragraphChanged = applyParagraphProperties(paragraph, rules) || paragraphChanged;
    if (hasRunRules(rules)) {
      const runs = descendants(paragraph, "r");
      for (const run of runs) {
        const runProperties = ensureWChild(run, "rPr", ["rPr", ...RUN_PROPERTY_ORDER]);
        paragraphChanged = applyRunProperties(runProperties, rules) || paragraphChanged;
      }
      const paragraphProperties = directChild(paragraph, "pPr");
      if (paragraphProperties || runs.length === 0) {
        const paragraphMarkProperties = ensureWChild(
          paragraphProperties || ensureWChild(paragraph, "pPr", ["pPr"]),
          "rPr",
          PARAGRAPH_PROPERTY_ORDER,
        );
        paragraphChanged = applyRunProperties(paragraphMarkProperties, rules) || paragraphChanged;
      }
    }
    if (paragraphChanged) modifiedCount += 1;
  }

  const pageSectionsModified = applyPageMargins(document, rules.pageMargins);
  const reportedParagraphs = new Set(skipped.map((item) => item.paragraphIndex));
  for (const paragraph of before.paragraphs) {
    const objects = complexObjects(paragraph);
    const paragraphIndex = globalParagraphIndexes.get(paragraph) || 0;
    if (!objects.length || reportedParagraphs.has(paragraphIndex)) continue;
    const text = paragraphText(paragraph);
    const protection = hasAncestor(paragraph, "tbl", before.body)
      ? "表格内段落保护"
      : "不在当前格式范围";
    skipped.push({
      paragraphIndex,
      textPreview: text.length > 120 ? `${text.slice(0, 120)}…` : text,
      reason: `${protection}；${unsafeReason(objects)}`,
      objects,
    });
    reportedParagraphs.add(paragraphIndex);
  }
  skipped.sort((first, second) => first.paragraphIndex - second.paragraphIndex);
  const warnings: string[] = [];
  if (Object.keys(zip.files).some((name) => /^word\/(header|footer|footnotes|endnotes|comments)[^/]*\.xml$/i.test(name))) {
    warnings.push("页眉、页脚、脚注、尾注或批注不在正文格式范围，已原样保留并纳入 ZIP 条目校验。");
  }
  if (before.tableCount && rules.scope === "all") {
    warnings.push(`已保留 ${before.tableCount} 个表格；表格内段落未自动修改，以避免破坏单元格结构。`);
  }
  if (rules.pageMargins && !pageSectionsModified) warnings.push("未找到可修改的 sectPr，页边距规则未应用。");
  if (!modifiedCount && !pageSectionsModified) warnings.push("当前范围与规则没有产生可应用的修改。");

  const serialized = new XMLSerializer().serializeToString(document);
  zip.file("word/document.xml", serialized);
  const blob = await zip.generateAsync({
    type: "blob",
    mimeType: DOCX_MIME,
    compression: "DEFLATE",
    compressionOptions: { level: 6 },
  });

  const outputZip = await JSZip.loadAsync(await blob.arrayBuffer());
  const outputDocumentFile = outputZip.file("word/document.xml");
  if (!outputDocumentFile) throw new Error("生成后的 DOCX 缺少正文，已停止输出。");
  const outputDocument = parseXml(await outputDocumentFile.async("string"), "生成后的 DOCX 正文");
  const after = documentFacts(outputDocument);
  const afterFingerprint = await packageFingerprint(outputZip, "word/document.xml");
  const textPreserved = before.textSignature === after.textSignature &&
    before.paragraphTexts.length === after.paragraphTexts.length &&
    before.paragraphTexts.every((text, index) => text === after.paragraphTexts[index]);
  const imagesPreserved = before.imageCount === after.imageCount;
  const tablesPreserved = before.tableCount === after.tableCount;
  const packageEntriesPreserved = sameFingerprint(beforeFingerprint, afterFingerprint);
  const verification: DocxVerification = {
    textPreserved,
    imagesBefore: before.imageCount,
    imagesAfter: after.imageCount,
    imagesPreserved,
    tablesBefore: before.tableCount,
    tablesAfter: after.tableCount,
    tablesPreserved,
    packageEntriesPreserved,
    mediaAndRelationshipsPreserved: packageEntriesPreserved,
    passed: textPreserved && imagesPreserved && tablesPreserved && packageEntriesPreserved,
  };
  if (!verification.passed) warnings.push("输出校验未完全通过，请勿使用该文件；可重新解析源文档或缩小格式范围。");

  return {
    blob,
    fileName: outputFileName(file.name),
    report: { modifiedCount, pageSectionsModified, skipped, warnings, verification },
  };
}

function numericAttribute(element: Element | undefined, name: string, fallback: number): number {
  if (!element) return fallback;
  const value = Number(getWAttribute(element, name));
  return Number.isFinite(value) && value >= 0 ? value : fallback;
}

export async function extractDocxTables(file: File): Promise<DocxTable[]> {
  const zip = await JSZip.loadAsync(await file.arrayBuffer());
  const documentFile = zip.file("word/document.xml");
  if (!documentFile) throw new Error("该文件不是有效的 DOCX：缺少 word/document.xml。");
  const document = parseXml(await documentFile.async("string"), "DOCX 正文");
  const body = document.getElementsByTagNameNS(W_NS, "body")[0];
  if (!body) throw new Error("DOCX 缺少正文。");
  const tableElements = descendants(body, "tbl");
  return tableElements.map((table, tableIndex) => {
    const grid = directChild(table, "tblGrid");
    const gridColumns = grid ? directChildren(grid, "gridCol").length : 0;
    const rows: string[][] = [];
    let previousRow: string[] = [];
    let maximumWidth = gridColumns;
    for (const row of descendants(table, "tr").filter((candidate) => !hasAncestor(candidate, "tbl", table))) {
      const matrix: string[] = [];
      let column = 0;
      for (const cell of Array.from(row.children).filter((child) => isWordElement(child, "tc"))) {
        const properties = directChild(cell, "tcPr");
        const gridSpan = numericAttribute(properties ? directChild(properties, "gridSpan") : undefined, "val", 1) || 1;
        const verticalMerge = properties ? directChild(properties, "vMerge") : undefined;
        const mergeValue = verticalMerge ? getWAttribute(verticalMerge, "val") || "continue" : null;
        const text = tableCellText(cell);
        for (let span = 0; span < gridSpan; span += 1) {
          const value = mergeValue === "continue" ? previousRow[column] || "" : text;
          matrix[column] = value;
          column += 1;
        }
      }
      while (matrix.length < maximumWidth) matrix.push("");
      maximumWidth = Math.max(maximumWidth, matrix.length);
      rows.push(matrix);
      previousRow = matrix;
    }
    rows.forEach((row) => {
      while (row.length < maximumWidth) row.push("");
    });
    return {
      index: tableIndex,
      rows,
      rowCount: rows.length,
      columnCount: maximumWidth,
    };
  });
}

function cleanXmlText(value: unknown): string {
  return String(value ?? "").replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\uFFFE\uFFFF]/g, "");
}

function escapeXml(value: unknown): string {
  return cleanXmlText(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&apos;");
}

function borderSize(points: number): number {
  return Math.max(0, Math.round(points * 8));
}

function borderXml(name: string, points: number): string {
  const size = borderSize(points);
  return size > 0
    ? `<w:${name} w:val="single" w:sz="${size}" w:space="0" w:color="000000"/>`
    : `<w:${name} w:val="nil"/>`;
}

function textContentXml(text: string): string {
  const pieces = text.split(/(\t|\r\n|\r|\n)/);
  const content = pieces.map((piece) => {
    if (piece === "\t") return "<w:tab/>";
    if (piece === "\r\n" || piece === "\r" || piece === "\n") return "<w:br/>";
    return `<w:t xml:space="preserve">${escapeXml(piece)}</w:t>`;
  }).join("");
  return content || "<w:t/>";
}

export async function createThreeLineDocx(rows: unknown[][], config: ThreeLineTableConfig = {}): Promise<Blob> {
  if (!rows.length) throw new Error("至少需要一行表格数据才能生成 DOCX。");
  const matrix = rows.map((row) => Array.from(row, (cell) => cleanXmlText(cell)));
  const columnCount = Math.max(1, ...matrix.map((row) => row.length));
  matrix.forEach((row) => {
    while (row.length < columnCount) row.push("");
  });

  const topBorderPt = config.topBorderPt ?? 1.5;
  const headerBorderPt = config.headerBorderPt ?? 0.75;
  const bottomBorderPt = config.bottomBorderPt ?? 1.5;
  const fontEastAsia = config.fontEastAsia || "宋体";
  const fontLatin = config.fontLatin || "Times New Roman";
  const fontSizePt = config.fontSizePt && config.fontSizePt > 0 ? config.fontSizePt : 10.5;
  const headerBold = config.headerBold ?? true;
  const alignment = config.alignment || "center";
  const cellMarginPt = config.cellMarginPt ?? 3;
  const halfPoints = Math.max(1, Math.round(fontSizePt * 2));
  const cellMargin = Math.max(0, Math.round(cellMarginPt * 20));
  const pageWidthTwips = 11906;
  const pageMarginTwips = 1440;
  const tableWidthTwips = pageWidthTwips - pageMarginTwips * 2;
  const columnWidth = Math.max(1, Math.floor(tableWidthTwips / columnCount));
  const gridWidth = columnWidth * columnCount;
  const now = new Date().toISOString();

  const tableRows = matrix.map((row, rowIndex) => {
    const isHeader = rowIndex === 0;
    const headerBorder = isHeader && matrix.length > 1
      ? `<w:tcBorders>${borderXml("bottom", headerBorderPt)}</w:tcBorders>`
      : "";
    const cells = row.map((cell) => `
      <w:tc>
        <w:tcPr>
          <w:tcW w:w="${columnWidth}" w:type="dxa"/>
          ${headerBorder}
          <w:vAlign w:val="center"/>
        </w:tcPr>
        <w:p>
          <w:pPr><w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/><w:jc w:val="${alignment === "justify" ? "both" : alignment}"/></w:pPr>
          <w:r><w:rPr><w:rFonts w:ascii="${escapeXml(fontLatin)}" w:hAnsi="${escapeXml(fontLatin)}" w:eastAsia="${escapeXml(fontEastAsia)}" w:cs="${escapeXml(fontLatin)}"/><w:b w:val="${isHeader && headerBold ? "1" : "0"}"/><w:sz w:val="${halfPoints}"/><w:szCs w:val="${halfPoints}"/></w:rPr>${textContentXml(cell)}</w:r>
        </w:p>
      </w:tc>`).join("");
    return `<w:tr><w:trPr><w:cantSplit/>${isHeader ? "<w:tblHeader/>" : ""}</w:trPr>${cells}</w:tr>`;
  }).join("");

  const documentXml = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="${W_NS}" xmlns:r="${R_NS}">
  <w:body>
    <w:tbl>
      <w:tblPr>
        <w:tblW w:w="${gridWidth}" w:type="dxa"/>
        <w:tblBorders>
          ${borderXml("top", topBorderPt)}
          <w:left w:val="nil"/>
          ${borderXml("bottom", bottomBorderPt)}
          <w:right w:val="nil"/>
          <w:insideH w:val="nil"/>
          <w:insideV w:val="nil"/>
        </w:tblBorders>
        <w:tblLayout w:type="fixed"/>
        <w:tblCellMar>
          <w:top w:w="${cellMargin}" w:type="dxa"/><w:left w:w="${cellMargin}" w:type="dxa"/>
          <w:bottom w:w="${cellMargin}" w:type="dxa"/><w:right w:w="${cellMargin}" w:type="dxa"/>
        </w:tblCellMar>
      </w:tblPr>
      <w:tblGrid>${Array.from({ length: columnCount }, () => `<w:gridCol w:w="${columnWidth}"/>`).join("")}</w:tblGrid>
      ${tableRows}
    </w:tbl>
    <w:sectPr>
      <w:pgSz w:w="${pageWidthTwips}" w:h="16838"/>
      <w:pgMar w:top="${pageMarginTwips}" w:right="${pageMarginTwips}" w:bottom="${pageMarginTwips}" w:left="${pageMarginTwips}" w:header="720" w:footer="720" w:gutter="0"/>
    </w:sectPr>
  </w:body>
</w:document>`;

  const contentTypes = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
</Types>`;

  const rootRelationships = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="${PKG_REL_NS}">
  <Relationship Id="rId1" Type="${R_NS}/officeDocument" Target="word/document.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
  <Relationship Id="rId3" Type="${R_NS}/extended-properties" Target="docProps/app.xml"/>
</Relationships>`;

  const documentRelationships = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="${PKG_REL_NS}">
  <Relationship Id="rId1" Type="${R_NS}/styles" Target="styles.xml"/>
</Relationships>`;

  const styles = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="${W_NS}">
  <w:docDefaults>
    <w:rPrDefault><w:rPr><w:rFonts w:ascii="${escapeXml(fontLatin)}" w:hAnsi="${escapeXml(fontLatin)}" w:eastAsia="${escapeXml(fontEastAsia)}"/><w:sz w:val="${halfPoints}"/><w:szCs w:val="${halfPoints}"/></w:rPr></w:rPrDefault>
    <w:pPrDefault><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr></w:pPrDefault>
  </w:docDefaults>
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>
</w:styles>`;

  const core = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dc:title>三线表</dc:title><dc:creator>文序浏览器工作台</dc:creator><cp:lastModifiedBy>文序浏览器工作台</cp:lastModifiedBy>
  <dcterms:created xsi:type="dcterms:W3CDTF">${now}</dcterms:created><dcterms:modified xsi:type="dcterms:W3CDTF">${now}</dcterms:modified>
</cp:coreProperties>`;

  const app = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">
  <Application>文序浏览器工作台</Application><DocSecurity>0</DocSecurity><ScaleCrop>false</ScaleCrop>
</Properties>`;

  const zip = new JSZip();
  zip.file("[Content_Types].xml", contentTypes);
  zip.file("_rels/.rels", rootRelationships);
  zip.file("word/document.xml", documentXml);
  zip.file("word/_rels/document.xml.rels", documentRelationships);
  zip.file("word/styles.xml", styles);
  zip.file("docProps/core.xml", core);
  zip.file("docProps/app.xml", app);
  return zip.generateAsync({ type: "blob", mimeType: DOCX_MIME, compression: "DEFLATE", compressionOptions: { level: 6 } });
}
