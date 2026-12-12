"""Build project-local symbols and label each interface net at its pin."""
import csv
from collections import defaultdict
from system import fpga, power

FONT = '(effects (font (size 1.27 1.27)))'
VCC = 'V3V3'
MOD = 'MOD_5V'
G = 'GND'


def generate(root, uid, signals, draw_module=None, memory_io=None):
    draw_module = draw_module or module30
    design_title = "SIMM 72" if memory_io else "SIMM / SIPP"
    symbols, instances, connections = {}, [], []
    bom = []
    sheet = uid("sheet")

    pages = {'simm-tester': instances, 'fpga': [], 'power': []}
    page = 'simm-tester'
    net_pages = defaultdict(set)
    labels = []
    path = '/' + sheet

    def part(ref, name, value, fp, x, y, left, right):
        if not ref.startswith("#"):
            bom.append((ref,value,fp))
        # Each tuple is (physical pin, pin name, electrical type, net).
        height = max(len(left), len(right)) * 2.54
        half = 5.08 if name in ('R', 'C') else (25.4 if ref == 'U7' else 12.7)
        x, y = x*1.27, y*1.27
        def props(r, v, a, b):
            return (f'(property "Reference" "{r}" (at {a:.2f} {b-3.81:.2f} 0) {FONT}) '
                    f'(property "Value" "{v}" (at {a:.2f} {b-1.27:.2f} 0) {FONT})')
        symbol = [f'(symbol "{name}" (in_bom yes) (on_board yes)',
                  props(ref[0], name, 0, 0),
                  f'(symbol "{name}_1_1" (rectangle (start {-half} 0) (end {half} {-height:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))']
        if name == "C":
            symbol[-1] = '(symbol "C_1_1"'
            for side in (-1,1):
                for start,end in [((5.08*side,-1.27),(0.635*side,-1.27)),
                                  ((0.635*side,0.25),(0.635*side,-2.79))]:
                    symbol.append(f'(polyline (pts (xy {start[0]} {start[1]}) (xy {end[0]} {end[1]})) (stroke (width 0.254) (type default)) (fill (type none)))')
        instance = [f'(symbol (lib_id "Tester:{name}") (at {x:.2f} {y:.2f} 0) (unit 1) (in_bom yes) (on_board yes) (dnp {"yes" if ref=="R20" else "no"}) (uuid "{uid(ref)}")',
                    props(ref,value,x,y),
                    f'(property "Footprint" "{fp}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1 1)) hide))']
        if ref.startswith('#'):
            instance[0] = instance[0].replace('(in_bom yes) (on_board yes)', '(in_bom no) (on_board no)')
        for side, group in [(-1,left),(1,right)]:
            dx = side*(half+5.08)
            for i,(num,label,kind,net) in enumerate(group):
                dy = 1.27 + i*2.54
                key = f'{ref}.{num}'
                symbol.append(f'(pin {kind} line (at {dx:.2f} {-dy:.2f} {180 if side>0 else 0}) (length 5.08) (name "{label}" {FONT}) (number "{num}" {FONT}))')
                instance.append(f'(pin "{num}" (uuid "{uid(key)}"))')
                point = f'{x+dx:.2f} {y+dy:.2f}'
                if net is None:
                    instances.append(f'(no_connect (at {point}) (uuid "{uid("nc"+key)}"))')
                else:
                    net_pages[net].add(page)
                    labels.append((page,net,point,side,key))
                if not ref.startswith("#"):
                    connections.append((ref,num,label,net))
        symbol.append('))')
        definition = '\n'.join(symbol)
        assert symbols.setdefault(name,definition) == definition
        instance.append(f'(instances (project "simm-tester" (path "{path}" (reference "{ref}") (unit 1)))))')
        instances.extend(instance)

    def note(x,y,line):
        instances.append(f'(text "{line}" (exclude_from_sim no) (at {x} {y} 0) (effects (font (size 1.8 1.8) (thickness 0.28)) (justify left bottom)) (uuid "{uid(line)}"))')

    draw_module(part, note, signals)
    for index, (page, title, draw) in enumerate([
        ('fpga', 'FPGA, configuration and host', fpga),
        ('power', 'Power conversion and isolation', power)
    ],2):
        sid = uid(page)
        y_sheet = 376 if memory_io else 251
        path = f'/{sheet}/{sid}'
        pages['simm-tester'].append(
            f'(sheet (at {22 if index==2 else 133} {y_sheet}) (size 93 12) '
            f'(stroke (width 0.254) (type solid)) (fill (color 0 0 0 0)) (uuid "{sid}") '
            f'(property "Sheetname" "{title}" (at {22 if index==2 else 133} {y_sheet-1} 0) (effects (font (size 1.6 1.6)) (justify left bottom))) '
            f'(property "Sheetfile" "{page}.kicad_sch" (at {22 if index==2 else 133} {y_sheet+13} 0) (effects (font (size 1.27 1.27)) (justify left top))) '
            f'(instances (project "simm-tester" (path "/{sheet}" (page "{index}")))))')
        instances = pages[page]
        if page == 'fpga':
            draw(part, note, root, memory_io)
        else:
            draw(part, note, root)
    for page,net,point,side,key in labels:
        shared = len(net_pages[net]) > 1
        kind = 'global_label' if shared else 'label'
        shape = '(shape bidirectional)' if shared else ''
        align = 'left' if side>0 else 'right'
        if not shared:
            align += ' bottom'
        pages[page].append(f'({kind} "{net}" {shape} (at {point} {0 if side>0 else 180}) '
                           f'(effects (font (size 1.12 1.12)) (justify {align})) (uuid "{uid("net"+key)}"))')
    library = '\n'.join(symbols.values())
    (root/'Tester.kicad_sym').write_text(f'(kicad_symbol_lib (version 20231120) (generator "simm_plan")\n{library})\n')
    (root/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "Tester")(type "KiCad")(uri "${KIPRJMOD}/Tester.kicad_sym")(options "")(descr "Bus interface")))\n')
    embedded = '\n'.join(s.replace('(symbol "', '(symbol "Tester:',1) for s in symbols.values())
    for page,content in pages.items():
        top = page == 'simm-tester'
        page_id = sheet if top else uid(page+'-file')
        sheet_text = [f'(kicad_sch (version 20231120) (generator "simm_plan") (uuid "{page_id}") (paper "{"A3" if top and not memory_io else "A2"}")',
                      f'(title_block (title "{design_title} - {page}") (rev "A draft"))',
                      f'(lib_symbols {embedded})', *content]
        if top:
            sheet_text.append('(sheet_instances (path "/" (page "1")))')
        (root/(page+'.kicad_sch')).write_text('\n'.join(sheet_text+[')', '']))
    if memory_io:
        with (root/'bom.csv').open('w') as f:
            writer = csv.writer(f,lineterminator='\n')
            writer.writerow(['ref','value','footprint'])
            writer.writerows(sorted(bom,key=lambda r:(r[0][0],int(r[0][1:]))))
    with (root/'connections.csv').open('w') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['ref','pin','function','net'])
        writer.writerows(sorted(connections,key=lambda r:(r[0],str(r[1]))))


def module30(part, note, signals):
    note(18,17,"01    MODULE BUS     /     5 V switched domain     /     Rev A working sheet")
    controls = ['A'+str(i) for i in range(12)] + ['RAS_N','CAS_N','WE_N','CASP_N']
    data = ['DQ'+str(i) for i in range(8)]
    for j, bus in enumerate([controls[:8],controls[8:],data]):
        left = [(i+3,f'A{i+1}','input',('W' if j==2 else 'F_')+n) for i,n in enumerate(bus)]
        right = [(21-i,f'B{i+1}','tri_state',n) for i,n in enumerate(bus)]
        left += [(1,'VCCA','power_in',VCC),(2,'DIR','input',VCC),
                 (22,'OE_N','input','WR_OE_N' if j==2 else 'CTRL_OE_N')]
        right += [(23,'VCCB','power_in',MOD),(24,'VCCB','power_in',MOD)]
        right += [(i,G,'power_in',G) for i in (11,12,13)]
        part(f'U{j+1}','LVC8T245','SN74LVC8T245PWR',
             'Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm',45+74*j,26,left,right)
    part('J1','Socket30','PPTC301LFBN-RC','Tester:PPTC301LFBN-RC',244,26,[],
         [(i+1,n,'passive',n) for i,n in enumerate(signals)])
    part('J4','SIMM30','AMP 643930-1','Tester:AMP_643930-1',292,26,[],
         [(i+1,n,'passive',n) for i,n in enumerate(signals)])
    note(297,116,'J1 SIPP    /    J4 SIMM')
    note(297,121,'Shared bus. Fit only ONE module.')
    note(297,126,'Remove power before changing modules.')
    note(18,85,'02    READBACK AND PARITY     /     3.3 V')
    part('U4','LVC541A','SN74LVC541APWR','Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm',45,76,
         [(i+2,f'A{i+1}','input',n) for i,n in enumerate(data)] +
         [(1,'OE1_N','input','RD_OE_N'),(19,'OE2_N','input','RD_OE_N')],
         [(18-i,f'Y{i+1}','tri_state','R'+n) for i,n in enumerate(data)] +
         [(20,'VCC','power_in',VCC),(10,G,'power_in',G)])
    for i,(src,dst,oe) in enumerate([('F_DP','DP','DP_OE_N'),('QP','F_QP','QP_OE_N')]):
        part(f'U{5+i}','LVC1G125','SN74LVC1G125DBVR','Package_TO_SOT_SMD:SOT-23-5',119+74*i,76,
             [(1,'OE_N','input',oe),(2,'A','input',src),(3,G,'power_in',G)],
             [(4,'Y','tri_state',dst),(5,'VCC','power_in',VCC)])
    note(122,121,'F_ and W/RDQ nets terminate at U7 on sheet 2.')
    note(122,128,'U17 gates all five enables on sheet 3.')
    note(122,135,'J1 mating fit unverified. Leave R20 open for the TM4100EAD9.')
    note(18,150,'03    DEFAULT STATES     /     3.3 V OE pull-ups, module strobe pull-ups and weak bus bias')
    resistors = [(VCC,n,'2k2') for n in ['CTRL_OE_N','WR_OE_N','RD_OE_N','DP_OE_N','QP_OE_N']]
    resistors += [(MOD,n,'10k') for n in controls[12:]]
    resistors += [(n,G,'10k') for n in data+['QP']]
    resistors += [('DP',G,'47k 1%'),('A11','PIN24','0R DNP')]
    caps = [(n,G,'100n') for n in [VCC,MOD]*3+[VCC]*3]+[(MOD,G,'10u')]
    for group, items, start in [('R',resistors,126), ('C',caps,168)]:
        for i,(a,b,value) in enumerate(items):
            fp = 'Resistor_SMD:R_0603_1608Metric' if group=='R' else 'Capacitor_SMD:C_0603_1608Metric'
            if value=='10u':
                fp = 'Capacitor_SMD:C_1206_3216Metric'
            part(group+str(i+1),group,value,fp,40+(i%5)*62,start+(i//5)*9,
                 [(1,'~','passive',a)],[(2,'~','passive',b)])
    note(18,204,'04    LOCAL BYPASS     /     C1-C6: U1-U3 supply pairs     C7-C9: U4-U6     C10: socket')
