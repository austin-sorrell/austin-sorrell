import math
from PIL import Image, ImageDraw  # pip install Pillow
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

# Glyphs ordered by actual ink coverage in this bitmap font.
RAMP = ".:+*#@"
W, H = 400, 320
R = 143
CW, CH = 6, 9
FRAMES = 160
BG = "#0d1117"
SEA = ["#587893", "#7393ad", "#88abc6", "#a0c1d7"]
LAND = ["#589d90", "#6eb7a4", "#88d0b6", "#ade8ce"]
INK = {g: [(x-2, y-3) for y, row in enumerate(rows)
           for x, bit in enumerate(row) if bit == "1"]
       for g, rows in GLYPHS.items()}
assert sorted(RAMP, key=lambda g: len(INK[g])) == list(RAMP)


def globe():
    # Sample in pixel coordinates so unequal cell dimensions preserve the circle.
    tilt = math.radians(13)
    for dy in range(-15, 16):
        for dx in range(-23, 24):
            u, v = dx * CW / R, dy * CH / R
            if u*u + v*v > 0.95:
                continue
            z = math.sqrt(1 - u*u - v*v)
            lat = math.degrees(math.asin(v*math.cos(tilt) + z*math.sin(tilt)))
            lon = math.degrees(math.atan2(u, z*math.cos(tilt) - v*math.sin(tilt)))
            light = max(0, min(1, 0.67*z - 0.34*u + 0.32*v + 0.15))
            level = min(3, int(light*4))
            yield W//2 + dx*CW, H//2 - dy*CH, lon, lat, level


def meteor(draw, frame):
    # One short pass behind the upper left limb on each rotation.
    t = (frame - 50) / 12
    if not 0 < t < 1:
        return
    x, y = round(156 - 143*t), round(3 + 93*t)
    for k in range(39, -1, -1):
        fade = (1-k/40)**2 * min(1, 5*t, 4*(1-t))
        color = tuple(round(b + (255-b)*fade) for b in (13, 17, 23))
        draw.point((x+k, y-round(k*0.65)), color)
        if k == 0:
            draw.line((x-1,y,x+1,y), color)
            draw.line((x,y-1,x,y+1), color)


def silhouette():
    disk = Image.new("RGB", (W,H), BG)
    for y in range(H):
        for x in range(W):
            radius = math.hypot(x-W//2, y-H//2)
            alpha = max(0, min(1, 1.35-abs(radius-R)))
            if alpha:
                disk.putpixel((x,y), tuple(round(b + alpha*(c-b))
                              for b,c in zip((13,17,23), (139,176,203))))
    return disk


DISK = silhouette()


def render(frame, cells):
    image = DISK.copy()
    draw = ImageDraw.Draw(image)
    meteor(draw, frame)
    angle = -75 + 360*frame/FRAMES
    for x,y,lon,lat,level in cells:
        longitude = (lon+angle+180)%360-180
        land = any(inside(longitude,lat,p) for p in CONTINENTS)
        glyph = RAMP[level + 2] if land else RAMP[(0, 1, 1, 2)[level]]
        color = (LAND if land else SEA)[level]
        draw.point([(x+i,y+j) for i,j in INK[glyph]], color)
    return image


if __name__ == "__main__":
    cells = list(globe())
    frames = [render(i,cells) for i in range(FRAMES)]
    frames[0].save(Path(__file__).with_name("earth.gif"), save_all=True,
                   append_images=frames[1:], duration=90, loop=0, disposal=1)

