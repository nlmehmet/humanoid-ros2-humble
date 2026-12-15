"""Produce a local, self-contained chart from a validated run."""
from pathlib import Path
import csv, sys, math, json
run,out=map(Path,sys.argv[1:3])
actor=list(csv.DictReader((run/"motion.csv").open()))
angles=[round(math.degrees(max(float(r[k]) for r in actor)-min(float(r[k]) for r in actor)),2) for k in ("left_shoulder","right_shoulder","neck_yaw","head")]
corrections=[max(abs(float(r[k])) for r in actor) for k in ("ppo_pitch","ppo_roll")]
def read(name):
    with (run/name).open() as f: return list(csv.DictReader(f))
trial=read('trial.csv')
support=read('support.csv')
transfers=read('transfers.csv')
walk=[r for r in trial if r['phase']=='walk']
start=[r for r in trial if r['phase']=='bend'][-1]
stand=[r for r in trial if r['phase']=='stand'][-1]
samples=[]
for r,s in zip(walk,support,strict=True):
    assert float(s['time'])==float(r['time'])
    def val(k):
        v=float(r[k])
        return round(v,5) if math.isfinite(v) else None
    samples.append([round(float(r['time'])-float(start['time']),4),int(s['step']),val('left_fz'),val('right_fz'),val('cop_x'),val('cop_y'),val('margin')])
assert len(transfers)==20 and set(v[1] for v in samples)==set(range(1,21))
negative=sum(min(float(r["left_fz"]),float(r["right_fz"]))<0 for r in walk)
lowest=min(min(float(r["left_fz"]),float(r["right_fz"])) for r in walk)
stand_loads=[round(float(stand[k]),4) for k in ('left_fz','right_fz')]
missing=sum(v[6] is None for v in samples)
no_pressure=sum(None in v[4:6] for v in samples)
distance=float(walk[-1]['x'])-float(start['x'])
duration=samples[-1][0]
print('Last standing sample, left and right loads (N)',stand_loads)
print('Walk samples',len(samples),'undefined support margins',missing,'undefined pressure centres',no_pressure)
meta=dict(upper_body_range_deg=angles,ppo_peak_rad=corrections,negative_vertical_samples=negative,lowest_vertical_N=lowest,travel_m=distance,duration_s=duration,standing_loads_N=stand_loads,transfers=len(transfers),samples=len(samples),undefined_margin=missing,undefined_pressure=no_pressure)
(out/'summary.json').write_text(json.dumps(meta,indent=2))
peak=max(max(v[2:4]) for v in samples)
high=math.ceil(peak/20)*20
low=min(0,math.floor(min(min(v[2:4]) for v in samples)/20)*20)
def y(n):return round(248-222*(n-low)/(high-low),2)
def x(t):return round(t/duration*960+60,2)
def line(index):return ' '.join(f'{x(v[0])},{y(v[index])}' for v in samples)
grid=''
for n in range(low,high+1,40 if high-low>160 else 20):
    grid+=f'<path d="M60 {y(n)} H1020" stroke="#dce5ed"/><text x="49" y="{y(n)+5}" text-anchor="end">{n}</text>'
for i in range(0,int(duration)+1,5):
    grid+=f'<text x="{x(i)}" y="275" text-anchor="middle">{i}s</text>'
page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Foot loads during walking</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f2f5f7;color:#102d42;font:16px/1.5 'Segoe UI',sans-serif;font-variant-numeric:tabular-nums}
main{max-width:1130px;margin:auto;padding:28px}header{display:flex;gap:16px;justify-content:space-between;align-items:center;flex-wrap:wrap}small{color:#47677b;letter-spacing:.09em;font-size:12px;font-weight:700}
h1{font-size:clamp(26px,4vw,38px);letter-spacing:-.04em;line-height:1.1;margin:8px 0}h2{font-size:20px;margin:0}p{margin:8px 0;color:#426070}
section{background:white;border:1px solid #dbe5eb;border-radius:15px;padding:24px;margin-top:24px}strong{font-size:21px}b{font-weight:650}
svg{width:100%;display:block;cursor:crosshair;touch-action:pan-y}text{font:14px 'Segoe UI',sans-serif;fill:#547184}input{width:100%;accent-color:#194d6c}
#read{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:14px 0;background:#f3f7f9;padding:16px;border-radius:10px}
#read span{display:block;color:#547184;font-size:13px}#read b{font-size:19px}a{color:#0c5971;margin-right:18px}
.left{color:#00796d}.right{color:#bd4816}footer{font-size:14px;margin:18px 0}
</style><main>
<header><div><small>GAZEBO FORTRESS &nbsp; / &nbsp; HUMANOID &nbsp; / &nbsp; INTEGRATED</small><h1>How the feet share the load</h1></div>
""" + f"""<strong>{len(transfers)} transfers · {distance:.3f} m · {duration:.3f} s</strong></header>
<p><b>Whole-body movement.</b> Shoulder ranges were {angles[0]}° left and {angles[1]}° right. Neck yaw spanned {angles[2]}° and head pitch spanned {angles[3]}°.</p>
<p><b>Learned ankle corrections.</b> Peak requested pitch and roll changes were {1000*corrections[0]:.2f} and {1000*corrections[1]:.2f} milliradians. The original feedback loop stayed active.</p>
<p>Before the first step, the estimated vertical force was {stand_loads[0]:.2f} N on the left and {stand_loads[1]:.2f} N on the right.</p>
<section><header><h2>Estimated vertical force (N)</h2><b><span class="left">● Left foot</span> &nbsp; <span class="right">● Right foot</span></b></header>
<svg id="plot" viewBox="0 0 1050 290" role="img" aria-label="Vertical foot forces versus simulated walking time">{grid}
<polyline points="{line(2)}" stroke="#00796d" stroke-width="2" fill="none"/><polyline points="{line(3)}" stroke="#ce561c" stroke-width="2" fill="none"/>
<path id="cursor" d="M0 15V250" stroke="#153c54" stroke-width="1.5" stroke-dasharray="5 3"/></svg>
<input id="slider" type="range" min="0" max="{len(samples)-1}" value="0" aria-label="Inspect a walking sample">
<div id="read"></div><p>Move over the graph or use the slider to inspect a sample. Time begins at the end of the knee bend. The centre of pressure is given in world coordinates.</p></section>
<footer><h2>What this run verifies</h2>
<p>Replay confirmed all {len(transfers)} foot transfers. The contact geometry left the support margin undefined in {missing:,} of {len(samples):,} walking samples. The centre of pressure was undefined in {no_pressure:,} samples. Missing values are shown as dashes.</p>
<p><b>Check the estimates.</b> In {negative:,} of {len(samples):,} walking samples at least one foot had a negative estimated vertical force. The lowest reading was {lowest:.2f} N. These values are shown as recorded. They do not establish that the floor pulled down on a foot.</p>
<p>The observer estimates ground force from ankle sensors and foot acceleration. It omits angular inertia. Measuring its accuracy during walking requires independent force and moment data.</p>
<a href="motion.csv">PPO and joints</a><a href="trial.csv">Measurements</a><a href="support.csv">Foot contacts</a><a href="transfers.csv">Step results</a><a href="replay.log">Replay log</a></footer></main>
<script>const data={json.dumps(samples,allow_nan=False)},duration={duration};
""" + """
const el=id=>document.getElementById(id), plot=el('plot'), slider=el('slider');
function paint(i){
 const [t,k,l,r,cx,cy,m]=data[i];
 el('cursor').setAttribute('transform','translate('+(60+960*t/duration)+' 0)');
 const metric=(label,v,c='')=>'<div><span>'+label+'</span><b class="'+c+'">'+v+'</b></div>';
 el('read').innerHTML=metric('Step '+k+' of 20',t.toFixed(3)+' s')+metric('Left foot',l.toFixed(2)+' N','left')+metric('Right foot',r.toFixed(2)+' N','right')+metric('Pressure centre (x, y) · m',cx===null||cy===null?'—':cx.toFixed(3)+', '+cy.toFixed(3))+metric('Support margin',m===null?'—':(m*1000).toFixed(1)+' mm');
 slider.value=i;
}
function inspect(e){
 const box=plot.getBoundingClientRect(),t=((e.clientX-box.left)/box.width*1050-60)*duration/960;
 let a=0,b=data.length-1;
 while(a<b){let mid=(a+b)>>1;if(data[mid][0]<t)a=mid+1;else b=mid}
 paint(a>0 && t-data[a-1][0]<data[a][0]-t?a-1:a)
}
plot.onpointermove=inspect; plot.onpointerdown=inspect;slider.oninput=()=>paint(+slider.value);paint(Math.floor(data.length/40));
</script></html>"""
(out/'Foot loads.html').write_text(page,encoding='utf8')
print("Chart saved in",out/'Foot loads.html')
