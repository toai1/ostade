const fs = require('fs');
const path = require('path');

const ts = require('C:/Users/User/Desktop/mizan/frontend/node_modules/typescript');

const root = 'C:/Users/User/Desktop/mizan/frontend';
const dirs = [path.join(root, 'app'), path.join(root, 'components')];
const files = [];

function walk(dir) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) walk(full);
    else if (/\.(jsx?|tsx?)$/.test(entry.name)) files.push(full);
  }
}
dirs.forEach(walk);

const found = new Map();

function add(text, file, kind) {
  const value = String(text).replace(/\s+/g, ' ').trim();
  if (!value) return;
  if (value.length < 2 || value.length > 160) return;
  if (!/[A-Za-z]/.test(value)) return;
  if (!/[A-Za-z]{2}/.test(value)) return;
  if (value.startsWith('http') || value.startsWith('/') || value.startsWith('.')) return;
  if (/\.(js|jsx|ts|tsx|css|json|png|jpg|svg|ico|woff2?)$/i.test(value)) return;
  if (/^(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)$/.test(value)) return;
  if (/^[a-z0-9-_./:#]+$/.test(value)) return;
  if (/\b(api|http|https|localhost|127\.0\.0\.1|Content-Type|Authorization|Bearer|application\/json)\b/.test(value)) return;
  if (/^[A-Za-z0-9-]+$/.test(value) && !/^[A-Z][a-z]/.test(value)) return;
  if (!found.has(value)) found.set(value, { value, kind, files: new Set() });
  found.get(value).files.add(path.relative(root, file).replace(/\\/g, '/'));
}

const UI_ATTRS = new Set(['placeholder', 'title', 'aria-label', 'alt', 'label']);
const SKIP_ATTRS = new Set(['className', 'href', 'src', 'id', 'key', 'type', 'name', 'value', 'htmlFor', 'role', 'method', 'action', 'target', 'rel', 'autoComplete', 'inputMode', 'accept', 'pattern', 'size', 'lang', 'dir']);

for (const file of files) {
  const text = fs.readFileSync(file, 'utf8');
  const sf = ts.createSourceFile(file, text, ts.ScriptTarget.Latest, true, ts.ScriptKind.JSX);

  function visit(node) {
    if (ts.isJsxText(node)) {
      add(node.text, file, 'jsx-text');
    } else if (ts.isJsxAttribute(node)) {
      const name = node.name.getText(sf);
      if (node.initializer) {
        if (ts.isStringLiteral(node.initializer)) {
          if (UI_ATTRS.has(name)) add(node.initializer.text, file, 'attr:' + name);
          else if (!SKIP_ATTRS.has(name) && !name.startsWith('on')) add(node.initializer.text, file, 'attr:' + name);
        } else if (ts.isJsxExpression(node.initializer) && node.initializer.expression) {
          const expr = node.initializer.expression;
          if (ts.isStringLiteral(expr) && (UI_ATTRS.has(name) || !SKIP_ATTRS.has(name))) add(expr.text, file, 'attr:' + name);
        }
      }
    } else if (ts.isStringLiteral(node) || ts.isNoSubstitutionTemplateLiteral(node)) {
      const parent = node.parent;
      let skip = false;
      if (ts.isImportDeclaration(parent) || ts.isExportDeclaration(parent) || ts.isExternalModuleReference(parent)) skip = true;
      if (ts.isJsxAttribute(parent) && SKIP_ATTRS.has(parent.name.getText(sf))) skip = true;
      if (ts.isPropertyAssignment(parent) || ts.isPropertyDeclaration(parent)) skip = true;
      if (!skip) add(node.text, file, 'string');
    } else if (ts.isTemplateHead(node) || ts.isTemplateMiddle(node) || ts.isTemplateTail(node)) {
      add(node.text, file, 'template');
    }
    ts.forEachChild(node, visit);
  }

  visit(sf);
}

const list = [...found.values()]
  .map((v) => ({ value: v.value, kind: v.kind, files: [...v.files] }))
  .sort((a, b) => a.value.localeCompare(b.value));

fs.writeFileSync(path.join(root, '..', 'menu-strings.json'), JSON.stringify(list, null, 2));
console.log('Files:', files.length, 'Strings:', list.length);
