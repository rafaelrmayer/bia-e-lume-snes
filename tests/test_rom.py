"""Regression checks on the ROM bytes. Limited CPU/MMIO model, not an SNES emulator."""
from pathlib import Path
import unittest, json, struct
from collections import deque
ROOT=Path(__file__).resolve().parents[1]
ROM=(ROOT/'build/Bia-e-Lume-v0.15.sfc').read_bytes()
M=json.loads((ROOT/'build/manifest.json').read_text())
L=M['labels']

class Machine:
    def __init__(self):
        self.ram=bytearray(0x2000)
        self.io=bytearray(0x4400)
        self.vram=bytearray(65536)
        self.cgram=bytearray(512)
        self.oam=bytearray(544)
        self.vp=self.cp=self.op=0
        self.a=self.x=0;self.z=False;self.c=False;self.stack=[]
        self.pc=int.from_bytes(ROM[0x7ffc:0x7ffe],'little')
        self.joy_h=self.joy_l=self.poll=0
        self.dmas=[]
    @property
    def play_oam(self):
        if self.ram[0] not in (1,3,4):return self.oam
        data=bytearray(self.oam[12:512])+bytearray(12)
        hi=int.from_bytes(self.oam[512:544],'little')>>6
        return data+hi.to_bytes(32,'little')
    def read(self,r):
        if r>=0x8000:return ROM[r-0x8000]
        if r<0x2000:return self.ram[r]
        if r==0x4212:
            v=(0,128,129,128)[self.poll%4];self.poll+=1;return v
        if r==0x4219:return self.joy_h
        if r==0x4218:return self.joy_l
        return self.io[r]
    def write(self,r,v):
        if r<0x2000:self.ram[r]=v;return
        self.io[r]=v
        if r in (0x2116,0x2117):
            self.vp=(self.io[0x2116]|self.io[0x2117]<<8)*2
        elif r==0x2118:self.vram[self.vp]=v
        elif r==0x2119:
            self.vram[self.vp+1]=v;self.vp=(self.vp+2)&65535
        elif r==0x2121:self.cp=v*2
        elif r==0x2122:self.cgram[self.cp]=v;self.cp=(self.cp+1)%512
        elif r in (0x2102,0x2103):
            self.op=(self.io[0x2102]|(self.io[0x2103]&1)<<8)*2
        elif r==0x2104:
            self.oam[self.op]=v;self.op=(self.op+1)%544
        elif r==0x420b and v==1:
            mode=self.io[0x4300];dest=self.io[0x4301]+0x2100
            addr=self.io[0x4302]|(self.io[0x4303]<<8)
            bank=self.io[0x4304];n=self.io[0x4305]|(self.io[0x4306]<<8)
            assert mode in (0,1) and addr>=0x8000 and n and addr+n<=0x10000
            start=bank*32768+addr-0x8000
            self.dmas.append((start,n,dest))
            for i in range(n):self.write(dest+(i%2 if mode else 0),ROM[start+i])
    def byte(self):
        v=self.read(self.pc);self.pc+=1;return v
    def word(self):
        lo=self.byte();return lo|self.byte()<<8
    def az(self,v):
        self.a=v&255;self.z=self.a==0
    def step(self):
        p=self.pc;op=self.byte()
        if op in (0x78,0xfb,0x9a,0x4b,0xab,0xd8):pass # modeled fixed widths / initial bank / stack
        elif op==0x18:self.c=False
        elif op==0x38:self.c=True
        elif op in (0xc2,0xe2):self.byte()
        elif op==0xa2:self.x=self.word()
        elif op==0xae:
            r=self.word();self.x=self.read(r)|(self.read(r+1)<<8);self.z=self.x==0
        elif op==0xa9:self.az(self.byte())
        elif op==0xad:self.az(self.read(self.word()))
        elif op==0xbd:self.az(self.read((self.word()+self.x)&65535))
        elif op==0x9d:self.write((self.word()+self.x)&65535,self.a)
        elif op==0x8d:self.write(self.word(),self.a)
        elif op==0x9c:self.write(self.word(),0)
        elif op in (0xc9,0xcd):
            v=self.byte() if op==0xc9 else self.read(self.word());self.z=self.a==v;self.c=self.a>=v
        elif op==0x29:self.az(self.a&self.byte())
        elif op==0x49:self.az(self.a^self.byte())
        elif op==0x09:self.az(self.a|self.byte())
        elif op==0x2d:self.az(self.a&self.read(self.word()))
        elif op in (0x6d,0x69):
            v=self.a+(self.read(self.word()) if op==0x6d else self.byte())+int(self.c);self.c=v>255;self.az(v)
        elif op in (0xed,0xe9):
            v=self.a-(self.read(self.word()) if op==0xed else self.byte())-(not self.c);self.c=v>=0;self.az(v)
        elif op in (0xce,0xee):
            r=self.word();v=(self.read(r)+(1 if op==0xee else -1))&255
            self.write(r,v);self.z=v==0
        elif op==0x20:
            target=self.word();self.stack.append(self.pc);self.pc=target
        elif op==0x60:self.pc=self.stack.pop()
        elif op==0x4c:self.pc=self.word()
        elif op in (0xf0,0xd0,0x90,0xb0):
            rel=self.byte();rel=rel-256 if rel>=128 else rel
            if (op==0xf0 and self.z) or (op==0xd0 and not self.z) or (op==0x90 and not self.c) or (op==0xb0 and self.c):self.pc+=rel
        else:raise AssertionError(f'Unsupported opcode {op:02x} at {p:04x}')
    def until_loop(self):
        for _ in range(20000):
            if self.pc==L['loop']:return
            self.step()
        raise AssertionError('Did not reach main loop')
    def frame(self,h=0,l=0):
        self.joy_h,self.joy_l=h,l;self.step();self.until_loop()
    def press(self,h=0,l=0):
        self.frame(h,l);self.frame()
def quit_game(c):
    c.press(h=128);assert c.ram[0]==5
    c.press(h=16);assert c.ram[0]==6
    c.press(l=128);assert c.ram[0]==0
def wake(c):
    c.press(l=128)
    for _ in range(80):
        if c.ram[14]==1:return
        c.frame()
    raise AssertionError('Wake animation failed to finish')
def asset(name):
    a=M['assets'][name];return ROM[a['offset']:a['offset']+a['size']]
def move(c,h,n):
    for _ in range(n):c.frame(h=h)
def enter_kitchen(c):
    c.press(l=128);wake(c)
    for _ in range(8):c.frame(h=4,l=128)
    c.frame();c.press(l=128)
    assert c.ram[15:17]==bytes([1,1])
    move(c,1,41);move(c,4,74);c.press(l=128)
    assert c.ram[0]==4
OUT=M['outdoor']
XMIN,XMAX,YMIN,YMAX=OUT['bounds']
SOLIDS=[]
for sector in OUT['sectors']:
    mask=bytearray(65536)
    for x0,x1,y0,y1 in sector['obstacles']:
        for y in range(y0,y1):mask[256*y+x0:256*y+x1]=bytes([1])*(x1-x0)
    SOLIDS.append(mask)
def blocked(s,x,y):return SOLIDS[s][256*y+x]
def pos(c):return (c.ram[36],c.ram[9],c.ram[10])
def find_path(start,target):
    assert not blocked(*start),start
    assert not blocked(*target),target
    q=deque([start]);parents={start:None}
    while q:
        s,x,y=q.popleft()
        if (s,x,y)==target:break
        for h,dx,dy in ((1,1,0),(4,0,1),(2,-1,0),(8,0,-1)):
            ns,nx,ny=s,x+dx,y+dy
            if nx>XMAX:
                if s%3==2:continue
                ns,nx=s+1,XMIN
            elif nx<XMIN:
                if s%3==0:continue
                ns,nx=s-1,XMAX
            elif ny>YMAX:
                if s//3==1:continue
                ns,ny=s+3,YMIN
            elif ny<YMIN:
                if s//3==0:continue
                ns,ny=s-3,YMAX
            p=(ns,nx,ny)
            if p not in parents and not blocked(*p):
                parents[p]=((s,x,y),h);q.append(p)
    if target not in parents:raise AssertionError(('unreachable',start,target))
    route=[]
    curr=target
    while curr!=start:
        prev,h=parents[curr];route.append((h,curr));curr=prev
    return route[::-1]
def travel(c,target,visited=None):
    for h,expected in find_path(pos(c),target):
        previous=c.ram[36]
        c.frame(h=h)
        assert pos(c)==expected,(pos(c),expected)
        if c.ram[36]!=previous:
            if visited is not None:visited.add(c.ram[36])
            assert c.vram[0xf000:0xf800]==asset(f'field_{c.ram[36]}_map')
            assert c.cgram==asset(f"field_{c.ram[36]}_"+('calm' if c.ram[2] else 'pal'))
    c.frame()
def enter_forest(c):
    enter_kitchen(c)
    move(c,4,24)
    for _ in range(4):c.press(l=128)
    assert c.ram[30]==1
    move(c,4,88)
    c.press(l=128)
    assert c.ram[0]==1
class TestROM(unittest.TestCase):
    def test_header_structure(self):
        self.assertEqual(len(ROM),1048576)
        comp,check=struct.unpack_from('<HH',ROM,0x7fdc)
        self.assertEqual(check^comp,65535)
        self.assertEqual(check,sum(ROM)&65535)
        self.assertEqual(ROM[0x7fd5],0x20)
        self.assertEqual(int.from_bytes(ROM[0x7ffc:0x7ffe],'little'),L['reset'])
        for n,a in M['assets'].items():
            o,s=a['offset'],a['size']
            self.assertLessEqual(o%32768+s,32768,n)
            self.assertLessEqual(o+s,len(ROM),n)
        for name,count in M['tiles'].items():
            self.assertLessEqual(count,896)
            self.assertEqual(len(asset(name+'_map')),2048)
            self.assertTrue(all(i<count for i in struct.unpack('<1024H',asset(name+'_map'))))
    def test_title_and_calm_mode(self):
        c=Machine();c.until_loop()
        self.assertEqual(c.ram[0],0)
        self.assertEqual(c.cgram,asset('title_calm'))
        self.assertEqual(c.vram[0xf000:0xf800],asset('title_map'))
        self.assertEqual(c.vram[0xe000:0xf000],asset('obj'))
        self.assertEqual(list(c.play_oam[:4]),[4,176,72,49])
        c.press(l=128)
        self.assertEqual(c.ram[0],3)
        self.assertEqual(c.cgram,asset('room_calm'))
        self.assertEqual(list(c.play_oam[:4]),[32,50,12,49])
        # Cannot wander before waking; A once wakes and steps onto clear floor.
        c.frame(h=1);self.assertEqual(c.ram[9],40)
        wake(c);self.assertEqual(c.ram[14],1)
        self.assertEqual(list(c.ram[9:11]),[79,99])
        self.assertEqual(c.play_oam[2],0)
        self.assertEqual(c.play_oam[512],0x0a)
        self.assertEqual(c.io[0x2101],0x63)
        # Cannot take giraffe before obtaining backpack.
        c.press(l=128);self.assertEqual(c.ram[15:17],bytes([0,0]))
        # Move toward bed; furniture collision stops entry.
        for _ in range(20):c.frame(h=2)
        self.assertEqual(c.ram[9],73)
        # Approach the chest from its right side.
        for _ in range(36):c.frame(h=4)
        for _ in range(13):c.frame(h=2)
        self.assertEqual(list(c.ram[9:11]),[60,135])
        c.press(l=128);self.assertEqual(c.ram[15],1)
        self.assertEqual(c.play_oam[2],0);self.assertEqual(c.play_oam[6],68)
        self.assertGreaterEqual(c.ram[23],12)
        # Approach table by walking back around bed, not through it.
        for _ in range(19):c.frame(h=1)
        for _ in range(36):c.frame(h=8)
        self.assertEqual(list(c.ram[9:11]),[79,99])
        c.press(l=128);self.assertEqual(c.ram[16],1)
        self.assertEqual(c.play_oam[2],0);self.assertGreaterEqual(c.ram[23],24);self.assertEqual(c.play_oam[9],240)
        self.assertEqual(c.play_oam[13],188)
        # Confirmed exit returns to title and hides all room objects.
        quit_game(c)
        self.assertEqual(c.ram[0],0)
        self.assertEqual([c.play_oam[i] for i in (5,9,13)],[240]*3)
        self.assertEqual(c.play_oam[512],0)
    def assert_pose(self,c,idx):
        self.assertEqual(c.ram[23],idx)
        for row in range(4):
            self.assertEqual(c.vram[0xe000+row*512:0xe000+row*512+128],asset(f'bia_pose_{idx:02}')[row*128:(row+1)*128])
    def test_four_directions_and_real_animation(self):
        c=Machine();c.until_loop();c.press(l=128);wake(c)
        self.assert_pose(c,0)
        c.frame(h=1)
        self.assert_pose(c,10) # right, first step
        c.frame(h=1); dmas=len(c.dmas)
        c.frame(h=1);self.assertEqual(len(c.dmas),dmas) # unchanged pose not retransferred
        for _ in range(5):c.frame(h=1)
        self.assert_pose(c,9) # right, neutral in mid gait
        for _ in range(6):c.frame(h=1)
        self.assert_pose(c,11) # right, other foot
        c.frame();self.assert_pose(c,9) # idle keeps facing
        x,y=c.ram[9:11];c.frame(h=4);self.assertEqual((c.ram[9],c.ram[10]),(x,y+1))
        self.assert_pose(c,1) # down, first step
        c.frame();self.assert_pose(c,0)
        c.frame(h=8);self.assert_pose(c,4) # up
        c.frame();self.assert_pose(c,3)
        c.frame(h=2);self.assert_pose(c,7) # left
        c.frame();self.assert_pose(c,6)
        self.assertEqual(c.vram[0xe800:0xf000],asset('obj')[0x800:]) # object bank intact
        self.assertGreaterEqual(len(set(asset(f'bia_pose_{i:02}') for i in range(36))),30)
    def test_latest_direction_no_diagonal_boost(self):
        c=Machine();c.until_loop();c.press(l=128);wake(c)
        c.frame(h=1);x,y=c.ram[9:11]
        c.frame(h=5);self.assertEqual((c.ram[9],c.ram[10]),(x,y+1))
        self.assertEqual(c.ram[19],0)
        c.frame(h=5);self.assertEqual((c.ram[9],c.ram[10]),(x,y+2))
        c.frame(h=1);self.assertEqual((c.ram[9],c.ram[10]),(x+1,y+2))
        self.assertEqual(c.ram[19],9)
    def test_wake_sequence_and_generous_interactions(self):
        c=Machine();c.until_loop();c.press(l=128)
        c.frame(l=128)
        self.assertEqual(c.ram[14],2)
        self.assertEqual(c.play_oam[2],4)
        self.assertEqual(list(c.ram[9:11]),[40,77])
        positions=[]
        for _ in range(80):
            c.frame()
            positions.append((c.ram[14],c.ram[9],c.ram[10],c.play_oam[2]))
            if c.ram[14]==1:break
        self.assertTrue(any(p[0]==3 and p[3]==0 for p in positions))
        self.assertGreater(len(set((p[1],p[2]) for p in positions)),20)
        self.assertEqual(positions[-1][:3],(1,79,99))
        # Approach chest with A held; can start holding before reaching target.
        c.frame()
        for _ in range(8):c.frame(h=4,l=128)
        self.assertEqual(c.ram[15],1)
        self.assertEqual(c.ram[16],0)
        # Continuing to hold A cannot grab giraffe without releasing it once.
        for _ in range(8):c.frame(l=128)
        self.assertEqual(c.ram[16],0)
        c.frame()
        self.assertEqual(c.ram[28],1)
        self.assertEqual(c.play_oam[14],104)
        c.press(l=128)
        self.assertEqual(c.ram[16],1)
        self.assertEqual(c.play_oam[9],240)
        # Menu works even mid-wake.
        quit_game(c);c.press(l=128);c.frame(l=128);quit_game(c)
        self.assertEqual(c.ram[0],0)
    def test_kitchen_dialogue_forest_round_trip(self):
        c=Machine();c.until_loop();enter_kitchen(c)
        self.assertEqual(tuple(c.ram[9:11]),(120,68))
        self.assertEqual(c.cgram,asset('kitchen_calm'))
        self.assertEqual(c.play_oam[6],8) # mother's native sprite
        self.assertEqual(c.play_oam[512],0x0a)
        self.assertEqual(c.vram[0xf000:0xf800],asset('kitchen_map'))
        # Return to bedroom using top passage preserves gear and awake state.
        c.press(l=128);self.assertEqual(c.ram[0],3)
        self.assertEqual(list(c.ram[14:17]),[1,1,1])
        c.press(l=128);self.assertEqual(c.ram[0],4)
        # The outside door is locked until conversation; gentle hint instead of failure.
        move(c,4,113)
        self.assertEqual(c.ram[31],4)
        c.press(l=128);self.assertEqual((c.ram[0],c.ram[29],c.ram[30]),(4,4,0))
        c.press(l=128);self.assertEqual((c.ram[29],c.ram[30]),(0,0))
        move(c,8,89)
        self.assertEqual(c.ram[31],1)
        original_bg=bytes(c.vram[:0xe000]);p0=tuple(c.ram[9:11])
        c.press(l=128);self.assertEqual(c.ram[29],1)
        self.assertEqual(bytes(c.vram[0xf500:0xf700]),asset('dialog_page_1'))
        move(c,1,12);self.assertEqual(tuple(c.ram[9:11]),p0)
        c.press(h=128);self.assertEqual(c.ram[29],0);self.assertEqual(c.ram[30],0)
        self.assertEqual(bytes(c.vram[:0xe000]),original_bg)
        self.assertEqual(bytes(c.vram[0xf000:0xf800]),asset('kitchen_map'))
        c.press(l=128);c.press(l=128);self.assertEqual(c.ram[29],2)
        self.assertEqual(bytes(c.vram[0xf500:0xf700]),asset('dialog_page_2'))
        c.press(l=128);self.assertEqual(c.ram[29],3)
        c.press(l=128);self.assertEqual((c.ram[29],c.ram[30]),(0,1))
        self.assertEqual(bytes(c.vram[:0xe000]),original_bg)
        self.assertEqual(bytes(c.vram[0xf000:0xf800]),asset('kitchen_map'))
        # Confirm collision with the mother, and return via the same clear corridor.
        move(c,1,30);self.assertEqual(c.ram[9],124)
        move(c,2,4);move(c,4,90);self.assertEqual(c.ram[31],3)
        c.press(l=128);self.assertEqual(c.ram[0],1)
        self.assertEqual(list(c.ram[14:17]),[1,1,1]);self.assertEqual(c.ram[30],1)
        home=OUT['home']
        self.assertEqual(c.cgram,asset(f'field_{home}_calm'))
        self.assertEqual(c.play_oam[6],76);self.assertEqual(c.play_oam[512],2)
        self.assertEqual(pos(c),(home,*OUT['spawn']))
        # Casa: movement stops at solid wall; interact from the clear threshold.
        move(c,8,80)
        self.assertEqual(c.ram[36],home)
        self.assertTrue(blocked(home,c.ram[9],c.ram[10]-1))
        travel(c,(home,*OUT['spawn']))
        c.press(l=128);self.assertEqual(c.ram[0],4)
        self.assertEqual(c.ram[30],1);self.assertEqual(c.ram[31],3)
        move(c,8,113);c.press(l=128);self.assertEqual(c.ram[0],3)
        self.assertEqual(list(c.ram[14:17]),[1,1,1])
    def test_expanded_forest_all_screens_and_bridge(self):
        c=Machine();c.until_loop();enter_forest(c)
        visited={c.ram[36]}
        # Visit the orchard, the sakura clearing, the bridge, the grove,
        # the central meadow, and return to the original front door.
        # All positions are native coordinates in their respective screens.
        for target in [(4,112,100),(5,110,125),(2,105,166),(1,84,111),(0,100,140),(3,*OUT['spawn'])]:
            travel(c,target,visited)
        self.assertEqual(visited,set(range(6)))
        self.assertEqual(c.ram[30],1)
        self.assertEqual(c.ram[15:17],bytes([1,1]))
        c.press(l=128);self.assertEqual(c.ram[0],4)
    def test_lume_retraces_footsteps(self):
        c=Machine();c.until_loop();enter_forest(c)
        history=[]
        route=find_path(pos(c),(4,112,100))
        last=c.ram[36]
        for h,expected in route:
            c.frame(h=h);self.assertEqual(pos(c),expected)
            if c.ram[36]!=last:
                history=[];last=c.ram[36]
            else:
                if len(history)>=24:self.assertEqual((c.ram[11],c.ram[12]),history[-24])
                history.append(tuple(c.ram[9:11]))
    def test_all_optional_discoveries(self):
        c=Machine();c.until_loop();enter_forest(c)
        picked=0; plush_picked=0
        for d in OUT['discoveries']:
            id,sector,kind=d['id'],d['sector'],d['kind']
            travel(c,(sector,*d['target']))
            self.assertEqual(c.ram[28],id,d)
            bg=bytes(c.vram[:0xe000])
            map0=bytes(c.vram[0xf000:0xf800])
            origin=pos(c)
            c.press(l=128);self.assertEqual(c.ram[43],id,d)
            self.assertEqual(c.vram[0xf580:0xf700],asset(f'out_{sector}_page_{kind}'),d)
            if d.get('plush'):plush_picked |= d['bit']
            else:picked |= d['bit']
            self.assertEqual(c.ram[42],picked,d)
            self.assertEqual(c.ram[44],plush_picked,d)
            self.assertEqual(c.vram[0xf800:],asset('plush_obj'))
            # No movement while reading or resting; no timer or automatic closing.
            move(c,8,40);self.assertEqual(pos(c),origin)
            self.assertEqual(c.ram[43],id)
            if kind=='bench':
                self.assertEqual(list(c.play_oam[:8]),[91,101,0,49,123,126,76,49])
                for row in range(4):
                    self.assertEqual(c.vram[0xe000+row*512:0xe000+row*512+128],
                                     asset('bench_pose')[row*128:(row+1)*128])
            c.press(l=128);self.assertEqual(c.ram[43],0)
            self.assertEqual(bytes(c.vram[:0xe000]),bg)
            self.assertEqual(bytes(c.vram[0xf000:0xf800]),map0)
            self.assertEqual(pos(c),origin)
            if d['bit']:
                self.assertFalse(c.ram[28],d)
                c.press(l=128);self.assertFalse(c.ram[43],d)
                # Collected item's sprite is no longer shown.
                slot=3+[v['id'] for v in OUT['discoveries'] if v['sector']==sector and v['sprite']].index(id)
                self.assertEqual(c.play_oam[slot*4+1],240)
            else:
                c.press(l=128);self.assertEqual(c.ram[43],id,d)
                c.press(h=128);self.assertFalse(c.ram[43])
        self.assertEqual(picked,15)
        self.assertEqual(plush_picked,63)
        travel(c,(OUT['home'],*OUT['spawn']))
        c.press(l=128);self.assertEqual(c.ram[0],4)
        self.assertEqual(c.ram[42],15)
        self.assertEqual([c.play_oam[i*4+1] for i in range(3,10)],[240]*7)
        self.assertEqual(c.ram[44],63)
        # Return to the bedroom and inspect all six collected toys.
        move(c,8,110);self.assertEqual(c.ram[31],2)
        c.press(l=128);self.assertEqual(c.ram[0],3)
        for i,d in enumerate(v for v in OUT['discoveries'] if v.get('plush')):
            self.assertEqual(list(c.play_oam[(4+i)*4:(5+i)*4]),[*d['room'],192+i*2,0x35+i*2])
        self.assertEqual(c.ram[44],63)
        c.frame();c.press(l=128);self.assertEqual(c.ram[0],4)
        move(c,4,112);c.frame()
        self.assertEqual(c.ram[31],3)
        c.press(l=128);self.assertEqual(c.ram[0],1);self.assertEqual(c.ram[42],15)
        first=OUT['discoveries'][0];travel(c,(first['sector'],*first['target']))
        self.assertFalse(c.ram[28]);c.press(l=128);self.assertFalse(c.ram[43])
        quit_game(c);c.press(l=128);self.assertEqual(c.ram[42],0)
        self.assertEqual(c.ram[44],0)
        self.assertEqual([c.play_oam[i*4+1] for i in range(4,10)],[240]*6)
    def test_partial_plush_collection_no_completion_requirement(self):
        c=Machine();c.until_loop();enter_forest(c)
        toys=[d for d in OUT['discoveries'] if d.get('plush')]
        chosen=toys[3]
        travel(c,(chosen['sector'],*chosen['target']))
        c.press(l=128);self.assertEqual(c.ram[43],chosen['id'])
        c.press(l=128);self.assertEqual(c.ram[44],8)
        self.assertEqual(c.ram[42],0)
        travel(c,(OUT['home'],*OUT['spawn']))
        c.press(l=128);self.assertEqual(c.ram[0],4)
        move(c,8,110);c.press(l=128);self.assertEqual(c.ram[0],3)
        for i,d in enumerate(toys):
            self.assertEqual(c.play_oam[(4+i)*4+1],d['room'][1] if i==3 else 240)
        c.frame();c.press(l=128);self.assertEqual(c.ram[0],4)
        self.assertEqual([c.play_oam[i*4+1] for i in range(3,10)],[240]*7)
        self.assertEqual(c.ram[44],8)
    def assert_life(self,c,energy=3):
        self.assertEqual(c.ram[45],energy)
        for i,x in enumerate((194,211,228)):
            self.assertEqual(list(c.oam[i*4:i*4+4]),[x,5,98 if i<energy else 100,0x31])
    def test_inventory_empty_and_resume_sleeping(self):
        c=Machine();c.until_loop();c.press(l=128)
        self.assert_life(c)
        start=bytes(c.ram[9:17]);c.press(h=128)
        self.assertEqual(c.ram[0],5)
        self.assertEqual(c.vram[0xf000:0xf800],asset('inventory_map'))
        self.assertEqual(c.cgram,asset('inventory_calm'))
        self.assert_life(c)
        self.assertEqual([c.oam[i*4+1] for i in range(3,15)],[240]*12)
        move(c,1,30);self.assertEqual(bytes(c.ram[9:17]),start)
        c.press(h=16);self.assertEqual(c.ram[0],6)
        self.assertEqual(c.vram[0xf000:0xf800],asset('leave_map'))
        self.assertTrue(all(c.oam[i*4+1]==240 for i in range(15)))
        c.press(h=128);self.assertEqual(c.ram[0],5)
        c.press(h=128);self.assertEqual(c.ram[0],3)
        self.assertEqual(bytes(c.ram[9:17]),start)
        self.assert_life(c);wake(c);self.assertEqual(c.ram[14],1)
    def test_inventory_real_items_pause_and_restore_all_scenes(self):
        c=Machine();c.until_loop();enter_kitchen(c)
        for scene in (4,):
            xy=bytes(c.ram[9:13]);bg=bytes(c.vram[0xf000:0xf800])
            c.press(h=128);self.assertEqual(c.ram[0],5)
            self.assertEqual([c.oam[i*4+1] for i in range(3,5)],[55,55])
            self.assertTrue(all(c.oam[i*4+1]==240 for i in range(5,15)))
            self.assert_life(c);c.press(h=128);self.assertEqual(c.ram[0],scene)
            self.assertEqual(bytes(c.ram[9:13]),xy);self.assertEqual(c.vram[0xf000:0xf800],bg)
        move(c,4,24);c.press(l=128);c.press(l=128);c.press(l=128);c.press(l=128)
        move(c,4,88);c.frame();c.press(l=128);self.assertEqual(c.ram[0],1)
        chosen=[next(d for d in OUT['discoveries'] if d['id']==i) for i in (2,14)]
        for d in chosen:
            travel(c,(d['sector'],*d['target']));c.press(l=128);c.press(l=128)
        self.assertEqual((c.ram[42],c.ram[44]),(1,8))
        start=bytes(c.ram[9:13]);sector=c.ram[36];trail=bytes(c.ram[0x100:0x138])
        bg=bytes(c.vram[:0xe000]);mp=bytes(c.vram[0xf000:0xf800])
        c.press(h=128);self.assertEqual(c.ram[0],5)
        self.assert_life(c)
        visible=[i for i in range(12) if c.oam[(3+i)*4+1]!=240]
        self.assertEqual(visible,[0,1,2,9])
        for i in visible:self.assertEqual(list(c.oam[(3+i)*4:(3+i)*4+2]),M['inventory_slots'][i])
        move(c,2,20);self.assertEqual(bytes(c.ram[9:13]),start)
        c.press(h=128);self.assertEqual(c.ram[0],1)
        self.assertEqual(c.ram[36],sector);self.assertEqual(bytes(c.ram[9:13]),start)
        self.assertEqual(bytes(c.ram[0x100:0x138]),trail)
        self.assertEqual(bytes(c.vram[:0xe000]),bg);self.assertEqual(bytes(c.vram[0xf000:0xf800]),mp)
        self.assertEqual((c.ram[42],c.ram[44]),(1,8));self.assert_life(c)
        self.assertEqual([c.oam[i*4+1] for i in (13,14)],[240,240])
        travel(c,(OUT['home'],*OUT['spawn']));c.press(l=128)
        move(c,8,110);c.press(l=128);self.assertEqual(c.ram[0],3)
        c.press(h=128);self.assertEqual(c.ram[0],5)
        self.assertEqual([i for i in range(12) if c.oam[(3+i)*4+1]!=240],visible)
        c.press(h=128);self.assertEqual(c.ram[0],3)
        self.assert_life(c)
        self.assertEqual(c.vram[0xf000:0xf800],asset('room_map'))
        self.assertEqual(c.play_oam[(4+3)*4+1],chosen[1]['room'][1])
        quit_game(c);c.press(l=128);self.assertEqual((c.ram[42],c.ram[44],c.ram[45]),(0,0,3))
    def test_life_indicator_supports_future_energy_states(self):
        c=Machine();c.until_loop();c.press(l=128)
        # Simulate future damage/restoration at the state boundary. Current
        # gameplay never changes energy, and zero does not end a game.
        for energy in (2,1,0,3):
            c.ram[45]=energy;c.press(h=128)
            self.assert_life(c,energy);c.press(h=128)
            self.assertEqual(c.ram[0],3);self.assert_life(c,energy)
    def test_father_optional_rest_and_energy(self):
        c=Machine();c.until_loop();enter_forest(c)
        # A collected item must survive an optional rest.
        item=next(d for d in OUT['discoveries'] if d['id']==2)
        travel(c,(item['sector'],*item['target']));c.press(l=128);c.press(l=128)
        d=next(d for d in OUT['discoveries'] if d['id']==17)
        travel(c,(d['sector'],*d['target']))
        c.ram[45]=1;c.frame();self.assert_life(c,1)
        start=pos(c);flags=(c.ram[42],c.ram[44]);trail=bytes(c.ram[0x100:0x140])
        c.press(l=128);self.assertEqual(c.ram[43],17);self.assert_life(c)
        self.assertEqual(list(c.play_oam[:8]),[32,99,0,49,18,126,76,49])
        move(c,1,40);self.assertEqual(pos(c),start);self.assertEqual(c.ram[43],17)
        c.press(h=128);self.assertFalse(c.ram[43]);self.assertEqual(pos(c),start)
        self.assertEqual((c.ram[42],c.ram[44]),flags);self.assertEqual(bytes(c.ram[0x100:0x140]),trail)
        self.assert_life(c)
    def test_father_dialogue_and_static_details(self):
        expected=['PAPAI','OI BIA, O QUE VOCÊ DESCOBRIU',
                  'ATÉ AGORA? CONTINUA EXPLORANDO','O MUNDO MINHA FILHA.','A/Z: LEVANTAR']
        self.assertEqual(OUT['dialogue']['father'],expected)
        kinds={d['kind'] for d in OUT['discoveries'] if d['sector']==1}
        chars=sorted(set(''.join(''.join(OUT['dialogue'][k]) for k in kinds)+' '))
        panel=struct.unpack('<192H',asset('out_1_page_father'))
        slot=panel[0]-len(chars)
        for y,line in enumerate(expected,1):
            self.assertEqual(list(panel[y*32+1:y*32+1+len(line)]),[slot+chars.index(ch) for ch in line])
        self.assertEqual(len(OUT['details']),14)
        self.assertEqual({d[2] for d in OUT['details']},{'mushroom','fern','lily','petals'})
    def test_ambient_life_static_calm_and_gentle_adventure(self):
        def ambient(m):return bytes(m.oam[36:60])
        for calm in (True,False):
            c=Machine();c.until_loop()
            if not calm:c.press(h=4)
            enter_forest(c);self.assertEqual(bool(c.ram[2]),calm)
            travel(c,(4,112,100));before=ambient(c);origin=pos(c)
            self.assertEqual([before[i] for i in (2,6,10,14)],[204,236,206,238])
            self.assertTrue(all(before[i]!=240 for i in range(1,24,4)))
            frames=[]
            for _ in range(192):
                c.frame();frames.append(ambient(c))
            self.assertEqual(pos(c),origin);self.assert_life(c)
            self.assertEqual((c.ram[42],c.ram[44]),(0,0))
            if calm:
                self.assertEqual(set(frames),{before})
            else:
                self.assertGreater(len(set(frames)),20)
                self.assertEqual({x[18] for x in frames},{224,226})
                self.assertEqual({x[22] for x in frames},{232,234})
                self.assertTrue(all(65<=x[0]<=88 and 107<=x[8]<=130 and x[0]==x[4] and x[8]==x[12] for x in frames))
            c.press(h=128);self.assertEqual(c.ram[0],5)
            clock=bytes(c.ram[47:50]);move(c,0,90);self.assertEqual(bytes(c.ram[47:50]),clock)
            c.press(h=128);self.assertEqual(c.ram[0],1)
            travel(c,(1,84,111));self.assertEqual([ambient(c)[i] for i in (9,13,17,21)],[240]*4)
            travel(c,(0,100,140));self.assertTrue(ambient(c)[6] in (228,230))
            frames=[]
            for _ in range(64):c.frame();frames.append(ambient(c)[6])
            self.assertEqual(set(frames),{228} if calm else {228,230})
    def test_hold_interaction_requires_release(self):
        c=Machine();c.until_loop();enter_forest(c)
        d=OUT['discoveries'][5];travel(c,(d['sector'],*d['target']))
        c.frame(l=128);self.assertEqual(c.ram[43],d['id'])
        for _ in range(30):c.frame(l=128)
        self.assertEqual(c.ram[43],d['id'])
        c.frame();c.press(l=128);self.assertFalse(c.ram[43])
        self.assertEqual(c.ram[28],d['id'])
    def test_room_plush_corner_and_clear_path(self):
        c=Machine();c.until_loop();c.press(h=4);c.press(l=128);wake(c)
        self.assertEqual(len(M['room_decorations']),15)
        self.assertEqual(len(M['room_plush_collisions']),3)
        # Traverse the central aisle to the toy corner. Its large penguin
        # stops the feet, but the central door route stays unobstructed.
        move(c,4,52);move(c,1,111)
        self.assertEqual(tuple(c.ram[9:11]),(190,151))
        move(c,4,30);self.assertEqual(tuple(c.ram[9:11]),(190,159))
        move(c,2,70);move(c,4,100)
        self.assertEqual(tuple(c.ram[9:11]),(120,187))
        self.assertEqual(c.ram[0],3)
    def test_settings_and_adventure(self):
        c=Machine();c.until_loop()
        c.press(h=4);self.assertEqual(c.ram[1],1)
        c.press(h=4);self.assertEqual(c.ram[1],2)
        c.press(h=4);self.assertEqual(c.ram[1],2)
        c.press(l=128);self.assertEqual(c.ram[0],2)
        self.assertEqual(c.cgram,asset('settings_pal'))
        self.assertEqual(c.play_oam[1],240)
        c.press(l=128);self.assertEqual(c.ram[13],1)
        self.assertEqual(c.cgram,asset('settings_calm'))
        self.assertEqual(c.play_oam[1],67)
        c.press(h=128);c.press(h=8);c.press(h=16)
        self.assertEqual(c.ram[0],3)
        self.assertEqual(c.cgram,asset('room_calm'))
        quit_game(c);c.press(h=4);c.press(l=128);c.press(l=128)
        self.assertEqual(c.ram[13],0)
        c.press(h=128);c.press(h=8);c.press(l=128)
        self.assertEqual(c.ram[0],3)
        self.assertEqual(c.cgram,asset('room_pal'))
if __name__=='__main__':unittest.main()
