'use strict';
const el = id => document.getElementById(id);
let pin = 40;
for(let m=15;m>0;m--){
  const bytes = [0,1,2,3].filter(i=>m & (1<<i));
  el('mask').add(new Option(m===15?'All bytes':'Byte '+bytes.join(' + '),m));
}
for(let n=72;n>=1;n--){
  const button=document.createElement('button');
  button.innerHTML=n+'<strong>'+simm.pins[n-1].replace('MOD_5V','5V')+'</strong>';
  button.id='pin'+n;
  button.onclick=()=>{pin=n; draw()};
  el('contacts').append(button);
}

function level(net,[addr,ras,cas,we,wr,rd,dp,word],parity){
  const bit = Number(net.match(/\d+/)?.[0]);
  const logic = value=>value?'H':'L';
  if(net==='GND') return '0 V';
  if(net==='MOD_5V') return '5 V';
  if(net==='WE_N') return logic(we);
  if(net.startsWith('RAS')) return logic(ras & (1<<bit));
  if(net.startsWith('CAS')) return logic(cas & (1<<bit));
  if(net.startsWith('A')) return logic(addr & (1<<bit));
  if(net==='NC'||net.startsWith('PD')) return 'NC';
  const check=net.startsWith('P');
  if(check && !parity) return 'NC';
  const lane=check?bit:Math.floor(bit/8);
  const driven=!(check?dp:wr) || (!rd && !(cas & (1<<lane)));
  if(!driven || word===null) return 'Z';
  return logic(Math.floor(word/2**(check?32+bit:bit))%2);
}

function draw(){
  const key=['write','rank','parity','mask'].map(id=>el(id).value).join('-');
  const frames=simm.cycles[key];
  const signal=simm.pins[pin-1];
  el('probe').textContent='Pin '+pin+' · '+signal;
  for(let n=1;n<=72;n++) el('pin'+n).setAttribute('aria-pressed',n===pin);
  const timing=el('timing');
  timing.replaceChildren();
  for(const net of new Set([signal,'RAS0_N','RAS1_N','RAS2_N','RAS3_N','CAS0_N','CAS1_N','CAS2_N','CAS3_N','WE_N','Time/ns'])){
    const row=document.createElement('div');
    row.className='trace72';
    row.textContent=net;
    frames.forEach((frame,i)=>{
      const cell=document.createElement('span');
      const state=net==='Time/ns'?i*40:level(net,frame,+el('parity').value);
      cell.className=state==='H'?'high':state==='L'?'low':'';
      cell.textContent=state;
      row.append(cell);
    });
    timing.append(row);
  }
  el('reading').textContent='Row 0x'+frames[0][0].toString(16)+' · Column 0x'+frames[3][0].toString(16)+
    ' · '+signal+' at 160 ns = '+level(signal,frames[4],+el('parity').value);
}
document.querySelectorAll('select').forEach(select=>select.onchange=draw);
draw();
