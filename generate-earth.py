import math
import struct
from pathlib import Path

# Original ASCII globe renderer. Geographic outlines are intentionally simplified.
GLYPHS = {
    '.':['00000','00000','00000','00000','00000','00100','00100'],
    ':':['00000','00100','00100','00000','00100','00100','00000'],
    '-':['00000','00000','00000','11111','00000','00000','00000'],
    '+':['00000','00100','00100','11111','00100','00100','00000'],
    '*':['00000','10101','01110','11111','01110','10101','00000'],
    '=':['00000','00000','11111','00000','11111','00000','00000'],
    '#':['01010','01010','11111','01010','11111','01010','01010'],
    '%':['11001','11010','00010','00100','01000','01011','10011'],
    '@':['01110','10001','10111','10101','10111','10000','01111'],
}
CONTINENTS = [
    [(-168,70),(-150,60),(-135,55),(-126,49),(-124,40),(-117,32),(-105,22),(-96,18),(-88,20),(-82,9),(-76,9),(-79,16),(-87,23),(-83,28),(-80,25),(-73,44),(-64,46),(-55,52),(-61,62),(-85,68),(-100,74),(-119,73),(-140,70)],
    [(-73,83),(-20,82),(-18,70),(-38,60),(-53,61),(-62,68)],
    [(-80,10),(-67,11),(-60,6),(-48,0),(-35,-6),(-39,-19),(-50,-29),(-58,-38),(-68,-55),(-75,-49),(-72,-32),(-79,-15),(-82,-3)],
    [(-17,37),(1,36),(12,35),(24,32),(34,31),(43,13),(51,11),(45,-11),(38,-21),(33,-31),(20,-35),(12,-29),(1,-16),(-2,-6),(-12,5),(-17,17),(-16,28)],
    [(-11,36),(-9,44),(2,51),(10,54),(6,61),(16,71),(24,71),(29,61),(35,68),(46,70),(57,74),(77,73),(91,76),(110,72),(131,72),(147,65),(169,66),(178,58),(158,50),(143,47),(135,38),(124,32),(121,22),(107,21),(100,13),(104,4),(96,8),(88,22),(79,8),(73,15),(68,24),(59,29),(55,25),(49,15),(42,14),(36,31),(30,40),(20,41),(14,37),(9,44),(0,42)],
    [(112,-22),(124,-16),(137,-13),(146,-20),(153,-28),(151,-39),(138,-38),(129,-32),(115,-34)],
    [(46,-13),(51,-15),(49,-25),(44,-26)],
    [(130,32),(142,45),(146,43),(141,36),(135,32)],
    [(95,5),(104,1),(107,-6),(118,-7),(130,-5),(140,-5),(151,-4),(148,-10),(133,-10),(120,-10),(108,-7),(98,-4)],
    [(166,-35),(177,-38),(174,-47),(168,-46)],
    [(-180,-73),(-140,-68),(-100,-72),(-65,-65),(-25,-74),(20,-69),(70,-66),(110,-71),(150,-67),(180,-73),(180,-90),(-180,-90)],
]

def inside(x,y,poly):
    flag=False
    px,py=poly[-1]
    for qx,qy in poly:
        if (py>y)!=(qy>y) and x<(qx-px)*(y-py)/(qy-py)+px:
            flag=not flag
        px,py=qx,qy
    return flag

COLORS=[(13,17,23),(28,69,86),(35,91,112),(48,116,139),(66,149,172),(92,186,202),(144,214,222),
        (34,79,59),(44,112,77),(65,145,94),(89,184,116),(130,220,153),(182,243,190),(221,252,224)]
COLORS += [(0,0,0)]*(16-len(COLORS))
W,H=400,320
CW,CH=7,10
RADIUS=143
XC,YC=W/2,H/2
N_FRAMES=100

def render(frame):
    pixels=bytearray(W*H)
    angle=math.radians(-75)+2*math.pi*frame/N_FRAMES
    tilt=math.radians(13)
    for cy in range(1,H//CH-1):
        for cx in range(1,W//CW-1):
            x=(cx*CW+3-XC)/RADIUS
            y=(YC-cy*CH-4)/RADIUS
            if x*x+y*y>1:
                continue
            z=math.sqrt(max(0,1-x*x-y*y))
            vy=y*math.cos(tilt)+z*math.sin(tilt)
            vz=z*math.cos(tilt)-y*math.sin(tilt)
            lat=math.degrees(math.asin(max(-1,min(1,vy))))
            lon=(math.degrees(math.atan2(x,vz)+angle)+180)%360-180
            land=any(inside(lon,lat,p) for p in CONTINENTS)
            shade=max(0,min(1,0.60*z-0.33*x+0.25*y+0.30))
            if land:
                marks=':+*#%@'
                g=marks[min(5,int(shade*6))]
                c=7+min(6,int(shade*7))
            else:
                marks='..::-=+'
                g=marks[min(6,int(shade*7))]
                c=1+min(5,int(shade*6))
            for yy,row in enumerate(GLYPHS[g]):
                for xx,b in enumerate(row):
                    if b=='1':
                        pixels[(cy*CH+yy)*W+cx*CW+xx]=c
    return pixels

def lzw(data):
    # Lossless GIF LZW encoding with a fixed four-bit color palette.
    min_code=4; clear=16; stop=17; n=18; width=5
    bits=0; acc=0; out=bytearray(); dic={}
    def emit(code):
        nonlocal bits,acc
        acc|=code<<bits; bits+=width
        while bits>=8:
            out.append(acc&255);acc>>=8;bits-=8
    emit(clear); prev=data[0]
    for k in data[1:]:
        key=(prev,k)
        if key in dic:
            prev=dic[key];continue
        emit(prev)
        if n==(1<<width) and width<12:width+=1
        if n<4096:
            dic[key]=n;n+=1
        else:
            emit(clear);dic.clear();n=18;width=5
        prev=k
    emit(prev)
    if n==(1<<width) and width<12:width+=1
    emit(stop)
    if bits:out.append(acc&255)
    return bytes([min_code])+b''.join(bytes([len(out[i:i+255])])+out[i:i+255] for i in range(0,len(out),255))+b'\x00'

def main():
    dst=Path(__file__).with_name('earth.gif')
    with dst.open('wb') as f:
        f.write(b'GIF89a'+struct.pack('<HHBBB',W,H,0xF3,0,0))
        f.write(bytes(c for rgb in COLORS for c in rgb))
        f.write(b'\x21\xff\x0bNETSCAPE2.0\x03\x01\x00\x00\x00')
        for i in range(N_FRAMES):
            f.write(b'\x21\xf9\x04\x04'+struct.pack('<H',14)+b'\x00\x00')
            f.write(b'\x2c'+struct.pack('<HHHHB',0,0,W,H,0))
            f.write(lzw(render(i)))
        f.write(b'\x3b')
    print(dst, dst.stat().st_size)

if __name__=='__main__':
    main()
