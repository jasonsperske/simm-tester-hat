'use strict';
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
