"""KiCad child sheets. Positions use a 1.27 mm grid."""
import csv

G, V, VIN = 'GND', 'V3V3', 'PI_5V'
P, I, O, B, D, S = 'power_in', 'input', 'output', 'bidirectional', 'open_collector', 'passive'
SOT = 'Package_TO_SOT_SMD:SOT-23-'
ENABLES = ['CTRL_OE_N','WR_OE_N','RD_OE_N','DP_OE_N','QP_OE_N']


def two(part, ref, value, x, y, a, b, footprint=None):
    kind = ref[0]
    fp = footprint or ('Resistor_SMD:R_0603_1608Metric' if kind=='R'
                       else 'Capacitor_SMD:C_0603_1608Metric')
    part(ref,kind,value,fp,x,y,[(1,'~',S,a)],[(2,'~',S,b)])


def array(part, prefix, start, items, x, y, cols, pitch=60):
    for i,(a,b,value) in enumerate(items):
        large = value in ['10u','22u','47u']
        two(part,prefix+str(start+i),value,x+pitch*(i%cols),y+10*(i//cols),a,b,
            'Capacitor_SMD:C_1206_3216Metric' if large else None)


def fpga(part,note,root,memory_io=None):
    note(18,16,'05    ECP5-25    /    caBGA256    /    VCCIO = 3.3 V throughout')
    note(178,34,'06    MSPI x1    /    CFG[2:0] = 010    /    25 MHz user clock')
    source = root.parent if memory_io else root
    with (source/'ecp5-25-cabga256.csv').open() as f:
        balls = {r['ball']:r for r in csv.DictReader(f)}
    io = {}
    def group(sites,nets,kind):
        assert len(sites.split()) == len(nets)
        for ball,net in zip(sites.split(),nets):
            assert ball not in io
            io[ball]=(net,kind)

    group('C13 E13 A13 B14 A14',['RAW_'+n for n in ENABLES],O)
    group('J1 K1 B1 B2 C1 C2 D1 E1 F1',
          ['CLK25','PI_SCLK','PI_MOSI','PI_CE_N','PI_RESET_N','MOD_OK',
           'FAULT_N','BUS_BLOCK','ALERT_N'],I)
    group('C3',['PI_MISO'],'tri_state')
    group('D3 E3',['PI_IRQ','ARM'],O)
    # Configuration and JTAG use dedicated hardware, outside the user LPF.
    dedicated = {'T9':('INITN',B),'N9':('MCLK',O),'R9':('PROGRAMN',I),
                 'P9':('DONE',D),'P10':('CFG1',I),'R10':('CFG2',I),'N10':('CFG0',I),
                 'M10':('TDO',O),'T10':('TCK',I),'R11':('TDI',I),'T11':('TMS',I),
                 'T7':('FLASH_SO',I),'T8':('FLASH_SI',O),'N8':('FLASH_CS_N',O)}
    if memory_io:
        # The wide variant fans out toward the translators along the socket edge.
        kinds = dict(memory_io)
        with (root/'memory-io.csv').open() as f:
            for row in csv.DictReader(f):
                ball,net = row['ball'],row['net']
                assert ball not in dedicated and balls[ball]['alternate']=='-'
                assert balls[ball]['function'].startswith(('PL','PR','PT','PB'))
                group(ball,[net],kinds.pop(net))
        assert not kinds
    else:
        group('A2 A3 B3 A4 E4 C4 D4 B4 E5 C5 D5 B5',
              [f'F_A{i}' for i in range(12)],O)
        group('A5 E6 A6 D6',['F_RAS_N','F_CAS_N','F_WE_N','F_CASP_N'],O)
        group('A9 B10 A10 C10 D10 B11 E10 C11',[f'WDQ{i}' for i in range(8)],O)
        group('D11 A11 E11 A12 B12 D12 C12 E12',[f'RDQ{i}' for i in range(8)],I)
        group('B13',['F_DP'],O)
        group('D13',['F_QP'],I)
    pins = []
    pin_map = []
    lpf = ['# ECP5-25 caBGA256. Port names match the schematic. Draft assignments.']
    for ball,r in balls.items():
        function = r['function']
        if ball in io:
            net,kind = io[ball]
            assert r['alternate']=='-' or 'PCLKT' in r['alternate']
            lpf += [f'LOCATE COMP "{net}" SITE "{ball}";',
                    f'IOBUF PORT "{net}" IO_TYPE=LVCMOS33 PULLMODE=NONE;']
        elif ball in dedicated:
            net,kind = dedicated[ball]
        elif function in ('VCC','VCCAUX',G) or function.startswith('VCCIO'):
            net,kind = {'VCC':'V1V1','VCCAUX':'V2V5',G:G}.get(function,V),P
        else:
            assert function.startswith(('PL','PR','PT','PB'))
            net,kind = None,B
        pins.append((ball,function,kind,net))
        pin_map.append([ball,function,r['bank'],net,kind])
    lpf.append('FREQUENCY PORT "CLK25" 25.0 MHz;')
    (root/'constraints'/'board.lpf').write_text('\n'.join(lpf)+'\n')
    with (root/'fpga-pins.csv').open('w') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['ball','function','bank','net','type'])
        writer.writerows(pin_map)
    # User signals on the left, supply balls on the right.
    signals = [pin for pin in pins if pin[2] != P and pin[3]]
    supplies = [pin for pin in pins if pin[2] == P]
    spare = [pin for pin in pins if not pin[3]]
    split = 128-len(signals)
    pins = signals + spare[:split] + supplies + spare[split:]
    part('U7','ECP5_25','LFE5U-25F-6BG256C',
         'Package_BGA:BGA-256_14.0x14.0mm_Layout16x16_P0.8mm_Ball0.45mm_Pad0.32mm_NSMD',
         65,32,pins[:128],pins[128:])
    part('U8','Flash','W25Q32JVSSIQ','Package_SO:SOIC-8_5.3x5.3mm_P1.27mm',184,38,
         [(1,'CS_N',I,'FLASH_CS_N'),(2,'DO',O,'FLASH_SO'),(3,'WP_N',I,'WP_N'),(4,G,P,G)],
         [(8,'VCC',P,V),(7,'HOLD_N',I,'HOLD_N'),(6,'CLK',I,'FLASH_CLK'),(5,'DI',I,'FLASH_SI')])
    part('Y1','OSC','ASE-25.000MHZ-LC-T','Oscillator:Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm',
         275,38,[(1,'EN',I,V),(2,G,P,G)],[(4,'VDD',P,V),(3,'OUT',O,'CLK25')])
    part('J3','JTAG','JTAG 3V3','Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical',
         385,38,[(i+1,n,S,n) for i,n in enumerate([V,G,'TCK','TMS','TDI','TDO'])],[])
    straps = [(V,n,'4k7') for n in ['TDI','TMS','TDO','PROGRAMN','INITN','DONE','FLASH_CS_N',
                                       'CFG1','WP_N','HOLD_N']]
    straps += [(n,G,'4k7') for n in ['TCK','CFG0','CFG2']]
    straps += [(V,'MCLK','1k'),('MCLK','FLASH_CLK','33R')]
    array(part,'R',21,straps,163,64,5,61)
    note(178,126,'07    Pi header    /    GPIO23 high permits power, low forces off    /    J3 pin 1 = voltage reference')
    host = {2:VIN,4:VIN,3:'SDA',5:'SCL',16:'PI_ALLOW',18:'PI_RESET_N',19:'PI_MOSI',
            21:'PI_MISO',22:'PI_IRQ',23:'PI_SCLK',24:'PI_CE_N'}
    host.update({n:G for n in [6,9,14,20,25,30,34,39]})
    def header(i):
        net=host.get(i)
        return (i,net or {1:'3V3',17:'3V3',27:'ID_SD',28:'ID_SC'}.get(i,'GPIO_NC'),'power_out' if i in (2,6) else S,net)
    part('J2','Pi40','Raspberry Pi','Connector_PinSocket_2.54mm:PinSocket_2x20_P2.54mm_Vertical',
         186,111,[header(i) for i in range(1,41,2)],[header(i) for i in range(2,41,2)])
    note(310,143,'R36-R38 keep ARM, PI_ALLOW and PI_RESET_N low at startup.')
    note(310,152,'Clock series resistor R35 belongs at U7. Keep SPI flash next to bank 8.')
    note(310,161,'Pi pins 27 and 28 reserved for a future ID EEPROM. Leave open.')
    array(part,'R',36,[('ARM',G,'2k2'),('PI_ALLOW',G,'2k2'),('PI_RESET_N',G,'10k'),
                       (V,'PI_CE_N','10k')],272,138,3,64)
    note(178,219,'08    Bypass    /    C11-C16 core, C17-C18 auxiliary, C19-C31 I/O banks, C32 flash, C33 clock')
    caps = [('V1V1',G,'100n')]*6+[('V2V5',G,'100n')]*2+[(V,G,'100n')]*15
    caps += [('V1V1',G,'10u')]*3+[('V2V5',G,'10u')]+[(V,G,'10u')]*7
    array(part,'C',11,caps,163,185,5,61)
    note(178,333,'One 100 nF per power ball. Place C38-C44 at banks 0, 1, 2, 3, 6, 7 and 8 respectively.')
    note(178,343,'U7 sites and LPF assignments are preliminary. Check routing, rail loading and timing before layout.')


def power(part,note,root):
    note(18,16,'09    DC conversion    /    Pi 5 V input    /    U9 power-good enables U10 and U11')
    # DGK variant has no WSON thermal pad. Output sensing precedes auxiliary bead.
    for i,(rail,top,pg) in enumerate([(V,'316k','IO_PG'),('V1V1','37k4','CORE_AUX_PG'),
                                      ('AUX_RAW','210k','CORE_AUX_PG')]):
        x=77+149*i
        sw,fb = f'SW{i}',f'FB{i}'
        part(f'U{9+i}','Buck','TPS62160DGKR','Package_SO:VSSOP-8_3x3mm_P0.65mm',x,27,
             [(1,'PGND',P,G),(2,'VIN',P,VIN),(3,'EN',I,'IO_PG' if i else VIN),(4,'AGND',P,G)],
             [(8,'PG',D,pg),(7,'SW',O,sw),(6,'VOS',I,rail),(5,'FB',I,fb)])
        two(part,f'L{i+1}','2u2',x-31,45,sw,rail,'Inductor_SMD:L_Bourns-SRN4018')
        two(part,f'C{45+i*2}','10u',x+31,45,VIN,G,'Capacitor_SMD:C_1206_3216Metric')
        two(part,f'C{46+i*2}','22u',x+31,56,rail,G,'Capacitor_SMD:C_1206_3216Metric')
        array(part,'R',40+i*2,[(rail,fb,top+' 0.1%'),(fb,G,'100k 0.1%')],x-31,56,1)
    two(part,'R46','10k',108,66,V,'IO_PG')
    two(part,'F1','120R @100MHz',406,66,'AUX_RAW','V2V5','Inductor_SMD:L_0805_2012Metric')
    note(18,104,'10    Module switch and telemetry    /    20k ILIM    /    Kelvin tap R48    /    INA226 address 0x40')
    part('U12','Latch','TPS2553DBVR-1',SOT+'6',56,94,
         [(1,'IN',P,VIN),(2,G,P,G),(3,'EN',I,'SW_EN')],
         [(6,'OUT','power_out','SW_5V'),(5,'ILIM',S,'LIMIT'),(4,'FAULT_N',D,'FAULT_N')])
    part('U13','Monitor','INA226AIDGSR','Package_SO:VSSOP-10_3x3mm_P0.5mm',172,94,
         [(1,'A1',I,G),(2,'A0',I,G),(3,'ALERT_N',D,'ALERT_N'),(4,'SDA',B,'SDA'),(5,'SCL',I,'SCL')],
         [(10,'IN+',I,'SW_5V'),(9,'IN-',I,'MOD_5V'),(8,'VBUS',I,'MOD_5V'),(7,G,P,G),(6,'VS',P,V)])
    part('U14','Supervisor','TPS3808G01DBVR',SOT+'6',285,94,
         [(1,'RESET_N',D,'MOD_OK'),(2,G,P,G),(3,'MR_N',I,'QUALIFY')],
         [(6,'VDD',P,V),(5,'SENSE',I,'VSENSE'),(4,'CT',S,None)])
    note(435,120,'CT open = 20 ms nominal.')
    note(435,128,'MR_N requires enable and no fault.')
    note(435,136,'Release above 4.58 V nominal.')
    two(part,'R47','20k 1%',44,119,'LIMIT',G)
    two(part,'R48','20m 1%',113,119,'SW_5V','MOD_5V','Resistor_SMD:R_2512_6332Metric')
    array(part,'R',49,[(V,'ALERT_N','10k'),(V,'FAULT_N','10k'),(V,'MOD_OK','10k'),
                       ('MOD_5V','VSENSE','103k 0.1%'),('VSENSE',G,'10k 0.1%')],182,119,5,60)
    array(part,'C',51,[(VIN,G,'100n'),(VIN,G,'10u'),(V,G,'100n'),(V,G,'100n')],44,132,4,69)
    array(part,'R',54,[('SW_EN',G,'10k'),('MOD_5V',G,'1k')],320,132,2,72)
    note(18,190,'11    Hardware permission    /    SW_EN = DONE AND ARM AND PERMIT    /    BUS_BLOCK = NAND(QUALIFY, MOD_OK)')
    part('U15','And3','SN74LVC1G11DBVR',SOT+'6',57,163,
         [(1,'A',I,'DONE'),(3,'B',I,'ARM'),(6,'C',I,'PERMIT')],
         [(5,'VCC',P,V),(4,'Y',O,'SW_EN'),(2,G,P,G)])
    part('U16','Nand','SN74LVC1G00DBVR',SOT+'5',165,163,
         [(1,'A',I,'QUALIFY'),(2,'B',I,'MOD_OK'),(3,G,P,G)],
         [(5,'VCC',P,V),(4,'Y',O,'BUS_BLOCK')])
    part('U18','And2','SN74LVC1G08DBVR',SOT+'5',402,163,
         [(1,'A',I,'SW_EN'),(2,'B',I,'FAULT_N'),(3,G,P,G)],
         [(5,'VCC',P,V),(4,'Y',O,'QUALIFY')])
    two(part,'C58','100n',402,186,V,G)
    # U17 uses the same symbol as U4. Its disabled outputs let R1-R5 isolate the bus.
    inputs=['RAW_'+n for n in ENABLES]+[G]*3
    outputs=ENABLES+[None]*3
    part('U17','LVC541A','SN74LVC541APWR','Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm',300,163,
         [(i+2,f'A{i+1}',I,n) for i,n in enumerate(inputs)] +
         [(1,'OE1_N',I,'BUS_BLOCK'),(19,'OE2_N',I,'BUS_BLOCK')],
         [(18-i,f'Y{i+1}','tri_state',n) for i,n in enumerate(outputs)] +
         [(20,'VCC',P,V),(10,G,P,G)])
    array(part,'C',55,[(V,G,'100n')]*3,45,186,3,65)
    array(part,'R',56,[(V,'RAW_'+n,'10k') for n in ENABLES],45,205,5,80)
    part('U19','And3','SN74LVC1G11DBVR',SOT+'6',403,237,
         [(1,'A',I,'IO_PG'),(3,'B',I,'CORE_AUX_PG'),(6,'C',I,'PI_ALLOW')],
         [(5,'VCC',P,V),(4,'Y',O,'PERMIT'),(2,G,P,G)])
    two(part,'C59','100n',402,253,V,G)
    two(part,'R61','10k',256,66,V,'CORE_AUX_PG')
    note(18,283,'12    Rail origins after passive elements    /    ERC power flags on buck outputs, bead and current shunt')
    for i,rail in enumerate([V,'V1V1','V2V5','MOD_5V']):
        part(f'#FLG0{i+1}','Rail','PWR_FLAG','',42+i*83,238,[],[(1,'RAIL','power_out',rail)])
    note(18,333,'R55 is a discharge path. Verify rail decay before handling modules. The switch latches off on sustained faults.')
    note(18,345,'C51-C52: switch input. C53-C59: U13-U19. Route short VIN / PGND loops and sense VOS at the local output capacitor.')
    note(18,357,'Engineering draft. Verify converter stability with distributed capacitance, startup, short-circuit response and host budget.')
