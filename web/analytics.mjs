// Run only when publishing to GitHub Pages, after testing the static build.
import {readFile, writeFile} from 'node:fs/promises'

const beacon = `<!-- Cloudflare Web Analytics --><script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{"token": "4476ea6ea7384739b768c142561eef15"}'></script><!-- End Cloudflare Web Analytics -->`
for (const path of ['build/site/index.html', 'build/site/app/index.html', 'build/site/docs/index.html']) {
  const html = await readFile(path, 'utf8')
  if (html.includes(beacon)) continue
  if (html.includes('data-cf-beacon') || html.split('</body>').length !== 2) {
    throw new Error(`Unexpected analytics tag or body markup in ${path}`)
  }
  await writeFile(path, html.replace('</body>', beacon + '\n</body>'))
}
