// Expose only generated public assets on loopback. Optionally run the
// identical scenario on a deployed site specified on the command line.
const {createServer} = require('node:http')
const fs = require('node:fs/promises')
const path = require('node:path')
const root = path.resolve('build/site')
const types = {'.html':'text/html', '.css':'text/css', '.mjs':'text/javascript',
  '.wasm':'application/wasm', '.png':'image/png', '.jpg':'image/jpeg'}

module.exports = async function withSite(check) {
  const url = process.argv.slice(2).find(arg=>arg.startsWith('https://'))
  if (url) return check(new URL(url).origin)
  const server = createServer(async (req,res)=>{
    try {
      let file = new URL(req.url,'http://localhost').pathname
      if (file.endsWith('/')) file += 'index.html'
      const location = await fs.realpath(path.join(root,file))
      if (!location.startsWith(root+path.sep)) throw Error('Outside site')
      const data = await fs.readFile(location)
      res.setHeader('content-type',types[path.extname(location)] || 'application/octet-stream')
      res.end(data)
    } catch {
      res.writeHead(404)
      res.end()
    }
  })
  try {
    await new Promise((resolve,reject)=>{
      server.once('error',reject)
      server.listen(0,'127.0.0.1',resolve)
    })
    await check('http://127.0.0.1:'+server.address().port)
  } finally {
    server.close()
    server.closeAllConnections()
  }
}
