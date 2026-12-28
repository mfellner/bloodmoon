// Local integration tests only. Never included in the website.
import {execFileSync} from 'node:child_process'
import {mkdtempSync, mkdirSync, readFileSync, writeFileSync, rmSync} from 'node:fs'
import {resolve, join} from 'node:path'
import {tmpdir} from 'node:os'
import assert from 'node:assert/strict'
import {execute} from '../build/site/host/task.mjs'

const cli = resolve('build/BloodMoon.app/Contents/MacOS/bloodmoon')
const siril = process.env.SIRIL_CLI || 'siril-cli'
const engine = await WebAssembly.compile(readFileSync('build/site/engine.wasm'))
const root = mkdtempSync(join(tmpdir(),'bloodmoon-check-'))
function run(cwd,program,...args) {
  return execFileSync(program,args,{cwd,encoding:'utf8',timeout:90000,stdio:'pipe'}).trim()
}
function reference(dir,body) {
  const script=join(dir,'check.ssf'), config=join(dir,'check.cfg')
  writeFileSync(script,'requires 1.4.0\nset32bits\n'+body+'\n')
  writeFileSync(config,'')
  const log = run(dir,siril,'-d',dir,'-i',config,'-s',script)
  assert.match(log,/Script execution finished successfully/i)
}
function decode(b) {
  const cards = new Map()
  let offset=0
  for (;;) {
    assert.ok(offset+80<=b.length)
    const c=b.toString('ascii',offset,offset+80)
    offset+=80
    const key=c.slice(0,8).trim()
    if(key==='END') break
    cards.set(key,Number(c.slice(10).split('/')[0].trim()))
  }
  assert.equal(cards.get('BITPIX'),-32)
  assert.equal(cards.get('BSCALE')??1,1)
  assert.equal(cards.get('BZERO')??0,0)
  const shape=[cards.get('NAXIS1'),cards.get('NAXIS2'),cards.get('NAXIS3')??1]
  offset=Math.ceil(offset/2880)*2880
  const samples=Array.from({length:shape[0]*shape[1]*shape[2]},(_,i)=>b.readFloatBE(offset+i*4))
  assert.ok(samples.length>0)
  return {shape,samples}
}
async function compare(dir,name,files,argument) {
  const target=decode(readFileSync(join(dir,'ref'+name+'.fit')))
  const native=decode(readFileSync(join(dir,'bm'+name+'.fit')))
  const {bytes}=await execute(engine,{files:files.map(path=>new Blob([readFileSync(join(dir,path))])),
    symbol:'bm_run',argument,a:4,b:93,header:8192,capacity:1048576})
  const browser=decode(Buffer.from(bytes))
  assert.deepEqual(native.shape,target.shape)
  assert.deepEqual(browser.shape,target.shape)
  let delta=0, web=0
  for(let i=0;i<target.samples.length;i++){
    delta=Math.max(delta,Math.abs(native.samples[i]-target.samples[i]))
    web=Math.max(web,Math.abs(native.samples[i]-browser.samples[i]))
  }
  console.log(name,target.shape.join('×'),'Siril max error',delta,'Wasm max error',web)
  assert.ok(delta<1e-6 && web<1e-6)
}

try {
  console.log(run(root,cli,'--version'),run(root,siril,'--version'))
  const commands = ['mirrorx','mirrory','rotate 180','crop 1 2 6 6','binxy 2']
  const values = Array.from({length:256},(_,i)=>[i,i>>1,255-i]).flat()
  writeFileSync(join(root,'pattern.ppm'),Buffer.concat([Buffer.from('P6\n16 16\n255\n'),Buffer.from(values)]))
  run(root,cli,'process','pattern.ppm','pattern.fit')
  reference(root,commands.map(op=>'load pattern.fit\n'+op+'\nsave ref'+op.split(' ')[0]).join('\n'))
  for(const op of commands){
    const name=op.split(' ')[0]
    writeFileSync(join(root,'geometry.ssf'),op+'\n')
    const recipe=run(root,cli,'migrate','geometry.ssf')
    run(root,cli,'process','pattern.fit','bm'+name+'.fit','@geometry.ssf')
    await compare(root,name,['pattern.fit'],'mean,off\n'+recipe)
  }
  // Controlled fixtures test sample ordering and integration only.
  for(const scene of ['rgb','mono','moving']){
    const dir=join(root,scene)
    mkdirSync(dir)
    const inputs=[]
    for(let frame=0;frame<4;frame++){
      const buf=Buffer.alloc(64*64*3)
      for(let y=0;y<64;y++)for(let x=0;x<64;x++){
        const dx=x-30-(scene==='moving'?frame*2:0)
        const peak=180*Math.exp(-(dx*dx+(y-28)**2)/9)
        for(let c=0;c<3;c++)buf[(y*64+x)*3+c]=12+((x*13+y*3+frame*7)%11)+peak*(1-0.18*c)
      }
      const filename='light'+frame+'.fit'
      const ppm=join(root,'input.ppm')
      writeFileSync(ppm,Buffer.concat([Buffer.from('P6\n64 64\n255\n'),buf]))
      run(dir,cli,'process',ppm,filename,...(scene==='mono'?['mono']:[]))
      inputs.push(filename)
    }
    reference(dir,'convert seq -out=.\nstack seq rej 0 0 -nonorm -out=ref'+scene)
    run(dir,cli,'stack','mean','bm'+scene+'.fit',...inputs)
    await compare(dir,scene,inputs,'mean,off\n')
  }
} finally {
  rmSync(root,{recursive:true,force:true})
}
