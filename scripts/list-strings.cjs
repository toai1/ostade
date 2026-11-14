const entries = require('../menu-strings.json')

const junk = [
  /^[#\d]/, /^\./, /^(absolute|relative|flex|grid|inline|block|hidden|w-|h-|p-|px-|py-|m-|mx-|my-|mt-|mb-|ml-|mr-|text-|bg-|border|rounded|shadow|opacity|transition|hover:|focus:|group|space-|gap-|top-|left-|right-|bottom-|z-|overflow|items-|justify-|font-|leading|tracking|uppercase|truncate|animate|rotate|scale|translate|cursor|select-|shrink|min-|max-|col-|row-|order-|aspect|divide|ring-|fill-|stroke-|object-)/,
]

function looksLikeProse(value) {
  const v = value.trim()
  if (!v) return false
  if (v.length < 2) return false
  if (/^[a-z0-9-]+(\s+[a-z0-9:\[\]\/_.%#-]+)+$/.test(v) && /(?:px|py|w-|h-|bg-|text-|flex|grid|rounded|border|hover|group|absolute|relative)/.test(v)) return false
  if (/^[\d#.]+$/.test(v)) return false
  if (/^https?:/.test(v)) return false
  if (/^[A-Za-z0-9+/=]{20,}$/.test(v)) return false
  return true
}

const byFile = new Map()
for (const e of entries) {
  if (!looksLikeProse(e.value)) continue
  const files = e.files || ['?']
  for (const f of files) {
    if (!byFile.has(f)) byFile.set(f, new Set())
    byFile.get(f).add(e.value)
  }
}

for (const [file, set] of [...byFile.entries()].sort()) {
  console.log(`\n=== ${file} (${set.size}) ===`)
  for (const v of [...set].sort()) console.log(v.replace(/\n/g, '\\n'))
}
