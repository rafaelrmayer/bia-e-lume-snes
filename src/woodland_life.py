"""Original pixel art for the woodland's quiet inhabitants.

The standing father and book are a fixed decoration in the background near the waterfall.
Animals and children are separate native sprites. No borrowed game art.
"""
from PIL import Image, ImageDraw

FATHER_POS=(4,65)
# Original 38x47 pixel-art interpretation. Standing adult proportions,
# longer legs, a relaxed stance, glasses, coffee and a book on the rock.
def father_art():
    im=Image.new('RGBA',(38,47));d=ImageDraw.Draw(im)
    ink=(50,37,42,255); shade=(81,64,61,255); stone=(129,110,101,255)
    light=(180,163,144,255);hair=(51,38,37,255);hairlight=(92,74,66,255)
    skin=(238,181,132,255);shadow=(177,117,83,255);shine=(255,214,166,255)
    black=(45,45,52,255);shirt=(75,75,83,255);pants=(184,158,122,255)
    tan=(222,194,151,255);cream=(255,237,202,255);coffee=(107,56,37,255)
    # Contact shadow beneath the shoes and small book rock to one side.
    d.ellipse((5,43,29,46),fill=(70,85,49,255))
    d.polygon([(26,37),(32,35),(36,38),(37,42),(33,45),(26,44),(24,41)],fill=ink)
    d.polygon([(26,38),(32,36),(35,38),(36,41),(32,43),(27,43),(26,41)],fill=stone)
    d.line((27,38,32,37,35,38),fill=light,width=2)
    # Long, straight hiking trousers and two independently planted feet.
    d.polygon([(10,26),(23,26),(24,31),(23,40),(25,43),(25,45),(18,45),(16,42),(16,34),(14,36),(13,42),(14,44),(13,45),(6,45),(6,43),(8,40),(8,33)],fill=ink)
    d.polygon([(10,27),(22,27),(22,34),(21,41),(18,42),(18,33),(16,31),(14,34),(12,41),(9,41),(10,34)],fill=pants)
    d.line((11,29,11,36,10,40),fill=tan,width=2)
    d.line((19,29,20,35,19,40),fill=tan)
    d.line((8,43,12,43),fill=shirt);d.line((19,43,23,43),fill=shirt)
    # A relaxed straight torso with distinct shoulders and waist.
    d.polygon([(10,15),(13,14),(19,14),(23,16),(24,20),(22,25),(23,28),(10,28),(9,23),(7,20),(7,17)],fill=ink)
    d.polygon([(10,17),(14,15),(19,15),(22,17),(22,21),(21,25),(21,27),(11,27),(10,21),(9,19)],fill=black)
    d.line((10,17,14,16,19,16,21,18),fill=shirt,width=2)
    d.line((11,23,11,26),fill=shirt)
    d.rectangle((14,13,18,15),fill=shadow);d.line((14,14,18,14),fill=skin)
    # Left arm relaxed beside the body, right arm bent toward the coffee.
    d.polygon([(7,19),(10,19),(10,25),(9,29),(8,31),(5,30),(5,27),(6,23)],fill=ink)
    d.polygon([(7,21),(9,21),(8,27),(8,29),(6,29),(6,27)],fill=skin)
    d.line((7,25,7,28),fill=shadow)
    d.polygon([(22,18),(24,18),(26,21),(28,21),(28,16),(31,16),(31,23),(28,25),(24,24),(22,21)],fill=ink)
    d.polygon([(23,20),(25,22),(28,23),(29,20),(29,18),(30,18),(30,22),(28,24),(25,23)],fill=skin)
    # Dark hair, rectangular glasses and a friendly expression.
    d.polygon([(10,5),(12,2),(18,1),(21,3),(23,6),(23,11),(21,14),(12,15),(9,12),(8,8)],fill=ink)
    d.polygon([(10,6),(12,4),(18,3),(21,6),(21,11),(19,13),(12,13),(10,11)],fill=skin)
    d.polygon([(9,7),(11,3),(14,2),(18,1),(21,3),(22,6),(19,5),(16,4),(12,6),(10,8)],fill=hair)
    d.line((12,4,16,3,19,4),fill=hairlight)
    d.rectangle((10,7,14,9),outline=ink);d.rectangle((17,7,21,9),outline=ink)
    d.line((15,8,16,8),fill=ink);d.point((12,8),fill=ink);d.point((19,8),fill=ink)
    d.point((11,7),fill=shine);d.point((18,7),fill=shine)
    d.point((16,10),fill=shadow);d.line((14,12,18,12),fill=coffee)
    # Take-away coffee, with contrasting lid and sleeve.
    d.polygon([(26,12),(34,12),(34,14),(33,20),(27,20),(26,14)],fill=ink)
    d.polygon([(27,14),(33,14),(32,19),(28,19)],fill=cream)
    d.rectangle((28,16,32,17),fill=coffee)
    d.line((27,12,33,12),fill=cream,width=2);d.line((28,13,32,13),fill=coffee)
    d.point((31,18),fill=shine)
    # Open book on the rock.
    d.polygon([(25,35),(29,34),(32,35),(36,34),(37,40),(33,42),(25,40)],fill=ink)
    d.polygon([(26,36),(29,35),(32,36),(35,35),(36,39),(33,40),(26,39)],fill=cream)
    d.line((32,36,33,40),fill=stone);d.point((28,37),fill=shade);d.point((35,37),fill=shade)
    return im

def life_art(palette):
    # All images are indexed to the game's own sprite palette.
    def c(size=(16,16)):
        im=Image.new('P',size,0);return im,ImageDraw.Draw(im)
    art={}
    for narrow,tile in [(False,224),(True,226)]:
        im,d=c()
        # Peach-pink butterfly, two gentle wing poses.
        if not narrow:
            for pts in [[(7,7),(3,2),(1,3),(1,7),(5,9),(7,8)],[(8,7),(12,2),(14,3),(14,7),(10,9),(8,8)],[(6,8),(2,9),(3,12),(6,12),(7,10)],[(9,8),(13,9),(12,12),(9,12),(8,10)]]:
                d.polygon(pts,fill=4)
            d.polygon([(6,7),(3,3),(2,5),(3,7),(6,8)],fill=3)
            d.polygon([(9,7),(12,3),(13,5),(12,7),(9,8)],fill=3)
            d.point((4,5),fill=7);d.point((11,5),fill=7)
        else:
            d.polygon([(7,7),(4,2),(3,3),(4,7),(7,10)],fill=4)
            d.polygon([(8,7),(11,2),(12,3),(11,7),(8,10)],fill=4)
            d.line((5,4,6,7),fill=3);d.line((10,4,9,7),fill=3)
        d.line((7,6,7,10),fill=1);d.point((6,5),fill=1);d.point((8,5),fill=1)
        art[tile]=im
    for hopped,tile in [(False,228),(True,230)]:
        im,d=c();off=0 if hopped else 2
        d.ellipse((2,7+off,12,13+off),fill=14);d.ellipse((3,8+off,11,12+off),fill=13)
        d.ellipse((7,4+off,14,11+off),fill=14);d.ellipse((8,5+off,13,10+off),fill=10)
        d.ellipse((8,1+off,10,6+off),fill=14);d.ellipse((11,0+off,13,6+off),fill=14)
        d.line((9,2+off,9,5+off),fill=3);d.line((12,1+off,12,5+off),fill=3)
        d.ellipse((1,8+off,4,11+off),fill=13);d.point((12,7+off),fill=1);d.point((14,9+off),fill=3)
        d.line((9,13+off,13,13+off),fill=14);art[tile]=im
    for wing,tile in [(False,232),(True,234)]:
        im,d=c()
        d.polygon([(2,9),(5,7),(8,5),(12,5),(14,8),(12,12),(7,13),(4,11)],fill=1)
        d.polygon([(4,9),(8,6),(11,6),(13,8),(11,11),(7,12)],fill=5)
        d.ellipse((9,4,14,9),fill=6);d.ellipse((10,5,13,8),fill=13)
        d.point((12,6),fill=1);d.polygon([(14,7),(15,8),(14,9)],fill=7)
        d.polygon([(5,9),(4,5 if wing else 8),(8,4 if wing else 8),(10,8),(8,11)],fill=6)
        d.line((6,10,8,11),fill=13);d.point((8,13),fill=8);d.point((10,13),fill=8);art[tile]=im
    # Two little children: each is two native 16x16 tiles vertically.
    for i,(shirt,hair) in enumerate([(12,11),(15,9)]):
        im,d=c((16,32))
        d.polygon([(3,4),(5,1),(11,1),(14,5),(14,12),(11,15),(5,15),(2,11)],fill=1)
        d.polygon([(4,5),(6,3),(10,3),(13,6),(13,11),(10,14),(6,14),(3,11)],fill=2)
        d.polygon([(3,6),(4,2),(7,1),(11,2),(13,4),(13,7),(9,5),(7,4),(4,7)],fill=hair)
        d.point((6,9),fill=1);d.point((10,9),fill=1);d.line((7,12,9,12),fill=11)
        d.polygon([(5,15),(11,15),(13,18),(13,24),(10,25),(5,25),(3,24),(3,18)],fill=1)
        d.rectangle((5,16,11,23),fill=shirt);d.line((5,17,10,17),fill=13)
        # One child reaches out; the other holds a small ball.
        d.line((4,17,1,15,0,12),fill=1,width=3);d.line((4,17,1,15,0,12),fill=2)
        d.line((12,18,15,16),fill=1,width=3);d.line((12,18,15,16),fill=2)
        if i:
            d.ellipse((11,13,15,17),fill=11);d.ellipse((12,13,15,16),fill=7);d.point((13,14),fill=10)
        d.polygon([(4,24),(11,24),(12,29),(10,30),(8,26),(6,30),(3,29)],fill=1)
        d.rectangle((5,24,10,25),fill=6)
        d.line((5,26,4,29),fill=6,width=2);d.line((10,26,11,29),fill=6,width=2)
        d.line((2,30,5,30),fill=11,width=2);d.line((10,30,13,30),fill=11,width=2)
        art[204+i*2]=im.crop((0,0,16,16))
        art[236+i*2]=im.crop((0,16,16,32))
    return art

# Each tuple is (kind, base x, y, movement direction).
# Children use two slots apiece. All movement is ambient, no collision.
AMBIENT={
    0:[('butterfly',105,47,1),('rabbit',132,169,1),('bird',216,51,-1)],
    1:[('butterfly',182,128,1),('bird',137,38,1)],
    2:[('butterfly',104,166,1),('rabbit',136,136,1),('bird',197,48,1)],
    3:[('butterfly',64,170,1),('bird',211,65,-1),('rabbit',192,183,1)],
    4:[('child_a',65,121,1),('child_b',130,121,-1),('butterfly',119,44,1),('bird',193,70,-1)],
    5:[('butterfly',130,168,1),('bird',28,85,1),('rabbit',116,138,1)],
}
