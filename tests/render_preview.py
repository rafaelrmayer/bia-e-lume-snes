"""Reconstruct representative frame images from the ROM's simulated VRAM/OAM.
This is a pixel-data preview, not cycle-accurate emulator output.
"""
import sys
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent))
from test_rom import Machine, ROOT, wake, move, enter_kitchen, travel, OUT, enter_forest

def color(c):
    return tuple(((c>>shift)&31)*255//31 for shift in (0,5,10))
def pixel(data,base,bpp,x,y):
    return sum(((data[base+(p//2)*16+y*2+p%2]>>(7-x))&1)<<p for p in range(bpp))
def render(c):
    im=Image.new('RGB',(256,224));pix=im.load()
    pal=[color(c.cgram[i]|(c.cgram[i+1]<<8)) for i in range(0,512,2)]
    assert c.io[0x2105]&7==3 and c.io[0x212c]&0x11==0x11
    map_base=(c.io[0x2107]&0xfc)*0x200
    chr_base=(c.io[0x210b]&15)*0x2000
    for y in range(224):
        for x in range(256):
            mapoff=map_base+2*((y//8)*32+x//8)
            tile=c.vram[mapoff]|(c.vram[mapoff+1]<<8)
            px=x%8 if not tile&0x4000 else 7-x%8
            py=y%8 if not tile&0x8000 else 7-y%8
            pix[x,y]=pal[pixel(c.vram,(chr_base+(tile&1023)*64)&65535,8,px,py)]
    obsel=c.io[0x2101];obj_base=(obsel&3)*0x4000
    secondary=(((obsel>>3)&3)+1)*0x2000
    sizes=((8,16),(8,32),(8,64),(16,32),(16,64),(32,64))
    assert obsel>>5<6
    for i in reversed(range(15)):
        x,y,tile,attr=c.oam[i*4:i*4+4]
        hi=(c.oam[512+i//4]>>((i%4)*2))&3
        if hi&1:x-=256
        if y>=224:continue
        size=sizes[obsel>>5][bool(hi&2)]
        base=(obj_base+(secondary if attr&1 else 0))&65535
        obj_pal=128+16*((attr>>1)&7)
        for dy in range(size):
            for dx in range(size):
                if not (0<=x+dx<256 and 0<=y+dy<224):continue
                px=dx if not attr&0x40 else size-1-dx
                py=dy if not attr&0x80 else size-1-dy
                n=((tile&0xf0)+(py//8)*16)|((tile+px//8)&15)
                v=pixel(c.vram,(base+n*32)&65535,4,px%8,py%8)
                if v:pix[x+dx,y+dy]=pal[obj_pal+v]
    return im
c=Machine();c.until_loop()
render(c).save(ROOT/'build/title-actual-preview.png')
c.press(h=4);c.press(l=128)
render(c).save(ROOT/'build/room-waking-preview.png')
wake(c)
render(c).save(ROOT/'build/room-awake-preview.png')
# Separate machine so direction previews cannot alter the scripted pickup sequence.
walk=Machine();walk.until_loop();walk.press(h=4);walk.press(l=128);wake(walk)
for label,h in [('right',1),('down',4),('left',2),('up',8)]:
    walk.frame()
    walk.frame(h=h)
    render(walk).save(ROOT/f'build/room-walk-{label}.png')

for _ in range(20):c.frame(h=2)
for _ in range(36):c.frame(h=4)
for _ in range(13):c.frame(h=2)
c.press(l=128)
render(c).save(ROOT/'build/room-backpack-preview.png')
for _ in range(19):c.frame(h=1)
for _ in range(36):c.frame(h=8)
c.press(l=128)
render(c).save(ROOT/'build/room-ready-preview.png')
print('Generated four room state previews from ROM data.')

# A four-direction circuit across unobstructed floor, built from actual ROM state.
demo=Machine();demo.until_loop();demo.press(h=4);demo.press(l=128);wake(demo)
# Pickup as in the actual game, before the movement circuit.
for _ in range(8):demo.frame(h=4,l=128)
demo.frame();demo.press(l=128)
assert demo.ram[15:17]==bytes([1,1])
for _ in range(38): demo.frame(h=4)
for _ in range(21): demo.frame(h=1)
demo.frame()
origin=tuple(demo.ram[9:11])
frames=[]
for direction in (1,8,2,4):
    for i in range(24):
        demo.frame(h=direction)
        if i%3==0: frames.append(render(demo).resize((512,448),Image.Resampling.NEAREST))
    demo.frame()
    frames.append(render(demo).resize((512,448),Image.Resampling.NEAREST))
assert tuple(demo.ram[9:11])==origin, (origin,tuple(demo.ram[9:11]))
frames[0].save(ROOT/'build/room-motion-preview.gif',save_all=True,append_images=frames[1:],duration=50,loop=0,optimize=True)
print('Generated movement GIF from ROM model.')

# Four standing directions, before and after acquiring gear, enlarged without filtering.
sheet=Image.open(ROOT/'build/bia-native-walk-sheet.png').convert('RGB')
visual=Image.new('RGB',(1024,512),(245,237,221))
for gear,row in ((0,0),(2,1)):
    for direction in range(4):
        x=direction*96
        frame=sheet.crop((x,gear*32,x+32,gear*32+32))
        visual.paste(frame.resize((256,256),Image.Resampling.NEAREST),(direction*256,row*256))
visual.save(ROOT/'build/bia-visual-preview.png')

# Intro preview directly from ROM data, without inventing intermediate poses.
intro=Machine();intro.until_loop();intro.press(h=4);intro.press(l=128)
def snapshot(m):return render(m).resize((512,448),Image.Resampling.NEAREST)
intro_frames=[snapshot(intro)]
intro_durations=[550]
intro.frame(l=128)
for t in range(70):
    if t%3==0:
        intro_frames.append(snapshot(intro));intro_durations.append(50)
    if intro.ram[14]==1:break
    intro.frame()
assert intro.ram[14]==1
intro_frames.append(snapshot(intro));intro_durations.append(600)
intro_frames[0].save(ROOT/'build/room-wake-animation.gif',save_all=True,append_images=intro_frames[1:],duration=intro_durations,loop=0,optimize=True)
print('Generated bed exit sequence from ROM state.')

# New scene previews from actual simulated VRAM/OAM/CGRAM, not concept drawings.
journey=Machine();journey.until_loop();journey.press(h=4);enter_kitchen(journey)
render(journey).save(ROOT/'build/kitchen-arrival-preview.png')
move(journey,4,24);journey.frame()
render(journey).save(ROOT/'build/kitchen-actual-preview.png')
journey.press(l=128)
render(journey).save(ROOT/'build/kitchen-dialogue-1-preview.png')
journey.press(l=128)
render(journey).save(ROOT/'build/kitchen-dialogue-2-preview.png')
journey.press(l=128)
render(journey).save(ROOT/'build/kitchen-dialogue-3-preview.png')
journey.press(l=128);move(journey,4,88);journey.frame()
render(journey).save(ROOT/'build/kitchen-exit-preview.png')
journey.press(l=128)
render(journey).save(ROOT/'build/forest-arrival-preview.png')
# Directly render six visited camera screens using only ROM-emitted state.
views={OUT['home']:render(journey)}
for target in [(4,112,100),(5,110,125),(2,105,166),(1,84,111),(0,100,140)]:
    travel(journey,target)
    views[target[0]]=render(journey)
world=Image.new('RGB',(768,448))
for i,im in views.items():
    im.save(ROOT/f'build/forest-sector-{i}-actual.png')
    world.paste(im,((i%3)*256,(i//3)*224))
world.save(ROOT/'build/forest-six-screens.png')
views[3].resize((768,672),Image.Resampling.NEAREST).save(ROOT/'build/forest-home-large.png')
views[1].resize((768,672),Image.Resampling.NEAREST).save(ROOT/'build/forest-bridge-large.png')
render(journey).save(ROOT/'build/forest-actual-preview.png')
print('Generated previews of all six playable forest screens.')
# Mother and prompt with Bia positioned nearby but not covering her face.
mom=Machine();mom.until_loop();mom.press(h=4);enter_kitchen(mom)
move(mom,4,24);move(mom,2,16);mom.frame()
assert mom.ram[31]==1
render(mom).resize((768,672),Image.Resampling.NEAREST).save(ROOT/'build/kitchen-eyes-large.png')

# Reconstruct actual gameplay frames for the new discoveries.
pick=Machine();pick.until_loop();pick.press(h=4);enter_forest(pick)
for d in OUT['discoveries']:
    travel(pick,(d['sector'],*d['target']))
    if d['id'] in (2,4,7,9,17) or d.get('plush'):
        render(pick).resize((768,672),Image.Resampling.NEAREST).save(ROOT/f'build/discovery-{d["id"]}-ready.png')
    pick.press(l=128)
    assert pick.ram[43]==d['id']
    render(pick).resize((768,672),Image.Resampling.NEAREST).save(ROOT/f'build/discovery-{d["id"]}-open.png')
    pick.press(l=128)

# Enlarged actual room preview; nearest-neighbor retains native SNES pixels.
plush=Machine();plush.until_loop();plush.press(h=4);plush.press(l=128)
render(plush).resize((768,672),Image.Resampling.NEAREST).save(ROOT/'build/room-plush-sleeping.png')
wake(plush)
render(plush).resize((768,672),Image.Resampling.NEAREST).save(ROOT/'build/room-plush-awake.png')

# A montage from actual ROM states, one plush ready to pick in each region.
montage=Image.new('RGB',(1536,896))
for i,d in enumerate(d for d in OUT['discoveries'] if d.get('plush')):
    im=Image.open(ROOT/f'build/discovery-{d["id"]}-ready.png')
    montage.paste(im.resize((512,448),Image.Resampling.NEAREST),((i%3)*512,(i//3)*448))
montage.save(ROOT/'build/forest-plush-six.png')
travel(pick,(OUT['home'],*OUT['spawn']))
pick.press(l=128);assert pick.ram[0]==4
move(pick,8,110);pick.press(l=128);assert pick.ram[0]==3
render(pick).resize((768,672),Image.Resampling.NEAREST).save(ROOT/'build/room-collected-plush.png')

# Real pause states reconstructed from the same ROM, with all discoveries.
pick.press(h=128);assert pick.ram[0]==5
render(pick).resize((1024,896),Image.Resampling.NEAREST).save(ROOT/'build/inventory-full.png')
pick.press(h=128);assert pick.ram[0]==3
menu=Machine();menu.until_loop();menu.press(l=128)
menu.press(h=128);assert menu.ram[0]==5
render(menu).resize((1024,896),Image.Resampling.NEAREST).save(ROOT/'build/inventory-empty.png')
menu.press(h=16);assert menu.ram[0]==6
render(menu).resize((768,672),Image.Resampling.NEAREST).save(ROOT/'build/inventory-exit-confirm.png')
