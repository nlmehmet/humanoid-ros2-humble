// Browser-to-physics qualification. Use a fresh server, with no other tab open.
const {chromium} = require('playwright')
const assert = require('node:assert/strict')
const pause = ms => new Promise(resolve => setTimeout(resolve, ms))
const norm = (a,b) => Math.hypot(a.x-b.x,a.y-b.y)
const delta = (a,b) => Math.atan2(Math.sin(a.yaw-b.yaw),Math.cos(a.yaw-b.yaw))
const report = {stops:[]}
const errors = []

async function exercise(p){
  const key=p.keyboard
  await p.addInitScript(()=>{
    window.samplePad=null
    Object.defineProperty(navigator,'getGamepads',{value:()=>[window.samplePad]})
  })
  p.on('pageerror',e=>errors.push(e.message))
  const url=process.env.PANEL_URL || 'http://127.0.0.1:8766/'
  const check=await p.request.get(url)
  assert((await check.text()).includes('<h1>Wheeled humanoid</h1>'),'Check PANEL_URL against the wheeled console')
  await p.goto(url)
  const state=()=>p.evaluate(()=>last)
  async function until(test,why){
    const end=Date.now()+11000
    let s
    do{
      s=await state()
      if(s&&test(s))return s
      await pause(25)
    }while(Date.now()<end)
    throw Error(why+' '+JSON.stringify(s))
  }
  async function advance(seconds){
    const t=(await state()).t
    return until(s=>s.t>=t+seconds,'Clock stalled')
  }
  async function stop(label){
    const a=await until(s=>s.velocity.every(v=>!v),'zero '+label)
    const still=await until(s=>s.rates.every(r=>Math.abs(r)<.02),'braking '+label)
    assert(still.t-a.t<=1.5)
    const b=await advance(.4)
    const drift=norm(b,still),yaw=Math.abs(delta(b,still))
    assert(drift<.01 && yaw<.02)
    report.stops.push({label,braking_s:still.t-a.t,drift_m:drift,drift_rad:yaw})
    return b
  }
  await until(s=>s.armed,'arm')
  await p.waitForSelector('#scene canvas',{timeout:9000})
  const rightAngles=s=>s.arms==='ready' && ['left','right'].every(side=>
    Math.abs(s.joints[side+'_forearm_joint']+Math.PI/2)<.0001 &&
    Math.abs(s.joints[side+'_shoulder_joint'])<.0001 &&
    Math.abs(s.joints[side+'_upper_arm_joint'])<.0001)
  const angles=s=>['left','right'].map(side=>-s.joints[side+'_forearm_joint']*180/Math.PI)
  report.starting_elbows_deg=angles(await until(rightAngles,'initial elbow angles'))
  const start=await state()
  await p.click('#trip')
  const outgoing=await until(s=>s.x-start.x>.38 && s.rates.every(v=>v>3.5),'demo forward')
  let far=outgoing
  const incoming=await until(s=>{
    if(s.x>far.x)far=s
    return s.rates.every(v=>v< -3.5)&&far.x-s.x>.35
  },'demo reverse')
  await p.waitForFunction(()=>trip===null,null,{timeout:14000})
  const initial=await until(s=>s.rates.every(v=>Math.abs(v)<.02),'demo stopped')
  assert(far.x-start.x>.86 && far.x-initial.x>.86 && norm(initial,start)<.085)
  assert(Math.abs(delta(initial,start))<.01 && Math.abs(incoming.y-start.y)<.01)
  report.demo={start_s:start.t,end_s:initial.t,forward_m:far.x-start.x,
    reverse_m:far.x-initial.x,final_error_m:norm(initial,start)}
  await p.click('#arms [value=greet]')
  await p.click('#head [value=left]')
  const pose=await until(s=>Math.abs(s.joints.right_forearm_joint+1.83)<.02 &&
    Math.abs(s.joints.neck_yaw_joint-.75)<.02,'gesture')
  report.neck_rad=pose.joints.neck_yaw_joint
  report.elbow_rad=pose.joints.right_forearm_joint
  await p.click('#head [value=center]')
  await p.click('#arms [value=ready]')
  await until(rightAngles,'90 degree selection')
  await key.down('w')
  const fwd=await until(s=>s.x-initial.x>=.31,'forward')
  assert(fwd.rates.every(r=>r>3.5))
  assert(rightAngles(fwd))
  report.driving_elbows_deg=angles(fwd)
  if(process.env.SNAPSHOT)await p.screenshot({path:process.env.SNAPSHOT})
  await key.down('s');await key.up('w')
  let peak=fwd.x
  const rev=await until(s=>{
    peak=Math.max(peak,s.x)
    return peak-s.x>=.26 && s.rates.every(r=>r< -3.5)
  },'reverse')
  report.forward_m=peak-initial.x
  report.reverse_m=peak-rev.x
  await key.up('s')
  let base=await stop('release')
  for(const [k,sign] of [['q',1],['d',-1]]){
    await key.down(k)
    const mid=await until(s=>sign*delta(s,base)>.55,'pivot '+k)
    assert(mid.rates[0]*sign<0 && mid.rates[1]*sign>0)
    await key.up(k)
    const end=await stop(k)
    report[k+'_turn_rad']=delta(end,base)
    report[k+'_shift_m']=norm(end,base)
    assert(norm(end,base)<.05)
    base=end
  }
  await p.click('#arms [value=rest]')
  await until(s=>Math.abs(s.joints.left_forearm_joint)<.001,'straight arm option')
  await key.down('w');await key.down('a')
  const arc=await until(s=>delta(s,base)>.4 && norm(s,base)>.12,'combined')
  assert(arc.rates[1]>arc.rates[0] && arc.rates[0]>0)
  report.arc_m=norm(arc,base)
  await key.down('Space')
  await until(s=>!s.armed,'space disarm')
  await stop('space')
  report.reset_elbows_deg=angles(await until(rightAngles,'90 degree reset'))
  await key.up('w');await key.up('a');await key.up('Space')
  await until(s=>s.armed,'rearm')
  await key.down('w')
  await until(s=>s.rates[0]>3,'motion before focus loss')
  await p.evaluate(()=>window.dispatchEvent(new Event('blur')))
  await stop('blur');await key.up('w')
  const rect=await p.locator('#W').boundingBox()
  await p.mouse.move(rect.x+12,rect.y+12);await p.mouse.down()
  await until(s=>s.rates[1]>3,'pointer')
  await p.mouse.move(1,1);await p.mouse.up()
  await stop('pointer release')
  const pad=(on)=>p.evaluate(on=>{
    window.samplePad={connected:true,mapping:'standard',index:0,
      axes:[0,-.86,-.55],buttons:[{},{},{},{},{pressed:on}]}
  },on)
  await pad(false);await advance(.25)
  await pad(true)
  await until(s=>s.source==='gamepad' && s.rates[1]>4,'gamepad')
  await pad(false)
  await stop('LB release')
  await key.down('w')
  await until(s=>s.rates[0]>3.5,'before network outage')
  const cutoff=await state()
  await p.route('**/drive',r=>r.abort())
  await pause(1100)
  await p.unroute('**/drive')
  const after=await until(s=>s.t>cutoff.t && !s.velocity[0],'lost command')
  report.outage_travel_m=norm(after,cutoff)
  const recovered=await stop('network loss')
  assert(norm(recovered,cutoff)<.38)
  report.stops.at(-1).braking_s=null // panel offline during braking, use drive.csv
  await key.up('w')
  report.peak_tilt_rad=(await state()).peak
  assert(report.peak_tilt_rad<.1)
  assert.deepEqual(errors,[])
  await p.click('#finish')
  await until(s=>s.finished||s.ending,'end session')
  console.log(JSON.stringify(report,null,2))
}

;(async()=>{
 const b=await chromium.launch({channel:process.env.BROWSER_CHANNEL||undefined,
     headless:true,args:['--enable-unsafe-swiftshader']})
 try{await exercise(await b.newPage({viewport:{width:1220,height:780}}))}
 finally{await b.close()}
})().catch(e=>{console.error(e,report);process.exitCode=1})
