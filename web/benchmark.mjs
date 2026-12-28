// macOS test harness only. No data or scripts from this directory ship to Pages.
import {createHash} from 'node:crypto'
import {execFileSync,spawnSync} from 'node:child_process'
import {existsSync,mkdirSync,mkdtempSync,readFileSync,rmSync,statSync,writeFileSync} from 'node:fs'
import {join,resolve} from 'node:path'
import {cpus,tmpdir} from 'node:os'
import assert from 'node:assert/strict'

const corpus=JSON.parse(readFileSync(new URL('./corpus-v1.json',import.meta.url)))
const cli=resolve('build/BloodMoon.app/Contents/MacOS/bloodmoon')
const fetchInputs=process.argv[2]==='--fetch'
assert.ok(process.argv.length===(fetchInputs?3:2),'Usage: node web/benchmark.mjs [--fetch]')
const root=mkdtempSync(join(tmpdir(),'bloodmoon-v1-'))
const hash=data=>createHash('sha256').update(data).digest('hex')
const median=a=>a.toSorted((x,y)=>x-y)[Math.floor(a.length/2)]
const read=(cmd,...args)=>execFileSync(cmd,args,{encoding:'utf8'}).trim()

function download({url,sha256}){
  const data=execFileSync('curl',['--proto','=https','--max-time','90','--retry','2','-fsSL',url],{maxBuffer:12<<20})
  assert.equal(hash(data),sha256,url)
  return data
}

function prepare(field){
  const dir=process.env[field.variable] || resolve('tracking/local/corpus-v1',field.id)
  console.log(field.credit,field.source)
  let archive
  for(const file of field.files){
    const path=join(dir,file.name)
    if(!existsSync(path)){
      assert.ok(fetchInputs,'Missing '+path+'. Set '+field.variable+' or review the source terms before using --fetch.')
      mkdirSync(dir,{recursive:true})
      if(field.archive && !archive){
        archive=join(root,field.id+'.zip')
        writeFileSync(archive,download(field.archive),{flag:'wx'})
      }
      const data=archive?execFileSync('unzip',['-p',archive,file.entry],{maxBuffer:12<<20}):download(file)
      assert.equal(hash(data),file.sha256,file.name)
      writeFileSync(path,data,{flag:'wx'})
    }
    assert.equal(hash(readFileSync(path)),file.sha256,file.name)
  }
  process.env[field.variable]=dir
}

function benchmark(field){
  const {warmups,runs}=corpus.benchmark
  const files=field.files.map(f=>resolve(process.env[field.variable],f.name))
  const times=[],memory=[]
  let digest
  for(let i=0;i<warmups+runs;i++){
    const cwd=mkdtempSync(join(root,field.id))
    const start=performance.now()
    const result=spawnSync('/usr/bin/time',['-l',cli,...field.args,...files],
      {cwd,encoding:'utf8',timeout:90000,env:{...process.env,LC_ALL:'C'}})
    const elapsed=performance.now()-start
    assert.equal(result.status,0,result.stderr)
    const output=join(cwd,'result.fit')
    const actual=hash(readFileSync(output))
    digest??=actual
    assert.equal(actual,digest,'Output changed between repeats')
    assert.match(read(cli,'info',output),/\d/)
    if(i<warmups) continue
    const peak=result.stderr.match(/(\d+)\s+maximum resident set size/)
    assert.ok(peak,'Expected macOS time -l')
    times.push(elapsed)
    memory.push(Number(peak[1]))
    if(i===warmups) console.log(field.id,'output bytes',statSync(output).size,'sha256',digest)
  }
  console.log(field.id,'median ms',median(times).toFixed(2),'median max RSS bytes',median(memory))
}

try {
  assert.equal(process.platform,'darwin')
  console.log('Corpus',corpus.version,read(cli,'--version'),read('git','rev-parse','--short','HEAD'),
    cpus()[0].model,'macOS',read('sw_vers','-productVersion'))
  for(const field of corpus.fields) prepare(field)
  execFileSync(process.execPath,['web/compare.mjs'],{stdio:'inherit',timeout:180000})
  for(const field of corpus.fields) benchmark(field)
} finally {
  rmSync(root,{recursive:true,force:true})
}
