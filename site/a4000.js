'use strict';
const el = id => document.getElementById(id);
let active='A', timer;
const channels=['A','B'];
for(const ch of channels){
  simm.pins.forEach((net,i)=>el('ch'+ch).add(new Option((i+1)+' · '+net,i+1)));
  el('ch'+ch).value=ch==='A'?40:2;
  el('use'+ch).onclick=()=>{active=ch; draw()};
}
for(let m=15;m>0;m--){
  const bytes = [0,1,2,3].filter(i=>m & (1<<i));
  el('mask').add(new Option(m===15?'All bytes':'Byte '+bytes.join(' + '),m));
}
for(let n=72;n>=1;n--){
  const button=document.createElement('button');
  button.innerHTML=n+'<strong>'+simm.pins[n-1].replace('MOD_5V','5V')+'</strong>';
  button.id='pin'+n;
  button.onclick=()=>{el('ch'+active).value=n; draw();
    el('timing').scrollIntoView({block:'nearest'})};
  el('contacts').append(button);
}

const contact=ch=>+el('ch'+ch).value;
const netFor=ch=>simm.pins[contact(ch)-1];
const scope=el('timing');
const cursor=el('sample72');

function trace(name,values,color){
  const row=document.createElement('div');
  row.className='trace72';
  const sample=values[+cursor.value];
  const y=v=>v==='H'||v==='5 V'?5:v==='L'||v==='0 V'?23:14;
  const paths=values.map((v,i)=>{
    const edge=i && values[i-1]!==v?'M'+i*10+' '+y(values[i-1])+'V'+y(v):'';
    const dash=v==='NC'||v==='Z'?'stroke-dasharray="3 3"':'';
    return '<path d="'+edge+'M'+i*10+' '+y(v)+'h10" '+dash+'/>';
  });
  row.style.color=color;
  row.innerHTML='<span>'+name+'</span><b>'+sample+'</b>'+
    '<svg viewBox="0 0 100 28" preserveAspectRatio="none" aria-hidden="true">'+paths.join('')+'</svg>';
  scope.append(row);
}

function draw(){
  const key=['write','rank','parity','mask'].map(id=>el(id).value).join('-');
  const frames=simm.cycles[key];
  const index=+cursor.value;
  const states=net=>frames.map(f=>level(net,f,+el('parity').value));
  for(const ch of channels) el('use'+ch).setAttribute('aria-pressed',active===ch);
  for(let n=1;n<=72;n++){
    const button=el('pin'+n);
    button.setAttribute('aria-pressed',n===contact(active));
    button.dataset.channels=channels.filter(c=>contact(c)===n).join('');
  }
  el('probe').textContent=channels.map(c=>c+' · '+contact(c)+' '+netFor(c)).join('   /   ');
  scope.replaceChildren();
  scope.style.setProperty('--sample',(index*10+5)+'%');
  for(const ch of channels) trace(ch+' '+netFor(ch),states(netFor(ch)),ch==='A'?'var(--lime)':'var(--sig)');
  for(const net of ['RAS0_N','RAS1_N','RAS2_N','RAS3_N','CAS0_N','CAS1_N','CAS2_N','CAS3_N','WE_N']){
    trace(net,states(net),'#aab6c8');
  }
  el('stamp').textContent=index*40+' ns';
  cursor.setAttribute('aria-valuetext',el('stamp').textContent);
  el('reading').textContent='Addr 0x'+frames[index][0].toString(16).toUpperCase()+
    ' · '+channels.map(c=>netFor(c)+' = '+states(netFor(c))[index]).join(' · ');
}

function pause(){
  clearInterval(timer);
  timer=null;
  el('play').textContent='Play';
}
el('play').onclick=()=>{
  if(timer) return pause();
  el('play').textContent='Pause';
  timer=setInterval(()=>{cursor.value=(+cursor.value+1)%10;draw()},550);
};
cursor.oninput=()=>{pause();draw()};
function seek(event){
  const box=scope.querySelector('svg').getBoundingClientRect();
  cursor.value=Math.floor(10*(event.clientX-box.left)/box.width);
  cursor.oninput();
}
scope.onpointerdown=event=>{
  scope.setPointerCapture(event.pointerId);
  seek(event);
};
scope.onpointermove=event=>{if(scope.hasPointerCapture(event.pointerId)) seek(event)};
document.querySelectorAll('.controls select,.channels select').forEach(select=>select.onchange=draw);
el('view').onchange=()=>{
  const view=el('view');
  el('render').alt='Six-layer 72-pin tester, '+view.selectedOptions[0].text+' view';
  el('full').href=el('render').src='72-'+view.value+'.png';
};
draw();
