"""Generate a render-only copy with stock package proxies for J1 and Y1."""
from pathlib import Path

source = Path("hardware/simm-tester.kicad_pcb").read_text()
start = source.index('(footprint "Tester:PPTC301LFBN-RC"')
end = source.index('\n\t)\n', start)
proxy = """
        (model "${KICAD9_3DMODEL_DIR}/Connector_PinSocket_2.54mm.3dshapes/PinSocket_1x30_P2.54mm_Vertical.step"
            (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 -90)))
"""
source = source[:end] + proxy + source[end:]
source = source.replace("${KIPRJMOD}/Tester.3dshapes", str(Path("hardware/Tester.3dshapes").resolve()))
missing = "Oscillator.3dshapes/Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm.step"
assert source.count(missing) == 1
Path("build/preview.kicad_pcb").write_text(source.replace(
    missing, "Crystal.3dshapes/Crystal_SMD_3225-4Pin_3.2x2.5mm.step"))
