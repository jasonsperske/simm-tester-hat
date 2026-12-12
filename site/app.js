'use strict';
const $ = id => document.getElementById(id);
const paths = {
  wave:'M2 12h4l3-9 5 18 3-9h5',list:'M8 6h13M8 12h13M8 18h13M3 6h.1M3 12h.1M3 18h.1',
  book:'M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14',
  external:'M5 19 19 5M7 5h12v12',reset:'M3 4v6h6M3 10a9 9 0 1 1 2 8',
  power:'M12 2v10M6 5a9 9 0 1 0 12 0',
  chip:'M5 5h14v14H5zM9 9h6v6H9zM9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3',
  expand:'M4 9V4h5m6 0h5v5M4 15v5h5m6 0h5v-5',probe:'M2 22l6-6m-3-1 4 4m-2-3 10-13 4 4L8 17m6-10 3 3',
  controls:'M3 7h4m4 0h10M3 17h10m4 0h4M7 4h4v6H7zM13 14h4v6h-4z',
  info:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 11v5m0-9v.4',
  pause:'M8 5v14m8-14v14',play:'M6 4l13 8-13 8z',download:'M12 2v13m-5-5 5 5 5-5M3 15v6h18v-6',
  search:'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0m-2 5 6 6',
  git:'M9 22v-4c-4 1-4-2-6-2m12 6v-3q0-2-1-2c5-1 7-3 7-7q0-2-2-4l-.2-4-4 2q-3-1-6 0l-4-2V6q-2 2-2 4c0 4 2 6 7 7q-1 1-1 2'
};
function icon(name) {
  return '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+paths[name]+'"/></svg>';
}
document.querySelectorAll('[data-icon]').forEach(i=>i.innerHTML=icon(i.dataset.icon));
const labels = {
  PI_5V:'Pi input',MOD_5V:'Module supply',V1V1:'FPGA core',V2V5:'Auxiliary rail',V3V3:'I/O rail',GND:'Ground',
  SW_5V:'Switch output',VSENSE:'Supervisor divider',CLK25:'FPGA clock',RAS_N:'Row strobe',CAS_N:'Column strobe',
  WE_N:'Write enable',CASP_N:'Parity strobe',FAULT_N:'Switch fault',SW_EN:'Switch enable',
  BUS_BLOCK:'Bus isolation',MOD_OK:'Power good',PIN24:'A11 link open',DP:'Parity in',QP:'Parity out'
};
const short = n=>({MOD_5V:'MOD 5V',PI_5V:'Pi 5V',V3V3:'3.3V',V1V1:'1.1V',V2V5:'2.5V',CLK25:'CLK25',SW_5V:'SW 5V'}[n]||n.replace(/^(.*)_N$/,'/$1'));
const net = id=>board.pads[id][0];
const nameOf = n=>labels[n] || (n.startsWith('DQ')?'Data bit '+n.slice(2):'Address '+n.slice(1));
const state = {power:true, trip:null, sample:10, play:true, id:'J4.1'};
let sim;
const extras = ['J2.2','R48.1','R48.2','R52.2','C46.1','C48.1','C37.1','J3.2','Y1.3','R6.2','R7.2','R8.2',
                'R9.2','U4.2','U12.4','U12.3','U16.4','R51.2'];
function options() {
  $('probe').replaceChildren();
  for (const [group,ids] of [['Board pads',extras],['Socket contacts',Array.from({length:30},(_,i)=>state.socket+'.'+(i+1))]]) {
    const el = document.createElement('optgroup');
    el.label = group;
    ids.forEach(id=>el.append(new Option(id+'  ·  '+nameOf(net(id)),id)));
    $('probe').append(el);
  }
  $('probe').value=state.id;
}
const colors={power:'#f8b86b',signal:'#6ed6ff',selected:'#c6f574'};
function drawBoard() {
  const w=$('canvas').clientWidth, h=$('canvas').clientHeight;
  if (!w || !h) return;
  const compact=w<510;
  const width=Math.min(w-(compact?38:205),(h-(compact?88:44))/.87);
  const height=width*.87, x0=(w-width)/2, y0=(h-height)/2;
  Object.assign($('assembly').style,{width:width+'px',height:height+'px'});
  const left=[state.socket+'.1','R7.2','R6.2','Y1.3','C46.1','C48.1','C37.1'];
  const right=['R8.2','U4.2','R48.1','R51.2','J3.2','J2.2'];
  const ids=[...left,...right];
  if (!ids.includes(state.id)) {
    // Suppress overlapping neighbours when selecting a densely pitched socket pin.
    ids.push(state.id);
  }
  const oldFocus=document.activeElement.dataset.probe;
  $('points').replaceChildren();
  let leaders='';
  ids.forEach((id,index)=>{
    const [n,x,y]=board.pads[id], active=id===state.id;
    const px=x0+x/100*width,py=y0+y/87*height;
    const color=active?colors.selected:rails.has(n)?colors.power:colors.signal;
    function add(kind,cx,cy) {
      const b=document.createElement('button');
      b.className=kind+(active?' active':'');
      b.style.cssText='left:'+cx+'px;top:'+cy+'px;--pin:'+color;
      b.dataset.probe=id;
      b.title=id+' · '+n+' · '+nameOf(n);
      b.setAttribute('aria-label',b.title);
      b.setAttribute('aria-pressed',active);
      if(kind==='marker') { b.textContent=short(n); b.tabIndex=-1; }
      if(active) b.style.zIndex=3;
      b.onclick=()=>choose(id);
      $('points').append(b);
    }
    const [,sx,sy]=board.pads[state.id];
    if(!active && Math.hypot((sx-x)*width/100,(sy-y)*height/87)<14) return;
    add('dot',px,py);
    if (!$('labels').checked || index>=left.length+right.length) return;
    const l=index<left.length, i=l?index:index-left.length;
    if (compact) {
      // Sparse labels leave the board tappable on phones.
      const order=[0,2,8,9,5,6,12,11].indexOf(index);
      if (order<0) return;
      const lx=w*(order%4+.5)/4,ly=order<4?20:h-20;
      leaders+='<path d="M'+lx+' '+ly+' L'+px+' '+py+'" stroke="'+color+'"/>';
      add('marker',lx,ly);
    } else {
      const lx=l?x0-58:x0+width+58;
      const ly=y0+height*(l?[.065,.19,.315,.435,.565,.735,.925]:[.065,.235,.40,.565,.735,.925])[i];
      const bend=l?x0-14:x0+width+14;
      leaders+='<path d="M'+lx+' '+ly+' H'+bend+' L'+px+' '+py+'" stroke="'+color+'"/>';
      add('marker',lx,ly);
    }
  });
  $('leaders').innerHTML='<g fill="none" opacity=".76" stroke-width="1.15">'+leaders+'</g>';
  if(oldFocus) $('points').querySelector('[data-probe="'+oldFocus+'"]')?.focus({preventScroll:true});
}
function choose(id) {
  state.id=id;
  $('probe').value=id;
  drawBoard(); drawScope(); read();
}
const baseChannels=['CLK25','RAS_N','CAS_N','WE_N','DQ0'];
const traceColors=['#73d7ff','#c4a2ff','#f4b66e','#ff8e9c','#68dfba'];
function drawScope() {
  const selected=net(state.id);
  const channels=[...baseChannels];
  if(!channels.includes(selected)) channels.push(selected);
  const width=$('plot').clientWidth;
  if(!width) return;
  const h=40+channels.length*36, dx=width/48;
  $('plot').style.height=h+'px';
  $('traces').setAttribute('viewBox','0 0 '+width+' '+h);
  let svg='';
  for(let t=0;t<48;t+=2) {
    const x=t*dx;
    svg+='<path stroke="'+(t%8?'#20282f':'#333e48')+'" d="M'+x+' 26V'+h+'"/>';
    if(!(t%(width<500?16:8))) svg+='<text x="'+(x+4)+'" y="15" fill="#92a0af" font-size="11" font-family="monospace">'+t*20+' ns</text>';
  }
  $('channels').replaceChildren();
  channels.forEach((n,k)=>{
    const color=n===selected?colors.selected:traceColors[k], y=48+k*36;
    const b=document.createElement('button');
    b.style.color=color; b.textContent=short(n);
    if(n===selected) b.className='active';
    b.onclick=()=>choose(n===selected?state.id:extras.find(id=>net(id)===n));
    b.title='Probe '+n;
    $('channels').append(b);
    svg+='<path stroke="#252e36" stroke-dasharray="2 4" d="M0 '+y+'H'+width+'"/>';
    let path='', z='', last=null;
    for(let i=0;i<48;i++){
      const bit=rails.has(n)?sim.read(state.id,i).voltage/5.25:sim.logic(n,i);
      const v=y+9-bit*18;
      if(bit===null) z+='M'+i*dx+' '+y+'h'+dx;
      else path+=(last===null?'M'+i*dx+' '+v:'V'+v)+'H'+(i+1)*dx;
      last=bit;
    }
    svg+='<path fill="none" stroke="'+color+'" stroke-width="1.8" d="'+path+'"/><path stroke="'+color+'" opacity=".6" stroke-dasharray="4 3" d="'+z+'"/>';
  });
  $('traces').innerHTML=svg;
  $('capture').textContent=state.mode+' · 960 ns capture · dashed = Z';
}
function read(){
  const n=net(state.id), v=sim.read(state.id,state.sample);
  $('voltage').textContent=v.voltage===null?'—':v.voltage.toFixed(3);
  $('zoomReadout').textContent=state.id+'  ·  '+n+'  ·  '+(v.voltage===null?'High Z':v.voltage.toFixed(3)+' V')+'  ·  '+state.sample*20+' ns';
  $('level').textContent=v.level==='Z'?'High Z':v.level;
  document.querySelector('.meter-line div').style.width=((v.voltage||0)/5.25*100)+'%';
  $('node').textContent=n;
  $('detail').textContent=rails.has(n)?Math.round(sim.current*1000)+' mA branch':state.sample*20+' ns';
  $('sample').value=state.sample;
  $('cursor').style.left=(state.sample+.5)/48*100+'%';
  $('cursor').firstChild.textContent=state.sample*20+' ns';
}
function conditions() {
  const socket=$('socket').value;
  if (state.id.startsWith('J1.')||state.id.startsWith('J4.')) state.id=socket+state.id.slice(2);
  if(state.socket!==socket){ state.socket=socket; options(); }
  state.mode=$('mode').value;
  state.load=+$('load').value;
  state.supply=+$('supply').value;
  sim=simulate(state);
  state.trip=sim.trip;
  $('ma').textContent=state.load.toLocaleString('en-US')+' mA';
  $('vin').textContent=(state.supply/100).toFixed(2)+' V';
  for (const r of [$('load'),$('supply')]) r.style.setProperty('--pos',100*(+r.value-r.min)/(r.max-r.min)+'%');
  $('status').textContent=state.trip?'Tripped':state.power?'Online':'Off';
  $('status').className='status '+(state.trip?'trip':state.power?'':'off');
  $('power').setAttribute('aria-pressed',sim.online);
  $('power').querySelector('span').textContent=state.trip?'Re-arm':state.power?'Power on':'Power off';
  $('fault').hidden=!state.trip;
  $('fault').textContent=state.trip+' · Module isolated. Adjust settings, then re-arm.';
  drawBoard();drawScope();read();
}
function playing(on) {
  state.play=on;
  $('play').firstChild.innerHTML=icon(on?'pause':'play');
  $('play').lastChild.textContent=on?'Pause':'Play';
}
$('power').onclick=()=>{state.power=!!state.trip||!state.power;state.trip=null;conditions();};
$('reset').onclick=()=>{
  for (const id of ['load','supply']) $(id).value=$(id).defaultValue;
  $('socket').selectedIndex=$('mode').selectedIndex=0;
  $('labels').checked=true;
  Object.assign(state,{power:true,trip:null,id:'J4.1',sample:10,socket:null});
  playing(!matchMedia('(prefers-reduced-motion: reduce)').matches);conditions();
};
$('play').onclick=()=>playing(!state.play);
$('sample').oninput=()=>{playing(false);state.sample=+$('sample').value;read();};
$('sample').onpointerdown=()=>playing(false);
$('probe').onchange=()=>choose($('probe').value);
$('labels').onchange=drawBoard;
$('expand').onclick=()=>{
  const full=document.querySelector('.board').classList.toggle('full');
  $('expand').title=full?'Close expanded board':'Expand board';
  $('expand').setAttribute('aria-label',$('expand').title);
};
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&document.querySelector('.full')) $('expand').click();});
for(const id of ['load','supply','socket','mode']) $(id).oninput=conditions;
setInterval(()=>{
  if(state.play && state.power && !$('bench').hidden && !document.hidden) {
    state.sample=(state.sample+1)%48;
    read();
  }
},180);

const groups=new Map();
for(const part of board.parts){
  const key=JSON.stringify([part.value,part.footprint,part.side,part.fit]);
  if(!groups.has(key)) groups.set(key,{...part,refs:[]});
  groups.get(key).refs.push(part.ref);
}
const dnp=board.parts.filter(p=>p.fit==='DNP').length;
$('totals').textContent=board.parts.length+' placements · '+(board.parts.length-dnp)+' fitted · '+dnp+' do not populate';
for(const c of new Set(board.parts.map(p=>p.category))) $('category').append(new Option(c,c));
function filter(){
  const q=$('search').value.trim().toLowerCase();
  const exact=board.parts.some(p=>p.ref.toLowerCase()===q);
  let count=0;
  $('parts').replaceChildren();
  for(const g of groups.values()){
    if($('category').value && g.category!==$('category').value) continue;
    if($('fit').value && g.fit!==$('fit').value) continue;
    const match=[g.category,g.value,g.footprint,g.side,g.fit].join(' ').toLowerCase().includes(q);
    const refs=exact?g.refs.filter(r=>r.toLowerCase()===q):match?g.refs:g.refs.filter(r=>r.toLowerCase().includes(q));
    if(!refs.length) continue;
    const row=$('parts').insertRow();
    for(const field of [g.value,refs.join(', '),refs.length,g.footprint,g.side,g.fit]) row.insertCell().textContent=field;
    const item=document.createElement('small');
    item.textContent=g.category;
    row.cells[0].append(item);
    if(g.fit==='DNP') row.cells[5].className='dnp';
    count+=refs.length;
  }
  $('results').textContent=count?count+' placements in '+$('parts').rows.length+' groups':'No matching components. Clear your search or filters.';
}
for(const id of ['search','category','fit']) $(id).oninput=filter;
filter();
const root='https://github.com/jasonsperske/simm-tester-hat/blob/main/';
for(const [text,href] of [['Schematic PDF','schematic.pdf'],['Assembly and copper PDF','layers.pdf'],['Printable fit template','fit.svg'],
  ['KiCad board',root+'hardware/simm-tester.kicad_pcb'],['Socket selection',root+'hardware/design.md'],
  ['Power and routing',root+'hardware/layout.md'],['Controller RTL',root+'hardware/rtl/dram_controller.v'],['Pi bench driver',root+'software/bench.md']]){
  const link=document.createElement('a');
  link.href=href;link.textContent=text;
  const arrow=document.createElement('i');arrow.innerHTML=icon('external');link.append(arrow);
  $('resources').append(link);
}
function navigate(){
  const page=['bom','reference'].includes(location.hash.slice(1))?location.hash.slice(1):'bench';
  document.querySelectorAll('main section').forEach(s=>s.hidden=s.id!==page);
  document.querySelectorAll('nav a').forEach(a=>{
    a.classList.toggle('active',a.hash==='#'+page);
    if(a.classList.contains('active')){
      a.setAttribute('aria-current','page');
      document.title='SIMM Tester · '+a.textContent;
    }else a.removeAttribute('aria-current');
  });
  window.scrollTo(0,0);
  drawBoard();drawScope();
}
window.onhashchange=navigate;
$('reset').click();
navigate();
new ResizeObserver(()=>{drawBoard();drawScope();read();}).observe($('canvas'));
