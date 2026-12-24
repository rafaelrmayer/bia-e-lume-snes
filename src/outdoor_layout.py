"""Native map geometry for the original six-screen spring woodland.
Rectangles are in world-space *feet* coordinates before conversion to the
player's local sprite anchor. Kept separate for level editing and tests.
"""
HOME=3
SPAWN=(126,131)
HOME_REACH=(106,150,117,146)
HOME_PROMPT=(151,116)
BOUNDS=(8,239,16,207)
NAMES=['Bosque das macieiras','Ponte do riacho','Cerejeiras','Casa da Bia','Clareira','Pomar']
# The feet may overlap a tree's canopy, but not its trunk. Buildings and
# stream beds are solid. The deck of the bridge is a deliberate clear gap.
# x0,x1,y0,y1, with exclusive maxima.
WORLD_SOLID=[
    # Perimeter tree trunks and upper grove
    (0,33,0,62),(43,58,0,18),(91,115,0,24),(175,205,0,36),
    (0,17,63,104),(49,70,98,135),(140,168,65,96),(196,226,96,129),
    (86,127,119,142),(42,67,164,180),(0,20,136,182),
    # Stream: individual stretches, leaving the bridge (y=110..143) free.
    (256,306,0,31),(260,312,31,52),(269,319,52,73),
    (276,334,73,91),(286,354,91,107),(344,391,90,110),
    (387,431,76,103),(418,461,63,90),(464,491,37,78),
    (480,515,8,45),(504,543,0,15),
    (319,371,144,161),(310,362,161,180),(274,340,177,197),(222,280,185,205),
    # Bridge posts/rails: leave traversable deck through central horizontal band.
    (306,394,102,112),(306,394,139,148),
    (402,419,39,66),(447,466,24,39),
    # Father's rock at the west bank below the waterfall; feet only.
    (264,287,104,112),
    # Sakura trunks and scattered rocks
    (602,625,78,108),(533,555,129,155),(657,687,28,62),(713,735,160,190),(748,768,90,118),
    (633,655,183,194),(416,441,217,230),
    # Main house (walls, roof, shed, pots); threshold stays open below.
    (39,206,211,350),(195,244,264,339),(0,34,191,271),(0,32,290,355),
    (0,31,381,448),(43,89,426,448),(208,254,416,448),
    (287,322,400,417),(388,436,430,448),(446,476,418,448),
    # Side yard and orchard.
    (226,252,237,268),(382,400,305,317),(487,502,235,283),
    (491,512,309,329),(497,561,315,335),(578,598,315,337),
    (524,546,275,302),(574,596,250,276),(600,628,308,337),
    (642,739,220,291),(715,758,285,319),(747,768,264,292),
    (670,699,333,360),(573,592,377,402),(629,649,373,394),
    (509,523,374,397),(520,612,400,417),(635,712,397,416),
    (710,725,376,403),(735,750,339,371),(748,768,395,448),
]
SECTORS=[]
for i,name in enumerate(NAMES):
    sx,sy=i%3*256,i//3*224
    # player anchor is eight pixels left and fifteen above the feet.
    boxes=[]
    for a,b,c,d in WORLD_SOLID:
        x0,x1=max(0,a-sx-8),min(256,b-sx-8)
        y0,y1=max(0,c-sy-15),min(256,d-sy-15)
        if x0<x1 and y0<y1 and x0<255 and y0<255:
            boxes.append((x0,min(255,x1),y0,min(255,y1)))
    SECTORS.append({'name':name,'obstacles':boxes})

# First discoveries. Sprite coordinates are visual top-left; reach is in
# player anchor coordinates. Fruit bit flags are session-local and optional.
# No tally, objectives, timer, or completion requirement.
DISCOVERIES=[
    dict(id=2, sector=0, kind='apple', sprite=(68,137), reach=(56,83,111,141), target=(67,128), bit=1),
    dict(id=3, sector=0, kind='apple', sprite=(166,96), reach=(152,184,76,106), target=(165,98), bit=2),
    dict(id=4, sector=0, kind='bench', sprite=None, prompt=(112,109), reach=(83,126,127,150), target=(102,137), bit=0),
    dict(id=5, sector=1, kind='water', sprite=None, prompt=(107,112), reach=(70,112,109,126), target=(84,111), bit=0),
    dict(id=6, sector=2, kind='flower', sprite=(84,142), reach=(70,100,118,150), target=(83,135), bit=0),
    dict(id=7, sector=3, kind='flower', sprite=(55,153), reach=(41,72,129,160), target=(54,145), bit=0),
    dict(id=8, sector=4, kind='flower', sprite=(102,86), reach=(88,119,65,94), target=(101,78), bit=0),
    dict(id=9, sector=5, kind='orange', sprite=(76,54), reach=(62,92,29,62), target=(75,45), bit=4),
    dict(id=10, sector=5, kind='orange', sprite=(102,116), reach=(88,118,91,124), target=(101,108), bit=8),
]
# One optional plush in each region. Independent bits from the fruit
# collection; the animal name also selects its original plush atlas cell.
PLUSHES=[
    ('plush_bear',0,'URSINHO',0,(174,155),(157,190,130,164),(159,135),(24,184)),
    ('plush_rabbit',1,'COELHINHO',1,(184,153),(170,200,130,162),(171,132),(43,184)),
    ('plush_fox',2,'RAPOSINHA',2,(155,94),(141,171,70,103),(141,72),(62,184)),
    ('plush_panda',3,'PANDA',3,(179,163),(165,195,139,170),(165,139),(163,184)),
    ('plush_penguin',4,'PINGUIM',8,(50,143),(36,66,119,152),(36,119),(182,184)),
    ('plush_dino',5,'DINOSSAURO',5,(194,102),(180,210,78,111),(180,78),(201,184)),
]
for i,(kind,sector,name,cell,sprite,reach,target,room) in enumerate(PLUSHES):
    DISCOVERIES.append(dict(id=11+i,sector=sector,kind=kind,sprite=sprite,
        reach=reach,target=target,bit=1<<i,plush=True,name=name,cell=cell,room=room))
# Repeatable rest with dad on the west bank near the visible waterfall.
DISCOVERIES.append(dict(id=17,sector=1,kind='father',sprite=None,
    prompt=(38,82),reach=(12,55,94,129),target=(33,111),bit=0))
# A visible icon next to an object indicates Z only within its reach.
for item in DISCOVERIES:
    if item['sprite']:
        x,y=item['sprite'];item['prompt']=(x+12,y-14)
