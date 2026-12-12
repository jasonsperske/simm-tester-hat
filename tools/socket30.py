"""Sullins 10492 rev H, single row. All coordinates in mm."""
NAME = "PPTC301LFBN-RC"


def footprint(nets=None):
    lines = ['(layer "F.Cu")']
    if nets:
        lines += ['(at 103.17 67)']
    lines += ['(attr through_hole)',
              '(fp_text reference "J1" (at -4 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
              f'(fp_text value "{NAME}" (at 36.83 2.8) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))']
    for layer, x, y in [('F.Fab',1.52,1.27), ('F.SilkS',1.85,1.55), ('F.CrtYd',2.5,2.05)]:
        lines.append(f'(fp_rect (start -{x} -{y}) (end {73.66+x:.2f} {y}) '
                     f'(stroke (width 0.1) (type default)) (fill none) (layer "{layer}"))')
    lines.append('(fp_text user "1" (at 0 -2.6) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))')
    for i in range(30):
        shape = 'circle' if i else 'rect'
        net = nets[i] if nets else ''
        lines.append(f'(pad "{i+1}" thru_hole {shape} (at {i*2.54:.2f} 0) '
                     f'(size 1.8 1.8) (drill 1.02) (layers "*.Cu" "*.Mask") {net})')
    name = "Tester:" + NAME if nets else NAME
    return '\n'.join([f'(footprint "{name}"', *lines, ')'])


def simm():
    """AMP 87-798 pp. 30, 32. Viewed from component side, small peg left."""
    lines = ['(footprint "AMP_643930-1" (layer "F.Cu") (attr through_hole)',
             '(descr "DIPLOMATE vertical 30-contact SIMM. Confirm key and pin 1 before build.")',
             '(fp_text reference "J4" (at 36.83 -4.6) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
             '(fp_text value "643930-1" (at 36.83 1.8) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))']
    for layer,x,y in [('F.Fab',11.43,3.43),('F.SilkS',11.58,3.58),('F.CrtYd',11.93,3.93)]:
        lines.append(f'(fp_rect (start -{x} -{y}) (end {73.66+x:.2f} {y}) '
                     f'(stroke (width 0.1) (type default)) (fill none) (layer "{layer}"))')
    for x,diameter in [(-9.525,1.60),(83.185,2.39)]:
        lines.append(f'(pad "" np_thru_hole circle (at {x} 0) (size {diameter} {diameter}) '
                     f'(drill {diameter}) (layers "*.Cu" "*.Mask"))')
    for i in range(30):
        shape = 'rect' if i == 0 else 'circle'
        lines.append(f'(pad "{i+1}" thru_hole {shape} (at {i*2.54:.2f} 0) '
                     '(size 1.8 1.8) (drill 0.99) (layers "*.Cu" "*.Mask"))')
    lines.append('(model "${KIPRJMOD}/Tester.3dshapes/AMP_643930-1.wrl" '
                 '(offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')
    return '\n'.join(lines+[')'])
