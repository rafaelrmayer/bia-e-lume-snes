"""Build a native, headerless 1 MiB LoROM. No external assembler required.
Python is a build-time graphics encoder and minimal 65C816 machine-code emitter.
The ROM runs on the SNES CPU; Python is never involved during gameplay.
"""
from pathlib import Path
from PIL import Image, ImageDraw
from woodland_life import father_art, FATHER_POS, life_art, AMBIENT
from room_plush import render_plush, PLUSH_TOYS, PLUSH_COLLISIONS
from outdoor_layout import SECTORS, HOME, SPAWN, HOME_REACH, HOME_PROMPT, BOUNDS, DISCOVERIES
import struct, json, random
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build'; OUT.mkdir(exist_ok=True)
def u16(n):return struct.pack('<H',n)
def rgb555(c):return (c[0]>>3)|((c[1]>>3)<<5)|((c[2]>>3)<<10)
def planar(rows,bpp):
    data=bytearray()
    for plane in range(0,bpp,2):
        for row in rows:
            for p in (plane,plane+1):
                data.append(sum(((v>>p)&1)<<(7-i) for i,v in enumerate(row)))
    return bytes(data)
def encode_bg(im,ncolors=80):
    # Keep the upper 128 CGRAM entries available for OBJ palettes.
    im=im.convert('RGB').quantize(colors=ncolors,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE)
    pal=im.getpalette(); pal=pal+[0]*max(0,336-len(pal))
    colors=[tuple(pal[i:i+3]) for i in range(0,336,3)]
    # Reserve pixel index zero (transparent); backdrop uses the same first color.
    idx=list(im.getdata()); tiles=[]; seen={}; tilemap=[]
    for ty in range(32):
        for tx in range(32):
            if ty>=28:
                tilemap.append(0);continue
            tile=tuple(tuple(idx[(ty*8+y)*256+tx*8+x]+1 if ty<28 else 0 for x in range(8)) for y in range(8))
            if tile not in seen:
                seen[tile]=len(tiles); tiles.append(planar(tile,8))
            tilemap.append(seen[tile])
    assert len(tiles)<=896, f'BG over reserved VRAM: {len(tiles)} tiles'
    palette=[colors[0]]+colors+[(0,0,0)]*(127-len(colors))
    assert len(palette)==128
    return b''.join(tiles),b''.join(u16(t) for t in tilemap),palette,len(tiles),im.convert('RGB')
# The title's decorative pointer is extracted into a real OBJ sprite.
title=Image.open(ROOT/'assets/title-reference.png').convert('RGB').resize((256,224),Image.Resampling.NEAREST)

# Original forest art created specifically for this game.
world=Image.open(ROOT/'assets/forest-expanded.png').convert('RGB').resize((768,448),Image.Resampling.NEAREST)
# Meaningful labels only, rendered with bundled pixel glyphs below in a 5x7 grid.
FONT={
'A':["01110","10001","10001","11111","10001","10001","10001"],
'B':["11110","10001","10001","11110","10001","10001","11110"],
'C':["01111","10000","10000","10000","10000","10000","01111"],
'D':["11110","10001","10001","10001","10001","10001","11110"],
'E':["11111","10000","10000","11110","10000","10000","11111"],
'F':["11111","10000","10000","11110","10000","10000","10000"],
'G':["01111","10000","10000","10111","10001","10001","01111"],
'I':["111","010","010","010","010","010","111"],
'L':["10000","10000","10000","10000","10000","10000","11111"],
'M':["10001","11011","10101","10101","10001","10001","10001"],
'N':["10001","11001","10101","10011","10001","10001","10001"],
'O':["01110","10001","10001","10001","10001","10001","01110"],
'P':["11110","10001","10001","11110","10000","10000","10000"],
'Q':["01110","10001","10001","10001","10101","10010","01101"],
'R':["11110","10001","10001","11110","10100","10010","10001"],
'S':["01111","10000","10000","01110","00001","00001","11110"],
'T':["11111","00100","00100","00100","00100","00100","00100"],
'U':["10001","10001","10001","10001","10001","10001","01110"],
'V':["10001","10001","10001","10001","10001","01010","00100"],
'X':["10001","10001","01010","00100","01010","10001","10001"],
'Z':["11111","00001","00010","00100","01000","10000","11111"],
'/':["00001","00001","00010","00100","01000","10000","10000"],
':':["0","1","1","0","1","1","0"],'-':["000","000","000","111","000","000","000"],
' ':["000"]*7}
def label(draw,x,y,s,color=(51,52,43),scale=1):
    for c in s:
        bits=FONT[c]
        for yy,row in enumerate(bits):
            for xx,v in enumerate(row):
                if v=='1':draw.rectangle((x+xx*scale,y+yy*scale,x+(xx+1)*scale-1,y+(yy+1)*scale-1),fill=color)
        x+=(len(bits[0])+1)*scale
# Menu text is drawn at the native 256x224 pixel resolution, never baked into the generated title art.
FONT['Ç']=['01111','10000','10000','10000','01111','00100','01000']
FONT['Õ']=['01010','01110','10001','10001','10001','10001','01110']
dt=ImageDraw.Draw(title)
for y,word in [(181,'MODO CALMO'),(194,'MODO AVENTURA'),(207,'CONFIGURAÇÕES')]:
    label(dt,22,y,word,(45,27,41))
title_chr,title_map,title_pal,title_n,title_preview=encode_bg(title,80)
def hud(im):
    d=ImageDraw.Draw(im)
    d.rectangle((3,208,107,222),fill=(250,239,209))
    d.rectangle((178,208,252,222),fill=(250,239,209))
    label(d,7,212,'A/Z: INTERAGIR')
    label(d,182,212,'B/X: MENU')
# Small original, static details; no collisions, triggers or new OBJ slots.
FOREST_DETAILS=[(36,149,'mushroom'),(181,84,'mushroom'),(235,74,'fern'),
    (284,55,'lily'),(350,164,'lily'),(449,61,'lily'),
    (588,117,'petals'),(690,124,'petals'),(48,380,'fern'),
    (180,392,'mushroom'),(351,235,'fern'),(411,280,'mushroom'),
    (565,348,'petals'),(698,325,'fern')]
def decorate_forest(im):
    d=ImageDraw.Draw(im)
    for x,y,kind in FOREST_DETAILS:
        if kind=='mushroom':
            for dx,dy in [(0,0),(5,3)]:
                a,b=x+dx,y+dy
                d.line((a,b,a,b+3),fill=(230,207,161),width=2)
                d.ellipse((a-3,b-3,a+3,b+1),fill=(169,100,79))
                d.point((a-1,b-2),fill=(245,213,174))
        elif kind=='fern':
            d.line((x,y+5,x,y-4),fill=(71,116,65))
            for dy in [-3,0,3]:
                d.line((x,y+dy,x-3,y+dy-2),fill=(102,151,77))
                d.line((x,y+dy,x+3,y+dy-2),fill=(126,166,86))
        elif kind=='lily':
            d.ellipse((x-4,y-2,x+4,y+2),fill=(79,132,93))
            d.line((x,y,x+4,y-2),fill=(112,172,157))
            d.point((x-2,y-1),fill=(218,184,192))
        else:
            for dx,dy in [(-4,0),(1,-2),(4,3),(-1,5)]:
                d.line((x+dx,y+dy,x+dx+1,y+dy),fill=(229,163,183))
decorate_forest(world)
fields={}
for i,sector in enumerate(SECTORS):
    sx,sy=(i%3)*256,(i//3)*224
    im=world.crop((sx,sy,sx+256,sy+224))
    if i==1:
        art=father_art();im.paste(art,FATHER_POS,art)
    hud(im)
    fields[i]=encode_bg(im,64)
# Settings has a real two-state contrast adjustment; calm mode starts with muted palette.
settings=Image.new('RGB',(256,224),(250,239,209)); ds=ImageDraw.Draw(settings)
label(ds,18,23,'CONFIGURACOES',scale=2)
label(ds,18,72,'CORES SUAVES',scale=2)
label(ds,18,104,'A/Z: ALTERNAR')
label(ds,18,134,'B/X: VOLTAR')
settings_chr,settings_map,settings_pal,settings_n,settings_preview=encode_bg(settings)
# Bedroom art is original concept art converted to a fixed console background.
# Furniture is static; interactable objects are separate sprites.
room=Image.open(ROOT/'assets/bedroom-reference.png').convert('RGB').resize((256,224),Image.Resampling.NEAREST)
room=render_plush(room,ROOT/'assets/plush-atlas.png')
dr=ImageDraw.Draw(room)
hud(room)
room_chr,room_map,room_pal,room_n,room_preview=encode_bg(room,64)
# New kitchen, with the upper passage back to the bedroom and lower door outdoors.
kitchen=Image.open(ROOT/'assets/kitchen-reference.png').convert('RGB').resize((256,224),Image.Resampling.NEAREST)
dk=ImageDraw.Draw(kitchen)
hud(kitchen)
kitchen_chr,kitchen_map,kitchen_pal,kitchen_n,kitchen_preview=encode_bg(kitchen,64)
# Dialogue pages use the very same background palette. Reuse a contiguous
# portion of CHR used only by the covered bottom rows of kitchen art.
FONT.update({
 'H':['10001','10001','10001','11111','10001','10001','10001'],
 'J':['00111','00010','00010','00010','00010','10010','01100'],
 'Ã':['01010','10100','01110','10001','11111','10001','10001'],
 'Á':['00010','00100','01110','10001','11111','10001','10001'],
 'Ê':['00100','01010','11111','10000','11110','10000','11111'],
 'É':['00010','00100','11111','10000','11110','10000','11111'],
 '!':['1','1','1','1','1','0','1'],
 '.':['0','0','0','0','0','0','1'],
 ',':['00','00','00','00','00','01','10'],
 '?':['01110','10001','00001','00110','00100','00000','00100'],
})
PAGES=[
 ('MAMÃE','BOM DIA, BIA!','PÃO, FRUTAS E CAFÉ NA MESA.','A/Z: CONTINUAR'),
 ('BIA','MOSTRA A MOCHILA E A GIRAFA.','MAMÃE SORRI.','A/Z: CONTINUAR'),
 ('MAMÃE','LUME ESTÁ LÁ FORA.','EXPLORE NO SEU RITMO!','A/Z: FECHAR'),
 ('BIA','A MAMÃE ESTÁ ME ESPERANDO.','VOU CONVERSAR COM ELA.','A/Z: FECHAR'),
]
FONT['Ú']=['00010','00100','10001','10001','10001','10001','01110']
FONT['Õ']=['01010','10100','01110','10001','10001','10001','01110']
# A distinct O with tilde is sufficient in the small typeface.
FONT['Ô']=['00100','01010','01110','10001','10001','10001','01110']
letters=sorted(set(''.join(''.join(page) for page in PAGES)+' '))
assert all(ch in FONT for ch in letters),set(letters)-set(FONT)
tiles_before=struct.unpack('<1024H',kitchen_map)
dialog_slot=max(tiles_before[:20*32])+1
assert dialog_slot+len(letters)+1<=min(896,kitchen_n),(dialog_slot,len(letters),kitchen_n)
nearest=lambda target:min(range(1,65),key=lambda i:sum((a-b)**2 for a,b in zip(kitchen_pal[i],target)))
paper,ink=nearest((250,239,209)),nearest((51,32,34))
assert paper!=ink
dialog_chr=b''
for letter in letters:
    glyph=[[paper]*8 for _ in range(8)]
    for yy,row in enumerate(FONT[letter]):
        for xx,v in enumerate(row):
            if v=='1':glyph[yy][xx+1]=ink
    dialog_chr+=planar(glyph,8)
dialog_chr+=planar([[ink]*8 for _ in range(8)],8)
letter_tile={ch:dialog_slot+i for i,ch in enumerate(letters)}
border_tile=dialog_slot+len(letters)
dialog_maps=[]
for page in PAGES:
    rows=[[letter_tile[' ']]*32 for _ in range(8)]
    rows[0]=[border_tile]*32
    for yy,txt in zip((1,3,4,6),page):
        assert len(txt)<=30,(yy,txt)
        for xx,ch in enumerate(txt,1):rows[yy][xx]=letter_tile[ch]
    dialog_maps.append(b''.join(u16(v) for row in rows for v in row))
dialog_restore_chr=kitchen_chr[dialog_slot*64:dialog_slot*64+len(dialog_chr)]
dialog_restore_map=kitchen_map[20*64:28*64]
assert len(dialog_restore_chr)==len(dialog_chr)
FONT['Í']=['001','010','111','010','010','010','111']
# The pause screen is a quiet, cream-and-rose inventory, using original
# sprites and the same native 5x7 font. Empty slots contain only faint dots.
def centered(draw,center,y,word,ink,scale=1):
    width=sum((len(FONT[c][0])+1)*scale for c in word)-scale
    label(draw,center-width//2,y,word,ink,scale)
INK=(76,45,51);ROSE=(148,81,99);PAPER=(255,238,219)
def menu_paper():
    im=Image.new('RGB',(256,224),(113,68,78)); d=ImageDraw.Draw(im)
    d.rectangle((3,3,252,220),fill=(218,153,158),outline=(78,45,58))
    d.rectangle((6,6,249,217),fill=PAPER,outline=(145,83,91))
    return im,d
inventory,di=menu_paper()
label(di,13,11,'MOCHILA',INK,2)
label(di,139,11,'ENERGIA',ROSE)
di.line((12,31,243,31),fill=(196,127,135))
label(di,13,36,'ITENS',INK)
inventory_slots=[]
def item_card(x,y,w,h,word):
    di.rectangle((x+1,y+2,x+w-1,y+h),fill=(217,168,159))
    di.rectangle((x,y,x+w-2,y+h-2),fill=(249,221,208),outline=(181,118,125))
    di.rectangle((x+3,y+3,x+w-5,y+h-5),outline=(255,240,224))
    centered(di,x+(w-2)//2,y+h-12,word,INK)
def slot_dot(x,y):
    di.rectangle((x+7,y+7,x+8,y+8),fill=(216,166,162))
for i,word in enumerate(('MOCHILA','GIRAFA','MAÇÃ','LARANJA')):
    x=12+i*59; item_card(x,48,55,43,word)
    icons=[x+19] if i<2 else [x+9,x+29]
    for ix in icons:slot_dot(ix,55)
    inventory_slots.extend([(ix,55) for ix in icons])
label(di,13,100,'PELÚCIAS',INK)
for i,word in enumerate(('URSINHO','COELHO','RAPOSA','PANDA','PINGUIM','DINOSSAURO')):
    x=12+(i%3)*79;y=112+(i//3)*42
    item_card(x,y,75,38,word)
    ix=x+29;iy=y+4;slot_dot(ix,iy)
    inventory_slots.append((ix,iy))
di.line((12,198,243,198),fill=(196,127,135))
label(di,14,205,'B/X: VOLTAR',INK)
label(di,150,205,'START: SAIR',INK)
inventory_chr,inventory_map,inventory_pal,inventory_n,inventory_preview=encode_bg(inventory,32)
leave,dl=menu_paper()
centered(dl,128,35,'VOLTAR AO TÍTULO?',INK,1)
centered(dl,128,77,'A PARTIDA NÃO SERÁ SALVA.',INK)
centered(dl,128,93,'VOCÊ PODE CONTINUAR.',ROSE)
dl.rectangle((31,124,224,154),fill=(249,221,208),outline=ROSE)
centered(dl,128,136,'B/X: CONTINUAR',INK)
centered(dl,128,176,'A/Z: SAIR',INK)
leave_chr,leave_map,leave_pal,leave_n,leave_preview=encode_bg(leave,32)
# Optional woodland discoveries. Panels occupy the bottom six rows only;
# use temporary CHR slots not referenced in the upper 22 rows.
OUT_PAGES={
    'apple':('MAÇÃ','BIA GUARDOU UMA MAÇÃ','NA MOCHILA.','A/Z: CONTINUAR'),
    'orange':('LARANJA','BIA GUARDOU UMA LARANJA','NA MOCHILA.','A/Z: CONTINUAR'),
    'flower':('FLORES','QUE CORES BONITAS!','VAMOS DEIXÁ-LAS CRESCER.','A/Z: CONTINUAR'),
    'bench':('BIA E LUME','UMA PAUSA NO BOSQUE.','FIQUE O QUANTO QUISER.','A/Z: LEVANTAR'),
    'water':('O RIACHO','A ÁGUA SEGUE SEU CAMINHO.','BIA E LUME OBSERVAM.','A/Z: CONTINUAR'),
    'father':('PAPAI','OI BIA, O QUE VOCÊ DESCOBRIU','ATÉ AGORA? CONTINUA EXPLORANDO','O MUNDO MINHA FILHA.','A/Z: LEVANTAR'),
}
for d in DISCOVERIES:
    if d.get('plush'):
        OUT_PAGES[d['kind']]=(d['name']+' DE PELÚCIA',
            'BIA GUARDOU O BICHINHO.','AGORA VAI PARA O QUARTO!','A/Z: CONTINUAR')
# Include missing accented glyph.
FONT['Ó']=['00010','00100','01110','10001','10001','10001','01110']
out_panels={}
for i,(chr_,mp,pal,n,_) in fields.items():
    kinds=sorted({d['kind'] for d in DISCOVERIES if d['sector']==i})
    chars=sorted(set(''.join(''.join(OUT_PAGES[k]) for k in kinds)+' '))
    assert not set(chars)-set(FONT),set(chars)-set(FONT)
    slot=max(struct.unpack('<1024H',mp)[:22*32])+1
    assert slot+len(chars)+1<=n,(i,slot,len(chars),n)
    near=lambda target:min(range(1,65),key=lambda j:sum((a-b)**2 for a,b in zip(pal[j],target)))
    paper,ink=near((250,239,209)),near((37,31,36))
    assert paper!=ink
    tiles=b''
    for ch in chars:
        glyph=[[paper]*8 for _ in range(8)]
        for yy,row in enumerate(FONT[ch]):
            for xx,v in enumerate(row):
                if v=='1':glyph[yy][xx+1]=ink
        tiles+=planar(glyph,8)
    tiles+=planar([[ink]*8 for _ in range(8)],8)
    idxs={ch:slot+j for j,ch in enumerate(chars)}
    maps={}
    for k in kinds:
        rows=[[idxs[' ']]*32 for _ in range(6)]
        rows[0]=[slot+len(chars)]*32
        for yy,txt in zip((1,2,3,4,5) if k=='father' else (1,2,3,5),OUT_PAGES[k]):
            assert len(txt)<=30,txt
            for xx,ch in enumerate(txt,1):rows[yy][xx]=idxs[ch]
        maps[k]=b''.join(u16(v) for row in rows for v in row)
    out_panels[i]=(slot,tiles,maps,chr_[slot*64:slot*64+len(tiles)],mp[22*64:28*64])
# Original 16x16 OBJ characters, transparent index 0. 16 colors shared across three OBJs.
sprite_colors=[(0,0,0),(29,24,34),(248,195,151),(255,182,201),(169,65,110),(186,179,191),(75,68,83),(247,206,93),(161,101,66),(219,139,71),(255,228,195),(69,42,39),(103,151,88),(225,219,226),(98,76,83),(231,121,164)]
def sprite():
    return [[0]*16 for _ in range(16)]
def rect(s,x,y,w,h,i):
    for yy in range(y,y+h):
        for xx in range(x,x+w):
            if 0<=xx<16 and 0<=yy<16:s[yy][xx]=i
flower=sprite()
for x,y in [(6,2),(2,6),(10,6),(4,10),(9,10)]:rect(flower,x,y,4,4,15)
rect(flower,6,6,4,4,7)
bia=sprite();rect(bia,5,0,6,7,1);rect(bia,4,2,8,5,1);rect(bia,5,3,6,5,2);rect(bia,9,0,4,3,1);rect(bia,9,2,2,2,15);rect(bia,6,5,1,1,1);rect(bia,9,5,1,1,1)
rect(bia,5,8,6,4,5);rect(bia,10,7,4,5,4);rect(bia,12,5,2,3,7);rect(bia,12,4,1,1,8);rect(bia,14,5,1,1,8);rect(bia,5,12,3,3,6);rect(bia,9,12,3,3,6);rect(bia,4,15,4,1,4);rect(bia,9,15,4,1,4)
lume=sprite();rect(lume,3,1,3,4,8);rect(lume,9,1,3,4,8);rect(lume,3,4,9,6,9);rect(lume,4,7,7,3,10);rect(lume,4,5,3,3,1);rect(lume,8,5,3,3,1);rect(lume,5,6,1,1,13);rect(lume,9,6,1,1,13);rect(lume,4,10,8,2,4);rect(lume,5,12,6,3,8);rect(lume,11,11,4,3,9);rect(lume,14,9,2,3,10);rect(lume,5,15,2,1,1);rect(lume,10,15,2,1,1)
# SNES 16x16 OBJ uses two 8x8 tiles on each row, stride 16 tiles.
# Additional original object/character sprites share the 4bpp OBJ palette.
# Index 0 flower, 1 Bia, 2 Lume, 3 chest closed, 4 chest open,
# 5 giraffe, 6 Bia with backpack, 7 Bia with backpack + giraffe, 8 sleeping Bia.
chest=sprite()
rect(chest,1,4,14,11,11);rect(chest,2,3,12,11,8);rect(chest,3,4,10,3,9)
rect(chest,2,8,12,2,11);rect(chest,3,10,10,3,9)
rect(chest,7,7,3,4,7);rect(chest,8,8,1,2,11)
opened=sprite()
rect(opened,1,2,14,13,11);rect(opened,2,3,12,6,8)
rect(opened,3,4,10,4,1);rect(opened,2,9,12,5,9)
rect(opened,7,9,3,3,7)
giraffe=sprite()
rect(giraffe,4,1,2,3,8);rect(giraffe,9,1,2,3,8)
rect(giraffe,4,3,8,5,7);rect(giraffe,3,4,2,2,9);rect(giraffe,11,4,2,2,9)
rect(giraffe,6,4,1,1,1);rect(giraffe,10,4,1,1,1);rect(giraffe,6,7,5,2,10)
rect(giraffe,7,8,3,4,7);rect(giraffe,5,11,7,3,7);rect(giraffe,6,13,2,2,8)
rect(giraffe,10,13,2,2,8);rect(giraffe,8,10,2,1,8)
# Keep visual identity consistent with approved concept: dark hair, pink sakura,
# pink plaid hoodie, dark trousers. The backpack appears only after acquisition.
bia0=sprite()
rect(bia0,4,0,7,7,1);rect(bia0,9,0,4,3,1);rect(bia0,9,2,2,2,15)
rect(bia0,5,3,6,5,2);rect(bia0,5,2,3,2,1);rect(bia0,6,5,1,1,1);rect(bia0,9,5,1,1,1)
rect(bia0,5,8,6,4,5);rect(bia0,4,8,2,4,6);rect(bia0,10,8,2,4,5)
rect(bia0,5,12,3,3,6);rect(bia0,9,12,3,3,6);rect(bia0,4,15,4,1,1);rect(bia0,9,15,4,1,1)
bia_bag=[r[:] for r in bia0];rect(bia_bag,10,7,4,6,4);rect(bia_bag,11,8,2,3,15)
bia_g=[r[:] for r in bia_bag];rect(bia_g,11,4,3,4,7);rect(bia_g,11,3,1,2,8);rect(bia_g,13,3,1,2,8);rect(bia_g,12,5,1,1,1)
sleep=sprite();rect(sleep,4,1,8,7,1);rect(sleep,5,3,6,5,2);rect(sleep,5,2,5,3,1)
rect(sleep,6,5,2,1,1);rect(sleep,9,5,2,1,1);rect(sleep,3,8,10,6,3);rect(sleep,3,9,10,1,15)
# True 32x32 character sprites made of original, manually placed pixel clusters.
# Index color table is shared with the small objects; avoid any scaling of a 16px sprite.
def canvas(size=32):
    im=Image.new('P',(size,size),0)
    return im,ImageDraw.Draw(im)
def polygon(d,pts,ink):d.polygon(pts,fill=ink)
def big_bia(gear=0):
    im,d=canvas()
    # Backpack behind character and visible side strap.
    if gear:
        polygon(d,[(21,11),(25,10),(29,13),(29,24),(27,27),(20,27),(19,15)],1)
        polygon(d,[(22,12),(25,11),(28,14),(28,24),(26,26),(22,26)],4)
        d.rectangle((24,15,26,21),fill=15)
        d.rectangle((23,22,27,24),fill=3)
        d.point((25,23),fill=7)
        if gear==2:
            polygon(d,[(22,5),(24,5),(24,7),(27,7),(27,5),(29,5),(29,11),(28,14),(23,14),(22,11)],11)
            d.rectangle((23,8,28,12),fill=7);d.point((24,6),fill=8);d.point((28,6),fill=8)
            d.point((24,9),fill=1);d.point((27,9),fill=1);d.rectangle((24,11,27,12),fill=10)
    # Body, small hoodie hood and sleeves.
    polygon(d,[(10,15),(21,15),(24,19),(24,24),(21,26),(10,26),(7,23),(8,19)],1)
    polygon(d,[(11,16),(20,16),(22,19),(22,24),(20,25),(11,25),(9,22),(10,18)],5)
    polygon(d,[(10,17),(12,16),(18,16),(21,18),(20,20),(13,20)],6)
    d.line((12,18,18,18),fill=13)
    d.rectangle((9,21,11,23),fill=2)
    d.rectangle((21,21,23,23),fill=2)
    d.rectangle((13,22,18,24),fill=6)
    d.line((14,22,17,22),fill=5)
    if gear:d.line((20,17,18,20,19,24),fill=4,width=2)
    # Trousers and pink sneakers.
    polygon(d,[(10,25),(21,25),(21,29),(18,30),(15,28),(13,30),(10,30)],1)
    d.rectangle((11,25,14,28),fill=6);d.rectangle((17,25,20,28),fill=6)
    d.rectangle((9,29,14,30),fill=4);d.rectangle((17,29,22,30),fill=4)
    d.line((10,31,14,31),fill=13);d.line((18,31,22,31),fill=13)
    # Bun, soft black hair silhouette and highlights.
    polygon(d,[(15,2),(17,0),(22,0),(25,3),(24,7),(21,9),(18,7)],1)
    polygon(d,[(18,1),(22,1),(23,3),(23,5),(22,6),(19,4)],14)
    polygon(d,[(8,4),(11,2),(18,2),(23,6),(24,11),(22,16),(19,18),(10,17),(6,13),(6,8)],1)
    polygon(d,[(8,7),(11,4),(16,3),(20,4),(21,6),(17,6),(13,5),(10,8)],14)
    # Face and gently curved fringe.
    polygon(d,[(10,7),(13,6),(17,7),(20,10),(21,13),(19,16),(15,17),(11,16),(8,13),(8,10)],2)
    polygon(d,[(9,8),(12,6),(15,6),(17,8),(13,8),(11,10),(8,11),(8,9)],1)
    d.point((9,13),fill=3);d.point((19,13),fill=3)
    d.line((12,10,12,12),fill=1);d.line((17,10,17,12),fill=1)
    d.point((15,14),fill=11)
    # Sakura clip: five softly defined petals.
    for x,y in [(21,3),(19,5),(23,5),(20,7),(22,7)]:
        d.rectangle((x,y,x+1,y+1),fill=15)
    d.point((22,5),fill=7)
    return im
def big_sleep():
    im,d=canvas()
    # Head rests on the drawn pillow. Blanket overlaps the body.
    polygon(d,[(9,4),(12,2),(20,2),(24,6),(24,12),(21,16),(12,16),(7,12),(7,7)],1)
    polygon(d,[(10,7),(13,5),(17,6),(21,9),(22,13),(19,16),(12,15),(9,12)],2)
    polygon(d,[(8,6),(12,3),(17,3),(20,5),(16,5),(12,7),(9,10)],14)
    d.line((11,11,13,11),fill=1);d.line((17,11,19,11),fill=1)
    d.point((15,14),fill=11);d.point((22,5),fill=15)
    polygon(d,[(5,16),(26,16),(28,20),(28,26),(5,26),(4,20)],4)
    d.rectangle((6,17,26,19),fill=3);d.rectangle((7,20,25,25),fill=15)
    for x in (8,14,20):d.rectangle((x,21,x+2,24),fill=3)
    return im
def big_chest(is_open=False):
    im,d=canvas()
    # Compact handmade chest with bevels, planks and a small brass lock.
    polygon(d,[(5,10),(8,7),(23,7),(26,10),(28,13),(28,25),(25,28),(6,28),(3,25),(3,13)],11)
    if is_open:
        polygon(d,[(6,10),(8,4),(23,4),(26,8),(26,15),(6,15)],1)
        polygon(d,[(8,10),(9,6),(22,6),(24,9),(24,13),(8,13)],8)
        d.line((9,7,22,7),fill=9);d.rectangle((9,10,23,13),fill=1)
    else:
        polygon(d,[(5,11),(8,8),(23,8),(26,11),(26,14),(5,14)],9)
        d.line((8,9,23,9),fill=7);d.line((7,11,24,11),fill=8)
    d.rectangle((5,16,26,25),fill=8)
    d.rectangle((7,17,24,20),fill=9)
    d.rectangle((7,22,24,24),fill=9)
    d.line((7,21,24,21),fill=11);d.line((8,24,23,24),fill=8)
    for xx in (7,24):
        d.line((xx,14,xx,25),fill=11,width=2)
        d.point((xx,15),fill=7);d.point((xx,24),fill=7)
    d.rectangle((13,13,19,20),fill=11);d.rectangle((14,14,18,19),fill=7)
    d.point((15,16),fill=10);d.line((16,16,16,18),fill=11)
    d.line((7,26,24,26),fill=8)
    return im
def small_art(rows):
    im=Image.new('P',(16,16));im.putdata([v for row in rows for v in row]);return im
# Deliberately shaped 16x16 flower pointer and giraffe plush.
flower2,fd=canvas(16)
for pts in [[(6,1),(9,1),(11,4),(9,7),(6,7),(4,4)],[(11,4),(14,5),(14,8),(12,10),(9,9),(9,6)],[(10,9),(13,10),(12,14),(9,15),(7,12),(8,9)],[(5,9),(8,11),(7,15),(3,14),(2,11),(4,9)],[(2,4),(5,4),(7,6),(5,10),(2,9),(0,6)]]:
    polygon(fd,pts,15)
fd.rectangle((6,6,9,9),fill=7);fd.point((7,7),fill=13)
giraffe2,gd=canvas(16)
polygon(gd,[(3,1),(5,1),(5,3),(10,3),(10,1),(12,1),(12,4),(14,5),(14,8),(11,10),(10,11),(12,13),(12,15),(4,15),(4,12),(6,10),(5,9),(2,8),(2,5),(3,4)],11)
gd.rectangle((4,2,4,4),fill=8);gd.rectangle((11,2,11,4),fill=8)
gd.rectangle((4,4,11,8),fill=7);gd.rectangle((3,5,4,6),fill=9);gd.rectangle((11,5,12,6),fill=9)
gd.point((5,6),fill=1);gd.point((10,6),fill=1);gd.rectangle((5,8,10,9),fill=10);gd.point((8,8),fill=11)
gd.rectangle((7,10,9,12),fill=7);gd.rectangle((5,12,10,14),fill=7);gd.point((6,12),fill=8);gd.point((9,13),fill=8)
# Allocate 128 tiles in the secondary OBJ bank, with native 16x16 / 32x32 sizes.
obj=bytearray(128*32)
for tile,im in [(0,big_bia()),(4,big_bia(1)),(8,big_bia(2)),(12,big_sleep()),(64,big_chest()),(68,big_chest(True)),(72,flower2),(74,giraffe2),(76,small_art(lume)),(78,small_art(bia0))]:
    px=list(im.getdata());w,h=im.size
    for ty in range(h//8):
        for tx in range(w//8):
            t=planar([px[(ty*8+y)*w+tx*8:(ty*8+y)*w+tx*8+8] for y in range(8)],4)
            off=(tile+tx+ty*16)*32
            assert off+32<=len(obj)
            obj[off:off+32]=t
# Convert the ORIGINAL transparent 4-direction, 3-pose sheet to native 32x32 OBJ tiles.
# Each sprite is aligned by its feet; nearest sampling and a single 15-color palette
# preserve a coherent silhouette. Gear variants are original sprite layers.
sheet=Image.open(ROOT/'assets/bia-walk-reference.png').convert('RGBA')
def base_pose(direction,pose):
    cell=sheet.crop((pose*sheet.width//3,direction*sheet.height//4,(pose+1)*sheet.width//3,(direction+1)*sheet.height//4))
    bbox=cell.getchannel('A').point(lambda v:255 if v>=128 else 0).getbbox()
    assert bbox, (direction,pose)
    cropped=cell.crop(bbox)
    w=round(cropped.width*30/cropped.height)
    scaled=cropped.resize((w,30),Image.Resampling.NEAREST)
    im=Image.new('P',(32,32),0)
    for y in range(30):
        for x in range(w):
            r,g,b,alpha=scaled.getpixel((x,y))
            if alpha<128:continue
            k=min(range(1,16),key=lambda p:(r-sprite_colors[p][0])**2+(g-sprite_colors[p][1])**2+(b-sprite_colors[p][2])**2)
            im.putpixel(((32-w)//2+x,y+2),k)
    # Pattern is encoded directly in native indexed OBJ pixel data.
    # Use the existing rose shades so the 4bpp palette, shape, poses and all
    # other objects remain unchanged. Skin, outlines, hair and trousers are
    # untouched. The checks follow the garment (including the lowered hood).
    for y in range(18,26):
        for x in range(32):
            shade=im.getpixel((x,y))
            if shade not in (5,6,12,13,14):continue
            # Rose-pink checks: light fabric, medium stripes and dark crossings.
            vertical=(x-2)%4==0
            horizontal=(y-19)%4==0
            if vertical and horizontal:k=4
            elif vertical or horizontal:k=15
            else:k=3
            # Preserve garment's shaded edges.
            if shade in (6,14):k=4 if k==15 else 15
            im.putpixel((x,y),k)
    return im
def equipment_layer(im,direction,gear,pose):
    if not gear:return im.copy()
    out,draw=canvas()
    # Backpack rests against Bia's back rather than extending as a second large body.
    # Front shows only straps and a tiny side glimpse; profile and back show the bag.
    bx,by,bw=(11,17,10) if direction==1 else ((5,17,7) if direction==3 else (19,17,7))
    def bag(d):
        polygon(d,[(bx,by+2),(bx+2,by),(bx+bw-3,by),(bx+bw-1,by+2),(bx+bw-1,by+9),(bx+bw-3,by+10),(bx+1,by+10),(bx,by+8)],1)
        polygon(d,[(bx+1,by+3),(bx+2,by+1),(bx+bw-3,by+1),(bx+bw-2,by+3),(bx+bw-2,by+8),(bx+bw-3,by+9),(bx+1,by+9)],4)
        d.rectangle((bx+2,by+3,bx+bw-3,by+6),fill=15)
        d.line((bx+1,by+7,bx+bw-2,by+7),fill=3)
        d.point((bx+bw//2,by+7),fill=7)
        if gear==2:
            gx=bx+(bw-6)//2;gy=by-7
            polygon(d,[(gx,gy+1),(gx+1,gy),(gx+2,gy+2),(gx+4,gy+2),(gx+5,gy),(gx+6,gy+1),(gx+6,gy+5),(gx+4,gy+7),(gx+2,gy+7),(gx,gy+5)],11)
            d.rectangle((gx+1,gy+3,gx+5,gy+5),fill=7)
            d.rectangle((gx+2,gy+5,gx+4,gy+6),fill=10)
            d.point((gx+2,gy+4),fill=1);d.point((gx+5,gy+4),fill=1)
            d.point((gx+1,gy+2),fill=8);d.point((gx+5,gy+2),fill=8)
    if direction==1:
        out=im.copy();draw=ImageDraw.Draw(out);bag(draw)
    else:
        bag(draw)
        for y in range(32):
            for x in range(32):
                v=im.getpixel((x,y))
                if v:out.putpixel((x,y),v)
        draw=ImageDraw.Draw(out)
        if direction==0:
            draw.line((12,19,12,23),fill=4)
            draw.line((20,19,20,23),fill=4)
        elif direction==2:draw.line((19,19,18,23),fill=4)
        else:draw.line((13,19,14,23),fill=4)
    return out
def packed_pose(im):
    px=list(im.getdata())
    return b''.join(planar([px[(ty*8+y)*32+tx*8:(ty*8+y)*32+tx*8+8] for y in range(8)],4)
                    for ty in range(4) for tx in range(4))
# Same head and clothing as the walking sprite; the bed supplies its own blanket.
sitting=base_pose(0,0).copy()
sd=ImageDraw.Draw(sitting)
sd.rectangle((0,26,31,31),fill=0)
polygon(sd,[(11,25),(20,25),(22,27),(20,29),(12,29),(10,28)],1)
sd.rectangle((12,26,19,27),fill=6)
sd.line((11,28,14,28),fill=15);sd.line((17,28,20,28),fill=15)
sleeping=base_pose(0,0).copy()
sl=ImageDraw.Draw(sleeping)
sl.rectangle((0,19,31,31),fill=0)
# Close eyes in the same face cluster.
sl.line((13,15,14,15),fill=11);sl.line((18,15,19,15),fill=11)
# A static Z marker replaces the flower when close enough to an object.
prompt,pd=canvas(16)
polygon(pd,[(4,1),(11,1),(14,4),(14,11),(11,14),(4,14),(1,11),(1,4)],11)
polygon(pd,[(4,2),(11,2),(13,4),(13,11),(11,13),(4,13),(2,11),(2,4)],10)
pd.rectangle((4,4,11,5),fill=11);pd.rectangle((4,10,11,11),fill=11)
for i in range(6):pd.rectangle((10-i,5+i,11-i,5+i),fill=11)
def stamp_obj(tile,im):
    px=list(im.getdata());w,h=im.size
    for ty in range(h//8):
        for tx in range(w//8):
            t=planar([px[(ty*8+y)*w+tx*8:(ty*8+y)*w+tx*8+8] for y in range(8)],4)
            off=(tile+tx+ty*16)*32
            obj[off:off+32]=t
stamp_obj(4,sitting);stamp_obj(12,sleeping);stamp_obj(104,prompt)
# Adult NPC: medium-brown hair, ivory blouse and rose apron. Same native
# 32x32 palette and scale as Bia; no photo or identifying data.
mother,md=canvas()
polygon(md,[(9,3),(13,1),(20,2),(24,5),(25,12),(24,18),(21,21),(10,21),(6,17),(6,9)],11)
polygon(md,[(9,5),(13,3),(20,3),(23,7),(23,15),(21,18),(10,18),(8,13)],8)
md.line((11,4,18,4),fill=9);md.line((8,8,8,14),fill=9)
polygon(md,[(10,8),(14,7),(18,8),(21,10),(22,15),(19,18),(13,18),(10,15)],2)
polygon(md,[(9,6),(14,4),(21,5),(23,9),(19,9),(16,7),(13,10),(10,11)],8)
# Readable eyes: ivory whites, two-pixel dark pupils and highlights, at native scale.
md.rectangle((11,11,15,14),fill=10);md.rectangle((17,11,21,14),fill=10)
md.rectangle((12,11,14,14),fill=1);md.rectangle((18,11,20,14),fill=1)
md.point((12,11),fill=13);md.point((18,11),fill=13)
md.point((10,15),fill=3);md.point((21,15),fill=3);md.line((15,16,17,16),fill=11)
polygon(md,[(10,18),(21,18),(24,20),(25,25),(22,28),(10,28),(6,24),(7,20)],1)
polygon(md,[(10,19),(21,19),(23,21),(24,23),(21,24),(12,24),(8,22)],13)
md.rectangle((13,19,19,27),fill=15);md.line((12,20,12,23),fill=4);md.line((20,20,20,23),fill=4)
md.rectangle((12,24,20,27),fill=4);md.rectangle((14,25,18,26),fill=3)
md.rectangle((8,23,10,25),fill=2);md.rectangle((21,23,23,25),fill=2)
md.rectangle((12,28,15,30),fill=6);md.rectangle((17,28,20,30),fill=6)
md.line((11,31,15,31),fill=1);md.line((17,31,21,31),fill=1)
stamp_obj(8,mother)
# Small fox Lume: cinnamon fur, cream muzzle, round glasses and pink scarf.
fox,fdx=canvas(16)
polygon(fdx,[(2,1),(5,2),(6,5),(10,5),(12,1),(14,3),(14,9),(12,12),(13,15),(3,15),(3,12),(1,10),(1,4)],11)
polygon(fdx,[(3,3),(5,5),(11,5),(12,3),(13,5),(13,9),(11,11),(4,11),(2,9),(2,5)],9)
polygon(fdx,[(3,7),(6,8),(8,7),(10,8),(13,7),(12,10),(9,12),(5,11)],10)
fdx.rectangle((3,6,6,8),fill=1);fdx.rectangle((9,6,12,8),fill=1)
fdx.point((4,7),fill=13);fdx.point((10,7),fill=13);fdx.line((6,7,9,7),fill=1);fdx.point((8,9),fill=1)
fdx.rectangle((4,11,11,12),fill=15);fdx.rectangle((10,12,12,14),fill=4)
fdx.rectangle((5,13,9,14),fill=8);fdx.point((4,15),fill=1);fdx.point((10,15),fill=1)
stamp_obj(76,fox)
# Ground fruit and low wildflower clusters (separate OBJ palette).
# They are not baked into the background, so collected fruit visibly disappears.
discovery_palette=[(0,0,0),(66,42,40),(116,62,46),(166,52,68),(225,79,84),(255,151,139),(125,54,38),(246,178,53),(255,218,111),(255,243,184),(74,107,58),(133,172,87),(201,220,129),(232,133,174),(254,190,210),(255,240,224)]
apple,ap=canvas(16)
ap.ellipse((3,11,12,14),fill=2)
polygon(ap,[(4,5),(7,4),(8,5),(11,4),(13,6),(13,10),(10,13),(6,13),(3,10),(3,7)],1)
polygon(ap,[(4,6),(7,5),(8,6),(11,5),(12,7),(12,10),(9,12),(6,12),(4,10)],4)
ap.line((5,8,5,10),fill=5);ap.point((6,7),fill=15);ap.line((8,3,8,6),fill=2)
polygon(ap,[(8,4),(9,2),(12,2),(11,4)],11)
orange,od=canvas(16)
od.ellipse((3,11,12,14),fill=2)
od.ellipse((3,4,13,13),fill=6);od.ellipse((4,5,12,12),fill=7)
od.point((6,7),fill=9);od.point((7,6),fill=8);od.line((8,3,8,5),fill=2)
polygon(od,[(8,4),(9,2),(12,2),(11,4)],11)
wild,wd=canvas(16)
for cx,cy,col in [(5,5,14),(11,7,13),(8,3,15)]:
    wd.line((cx,cy+2,8,13),fill=10)
    for dx,dy in [(0,-2),(-2,0),(2,0),(0,2)]:wd.point((cx+dx,cy+dy),fill=col)
    wd.rectangle((cx-1,cy-1,cx+1,cy+1),fill=col);wd.point((cx,cy),fill=7)
wd.line((4,11,8,13),fill=11,width=2);wd.line((11,11,8,13),fill=11,width=2)
stamp_obj(106,apple);stamp_obj(108,orange);stamp_obj(110,wild)
# One original backpack icon, and a five-petal cherry blossom indicator.
# Three tiles at 96,98,100 use previously unused 16x16 OBJ space.
bag_icon,bd=canvas(16)
bd.rectangle((5,1,10,3),fill=1);bd.rectangle((6,2,9,3),fill=15)
polygon(bd,[(4,3),(11,3),(14,6),(14,13),(12,15),(3,15),(1,13),(1,6)],1)
polygon(bd,[(4,4),(11,4),(13,6),(13,12),(11,14),(4,14),(2,12),(2,6)],4)
bd.rectangle((4,5,11,9),fill=15);bd.line((4,8,11,8),fill=3)
bd.rectangle((4,10,11,12),fill=3);bd.point((8,10),fill=7)
stamp_obj(96,bag_icon)
for filled,tile in [(True,98),(False,100)]:
    blossom,bld=canvas(16)
    # Soft paper backing keeps the icon readable on busy forest scenery.
    polygon(bld,[(2,0),(13,0),(15,2),(15,13),(13,15),(2,15),(0,13),(0,2)],11)
    polygon(bld,[(2,1),(13,1),(14,2),(14,13),(13,14),(2,14),(1,13),(1,2)],10)
    rim=4 if filled else 14;petal=15 if filled else 13;highlight=3 if filled else 5
    for pts in [[(5,2),(7,3),(8,2),(10,3),(10,6),(8,8),(5,6)],
                [(10,5),(12,4),(13,5),(14,7),(12,9),(9,9)],
                [(10,9),(13,10),(12,13),(10,14),(8,11)],
                [(6,9),(8,11),(6,14),(3,13),(3,10)],
                [(2,5),(4,4),(6,5),(7,8),(5,10),(2,9),(1,7)]]:
        polygon(bld,pts,rim)
    for x,y in [(7,4),(11,7),(10,11),(5,11),(4,7)]:
        bld.rectangle((x,y,x+1,y+1),fill=petal);bld.point((x,y),fill=highlight)
    bld.rectangle((7,7,9,9),fill=7 if filled else 14);bld.point((8,8),fill=10)
    stamp_obj(tile,blossom)
OBJECT_TILE={'apple':106,'orange':108,'flower':110}
OBJECT_ATTR={}
plush_discoveries=[d for d in DISCOVERIES if d.get('plush')]
# Secondary OBJ bank tile 192..255 occupies VRAM $F800-$FFFF, past
# the BG tilemap. Keep its data separate from the existing $E000 OBJ upload.
plush_obj=bytearray(0x800)
plush_palettes=[]
atlas=Image.open(ROOT/'assets/plush-atlas.png').convert('RGBA')
aw,ah=atlas.size
for i,d in enumerate(plush_discoveries):
    col,row=d['cell']%4,d['cell']//4
    toy=atlas.crop((col*aw//4,row*ah//3,(col+1)*aw//4,(row+1)*ah//3))
    mask=toy.getchannel('A').point(lambda a:255 if a>=128 else 0)
    assert mask.getbbox()
    toy.putalpha(mask);toy=toy.crop(mask.getbbox())
    scale=min(16/toy.width,16/toy.height)
    toy=toy.resize((max(1,round(toy.width*scale)),max(1,round(toy.height*scale))),Image.Resampling.NEAREST)
    pixels=[px[:3] for px in toy.getdata() if px[3]]
    samples=Image.new('RGB',(len(pixels),1));samples.putdata(pixels)
    qp=samples.quantize(colors=15,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE).getpalette()
    colors=[tuple(qp[j:j+3]) for j in range(0,45,3)]
    palette=[(0,0,0)]+colors
    plush_palettes.extend(palette)
    native=Image.new('P',(16,16),0)
    offx,offy=(16-toy.width)//2,16-toy.height
    for py in range(toy.height):
        for px in range(toy.width):
            rgba=toy.getpixel((px,py))
            if rgba[3]:
                native.putpixel((px+offx,py+offy),1+min(range(15),key=lambda j:sum((a-b)**2 for a,b in zip(colors[j],rgba[:3]))))
    tile=192+i*2
    OBJECT_TILE[d['kind']]=tile
    OBJECT_ATTR[d['kind']]=0x35+i*2
    data=list(native.getdata())
    for ty in range(2):
        for tx in range(2):
            b=planar([data[(ty*8+y)*16+tx*8:(ty*8+y)*16+tx*8+8] for y in range(8)],4)
            offset=(tile-192+tx+ty*16)*32
            plush_obj[offset:offset+32]=b
assert len(plush_palettes)==96
# Existing plush tiles 192..203 and 208..219 are immutable. Ambient
# art fills only unused blocks in the same native OBJ allocation.
used=set(range(192,204))|set(range(208,220))
ambient_tiles=[]
for tile,im in life_art(sprite_colors).items():
    data=list(im.getdata())
    for ty in range(2):
        for tx in range(2):
            n=tile+tx+ty*16
            assert 192<=n<=255 and n not in used,n
            used.add(n);ambient_tiles.append(n)
            b=planar([data[(ty*8+y)*16+tx*8:(ty*8+y)*16+tx*8+8] for y in range(8)],4)
            off=(n-192)*32;plush_obj[off:off+32]=b

bench_pose=equipment_layer(sitting,0,2,0)
walk_images=[equipment_layer(base_pose(d,p),d,g,p) for g in range(3) for d in range(4) for p in range(3)]
walk_bytes=[packed_pose(im) for im in walk_images]
# Preview actual palette-index sprite sheets (not used as a bitmap at runtime).
sheet_preview=Image.new('RGB',(32*12,32*3),(245,237,221))
for i,im in enumerate(walk_images):
    for y in range(32):
        for x in range(32):
            v=im.getpixel((x,y))
            if v:sheet_preview.putpixel(((i%12)*32+x,(i//12)*32+y),sprite_colors[v])
sheet_preview.save(OUT/'bia-native-walk-sheet.png')
def make_palette(bg,calm=False):
    if calm:
        bg=[tuple(round(v*.68+(sum(c)/3)*.32) for v in c) for c in bg]
    toys=plush_palettes if not calm else [tuple(round(v*.68+(sum(c)/3)*.32) for v in c) for c in plush_palettes]
    return b''.join(u16(rgb555(c)) for c in bg+sprite_colors+discovery_palette+toys)
# ROM allocation: one 32K code bank, remaining bank-aligned data blocks (DMA never crosses a bank).
rom=bytearray(b'\xff'*(1024*1024)); pos=0x8000; manifests={}
def put(name,data):
    global pos
    if len(data)>32768:raise ValueError(name)
    if pos%32768+len(data)>32768:pos=(pos+32767)&~32767
    assert pos+len(data)<=len(rom)
    off=pos;rom[off:off+len(data)]=data;pos+=len(data)
    addr=((off//32768)<<16)|0x8000|(off%32768)
    manifests[name]={'offset':off,'address':addr,'size':len(data)}
    return addr,len(data)
def chunks(name,data):
    return [put(name+str(i//32768),data[i:i+32768]) for i in range(0,len(data),32768)]
assets={}
for name,chr_,mp,pal in [('title',title_chr,title_map,title_pal),('settings',settings_chr,settings_map,settings_pal),('room',room_chr,room_map,room_pal),('kitchen',kitchen_chr,kitchen_map,kitchen_pal),('inventory',inventory_chr,inventory_map,inventory_pal),('leave',leave_chr,leave_map,leave_pal)]:
    assets[name]=(chunks(name+'_chr',chr_),put(name+'_map',mp),put(name+'_pal',make_palette(pal)),put(name+'_calm',make_palette(pal,True)))
for i,(chr_,mp,pal,*_) in fields.items():
    name=f'field_{i}'
    assets[name]=(chunks(name+'_chr',chr_),put(name+'_map',mp),put(name+'_pal',make_palette(pal)),put(name+'_calm',make_palette(pal,True)))
dialog_tiles_addr=put('dialog_chr',dialog_chr)
dialog_pages_addr=[put(f'dialog_page_{i+1}',v) for i,v in enumerate(dialog_maps)]
dialog_rest_chr_addr=put('dialog_restore_chr',dialog_restore_chr)
dialog_rest_map_addr=put('dialog_restore_map',dialog_restore_map)
out_panel_addr={}
for i,(slot,tiles,maps,restore_chr,restore_map) in out_panels.items():
    out_panel_addr[i]=(slot,put(f'out_{i}_glyphs',tiles),
        {k:put(f'out_{i}_page_{k}',v) for k,v in maps.items()},
        put(f'out_{i}_restore_chr',restore_chr),put(f'out_{i}_restore_map',restore_map))
bench_pose_addr=put('bench_pose',packed_pose(bench_pose))
obj_addr=put('obj',obj)
plush_obj_addr=put('plush_obj',plush_obj)
oam=bytearray([0,240,0,0]*128+[0]*32);oam[512]=0
oam_addr=put('oam_init',oam)
pose_assets=[put(f'bia_pose_{i:02}',v) for i,v in enumerate(walk_bytes)]

# Small assembler with labels and verified branch ranges; register width M=8, X=16 throughout.
class A:
    def __init__(self):self.code=bytearray();self.labels={};self.fix=[]
    def e(self,*v):self.code.extend(v)
    def l(self,n):assert n not in self.labels;self.labels[n]=0x8000+len(self.code)
    def abs(self,op,n):
        self.e(op);self.code.extend(u16(n))
    def j(self,n,op=0x4c):
        self.e(op);self.fix.append((len(self.code),n,'abs'));self.e(0,0)
    def br(self,op,n):
        self.e(op);self.fix.append((len(self.code),n,'rel'));self.e(0)
    def lda(self,n):self.e(0xa9,n)
    def sta(self,r):self.abs(0x8d,r)
    def stz(self,r):self.abs(0x9c,r)
    def load(self,r):self.abs(0xad,r)
    def set(self,r,v):self.lda(v);self.sta(r)
    def cmp(self,v):self.e(0xc9,v)
    def bitmask(self,v):self.e(0x29,v)
    def jsr(self,n):self.j(n,0x20)
    def rts(self):self.e(0x60)
    def finish(self):
        for at,n,mode in self.fix:
            addr=self.labels[n]
            if mode=='abs':self.code[at:at+2]=u16(addr)
            else:
                x=addr-(0x8000+at+1);assert -128<=x<=127,(n,x);self.code[at]=x&255
        return self.code
a=A()
# Low WRAM mirror at CPU $0000.
STATE=0; SEL=1; CALM=2; OLDH=3; OLDL=4; NEW_H=5; NEW_L=6; PRESS_H=7; PRESS_L=8; X=9; Y=10; LX=11; LY=12; PREF=13; WOKE=14; BAG=15; GIRA=16; PREV=17; BLOCK=18; DIR=19; DIRMASK=20; POSE=21; WALK=22; CACHE=23; FRAME_ID=24; CHOOSE=25; WAKE_TICK=26; INTERACT=27; REACH=28; DIALOG=29; TALKED=30; ACTION=31; SX=32; SY=33; OLDLX=34; OLDLY=35; SECTOR=36; OLDSECTOR=37; CROSSED=38; TRAIL_INDEX=40; TRAIL_HI=41; PICKED=42; OUT_DIALOG=43; PLUSH_PICKED=44; ENERGY=45; RETURN_STATE=46; AMB_TICK=47; AMB_COUNT=48; AMB_SHIFT=49; TRAIL_X=0x100; TRAIL_Y=0x120
def dma(pair,dest,mode):
    addr,n=pair
    for reg,v in [(0x4300,mode),(0x4301,dest),(0x4302,addr&255),(0x4303,(addr>>8)&255),(0x4304,addr>>16),(0x4305,n&255),(0x4306,n>>8),(0x420b,1)]:a.set(reg,v)
def vraddr(word):a.set(0x2116,word&255);a.set(0x2117,word>>8)
def pal(pair):a.stz(0x2121);dma(pair,0x22,0)
def upload(name):
    ch,mp,p,n=assets[name]
    a.set(0x2100,0x80);a.set(0x2115,0x80);vraddr(0)
    for chunk in ch:dma(chunk,0x18,1)
    vraddr(0x7800);dma(mp,0x18,1)
    a.load(CALM);a.br(0xf0,name+'_normal')
    pal(n);a.j(name+'_pal_done');a.l(name+'_normal');pal(p);a.l(name+'_pal_done')
def oam_begin():
    a.stz(0x2102);a.stz(0x2103)
def oam_byte(v=None,reg=None):
    if reg is not None:a.load(reg)
    else:a.lda(v)
    a.sta(0x2104)
def set_sizes(value,hud=False):
    # Three 16x16 HUD sprites are physically first in OAM, so they stay
    # in front of gameplay sprites. Shift their size bits by three slots.
    value=value<<6 if hud else value
    a.stz(0x2102);a.set(0x2103,1);oam_byte(value&255);oam_byte(value>>8)
def game_oam_begin():
    oam_begin();a.jsr('life_oam')
def hide_second():
    for v in [0,240,0,0]*14:oam_byte(v)
def within(x0,x1,y0,y1,fail):
    a.load(X);a.cmp(x0);a.br(0x90,fail);a.cmp(x1);a.br(0xb0,fail)
    a.load(Y);a.cmp(y0);a.br(0x90,fail);a.cmp(y1);a.br(0xb0,fail)
a.l('reset');a.e(0x78,0x18,0xfb,0xc2,0x10,0xe2,0x20,0xa2,0xff,0x1f,0x9a,0x4b,0xab,0xd8)
a.set(0x2100,0x80);a.stz(0x4200);a.stz(0x420c)
for r in range(50):a.stz(r)
a.set(CALM,1)
for r,v in [(0x2101,0x63),(0x2105,3),(0x2106,0),(0x2107,0x78),(0x2108,0),(0x210b,0),(0x212c,0x11),(0x212d,0),(0x212e,0),(0x212f,0),(0x2130,0),(0x2131,0),(0x2133,0),(0x2115,0x80)]:a.set(r,v)
for r in [0x210d,0x210e]:a.stz(r);a.stz(r)
vraddr(0x7000);dma(obj_addr,0x18,1)
vraddr(0x7c00);dma(plush_obj_addr,0x18,1)
oam_begin();dma(oam_addr,0x04,0)
a.jsr('title_load')
a.set(0x4200,1) # joypad autoread, poll vblank rather than using interrupt.
a.l('loop');a.jsr('frame');a.load(STATE);a.br(0xf0,'menu_call');a.cmp(1);a.br(0xf0,'field_call');a.cmp(3);a.br(0xf0,'room_call');a.cmp(4);a.br(0xf0,'kitchen_call');a.cmp(5);a.br(0xf0,'inventory_call');a.cmp(6);a.br(0xf0,'leave_call');a.jsr('settings_update');a.j('loop')
a.l('menu_call');a.jsr('menu_update');a.j('loop')
a.l('field_call');a.jsr('field_update');a.j('loop')
a.l('room_call');a.jsr('room_update');a.j('loop')
a.l('kitchen_call');a.jsr('kitchen_update');a.j('loop')
a.l('inventory_call');a.jsr('inventory_update');a.j('loop')
a.l('leave_call');a.jsr('leave_update');a.j('loop')
# wait for new vblank and autojoy completion
a.l('frame');a.l('end_blank');a.load(0x4212);a.bitmask(0x80);a.br(0xd0,'end_blank')
a.l('begin_blank');a.load(0x4212);a.bitmask(0x80);a.br(0xf0,'begin_blank')
# autojoy may not be busy on first scanline; wait until it has begun, then ended.
a.l('joy_begin');a.load(0x4212);a.bitmask(1);a.br(0xf0,'joy_begin')
a.l('joy_end');a.load(0x4212);a.bitmask(1);a.br(0xd0,'joy_end')
for hw,new,old,press in [(0x4219,NEW_H,OLDH,PRESS_H),(0x4218,NEW_L,OLDL,PRESS_L)]:
    a.load(hw);a.sta(new);a.load(old);a.e(0x49,255);a.abs(0x2d,new);a.sta(press);a.load(new);a.sta(old)
a.rts()
# title loader, cursor coordinates match the three lines in the approved title illustration
a.l('title_load');a.stz(STATE);upload('title');set_sizes(0);a.jsr('title_cursor');a.set(0x2100,0x0f);a.rts()
a.l('title_cursor');oam_begin();oam_byte(4);a.load(SEL);a.br(0xf0,'cursor0');a.cmp(1);a.br(0xf0,'cursor1');a.lda(202);a.j('cursor_y')
a.l('cursor0');a.lda(176);a.j('cursor_y');a.l('cursor1');a.lda(189);a.l('cursor_y');a.sta(0x2104);oam_byte(72);oam_byte(0x31);hide_second();a.rts()
# high byte: B/Y/Select/Start/Up/Down/Left/Right; low byte: A/X/L/R.
a.l('menu_update');a.load(PRESS_H);a.bitmask(8);a.br(0xf0,'menu_down');a.load(SEL);a.br(0xf0,'menu_down');a.abs(0xce,SEL)
a.l('menu_down');a.load(PRESS_H);a.bitmask(4);a.br(0xf0,'menu_select');a.load(SEL);a.cmp(2);a.br(0xf0,'menu_select');a.abs(0xee,SEL)
a.l('menu_select');a.load(PRESS_L);a.bitmask(0x80);a.br(0xd0,'enter');a.load(PRESS_H);a.bitmask(0x10);a.br(0xd0,'enter');a.jsr('title_cursor');a.rts()
a.l('enter');a.load(SEL);a.cmp(2);a.br(0xf0,'settings_enter');a.load(SEL);a.br(0xf0,'choose_calm');a.load(PREF);a.j('enter_field');a.l('choose_calm');a.lda(1);a.l('enter_field');a.sta(CALM);a.jsr('room_load');a.rts()
a.l('settings_enter');a.jsr('settings_load');a.rts()
# Life marker: three static sakuras. No damage, depletion or death yet.
a.l('life_oam')
for i,x in enumerate((194,211,228),1):
    oam_byte(x);oam_byte(5);a.load(ENERGY);a.cmp(i);a.br(0x90,f'life_empty_{i}')
    a.lda(98);a.j(f'life_tile_{i}');a.l(f'life_empty_{i}');a.lda(100)
    a.l(f'life_tile_{i}');a.sta(0x2104);oam_byte(0x31)
a.rts()
# Pause without altering location, movement, followers or collected flags.
a.l('inventory_open');a.load(STATE);a.sta(RETURN_STATE)
a.l('inventory_show');a.set(STATE,5);upload('inventory');set_sizes(0)
game_oam_begin()
items=[(BAG,0,96,0x31),(GIRA,0,74,0x31),(PICKED,1,106,0x33),(PICKED,2,106,0x33),
       (PICKED,4,108,0x33),(PICKED,8,108,0x33)]
items += [(PLUSH_PICKED,d['bit'],OBJECT_TILE[d['kind']],OBJECT_ATTR[d['kind']]) for d in plush_discoveries]
assert len(items)==len(inventory_slots)==12
for i,((reg,mask,tile,attr),(ix,iy)) in enumerate(zip(items,inventory_slots)):
    a.load(reg)
    if mask:a.bitmask(mask)
    a.br(0xf0,f'inventory_hide_{i}')
    oam_byte(ix);oam_byte(iy);a.j(f'inventory_item_{i}')
    a.l(f'inventory_hide_{i}');oam_byte(0);oam_byte(240)
    a.l(f'inventory_item_{i}');oam_byte(tile);oam_byte(attr)
a.set(0x2100,0x0f);a.rts()
a.l('inventory_update');a.load(PRESS_H);a.bitmask(0x80);a.br(0xf0,'inventory_check_start')
a.jsr('inventory_resume');a.rts()
a.l('inventory_check_start');a.load(PRESS_H);a.bitmask(0x10);a.br(0xf0,'inventory_stay')
a.jsr('leave_show');a.l('inventory_stay');a.rts()
a.l('inventory_resume');a.load(RETURN_STATE);a.sta(STATE);a.set(INTERACT,1)
a.load(STATE);a.cmp(1);a.br(0xd0,'inventory_resume_room');a.jsr('field_background');a.rts()
a.l('inventory_resume_room');a.cmp(3);a.br(0xd0,'inventory_resume_kitchen');a.jsr('room_background');a.rts()
a.l('inventory_resume_kitchen');a.jsr('kitchen_background');a.rts()
a.l('leave_show');a.set(STATE,6);upload('leave');set_sizes(0);oam_begin()
for v in [0,240,0,0]*15:oam_byte(v)
a.set(0x2100,0x0f);a.rts()
a.l('leave_update');a.load(PRESS_H);a.bitmask(0x80);a.br(0xf0,'leave_confirm')
a.jsr('inventory_show');a.rts()
a.l('leave_confirm');a.load(PRESS_L);a.bitmask(0x80);a.br(0xf0,'leave_stay')
a.jsr('title_load');a.l('leave_stay');a.rts()
# Six connected outdoor screens, arranged in three columns by two rows.
# The camera advances a screen at each traversable edge; no map-scale character shrink.
a.l('field_load');a.stz(OUT_DIALOG);a.set(STATE,1);a.set(SECTOR,HOME)
a.set(X,SPAWN[0]);a.set(Y,SPAWN[1]);a.set(LX,SPAWN[0]+20);a.set(LY,SPAWN[1])
a.set(DIR,0);a.set(DIRMASK,4);a.stz(POSE);a.stz(WALK);a.set(CACHE,255);a.set(INTERACT,1)
a.jsr('trail_reset');a.jsr('field_background');a.rts()
a.l('field_background')
for i in range(len(SECTORS)):
    a.load(SECTOR);a.cmp(i);a.br(0xd0,f'field_bg_next_{i}');a.jsr(f'field_bg_load_{i}');a.j('field_bg_ready');a.l(f'field_bg_next_{i}')
a.rts()
a.l('field_bg_ready');set_sizes(0x02,hud=True);a.jsr('room_animate');a.jsr('field_reach');a.jsr('field_oam');a.set(0x2100,0x0f);a.rts()
for i in range(len(SECTORS)):
    a.l(f'field_bg_load_{i}');upload(f'field_{i}');a.rts()
# Outdoor OAM: Bia, Lume, one proximity prompt, up to three discoveries.
# All six slots are explicitly refreshed, avoiding old-screen ghost objects.
a.l('field_oam');game_oam_begin()
a.load(OUT_DIALOG);a.cmp(17);a.br(0xd0,'field_try_bench')
# Bia is seated on the grassy bank, Lume just beside her.
for v in (32,99,0,0x31,18,126,76,0x31):oam_byte(v)
a.j('field_players_ready')
a.l('field_try_bench');a.cmp(4);a.br(0xd0,'field_normal_bia')
# Draw the seated pose on the actual bench; logical position stays safe.
for v in (91,101,0,0x31,123,126,76,0x31):oam_byte(v)
a.j('field_players_ready')
a.l('field_normal_bia');a.jsr('standing_oam')
# Only hide the fox if it would obscure the open reading panel.
oam_byte(reg=LX);a.load(OUT_DIALOG);a.br(0xf0,'field_fox_visible')
a.load(LY);a.cmp(161);a.br(0x90,'field_fox_visible');a.lda(240);a.j('field_fox_y')
a.l('field_fox_visible');a.load(LY);a.l('field_fox_y');a.sta(0x2104);oam_byte(76);oam_byte(0x31)
a.l('field_players_ready')
a.load(OUT_DIALOG);a.br(0xd0,'field_hide_prompt');a.load(REACH);a.br(0xf0,'field_hide_prompt')
a.cmp(1);a.br(0xd0,'field_other_prompt')
oam_byte(HOME_PROMPT[0]);oam_byte(HOME_PROMPT[1]);a.j('field_prompt_tail')
a.l('field_other_prompt');a.jsr('discovery_prompt');a.j('field_prompt_tail')
a.l('field_hide_prompt');oam_byte(0);oam_byte(240)
a.l('field_prompt_tail');oam_byte(104);oam_byte(0x31)
a.jsr('discovery_oam');a.jsr('ambient_oam');a.rts()
a.l('discovery_prompt')
for d in DISCOVERIES:
    i=d['id'];a.load(REACH);a.cmp(i);a.br(0xd0,f'prompt_next_{i}')
    oam_byte(d['prompt'][0]);oam_byte(d['prompt'][1]);a.rts();a.l(f'prompt_next_{i}')
oam_byte(0);oam_byte(240);a.rts()
a.l('discovery_oam')
for i in range(len(SECTORS)):
    a.load(SECTOR);a.cmp(i);a.br(0xd0,f'discovery_oam_next_{i}')
    a.j(f'discovery_oam_{i}');a.l(f'discovery_oam_next_{i}')
for v in [0,240,0,0]*3:oam_byte(v)
a.rts()
for i in range(len(SECTORS)):
    a.l(f'discovery_oam_{i}')
    visible=[d for d in DISCOVERIES if d['sector']==i and d['sprite']]
    assert len(visible)<=3
    for d in visible:
        id=d['id'];x,y=d['sprite']
        if d['bit']:
            a.load(PLUSH_PICKED if d.get('plush') else PICKED);a.bitmask(d['bit']);a.br(0xf0,f'discovery_show_{id}')
            oam_byte(0);oam_byte(240);a.j(f'discovery_sprite_tail_{id}');a.l(f'discovery_show_{id}')
        oam_byte(x);oam_byte(y)
        if d['bit']:a.l(f'discovery_sprite_tail_{id}')
        oam_byte(OBJECT_TILE[d['kind']]);oam_byte(OBJECT_ATTR.get(d['kind'],0x33))
    for v in [0,240,0,0]*(3-len(visible)):oam_byte(v)
    a.rts()
# Ambient movement: 23px triangle wave, one step every four frames.
# No random movement, flashing, sound, obstruction, or input requirement.
a.l('ambient_update');a.load(CALM);a.br(0xd0,'ambient_update_done')
a.abs(0xee,AMB_TICK);a.load(AMB_TICK);a.bitmask(3);a.br(0xd0,'ambient_update_done')
a.abs(0xee,AMB_COUNT);a.load(AMB_COUNT);a.cmp(48);a.br(0x90,'ambient_count_ok')
a.stz(AMB_COUNT);a.lda(0)
a.l('ambient_count_ok');a.cmp(24);a.br(0x90,'ambient_store_shift')
a.lda(47);a.e(0x38);a.abs(0xed,AMB_COUNT)
a.l('ambient_store_shift');a.sta(AMB_SHIFT)
a.l('ambient_update_done');a.rts()
# Six OAM slots available after player, companion, prompt and discovery
# sprites. Every slot rewritten on every frame, avoiding scene ghosts.
a.l('ambient_oam')
for i in range(6):
    a.load(SECTOR);a.cmp(i);a.br(0xd0,f'ambient_next_{i}');a.j(f'ambient_sector_{i}');a.l(f'ambient_next_{i}')
for v in [0,240,0,0]*6:oam_byte(v)
a.rts()
def ambient_x(x,direction):
    a.lda(x);a.e(0x18 if direction==1 else 0x38);a.abs(0x6d if direction==1 else 0xed,AMB_SHIFT);a.sta(0x2104)
for i,things in AMBIENT.items():
    a.l(f'ambient_sector_{i}');slots=0
    for j,(kind,x,y,direction) in enumerate(things):
        if kind.startswith('child'):
            # Two 16x16 sprites form one 16x32 child, preserving size table.
            t=204 if kind=='child_a' else 206
            for k in range(2):
                ambient_x(x,direction);oam_byte(y+16*k);oam_byte(t+32*k);oam_byte(0x31)
            slots+=2
        else:
            tile={'butterfly':224,'rabbit':228,'bird':232}[kind]
            ambient_x(x,direction)
            # During a dialogue hide a sprite only if it would cover the panel.
            if y>=160:
                a.load(OUT_DIALOG);a.br(0xf0,f'ambient_visible_{i}_{j}')
                a.lda(240);a.j(f'ambient_y_{i}_{j}');a.l(f'ambient_visible_{i}_{j}')
                a.lda(y);a.l(f'ambient_y_{i}_{j}');a.sta(0x2104)
            else:oam_byte(y)
            a.load(AMB_TICK);a.bitmask(8 if kind!='rabbit' else 16)
            a.br(0xf0,f'ambient_frame_a_{i}_{j}');a.lda(tile+2);a.j(f'ambient_frame_tile_{i}_{j}')
            a.l(f'ambient_frame_a_{i}_{j}');a.lda(tile)
            a.l(f'ambient_frame_tile_{i}_{j}');a.sta(0x2104);oam_byte(0x31)
            slots+=1
    assert slots<=6
    for v in [0,240,0,0]*(6-slots):oam_byte(v)
    a.rts()
a.l('field_update');a.jsr('release_interact')
a.load(OUT_DIALOG);a.br(0xf0,'field_check_menu');a.j('out_dialog_update')
a.l('field_check_menu');a.load(PRESS_H);a.bitmask(0x80);a.br(0xf0,'field_play');a.jsr('inventory_open');a.rts()
a.l('field_play');a.jsr('ambient_update');a.jsr('room_direction');a.jsr('field_motion')
a.load(CROSSED);a.br(0xf0,'field_still_here')
a.jsr('field_join');a.jsr('field_background');a.rts()
a.l('field_still_here');a.jsr('field_reach')
a.load(REACH);a.br(0xf0,'field_continue');a.load(INTERACT);a.br(0xd0,'field_continue')
a.load(NEW_L);a.bitmask(0x80);a.br(0xf0,'field_continue')
a.load(REACH);a.cmp(1);a.br(0xd0,'field_discover');a.jsr('kitchen_from_field');a.rts()
a.l('field_discover');a.jsr('discovery_interact');a.rts()
a.l('field_continue');a.jsr('follow_lume');a.jsr('room_animate');a.jsr('field_oam');a.rts()
a.l('field_reach');a.stz(REACH);a.load(SECTOR);a.cmp(HOME);a.br(0xd0,'field_other_reach');within(*HOME_REACH,'field_other_reach');a.set(REACH,1);a.rts()
a.l('field_other_reach')
for d in DISCOVERIES:
    i=d['id'];a.load(SECTOR);a.cmp(d['sector']);a.br(0xd0,f'reach_discovery_next_{i}')
    if d['bit']:
        a.load(PLUSH_PICKED if d.get('plush') else PICKED);a.bitmask(d['bit']);a.br(0xd0,f'reach_discovery_next_{i}')
    within(*d['reach'],f'reach_discovery_next_{i}');a.set(REACH,i);a.rts();a.l(f'reach_discovery_next_{i}')
a.rts()
a.l('discovery_interact');a.set(INTERACT,1);a.load(REACH);a.sta(OUT_DIALOG)
# Record each fruit or plush at most once; neither gates progression.
for d in DISCOVERIES:
    if not d['bit']:continue
    i=d['id'];a.load(OUT_DIALOG);a.cmp(i);a.br(0xd0,f'collect_next_{i}')
    reg=PLUSH_PICKED if d.get('plush') else PICKED
    a.load(reg);a.e(0x09,d['bit']);a.sta(reg);a.l(f'collect_next_{i}')
a.jsr('room_idle');a.load(OUT_DIALOG);a.cmp(17);a.br(0xd0,'out_try_bench_pose')
a.set(ENERGY,3);a.jsr('upload_bench_pose');a.j('out_pose_ready')
a.l('out_try_bench_pose');a.cmp(4);a.br(0xd0,'out_normal_pose');a.jsr('upload_bench_pose');a.j('out_pose_ready')
a.l('out_normal_pose');a.jsr('room_animate')
a.l('out_pose_ready');a.jsr('out_open');a.jsr('field_oam');a.rts()
a.l('upload_bench_pose')
addr,_=bench_pose_addr
for row in range(4):
    vraddr(0x7000+row*0x100);dma((addr+row*128,128),0x18,1)
a.rts()
a.l('out_dialog_update');a.load(PRESS_H);a.bitmask(0x80);a.br(0xd0,'out_close')
a.load(PRESS_L);a.bitmask(0x80);a.br(0xf0,'out_dialog_hold')
a.l('out_close');a.jsr('out_restore');a.stz(OUT_DIALOG);a.set(INTERACT,1);a.set(CACHE,255)
a.jsr('room_animate');a.jsr('field_reach');a.jsr('field_oam')
a.l('out_dialog_hold');a.rts()
# Use each region's actual palette and only overwrite the covered BG rows.
for action in ('open','restore'):
    a.l('out_'+action)
    for i in range(len(SECTORS)):
        a.load(SECTOR);a.cmp(i);a.br(0xd0,f'out_{action}_next_{i}');a.j(f'out_{action}_{i}');a.l(f'out_{action}_next_{i}')
    a.rts()
for i,(slot,tiles,maps,restore_chr,restore_map) in out_panel_addr.items():
    a.l(f'out_open_{i}');vraddr(slot*32);dma(tiles,0x18,1)
    for d in DISCOVERIES:
        if d['sector']!=i:continue
        n=d['id'];a.load(OUT_DIALOG);a.cmp(n);a.br(0xd0,f'out_page_next_{n}')
        vraddr(0x7800+22*32);dma(maps[d['kind']],0x18,1);a.rts();a.l(f'out_page_next_{n}')
    a.rts()
    a.l(f'out_restore_{i}');vraddr(slot*32);dma(restore_chr,0x18,1)
    vraddr(0x7800+22*32);dma(restore_map,0x18,1);a.rts()
# Record the player's actual successful footsteps in a small circular buffer.
# Lume retraces them, rather than trying to cut across walls or water.
a.l('trail_reset');a.stz(TRAIL_INDEX);a.stz(TRAIL_HI)
for i in range(24):
    a.load(LX);a.sta(TRAIL_X+i);a.load(LY);a.sta(TRAIL_Y+i)
a.rts()
a.l('follow_lume');a.load(WALK);a.br(0xf0,'follow_done')
a.abs(0xae,TRAIL_INDEX)
a.abs(0xbd,TRAIL_X);a.sta(LX);a.abs(0xbd,TRAIL_Y);a.sta(LY)
a.load(X);a.abs(0x9d,TRAIL_X);a.load(Y);a.abs(0x9d,TRAIL_Y)
a.abs(0xee,TRAIL_INDEX);a.load(TRAIL_INDEX);a.cmp(24);a.br(0x90,'follow_done');a.stz(TRAIL_INDEX)
a.l('follow_done');a.rts()
a.l('field_join');a.load(X);a.sta(LX);a.load(Y);a.sta(LY)
# Put the fox just behind the entry direction. At the very edge the fox
# may be partially clipped for a short moment instead of teleporting ahead.
for d,r,op,name in [(0,LY,0xe9,'down'),(3,LY,0x69,'up'),(6,LX,0x69,'left'),(9,LX,0xe9,'right')]:
    a.load(DIR);a.cmp(d);a.br(0xd0,'join_next_'+name)
    a.load(r);a.e(0x38 if op==0xe9 else 0x18,op,10);a.sta(r);a.j('join_done')
    a.l('join_next_'+name)
a.l('join_done');a.jsr('trail_reset');a.rts()
# Separate outdoor movement: all four edges are evaluated for a physical
# neighbor. A blocked destination is rejected before changing the camera.
xmin,xmax,ymin,ymax=BOUNDS
a.l('field_motion');a.stz(CROSSED);a.load(NEW_H);a.bitmask(15);a.br(0xd0,'field_motion_go');a.j('room_idle')
a.l('field_motion_go')
for d,r,near,far,op,side in [(0,Y,ymax,ymin,0xee,'down'),(3,Y,ymin,ymax,0xce,'up'),(6,X,xmin,xmax,0xce,'left'),(9,X,xmax,xmin,0xee,'right')]:
    a.load(DIR);a.cmp(d);a.br(0xd0,'field_dir_next_'+side)
    a.load(r);a.sta(PREV);a.cmp(near);a.br(0xd0,'field_move_local_'+side)
    a.jsr('cross_'+side);a.rts()
    a.l('field_move_local_'+side);a.abs(op,r);a.jsr('room_collision')
    a.load(BLOCK);a.br(0xf0,'field_move_success_'+side);a.load(PREV);a.sta(r);a.j('room_idle')
    a.l('field_move_success_'+side);a.j('room_step_phase')
    a.l('field_dir_next_'+side)
a.j('room_idle')
for side,r,far,dx,dy in [('down',Y,ymin,0,1),('up',Y,ymax,0,-1),('left',X,xmax,-1,0),('right',X,xmin,1,0)]:
    a.l('cross_'+side);a.load(SECTOR);a.sta(OLDSECTOR)
    for i in range(len(SECTORS)):
        x,y=i%3+dx,i//3+dy
        if 0<=x<3 and 0<=y<2:
            a.load(SECTOR);a.cmp(i);a.br(0xd0,f'cross_{side}_next_{i}')
            a.set(SECTOR,y*3+x);a.j(f'cross_{side}_candidate');a.l(f'cross_{side}_next_{i}')
    a.j('room_idle')
    a.l(f'cross_{side}_candidate');a.set(r,far);a.jsr('room_collision');a.load(BLOCK);a.br(0xf0,f'cross_{side}_ok')
    a.load(OLDSECTOR);a.sta(SECTOR);a.load(PREV);a.sta(r);a.j('room_idle')
    a.l(f'cross_{side}_ok');a.set(CROSSED,1);a.j('room_step_phase')
a.l('settings_load');a.set(STATE,2);a.load(PREF);a.sta(CALM);upload('settings');set_sizes(0);a.jsr('settings_cursor');a.set(0x2100,0x0f);a.rts()
a.l('settings_cursor');oam_begin();oam_byte(180);a.load(PREF);a.br(0xf0,'no_flower');a.lda(67);a.j('settings_y');a.l('no_flower');a.lda(240);a.l('settings_y');a.sta(0x2104);oam_byte(72);oam_byte(0x31);hide_second();a.rts()
a.l('settings_update');a.load(PRESS_H);a.bitmask(0x80);a.br(0xf0,'setting_toggle');a.jsr('title_load');a.rts()
a.l('setting_toggle');a.load(PRESS_L);a.bitmask(0x80);a.br(0xf0,'setting_done');a.load(PREF);a.e(0x49,1);a.sta(PREF);a.sta(CALM);a.jsr('settings_load');a.l('setting_done');a.rts()
# Room intro, first self-contained playable scene.
a.l('room_load')
a.stz(PICKED);a.stz(PLUSH_PICKED);a.stz(OUT_DIALOG);a.stz(AMB_TICK);a.stz(AMB_COUNT);a.stz(AMB_SHIFT);a.set(ENERGY,3);a.set(STATE,3);a.stz(WOKE);a.stz(BAG);a.stz(GIRA);a.stz(WAKE_TICK);a.stz(INTERACT);a.stz(REACH);a.stz(TALKED);a.stz(DIALOG);a.set(X,40);a.set(Y,54);a.stz(DIR);a.set(DIRMASK,4);a.stz(POSE);a.stz(WALK);a.set(CACHE,255)
a.jsr('room_background');a.rts()
a.l('room_return');a.set(STATE,3);a.set(X,120);a.set(Y,180);a.set(DIR,3);a.set(DIRMASK,8);a.set(POSE,0);a.stz(WALK);a.set(CACHE,255);a.set(INTERACT,1);a.set(WOKE,1)
a.jsr('room_reach');a.jsr('room_background');a.rts()
a.l('room_background');upload('room');set_sizes(0x0a,hud=True)
a.load(WOKE);a.br(0xf0,'room_render_only');a.jsr('room_animate')
a.l('room_render_only');a.jsr('room_oam');a.set(0x2100,0x0f);a.rts()
a.l('room_oam');game_oam_begin()
# Bia's sprite changes as she obtains her belongings.
# Anchor larger sprite around the previous foot-position, preserving responsive collisions.
a.load(X);a.e(0x38,0xe9,8);a.sta(0x2104)
a.load(WOKE);a.br(0xd0,'room_large_awake')
a.load(Y);a.e(0x38,0xe9,4);a.sta(0x2104);a.lda(12);a.j('room_bia_tile')
a.l('room_large_awake');a.load(Y);a.e(0x38,0xe9,16);a.sta(0x2104)
a.load(WOKE);a.cmp(2);a.br(0xd0,'room_standing_tile');a.lda(4);a.j('room_bia_tile')
a.l('room_standing_tile');a.lda(0)
a.l('room_bia_tile');a.sta(0x2104);oam_byte(0x31)
# Chest at foot of bed; open state persists during the scene.
oam_byte(32);oam_byte(113);a.load(BAG);a.br(0xf0,'room_closed');a.lda(68);a.j('room_chest_tile')
a.l('room_closed');a.lda(64);a.l('room_chest_tile');a.sta(0x2104);oam_byte(0x31)
# Giraffe is on bedside table, removed when acquired.
oam_byte(79);a.load(GIRA);a.br(0xf0,'room_gira_present');a.lda(240);a.j('room_gira_y')
a.l('room_gira_present');a.lda(51);a.l('room_gira_y');a.sta(0x2104);oam_byte(74);oam_byte(0x31)
# Unanimated, optional visual guide: flower points to each next interaction.
a.load(WOKE);a.br(0xf0,'guide_wake');a.cmp(1);a.br(0xd0,'guide_done');a.j('guide_chest')
a.l('guide_wake');oam_byte(62);oam_byte(51);a.lda(104);a.j('guide_write_tile')
a.l('guide_chest');a.load(BAG);a.br(0xd0,'guide_giraffe');oam_byte(62);oam_byte(122);a.j('guide_tail')
a.l('guide_giraffe');a.load(GIRA);a.br(0xd0,'guide_door');oam_byte(96);oam_byte(51);a.j('guide_tail')
a.l('guide_door');oam_byte(145);oam_byte(188);a.j('guide_tail')
a.l('guide_done');oam_byte(0);oam_byte(240)
a.l('guide_tail');a.load(REACH);a.br(0xf0,'guide_flower');a.lda(104);a.j('guide_write_tile')
a.l('guide_flower');a.lda(72)
a.l('guide_write_tile');a.sta(0x2104);oam_byte(0x31)
# Collected plushies decorate the bottom corners, leaving the door clear.
for d in plush_discoveries:
    i=d['id']
    a.load(PLUSH_PICKED);a.bitmask(d['bit']);a.br(0xf0,f'room_plush_hide_{i}')
    oam_byte(d['room'][0]);oam_byte(d['room'][1]);a.j(f'room_plush_tail_{i}')
    a.l(f'room_plush_hide_{i}');oam_byte(0);oam_byte(240)
    a.l(f'room_plush_tail_{i}');oam_byte(OBJECT_TILE[d['kind']]);oam_byte(OBJECT_ATTR[d['kind']])
for v in [0,240,0,0]*2:oam_byte(v)
a.rts()
a.l('room_update')
a.load(PRESS_H);a.bitmask(0x80);a.br(0xf0,'room_check_wake');a.jsr('inventory_open');a.rts()
a.l('room_check_wake')
# Release allows the next interaction; a held A is accepted when approaching.
a.load(NEW_L);a.bitmask(0x80);a.br(0xd0,'room_a_held');a.stz(INTERACT)
a.l('room_a_held');a.load(WOKE);a.cmp(1);a.br(0xd0,'room_not_awake');a.j('room_move');a.l('room_not_awake');a.cmp(0);a.br(0xf0,'room_sleeping');a.j('room_wake_sequence')
a.l('room_sleeping');a.load(PRESS_L);a.bitmask(0x80);a.br(0xf0,'room_stay_asleep')
# Sit up at the pillow, then move toward the edge over several visible frames.
a.set(WOKE,2);a.set(INTERACT,1);a.set(X,40);a.set(Y,77);a.stz(WAKE_TICK);a.jsr('room_oam')
a.l('room_stay_asleep');a.rts()
a.l('room_wake_sequence');a.abs(0xee,WAKE_TICK)
a.load(WAKE_TICK);a.cmp(13);a.br(0xb0,'wake_stand')
a.jsr('room_oam');a.rts()
# Stand after the short seated pause. Real walking poses are used throughout
# the route; no sliding static sprite or teleport across the room.
a.l('wake_stand');a.load(WOKE);a.cmp(2);a.br(0xd0,'wake_walk')
a.set(WOKE,3);a.set(DIR,9);a.set(DIRMASK,1);a.stz(POSE);a.stz(WALK)
a.l('wake_walk')
# Walk to the mattress edge, then step diagonally down beside the bed.
a.load(X);a.cmp(79);a.br(0xf0,'wake_x_done');a.abs(0xee,X)
a.l('wake_x_done');a.load(X);a.cmp(60);a.br(0x90,'wake_y_done')
a.load(Y);a.cmp(99);a.br(0xf0,'wake_y_done');a.abs(0xee,Y)
a.l('wake_y_done');a.load(X);a.cmp(79);a.br(0xd0,'wake_step');a.load(Y);a.cmp(99);a.br(0xd0,'wake_step')
a.set(WOKE,1);a.stz(DIR);a.set(DIRMASK,4);a.jsr('room_idle');a.jsr('room_reach');a.j('room_finish')
a.l('wake_step');a.jsr('room_step_phase');a.j('room_finish')
a.l('room_move');a.jsr('room_direction');a.jsr('room_motion');a.jsr('room_reach')
a.load(REACH);a.br(0xf0,'room_finish');a.load(INTERACT);a.br(0xd0,'room_finish')
a.load(NEW_L);a.bitmask(0x80);a.br(0xf0,'room_finish')
a.set(INTERACT,1);a.load(BAG);a.br(0xd0,'room_get_gira');a.set(BAG,1);a.j('room_reach_after')
a.l('room_get_gira');a.load(GIRA);a.br(0xf0,'room_pick_gira');a.jsr('kitchen_from_room');a.rts()
a.l('room_pick_gira');a.set(GIRA,1)
a.l('room_reach_after');a.jsr('room_reach')
a.l('room_finish');a.jsr('room_animate');a.jsr('room_oam');a.rts()
# Prompts and interactions use precisely the same forgiving area.
a.l('room_reach');a.stz(REACH);a.load(BAG);a.br(0xd0,'reach_gira')
within(18,87,103,161,'reach_done');a.set(REACH,1);a.rts()
a.l('reach_gira');a.load(GIRA);a.br(0xd0,'reach_bedroom_door')
within(60,140,65,124,'reach_done');a.set(REACH,1);a.rts()
a.l('reach_bedroom_door');within(100,144,170,188,'reach_done');a.set(REACH,1)
a.l('reach_done');a.rts()

# Helpers for scenes where Bia is standing.
a.l('release_interact');a.load(NEW_L);a.bitmask(0x80);a.br(0xd0,'release_done');a.stz(INTERACT);a.l('release_done');a.rts()
a.l('standing_oam');a.load(X);a.e(0x38,0xe9,8);a.sta(0x2104);a.load(Y);a.e(0x38,0xe9,16);a.sta(0x2104);oam_byte(0);oam_byte(0x31);a.rts()
# Kitchen transitions. All belongings and the completed conversation persist.
a.l('kitchen_from_room');a.set(X,120);a.set(Y,68);a.set(DIR,0);a.set(DIRMASK,4);a.j('kitchen_load')
a.l('kitchen_from_field');a.set(X,120);a.set(Y,181);a.set(DIR,3);a.set(DIRMASK,8)
a.l('kitchen_load');a.set(STATE,4);a.stz(DIALOG);a.stz(WALK);a.stz(POSE);a.set(CACHE,255);a.set(INTERACT,1)
a.jsr('kitchen_background');a.rts()
a.l('kitchen_background');upload('kitchen');set_sizes(0x0a,hud=True);a.jsr('room_animate');a.jsr('kitchen_reach');a.jsr('kitchen_oam');a.set(0x2100,0x0f);a.rts()
a.l('kitchen_oam');game_oam_begin();a.jsr('standing_oam')
oam_byte(125);oam_byte(82);oam_byte(8);oam_byte(0x31)
# One guide at a time: Z when reachable, flower indicating next destination.
a.load(DIALOG);a.br(0xd0,'kitchen_hide_guide')
a.load(ACTION);a.cmp(2);a.br(0xf0,'kitchen_guide_back');a.cmp(3);a.br(0xf0,'kitchen_guide_exit');a.cmp(4);a.br(0xf0,'kitchen_guide_exit')
a.load(TALKED);a.br(0xd0,'kitchen_after_talk_guide')
a.l('kitchen_guide_mom');oam_byte(151);oam_byte(88);a.j('kitchen_guide_tile')
a.l('kitchen_after_talk_guide');a.load(ACTION);a.cmp(1);a.br(0xf0,'kitchen_guide_mom')
a.l('kitchen_guide_exit');oam_byte(146);oam_byte(188);a.j('kitchen_guide_tile')
a.l('kitchen_guide_back');oam_byte(145);oam_byte(47);a.j('kitchen_guide_tile')
a.l('kitchen_hide_guide');oam_byte(0);oam_byte(240)
a.l('kitchen_guide_tile');a.load(ACTION);a.br(0xf0,'kitchen_guide_flower');a.lda(104);a.j('kitchen_guide_write')
a.l('kitchen_guide_flower');a.lda(72)
a.l('kitchen_guide_write');a.sta(0x2104);oam_byte(0x31)
for v in [0,240,0,0]*9:oam_byte(v)
a.rts()
a.l('kitchen_update');a.jsr('release_interact');a.load(DIALOG);a.br(0xf0,'kitchen_explore');a.j('dialog_update')
a.l('kitchen_explore');a.load(PRESS_H);a.bitmask(0x80);a.br(0xf0,'kitchen_move');a.jsr('inventory_open');a.rts()
a.l('kitchen_move');a.jsr('room_direction');a.jsr('room_motion');a.jsr('kitchen_reach')
a.load(ACTION);a.br(0xf0,'kitchen_continue');a.load(INTERACT);a.br(0xd0,'kitchen_continue');a.load(NEW_L);a.bitmask(0x80);a.br(0xf0,'kitchen_continue')
a.set(INTERACT,1);a.load(ACTION);a.cmp(2);a.br(0xd0,'kitchen_not_back');a.jsr('room_return');a.rts()
a.l('kitchen_not_back');a.cmp(3);a.br(0xd0,'kitchen_maybe_locked');a.jsr('field_load');a.rts()
a.l('kitchen_maybe_locked');a.cmp(4);a.br(0xd0,'kitchen_talk');a.set(DIALOG,4);a.j('kitchen_dialog_start')
a.l('kitchen_talk');a.set(DIALOG,1);a.l('kitchen_dialog_start');a.jsr('room_idle');a.jsr('room_animate');a.jsr('dialog_open');a.jsr('kitchen_oam');a.rts()
a.l('kitchen_continue');a.jsr('room_animate');a.jsr('kitchen_oam');a.rts()
a.l('kitchen_reach');a.stz(ACTION)
within(100,142,65,80,'kitchen_try_mom');a.set(ACTION,2);a.rts()
a.l('kitchen_try_mom');within(100,165,80,135,'kitchen_try_exit');a.set(ACTION,1);a.rts()
a.l('kitchen_try_exit');within(100,144,170,188,'kitchen_reach_done');a.load(TALKED);a.br(0xf0,'kitchen_locked_exit');a.set(ACTION,3);a.rts()
a.l('kitchen_locked_exit');a.set(ACTION,4)
a.l('kitchen_reach_done');a.rts()
# Dialogue overlay replaces only the last 8 BG1 tilemap rows.
# Tiles overwritten are referenced exclusively by those rows; restore on close.
a.l('dialog_open');vraddr(dialog_slot*32);dma(dialog_tiles_addr,0x18,1);a.jsr('dialog_page');a.rts()
a.l('dialog_page')
for i,pair in enumerate(dialog_pages_addr,1):
    a.load(DIALOG);a.cmp(i);a.br(0xd0,'dialog_next_'+str(i))
    vraddr(0x7800+20*32);dma(pair,0x18,1);a.rts();a.l('dialog_next_'+str(i))
a.rts()
a.l('dialog_restore');vraddr(dialog_slot*32);dma(dialog_rest_chr_addr,0x18,1)
vraddr(0x7800+20*32);dma(dialog_rest_map_addr,0x18,1);a.rts()
a.l('dialog_update');a.load(PRESS_H);a.bitmask(0x80);a.br(0xf0,'dialog_check_a');a.j('dialog_cancel')
a.l('dialog_check_a');a.load(PRESS_L);a.bitmask(0x80);a.br(0xf0,'dialog_done')
a.load(DIALOG);a.cmp(4);a.br(0xf0,'dialog_cancel');a.cmp(3);a.br(0xf0,'dialog_complete');a.abs(0xee,DIALOG);a.jsr('dialog_page');a.rts()
a.l('dialog_complete');a.set(TALKED,1)
a.l('dialog_cancel');a.stz(DIALOG);a.set(INTERACT,1);a.jsr('dialog_restore');a.jsr('kitchen_reach');a.jsr('kitchen_oam')
a.l('dialog_done');a.rts()

# Prefer the latest directional press, keep that direction while held.
# Cardinal movement avoids faster diagonal travel or fighting opposite inputs.
a.l('room_direction')
a.load(NEW_H);a.bitmask(15);a.br(0xf0,'direction_none')
a.load(PRESS_H);a.bitmask(15);a.br(0xd0,'direction_pick')
a.load(NEW_H);a.abs(0x2d,DIRMASK);a.br(0xd0,'direction_keep')
a.load(NEW_H);a.bitmask(15)
a.l('direction_pick');a.sta(CHOOSE)
for mask,d,n in [(4,0,'face_down'),(8,3,'face_up'),(2,6,'face_left'),(1,9,'face_right')]:
    a.load(CHOOSE);a.bitmask(mask);a.br(0xf0,n+'_next')
    a.set(DIR,d);a.set(DIRMASK,mask);a.rts();a.l(n+'_next')
a.l('direction_keep');a.rts()
a.l('direction_none');a.rts()
# Move one pixel per game frame, as before; now the character turns and takes steps.
# The smaller foot hitbox allows the head/shoulders to overlap furniture naturally.
a.l('room_motion');a.load(NEW_H);a.bitmask(15);a.br(0xd0,'room_motion_go');a.j('room_idle')
a.l('room_motion_go')
for d,r,minval,maxval,op,n in [(0,Y,65,187,0xee,'walk_down'),(3,Y,65,187,0xce,'walk_up'),(6,X,14,224,0xce,'walk_left'),(9,X,14,224,0xee,'walk_right')]:
    a.load(DIR);a.cmp(d);a.br(0xd0,n+'_next')
    a.load(r);a.cmp(minval if op==0xce else maxval);a.br(0xd0,n+'_advance');a.j('room_idle')
    a.l(n+'_advance');a.sta(PREV);a.abs(op,r);a.jsr('room_collision')
    a.load(BLOCK);a.br(0xf0,n+'_success');a.load(PREV);a.sta(r);a.j('room_idle')
    a.l(n+'_success');a.j('room_step_phase')
    a.l(n+'_next')
a.j('room_idle')
a.l('room_step_phase');a.abs(0xee,WALK);a.load(WALK);a.cmp(25);a.br(0x90,'room_phase_range');a.set(WALK,1);a.lda(1)
a.l('room_phase_range');a.cmp(7);a.br(0x90,'room_step_a');a.cmp(13);a.br(0x90,'room_step_neutral');a.cmp(19);a.br(0x90,'room_step_b')
a.l('room_step_neutral');a.stz(POSE);a.rts()
a.l('room_step_a');a.set(POSE,1);a.rts()
a.l('room_step_b');a.set(POSE,2);a.rts()
a.l('room_idle');a.stz(WALK);a.stz(POSE);a.rts()

# Only upload changed animation poses; four rows of 128 bytes, straight into
# the allocated 32x32 OBJ tile slot during the VBlank update.
a.l('room_animate')
a.load(GIRA);a.br(0xf0,'pose_check_bag');a.lda(24);a.j('pose_compute')
a.l('pose_check_bag');a.load(BAG);a.br(0xf0,'pose_plain');a.lda(12);a.j('pose_compute')
a.l('pose_plain');a.lda(0)
a.l('pose_compute');a.e(0x18);a.abs(0x6d,DIR);a.e(0x18);a.abs(0x6d,POSE)
a.abs(0xcd,CACHE);a.br(0xd0,'pose_changed');a.rts()
a.l('pose_changed');a.sta(CACHE);a.sta(FRAME_ID)
for i in range(36):
    a.cmp(i);a.br(0xd0,f'pose_dispatch_{i+1}');a.j(f'pose_upload_{i}');a.l(f'pose_dispatch_{i+1}')
a.rts()
for i,(addr,length) in enumerate(pose_assets):
    assert length==512
    a.l(f'pose_upload_{i}')
    for row in range(4):
        vraddr(0x7000+row*0x100)
        dma((addr+row*128,128),0x18,1)
    a.rts()
a.l('room_collision');a.stz(BLOCK);a.load(STATE);a.cmp(4);a.br(0xd0,'collision_not_kitchen');a.j('kitchen_collision');a.l('collision_not_kitchen');a.cmp(1);a.br(0xd0,'collision_bedroom');a.j('field_collision');a.l('collision_bedroom')
# Conservative rectangles based on resized bedroom artwork, tested for both axes.
for i,(x0,x1,y0,y1) in enumerate([(14,73,65,106),(70,96,65,74),(182,230,65,74),(208,225,81,108),(24,59,106,130)]+PLUSH_COLLISIONS):
    within(x0,x1,y0,y1,'room_obstacle_'+str(i));a.set(BLOCK,1);a.rts();a.l('room_obstacle_'+str(i))
a.rts()
# Kitchen floor collisions: upper stove/cupboards, breakfast table, mother, sideboard.
a.l('kitchen_collision')
for i,(x0,x1,y0,y1) in enumerate([(14,102,65,78),(143,240,65,80),(148,233,96,150),(125,143,88,105),(14,48,150,187)]):
    within(x0,x1,y0,y1,'kitchen_obstacle_'+str(i));a.set(BLOCK,1);a.rts();a.l('kitchen_obstacle_'+str(i))
a.rts()
# Collision geometry uses each sector's native coordinate system.
a.l('field_collision')
for i in range(len(SECTORS)):
    a.load(SECTOR);a.cmp(i);a.br(0xd0,f'field_collision_next_{i}');a.j(f'field_collision_{i}');a.l(f'field_collision_next_{i}')
a.set(BLOCK,1);a.rts()
for i,sector in enumerate(SECTORS):
    a.l(f'field_collision_{i}')
    for j,(x0,x1,y0,y1) in enumerate(sector['obstacles']):
        within(x0,x1,y0,y1,f'field_obstacle_{i}_{j}');a.set(BLOCK,1);a.rts();a.l(f'field_obstacle_{i}_{j}')
    a.rts()
a.l('irq');a.e(0x40)
code=a.finish();assert len(code)<0x7fc0;rom[:len(code)]=code
# Header + vectors, NTSC, ROM-only, 1 MiB. No copyrighted BIOS or game data.
rom[0x7fc0:0x7fd5]=b'BIA E LUME V0.15'.ljust(21,b' ')
rom[0x7fd5:0x7fdc]=bytes([0x20,0,10,0,1,0x33,0])
for v in [0x7fe4,0x7fe6,0x7fe8,0x7fea,0x7fee,0x7ff4,0x7ff8,0x7ffa,0x7ffe]:rom[v:v+2]=u16(a.labels['irq'])
rom[0x7ffc:0x7ffe]=u16(a.labels['reset'])
rom[0x7fdc:0x7fe0]=b'\0\0\0\0'
checksum=(sum(rom)+510)&0xffff
rom[0x7fdc:0x7fe0]=u16(checksum^0xffff)+u16(checksum)
assert sum(rom)&0xffff==checksum
path=OUT/'Bia-e-Lume-v0.15.sfc';path.write_bytes(rom)
# Reference previews of encoded graphics, before hardware output.
for name,im in [('title',title_preview),('settings',settings_preview),('room',room_preview),('kitchen',kitchen_preview),('inventory',inventory_preview),('leave',leave_preview)]:im.save(OUT/(name+'-preview.png'))
for i,(_,_,_,_,im) in fields.items():im.save(OUT/f'field_{i}-preview.png')
(OUT/'manifest.json').write_text(json.dumps({'rom_bytes':len(rom),'checksum':checksum,'code_bytes':len(code),'tiles':{'title':title_n,**{f'field_{i}':v[3] for i,v in fields.items()},'settings':settings_n,'room':room_n,'kitchen':kitchen_n,'inventory':inventory_n,'leave':leave_n},'inventory_slots':inventory_slots,'dialog_slot':dialog_slot,'room_decorations':PLUSH_TOYS,'room_plush_collisions':PLUSH_COLLISIONS,'assets':manifests,'labels':a.labels,'outdoor':{'home':HOME,'spawn':SPAWN,'bounds':BOUNDS,'sectors':SECTORS,'discoveries':DISCOVERIES,'ambient':AMBIENT,'details':FOREST_DETAILS,'dialogue':OUT_PAGES}},indent=2))
print(path, 'code',len(code),'tiles:',title_n,[v[3] for v in fields.values()],settings_n,'checksum',hex(checksum))
