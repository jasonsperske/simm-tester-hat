"""Render the checked-in board with a representative oscillator body."""
from pathlib import Path

root = Path('hardware/72')
source = (root/'simm-tester.kicad_pcb').read_text()
source = source.replace('${KIPRJMOD}/Tester72.3dshapes', str((root/'Tester72.3dshapes').resolve()))
oscillator = 'Oscillator.3dshapes/Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm.step'
assert source.count(oscillator)==1
Path('build/preview72.kicad_pcb').write_text(source.replace(
    oscillator, 'Crystal.3dshapes/Crystal_SMD_3225-4Pin_3.2x2.5mm.step'))
