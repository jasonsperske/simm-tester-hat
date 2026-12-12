"""Illustrative AMP DIPLOMATE envelope for KiCad. VRML units are 0.1 inch."""
from math import cos, sin, pi


def model(wide=False):
    # Body dimensions and post spacing from AMP 87-798 pp. 30, 32.
    # Guide, latch and contact profiles are illustrative.
    text = ['#VRML V2.0 utf8', '# 643930-1 visual approximation, not tooling data']
    palette = {"body":"0.19 0.20 0.22", "metal":"0.70 0.71 0.73",
               "slot":"0.065 0.072 0.08", "key":"0.78 0.76 0.66"}
    materials = {}
    for name, color in palette.items():
        materials[name] = (f'DEF {name} Appearance {{ material Material {{ diffuseColor {color} '
                    'specularColor 0.22 0.22 0.22 shininess 0.28 } }')

    def prism(material, polygon, base, top):
        n = len(polygon)
        points = ', '.join(f'{x/2.54:.5f} {y/2.54:.5f} {z/2.54:.5f}'
                           for z in (base,top) for x,y in polygon)
        faces = [list(reversed(range(n))),list(range(n,2*n))]
        for i in range(n):
            j = (i+1)%n
            faces.append([i,j,j+n,i+n])
        index = ', '.join(' '.join(map(str,face))+' -1' for face in faces)
        appearance = materials.pop(material, "USE "+material)
        text.append(f'Shape {{ appearance {appearance} geometry IndexedFaceSet {{ '
                    f'coord Coordinate {{ point [ {points} ] }} coordIndex [ {index} ] }} }}')

    def box(x1,x2,y1,y2,z1,z2,color="body"):
        prism(color,[(x1,y1),(x2,y1),(x2,y2),(x1,y2)],z1,z2)

    if wide:
        text[1] = "# E-tec 72-pin visual envelope. Illustrative latches and contacts."
        box(-57.725,57.725,-3.675,3.675,.15,4)
        box(-51,51,-.85,.85,4,4.1,"slot")
        for sign in (-1,1):
            a,b=sorted((sign*.85,sign*3.675))
            box(-52,52,a,b,4,6)
            for i in range(72):
                x=47.625-1.27*i-(5.08 if i>=36 else 0)
                a,b=sorted((sign*.82,sign*2.9))
                box(x-.47,x+.47,a,b,6,6.1,"slot")
                a,b=sorted((sign*.71,sign*2.54))
                box(x-.25,x+.25,a,b,6.1,6.28,"metal")
                if sign==1:
                    y=-1.27 if i%2==0 else 1.27
                    box(x-.2,x+.2,y-.2,y+.2,-3.5,.16,"metal")
            a,b=sorted((sign*52,sign*57.725))
            box(a,b,-3.675,3.675,4,15)
            a,b=sorted((sign*50,sign*54))
            box(a,b,-3.2,-1.4,6,14)
            box(a,b,1.4,3.2,6,14)
            box(a,b,-1.4,1.4,12,13,"metal")
        box(-1,1,-.85,.85,4.1,6,"key")
        return '\n'.join(text)+'\n'

    box(-11.43,85.09,-3.43,3.43,.15,3.7)
    box(-7.85,81.51,-.85,.85,3.7,3.8,"slot")
    for sign in (-1,1):
        low,high = sorted((sign*.86,sign*3.43))
        box(-11.43,85.09,low,high,3.7,5.1)
        for i in range(30):
            x = i*2.54
            low,high = sorted((sign*.76,sign*2.67))
            box(x-.51,x+.51,low,high,5.1,5.21,"slot")
            low,high = sorted((sign*.71,sign*2.38))
            box(x-.28,x+.28,low,high,5.21,5.42,"metal")
    for i in range(30):
        x = i*2.54
        box(x-.22,x+.22,-.14,.14,-4.05,.16,"metal")
    for x,r in [(-9.525,.72),(83.185,1.10)]:
        prism("body",[(x+r*cos(i*pi/12),r*sin(i*pi/12)) for i in range(24)],-5.1,.16)
        box(x-1.89,x+1.89,-3.43,3.43,5.1,12.95)
    for left,right in [(-7.65,-3.55),(77.21,81.31)]:
        box(left,right,.86,3.43,5.1,12.95)
        box(left,right,-3.43,-.86,5.1,8.45)
        box(left+.55,right-.55,-3.45,-1.82,8.45,12.6)
        box(left+.55,right-.55,-1.82,-.41,11.5,12.1)
    box(-8.5,-7.65,-3.44,-1.85,12.95,13.0,"key")
    return '\n'.join(text)+'\n'
