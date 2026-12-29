// Compare retouched and untouched science values with the CLI on each
// visit in the field protocol. Input FLTs never enter the web artifact.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {mkdtemp,readFile,rm} from 'node:fs/promises'
import {tmpdir} from 'node:os'
import {execFileSync} from 'node:child_process'
import path from 'node:path'
import {execute} from '../build/site/host/task.mjs'

const root=path.resolve(process.argv[2])
const report=JSON.parse(await readFile(path.join(root,'report.json')))
const cli=path.resolve(process.argv[3])
const recipes={denoise:'denoise=0.5',stars:'stars=1',starless:'starless=1',starmask:'starmask=0.5',range:'range=0.5'}
const digest=data=>createHash('sha256').update(data).digest('hex')
const samples=1014*1014
function pixels(buf){
  const cards=buf.subarray(0,2880).toString('ascii')
  assert.match(cards,/BITPIX\s*=\s*-32\b/)
  assert.match(cards,/NAXIS1\s*=\s*1014\b/)
  assert.match(cards,/NAXIS2\s*=\s*1014\b/)
  assert.match(cards,/END {77}/)
  assert.ok(buf.length>=2880+samples*4)
  return buf.subarray(2880,2880+samples*4)
}

assert.equal(digest(await readFile(cli)),report.cli)
async function reopen(image,kind,buf){
  const temp=await mkdtemp(path.join(tmpdir(),'tarantula-'))
  try{
    const out=path.join(temp,'original.fit')
    execFileSync(cli,['process',path.join(root,image.id,kind,'input.fit'),out],{cwd:temp,timeout:120000})
    const converted=pixels(await readFile(out))
    const stored=pixels(buf)
    let zeroSigns=0
    for(let i=0;i<stored.length;i+=4){
      if(stored.readUInt32BE(i)!==converted.readUInt32BE(i)){
        // Physical input is stored * BSCALE + BZERO, with omitted
        // BZERO equal to +0. Preserve the raw difference in the log.
        assert.equal(stored.readUInt32BE(i),0x80000000)
        assert.equal(converted.readUInt32BE(i),0)
        zeroSigns++
      }
    }
    console.log(image.id,kind,'stored negative zeros converted to positive zero',zeroSigns)
    return digest(converted)
  } finally {await rm(temp,{recursive:true,force:true})}
}

for(const variant of ['web','site']){
  const module=await readFile('build/'+variant+'/engine.wasm')
  const engine=await WebAssembly.compile(module)
  console.log(variant,digest(module))
  for(const image of report.images)for(const kind of ['original','added']){
    const stamp=image[kind]
    assert.equal(stamp.samples,samples)
    const source=async name=>{
      const data=await readFile(path.join(root,image.id,kind,name+'.fit'))
      assert.equal(digest(data),stamp.sha256[name])
      return data
    }
    const input=await source('input')
    const run=expr=>execute(engine,{files:[new Blob([input])],symbol:'bm_run',
      argument:'mean,off\n'+expr,a:4,b:93,header:8192,capacity:samples*12+8388608})
    const frames={}
    for(const [name,recipe] of Object.entries(recipes)){
      const actual=pixels(Buffer.from((await run(recipe)).bytes))
      assert.equal(digest(actual),digest(pixels(await source(name))),name)
      frames[name]=actual
    }
    const sum=pixels(await source('sum'))
    for(let i=0;i<sum.length;i+=4){
      const combined=Math.fround(frames.stars.readFloatBE(i)+frames.starless.readFloatBE(i))
      assert.ok(combined===sum.readFloatBE(i))
    }
    for(const {expr} of stamp.refusals)await assert.rejects(run(expr))
    assert.equal(digest(pixels(Buffer.from((await run('')).bytes))),await reopen(image,kind,input))
    console.log(image.id,kind,'five outputs, recombination, unsafe controls and reopen exact')
  }
}
