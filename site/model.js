// Units: volts, amperes, ohms. Plane slopes are mV/A from the KiCad mesh.
const rails = new Set(['PI_5V','MOD_5V','GND','V3V3','V1V1','V2V5','SW_5V','VSENSE']);
function simulate({power, trip, load, supply, socket, mode}) {
  const vin = power ? supply / 100 : 0;
  const loss = (net, amps) => board.drops[net] * amps / 1000;
  const request = load / 1000;
  const switched = vin - loss('PI_5V', .79 + request) - request * .1;
  const shunt = switched - request * .02;
  if (power && !trip) {
    if (load >= 1295) trip = 'Overcurrent';
    else if (shunt < 4.58) trip = 'Undervoltage';
  }
  const online = power && !trip;
  const current = online ? request : 0;
  const io = power ? 3.328 - loss('V3V3', .6) : 0;
  const moduleV = online ? shunt - loss('MOD_5V:' + socket,current) : 0;
  const dc = {
    PI_5V:vin, V3V3:io, V1V1:power ? 1.099-loss('V1V1',.75) : 0, V2V5:power ? 2.48 : 0,
    MOD_5V:moduleV, GND:0, SW_5V:online ? switched : 0, VSENSE:online ? shunt * 10/113 : 0
  };
  function logic(net, sample) {
    if (!power) return null;
    if (net==='CLK25') return 1 - sample%2;
    if (net==='MOD_OK' || net==='SW_EN') return +online;
    if (net==='BUS_BLOCK') return +!online;
    if (net==='FAULT_N') return +(trip!=='Overcurrent');
    if (!online) return null;
    const [ras,cas,we,wr,rd,addr] = board.frames[mode][sample >> 1];
    if (net==='RAS_N') return ras;
    if (net==='CAS_N' || net==='CASP_N') return cas;
    if (net==='WE_N') return we;
    if (/^A\d+$/.test(net)) return addr >> Number(net.slice(1)) & 1;
    if (net==='DP') return !wr ? 1 : null;
    if (net==='QP') return !rd && !cas ? 1 : null;
    if (/^DQ\d$/.test(net) && (!wr || (!rd && !cas))) return 0xa5 >> Number(net.slice(2)) & 1;
    return null;
  }
  function read(id,sample) {
    const [net] = board.pads[id];
    if (rails.has(net)) {
      let voltage = dc[net];
      if (online && net==='MOD_5V' && id.startsWith('R')) voltage = shunt;
      return {voltage, level:'DC'};
    }
    const bit = logic(net,sample);
    const high = ['MOD_OK','CLK25','DP','FAULT_N','SW_EN','BUS_BLOCK'].includes(net) ? io : moduleV;
    return {voltage:bit===null ? null : bit*high, level:bit===null ? 'Z' : bit ? 'HIGH' : 'LOW'};
  }
  return {read,logic,trip,online,current,moduleV};
}
