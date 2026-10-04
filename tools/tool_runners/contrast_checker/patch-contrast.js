// patch_contrast.js
const fs = require('fs');
const path = require('path');

function findAndPatch(dir) {
  const entries = fs.readdirSync(dir, { withFileTypes: true });
  for (const entry of entries) {
    const fullPath = path.join(dir, entry.name);
    if (entry.isDirectory() && entry.name !== 'node_modules') {
      findAndPatch(fullPath);
    } else if (entry.isFile() && (entry.name.endsWith('.js') || entry.name.endsWith('.cjs'))) {
      const content = fs.readFileSync(fullPath, 'utf8');
      if (content.includes('networkidle') && content.includes('30000')) {
        const updated = content
          .replace(/waitUntil:\s*['"]networkidle['"]/g, "waitUntil: 'domcontentloaded'")
          .replace(/timeout:\s*30000/g, "timeout: 60000");
        if (content !== updated) {
          fs.writeFileSync(fullPath, updated, 'utf8');
          console.log(`Successfully patched: ${fullPath}`);
        }
      }
    }
  }
}

findAndPatch(path.resolve(__dirname, 'node_modules'));