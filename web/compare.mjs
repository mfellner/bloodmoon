// Local integration tests only. Never included in the website.
import {createHash} from 'node:crypto'
import {execFileSync} from 'node:child_process'
import {mkdtempSync, mkdirSync, readFileSync, writeFileSync, rmSync} from 'node:fs'
import {resolve, join} from 'node:path'
import {tmpdir} from 'node:os'
import assert from 'node:assert/strict'
import {execute} from '../build/site/host/task.mjs'

const corpus = JSON.parse(readFileSync(new URL('./corpus-v1.json',import.meta.url)))
const filesFor = key => corpus.fields.find(field=>field.variable===key).files
const cli = resolve(process.env.BLOODMOON_CLI || 'build/BloodMoon.app/Contents/MacOS/bloodmoon')
const siril = process.env.SIRIL_CLI || 'siril-cli'
const engine = await WebAssembly.compile(readFileSync('build/site/engine.wasm'))
const root = mkdtempSync(join(tmpdir(),'bloodmoon-check-'))
function run(cwd,program,...args) {
  return execFileSync(program,args,{cwd,encoding:'utf8',timeout:90000,stdio:'pipe'}).trim()
}
function reference(dir,body,version='1.4.0') {
  const script=join(dir,'check.ssf'), config=join(dir,'check.cfg')
  writeFileSync(script,'requires '+version+'\nset32bits\n'+body+'\n')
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
  return {shape,samples,offset}
}
async function compare(dir,name,files,argument,exact=false) {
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
  if(exact) assert.equal(Math.max(delta,web),0)
  else assert.ok(delta<1e-6 && web<1e-6)
}

try {
  console.log(run(root,cli,'--version'),run(root,siril,'--version'))
  const commands = ['mirrorx','mirrory','rotate 180','crop 1 2 6 6','binxy 2','fmul 1.25','offset -655','threshlo 10000','threshhi 50000']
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
  // A square would hide the crop difference. Use signed, non-square data
  // with samples on both sides of the thresholds and above display white.
  const turns = [
    ['neg','neg'], ['thresh','thresh 123 57899'],
    ['quarter','rotate 90 -nocrop'], ['half','rotate 180 -nocrop'],
    ['threequarter','rotate 270 -nocrop'],
    ['signed','rotate 90 -nocrop\nneg\nthresh 0 65535\ncrop 1 2 5 7']
  ]
  for (const planes of [1,3]) {
    const dir=join(root,'signed-'+planes)
    mkdirSync(dir)
    run(root,cli,'process','pattern.fit',join(dir,'input.fit'),'crop=1,2,11,7',...(planes===1?['mono']:[]))
    const src=readFileSync(join(dir,'input.fit'))
    const {shape,offset}=decode(src)
    assert.deepEqual(shape,[11,7,planes])
    assert.ok(offset>0 && src.length>=offset+11*7*planes*4)
    for (let i=0;i<11*7*planes;i++) src.writeFloatBE(((i*97)%271-63)/128,offset+4*i)
    writeFileSync(join(dir,'input.fit'),src)
    reference(dir,turns.map(([name,op])=>'load input.fit\n'+op+'\nsave ref'+name).join('\n'),'1.4.6')
    for (const [name,op] of turns) {
      writeFileSync(join(dir,'steps.ssf'),'requires 1.4.6\nset32bits\n'+op+'\n')
      const recipe=run(dir,cli,'migrate','steps.ssf')
      run(dir,cli,'process','input.fit','bm'+name+'.fit','@steps.ssf')
      await compare(dir,name,['input.fit'],'mean,off\n'+recipe,true)
    }
    writeFileSync(join(dir,'steps.ssf'),'neg\nthresh 0 65535\nsave different.fit\n')
    const prior=readFileSync(join(dir,'bmsigned.fit'))
    assert.throws(()=>run(dir,cli,'process','input.fit','bmsigned.fit','@steps.ssf','--force'))
    assert.deepEqual(readFileSync(join(dir,'bmsigned.fit')),prior)
    assert.deepEqual(readFileSync(join(dir,'input.fit')),src)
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
  if (process.env.NARROWBAND_DIR) {
    const dir=join(root,'narrowband')
    mkdirSync(dir)
    const inputs=filesFor('NARROWBAND_DIR').map(f=>f.name)
    const hashes=filesFor('NARROWBAND_DIR').map(f=>f.sha256)
    const files=inputs.map((name,i)=>{
      const data=readFileSync(join(process.env.NARROWBAND_DIR,name))
      assert.equal(createHash('sha256').update(data).digest('hex'),hashes[i])
      writeFileSync(join(dir,name),data)
      return new Blob([data])
    })
    reference(dir,'rgbcomp sii.fits halpha.fits oiii.fits -nosum -out=result')
    const referencePixels=decode(readFileSync(join(dir,'result.fit')))
    for (const [mode,start,order] of [['sho:SHO',0,[0,1,2]],['hoo:HO',1,[1,2,2]]]) {
      const file=mode.slice(0,3)+'.fit'
      run(dir,cli,'stack',mode,file,...inputs.slice(start))
      const master=readFileSync(join(dir,file))
      const native=decode(master)
      const {bytes}=await execute(engine,{files:files.slice(start),symbol:'bm_run',argument:mode+',off\n',a:4,b:93,header:8192,capacity:4000000})
      assert.ok(master.equals(Buffer.from(bytes)))
      assert.deepEqual(native.shape,[512,512,3])
      let delta=0,relative=0
      for(let j=0;j<native.samples.length;j++){
        const expected=referencePixels.samples[order[Math.floor(j/262144)]*262144+j%262144]*65535
        const err=Math.abs(expected-native.samples[j])
        delta=Math.max(delta,err)
        relative=Math.max(relative,err/expected)
      }
      console.log(mode,'native and Wasm identical, Siril RGB channel max error',delta,'relative',relative)
      assert.ok(relative<3e-7)
    }
  }
  if (process.env.ASTEROID_DIR) {
    const dir=join(root,'asteroid')
    mkdirSync(dir)
    const inputs=filesFor('ASTEROID_DIR').map(({name,sha256:hash})=>{
      const data=readFileSync(join(process.env.ASTEROID_DIR,name))
      assert.equal(createHash('sha256').update(data).digest('hex'),hash,name)
      writeFileSync(join(dir,name),data)
      return name
    })
    reference(dir,'convert seq -out=.\nstack seq rej 0 0 -nonorm -out=reference')
    run(dir,cli,'stack','mean','plain.fit',...inputs)
    const baseline=decode(readFileSync(join(dir,'reference.fit')))
    const plain=decode(readFileSync(join(dir,'plain.fit')))
    assert.deepEqual(baseline.shape,[1024,1024,1])
    let worst=0
    for(let i=0;i<plain.samples.length;i++) worst=Math.max(worst,Math.abs(baseline.samples[i]*65535-plain.samples[i]))
    console.log('Asteroid unregistered mean, Siril max error in input units',worst)
    assert.ok(worst<0.001)
    const files=inputs.map(name=>new Blob([readFileSync(join(dir,name))]))
    const measurements=[]
    for(const [name,mode,rate] of [['fixed','mean','12,9.66667'],['follow','mean','12,9.66667,178,701'],['tiled','sigma','12,9.66667,178,701']]) {
      const file=name+'.fit'
      run(dir,cli,'stack',mode,file,'--track='+rate,...inputs)
      const master=readFileSync(join(dir,file))
      const {bytes}=await execute(engine,{files,symbol:'bm_run',argument:mode+',track:'+rate.replaceAll(',',':')+'\n',a:4,b:93,header:8192,capacity:5000000})
      assert.ok(master.equals(Buffer.from(bytes)),name+' asteroid output mismatch')
      const row=run(dir,cli,'photometry',file,'178','701','6').split('\n')[1].split(',').map(Number)
      const pixels=decode(master).samples, aperture=[], sky=[]
      for(let y=-12;y<=12;y++)for(let x=-12;x<=12;x++){
        const d=x*x+y*y, value=pixels[(701+y)*1024+178+x]
        if(d<=36) aperture.push(value)
        else if(d>=81 && d<=144) sky.push(value)
      }
      const sum=values=>values.reduce((a,b)=>a+b,0)
      const background=sum(sky)/sky.length
      const sigma=Math.sqrt(sum(sky.map(x=>(x-background)**2))/(sky.length-1))
      const flux=sum(aperture)-aperture.length*background
      const error=sigma*Math.sqrt(aperture.length*(1+aperture.length/sky.length))
      for(const [i,v] of [[4,flux],[9,sigma],[10,error],[11,flux/error]]) assert.ok(Math.abs(row[i]-v)<1e-8)
      console.log('Asteroid',name,'flux',row[4],'FWHM',row[8],'sky-only SNR',row[11],'native and Wasm identical')
      measurements.push(row)
    }
    assert.ok(measurements[1][8]<measurements[0][8])
    assert.ok(Math.abs(measurements[1][4]/measurements[0][4]-1)<0.05)
    assert.ok(Math.abs(measurements[1][1]-178)<0.5)
  }
  if (process.env.M13_DIR) {
    const dir=join(root,'M13')
    mkdirSync(dir)
    const names=filesFor('M13_DIR').map(({name,sha256:hash})=>{
      const data=readFileSync(join(process.env.M13_DIR,name))
      assert.equal(createHash('sha256').update(data).digest('hex'),hash,name)
      writeFileSync(join(dir,name),data)
      return name
    })
    reference(dir,'convert seq -out=.\nstack seq rej 0 0 -nonorm -out=reference')
    const files=names.map(name=>new Blob([readFileSync(join(dir,name))]))
    const raw=decode(readFileSync(join(dir,'reference.fit')))
    assert.deepEqual(raw.shape,[1392,1040,1])
    const report=run(dir,cli,'registration','correlation',...names)
    const rows=report.split('\n').slice(1).map(row=>row.split(','))
    const expected=[[0,0],[-12,1],[-24,3],[-35,4],[-46,4]]
    assert.equal(rows.length,5)
    for (const [i,row] of rows.entries()) {
      assert.ok(Number(row[8])>0.85)
      for (let j=0;j<2;j++) assert.ok(Math.abs(Number(row[6+j])-expected[i][j])<0.7)
    }
    console.log(report)
    for (const [mode,method] of [['mean','off'],['mean','correlation'],['sigma','correlation']]) {
      const file=mode+'-'+method+'.fit'
      run(dir,cli,'stack',mode,file,...(method==='off'?[]:['--correlation']),...names)
      const master=readFileSync(join(dir,file))
      const {bytes}=await execute(engine,{files,symbol:'bm_run',argument:mode+','+method+'\n',a:4,b:93,header:8192,capacity:8000000})
      assert.ok(master.equals(Buffer.from(bytes)),method+' native/wasm M13 output mismatch')
      const frame=decode(master)
      assert.deepEqual(frame.shape,raw.shape)
      if(method==='off') {
        const differences=[]
        for(let i=0;i<raw.samples.length;i++){
          const delta=Math.abs(raw.samples[i]*65535-frame.samples[i])
          if(delta>0.001) differences.push(i)
        }
        const idx=669*1392+1330
        assert.deepEqual(differences,[idx])
        assert.equal(frame.samples[idx],12)
        assert.ok(Math.abs(raw.samples[idx]*65535-20)<0.001)
      }
      console.log('M13',mode,method,master.length,'bytes, native and Wasm identical')
    }
  }
} finally {
  rmSync(root,{recursive:true,force:true})
}
