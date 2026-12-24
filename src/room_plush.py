"""Original plush-toy atlas and bedroom prop placements at 256x224.
The toys are drawn as room decorations onto the existing game background
during asset compilation. Floor plushies use three small local hitboxes.
"""
from PIL import Image

# (animal, atlas cell, x, y, max width, max height), arranged on existing
# furniture surfaces. The door, floor, chest, Bia's pillow and collectible
# giraffe remain in their original positions.
PLUSH_TOYS=[
    ('ursinho',0,24,84,16,19),
    ('coelho',1,40,85,14,19),
    ('raposa',2,54,86,15,18),
    ('panda',3,195,34,13,14),
    ('gatinho',4,207,34,13,14),
    ('dinossauro',5,195,49,13,13),
    ('elefante',6,208,49,12,13),
    ('cachorrinho',7,220,49,12,13),
    ('pinguim',8,195,64,11,13),
    ('ouriço',9,207,64,12,12),
    ('sapo',10,220,64,11,13),
    ('baleia',11,24,66,13,10),
    ('panda_grande',3,205,125,29,29),
    ('coelho_grande',1,217,157,26,31),
    ('pinguim_grande',8,181,162,28,27),
]

# Feet-only collision around the three large floor plushies. Each stays
# at the far-right corner, leaving the rug and route to the door clear.
PLUSH_COLLISIONS=[(199,224,128,140),(211,230,159,174),(176,201,160,175)]

def render_plush(base,atlas_path):
    atlas=Image.open(atlas_path).convert('RGBA')
    assert atlas.getchannel('A').getextrema()[0]==0, 'atlas needs transparent background'
    w,h=atlas.size
    scene=base.convert('RGBA')
    for animal,cell,x,y,mw,mh in PLUSH_TOYS:
        col,row=cell%4,cell//4
        tile=atlas.crop((col*w//4,row*h//3,(col+1)*w//4,(row+1)*h//3))
        alpha=tile.getchannel('A').point(lambda a:255 if a>=128 else 0)
        bbox=alpha.getbbox()
        assert bbox, f'missing plush {animal}'
        tile.putalpha(alpha)
        tile=tile.crop(bbox)
        scale=min(mw/tile.width,mh/tile.height)
        tw,th=max(1,round(tile.width*scale)),max(1,round(tile.height*scale))
        toy=tile.resize((tw,th),Image.Resampling.NEAREST)
        scene.alpha_composite(toy,(x+(mw-tw)//2,y+mh-th))
    return scene.convert('RGB')
