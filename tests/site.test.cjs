const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const read = name => fs.readFileSync('build/pages/'+name,'utf8');
const {board,simulate} = vm.runInNewContext(read('board-data.js')+'\n'+read('model.js')+'\n;({board,simulate})');
const bench = opts=>simulate({load:450,supply:500,power:true,socket:'J4',mode:'Read',...opts});

test('all placements and do-not-populate status match the CSV',()=>{
  const csv=read('bom.csv').trim().split(/\r?\n/);
  assert.equal(csv.length,149);
  assert.equal(board.parts.length,148);
  assert.equal(board.parts.filter(p=>p.fit==='DNP').length,1);
  assert.ok(csv.some(line=>line.startsWith('R20,') && line.endsWith(',DNP')));
});
test('the socket selector projects the same 30 nets with a 12 mm offset',()=>{
  for(let i=1;i<=30;i++){
    const [na,xa,ya]=board.pads['J1.'+i], [nb,xb,yb]=board.pads['J4.'+i];
    assert.equal(na,nb);assert.equal(xa,xb);assert.equal(ya-yb,12);
    for(const mode of Object.keys(board.frames)){
      const sim=bench({mode});
      for(let t=0;t<48;t++){
        const {voltage,level}=sim.read('J4.'+i,t);
        assert.ok(level==='Z'?voltage===null:Number.isFinite(voltage));
      }
    }
  }
});
test('switch and shunt cause load-dependent drop with distinct J1 and J4 paths',()=>{
  const a=bench(),b=bench({load:950});
  assert.ok(b.read('J4.1',0).voltage<a.read('J4.1',0).voltage);
  assert.equal(a.read('J2.2',0).voltage,5);
  assert.equal(a.read('J3.2',0).voltage,0);
  assert.ok(Math.abs(a.read('R48.1',0).voltage-a.read('R48.2',0).voltage-.009)<1e-10);
  assert.ok(bench({socket:'J1'}).moduleV>a.moduleV);
});
test('overload, undervoltage, power off and explicit restart',()=>{
  const tripped=bench({load:1295});
  assert.equal(tripped.trip,'Overcurrent');
  assert.equal(tripped.moduleV,0);
  assert.equal(tripped.logic('RAS_N',6),null);
  assert.equal(tripped.logic('BUS_BLOCK',10),1);
  assert.equal(bench({trip:tripped.trip}).online,false);
  assert.equal(bench({supply:450}).trip,'Undervoltage');
  assert.equal(bench({power:false}).read('C48.1',0).voltage,0);
  assert.equal(bench({trip:null}).online,true);
});
test('captured read/write timing, startup refresh and high impedance',()=>{
  const r=bench(), w=bench({mode:'Write'}), f=bench({mode:'Refresh'});
  assert.equal(r.read('R7.2',10).level,'LOW');
  assert.equal(r.read('R8.2',10).level,'HIGH');
  assert.equal(w.read('R8.2',10).level,'LOW');
  assert.equal(r.read('U4.2',0).level,'Z');
  assert.equal(r.read('U4.2',10).level,'HIGH');
  assert.equal(r.read('J4.24',10).level,'Z');
  assert.equal(w.read('J4.29',10).level,'HIGH');
  for(let t=0;t<48;t++) assert.equal(f.logic('CAS_N',t),1);
});

test('72-pin captures cover both ranks and every nonempty byte selection',()=>{
  const {cycles,pins}=vm.runInNewContext(read('cycles.js')+'\n;simm');
  assert.equal(pins.length,72);
  assert.equal(Object.keys(cycles).length,120);
  for(const [key,frames] of Object.entries(cycles)){
    const [write,rank,parity,mask]=key.split('-').map(Number);
    const transfer=frames.filter(f=>f[2]!==15);
    assert.equal(transfer.length,3);
    for(const [addr,ras,cas,we,wr,rd,dp,word] of transfer){
      assert.equal(addr,0x355);
      assert.equal(ras,rank?5:10);
      assert.equal(cas,15^mask);
      assert.equal(we,1-write);
      assert.equal(wr,1-write);
      assert.equal(rd,write);
      assert.equal(dp,1-write*parity);
      assert.ok(Number.isInteger(word));
    }
  }
});

test('72-pin scope distinguishes bus release, lane masks, parity and rails',()=>{
  const {cycles,level}=vm.runInNewContext(read('cycles.js')+'\n'+read('levels72.js')+'\n;({cycles:simm.cycles,level})');
  const readAll=cycles['0-0-0-15'];
  assert.equal(level('CAS0_N',readAll[2],0),'H');
  assert.equal(level('DQ0',readAll[2],0),'Z');
  assert.equal(level('CAS0_N',readAll[4],0),'L');
  assert.equal(level('DQ0',readAll[4],0),'L');
  assert.equal(level('DQ0',cycles['0-0-0-2'][4],0),'Z');
  assert.equal(level('P0',readAll[4],0),'NC');
  assert.equal(level('P0',cycles['0-0-1-15'][4],1),'H');
  assert.equal(level('P3',cycles['1-1-1-15'][4],1),'H');
  assert.equal(level('MOD_5V',readAll[0],0),'5 V');
  assert.equal(level('GND',readAll[0],0),'0 V');
});

test('both benches share navigation and identify their own active tab',()=>{
  function header(file){
    const bar=read(file).match(/<header>.*?<\/header>/s)[0].replaceAll('index.html#','#');
    const active='class="active" aria-current="page" ';
    assert.equal(bar.split(active).length,2);
    assert.ok(bar.includes(active+'href="'+(file==='index.html'?'#bench':'a4000.html')+'"'));
    return bar.replace(active,'');
  }
  assert.equal(header('index.html'),header('a4000.html'));
});
