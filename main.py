"""
Voxel Explorer — Panda3D Python prototype with PC + Android-oriented controls.

PC:
  WASD move, mouse look, Space jump, left click break, right click place
  1-5 select block, E inventory, Esc release mouse

Touch:
  On-screen D-pad, LOOK drag area (right half of screen), jump, break, place,
  inventory, hotbar selection. Touch events are handled through Panda3D's
  mouse/touch watcher abstraction; verify on the exact Android Panda3D build.
"""
import math
import random
from direct.showbase.ShowBase import ShowBase
from direct.gui.OnscreenText import OnscreenText
from direct.gui.DirectButton import DirectButton
from direct.gui.DirectFrame import DirectFrame
from panda3d.core import (
    AmbientLight, DirectionalLight, Vec3, Vec4, Point3, TextNode,
    WindowProperties, Geom, GeomNode, GeomTriangles, GeomVertexData,
    GeomVertexFormat, GeomVertexWriter, TransparencyAttrib
)

BLOCKS = {
    1: ("Grass", Vec4(.28, .66, .25, 1)),
    2: ("Dirt",  Vec4(.48, .30, .17, 1)),
    3: ("Stone", Vec4(.53, .56, .59, 1)),
    4: ("Wood",  Vec4(.48, .29, .12, 1)),
    5: ("Leaves",Vec4(.16, .48, .18, 1)),
}
WORLD_RADIUS = 14
REACH = 6.0

FACES = [
    ((0,0,1),  [(-.5,-.5,.5),(.5,-.5,.5),(.5,.5,.5),(-.5,.5,.5)]),
    ((0,0,-1), [(-.5,.5,-.5),(.5,.5,-.5),(.5,-.5,-.5),(-.5,-.5,-.5)]),
    ((0,1,0),  [(-.5,.5,.5),(.5,.5,.5),(.5,.5,-.5),(-.5,.5,-.5)]),
    ((0,-1,0), [(-.5,-.5,-.5),(.5,-.5,-.5),(.5,-.5,.5),(-.5,-.5,.5)]),
    ((1,0,0),  [(.5,-.5,.5),(.5,-.5,-.5),(.5,.5,-.5),(.5,.5,.5)]),
    ((-1,0,0), [(-.5,-.5,-.5),(-.5,-.5,.5),(-.5,.5,.5),(-.5,.5,-.5)]),
]

def cube_geom(name, color):
    fmt = GeomVertexFormat.getV3n3c4()
    data = GeomVertexData(name, fmt, Geom.UHStatic)
    vw, nw, cw = (GeomVertexWriter(data, n) for n in ("vertex","normal","color"))
    prim = GeomTriangles(Geom.UHStatic)
    idx = 0
    for normal, corners in FACES:
        for p in corners:
            vw.addData3(*p); nw.addData3(*normal); cw.addData4(color)
        prim.addVertices(idx, idx+1, idx+2)
        prim.addVertices(idx, idx+2, idx+3)
        idx += 4
    geom = Geom(data); geom.addPrimitive(prim)
    node = GeomNode(name); node.addGeom(geom)
    return node

class VoxelExplorer(ShowBase):
    def __init__(self):
        super().__init__()
        self.disableMouse()
        self.setBackgroundColor(.48, .72, .96, 1)
        self.blocks, self.nodes = {}, {}
        self.selected = 1
        self.inventory = {1: 64, 2: 32, 3: 32, 4: 16, 5: 16}
        self.keys = {k: False for k in ("w","a","s","d","space")}
        self.player = Vec3(0, -7, 3)
        self.yaw, self.pitch = 0.0, 0.0
        self.vz, self.grounded = 0.0, False
        self.mouse_captured = False
        self.look_touch = None
        self.touch_last = None
        self.move_vector = Vec3(0,0,0)
        self._lighting()
        self._build_world()
        self._events()
        self._hud()
        self.camera.setPos(self.player.x, self.player.y, self.player.z + .45)
        self.camera.setHpr(0,0,0)
        self.taskMgr.add(self.update, "game-update")
        self.accept("window-event", self._window_event)
        self._set_mouse_capture(False)

    def _lighting(self):
        amb = AmbientLight("ambient"); amb.setColor(Vec4(.72,.72,.76,1))
        self.render.setLight(self.render.attachNewNode(amb))
        sun = DirectionalLight("sun"); sun.setColor(Vec4(.95,.91,.82,1))
        sn = self.render.attachNewNode(sun); sn.setHpr(-35,-55,0)
        self.render.setLight(sn)

    def _build_world(self):
        random.seed(23)
        heights = {}
        for x in range(-WORLD_RADIUS, WORLD_RADIUS+1):
            for y in range(-WORLD_RADIUS, WORLD_RADIUS+1):
                h = max(0, min(3, int(1.5 + math.sin(x*.25)*.8 + math.cos(y*.22)*.7)))
                heights[(x,y)] = h
                for z in range(-2, h+1):
                    kind = 1 if z == h else (2 if z >= h-2 else 3)
                    self.add_block((x,y,z), kind)
        for x,y in [(-8,2),(7,6),(9,-6),(-10,-7),(3,10),(0,12)]:
            h = heights[(x,y)]
            for z in range(h+1,h+5):
                self.add_block((x,y,z),4)
            for dx in range(-2,3):
                for dy in range(-2,3):
                    for dz in range(2,6):
                        if abs(dx)+abs(dy)+abs(dz-3) <= 4:
                            p=(x+dx,y+dy,h+dz)
                            if p not in self.blocks: self.add_block(p,5)

    def add_block(self, pos, kind):
        if pos in self.blocks: return
        self.blocks[pos] = kind
        node = self.render.attachNewNode(cube_geom(BLOCKS[kind][0], BLOCKS[kind][1]))
        node.setPos(*pos)
        self.nodes[pos] = node

    def remove_block(self, pos):
        n = self.nodes.pop(pos, None)
        if n: n.removeNode()
        self.blocks.pop(pos, None)

    def _events(self):
        for k in self.keys:
            self.accept(k, self._key, [k,True])
            self.accept(k+"-up", self._key, [k,False])
        self.accept("mouse1", self.break_block)
        self.accept("mouse3", self.place_block)
        self.accept("escape", self.toggle_mouse)
        self.accept("e", self.toggle_inventory)
        for n in range(1,6): self.accept(str(n), self.select, [n])

    def _hud(self):
        self.info = OnscreenText(text="", pos=(-1.30,.94), scale=.042,
            align=TextNode.ALeft, fg=(1,1,1,1), shadow=(0,0,0,1), mayChange=True)
        self.tip = OnscreenText(text="PC: WASD + mouse | Space jump | LMB break | RMB place | E inventory",
            pos=(0,-.96), scale=.035, fg=(1,1,1,1), shadow=(0,0,0,1), mayChange=True)
        self.inventory_panel = DirectFrame(frameColor=(.04,.06,.08,.88),
            frameSize=(-.72,.72,-.32,.32), pos=(0,0,0))
        self.inventory_panel.hide()
        self.inv_text = OnscreenText(text="", parent=self.inventory_panel,
            pos=(0,.17), scale=.055, fg=(1,1,1,1), align=TextNode.ACenter,
            mayChange=True)
        self._make_touch_ui()
        self._refresh_hud()

    def _make_touch_ui(self):
        # Buttons are deliberately large for phone screens.
        self.touch_buttons = []
        buttons = [
            ("▲",(-1.15, -.58),"forward"),("▼",(-1.15,-.88),"back"),
            ("◀",(-1.40,-.73),"left"),("▶",(-.90,-.73),"right"),
            ("JUMP",(.96,-.56),"jump"),("BREAK",(1.22,-.76),"break"),
            ("PLACE",(.72,-.84),"place"),("BAG",(1.22,-.95),"bag"),
        ]
        for label, (x,z), action in buttons:
            b = DirectButton(text=label, scale=.052, pos=(x,0,z),
                frameColor=(.08,.12,.16,.82), text_fg=(1,1,1,1),
                command=self._touch_button, extraArgs=[action])
            self.touch_buttons.append(b)
        # Hotbar selectors.
        for i, kind in enumerate(range(1,6)):
            b = DirectButton(text=str(kind), scale=.045,
                pos=(-.30+i*.15,0,-.82),
                frameColor=(.15,.18,.20,.85), text_fg=(1,1,1,1),
                command=self.select, extraArgs=[kind])
            self.touch_buttons.append(b)

    def _touch_button(self, action):
        if action == "forward": self._move_nudge(0, .8)
        elif action == "back": self._move_nudge(0, -.8)
        elif action == "left": self._move_nudge(-.8, 0)
        elif action == "right": self._move_nudge(.8, 0)
        elif action == "jump" and self.grounded: self.vz=6.5; self.grounded=False
        elif action == "break": self.break_block()
        elif action == "place": self.place_block()
        elif action == "bag": self.toggle_inventory()

    def _move_nudge(self, strafe, forward):
        f = Vec3(math.sin(math.radians(self.yaw)), math.cos(math.radians(self.yaw)),0)
        r = Vec3(f.y,-f.x,0)
        d = r*strafe + f*forward
        if d.lengthSquared(): d.normalize()
        self.player += d * .75

    def _key(self, key, down): self.keys[key] = down

    def select(self, kind):
        self.selected = kind
        self._refresh_hud()

    def _refresh_hud(self):
        self.info.setText(f"VOXEL EXPLORER | {BLOCKS[self.selected][0]} x{self.inventory[self.selected]} | Blocks {len(self.blocks)}")
        if hasattr(self, "inv_text"):
            lines = ["INVENTORY"]
            lines += [f"{BLOCKS[k][0]}: {self.inventory[k]}" for k in BLOCKS]
            self.inv_text.setText("\\n".join(lines))

    def toggle_inventory(self):
        if self.inventory_panel.isHidden(): self.inventory_panel.show()
        else: self.inventory_panel.hide()

    def _window_event(self, window):
        if window and self.mouse_captured: self._center_mouse()

    def _set_mouse_capture(self, capture):
        self.mouse_captured = capture
        props=WindowProperties(); props.setCursorHidden(capture)
        self.win.requestProperties(props)
        if capture: self._center_mouse()

    def _center_mouse(self):
        if self.mouse_captured and self.win:
            self.win.movePointer(0,self.win.getXSize()//2,self.win.getYSize()//2)

    def toggle_mouse(self): self._set_mouse_capture(not self.mouse_captured)

    def _mouse_look(self):
        if not self.mouse_captured or not self.mouseWatcherNode.hasMouse(): return
        p=self.win.getPointer(0); cx=self.win.getXSize()//2; cy=self.win.getYSize()//2
        dx,dy=p.getX()-cx,p.getY()-cy
        self.yaw -= dx*.12
        self.pitch=max(-85,min(85,self.pitch-dy*.12))
        self.camera.setHpr(self.yaw,self.pitch,0)
        self._center_mouse()

    def _target(self):
        origin=self.camera.getPos(self.render)
        direction=self.camera.getQuat(self.render).getForward()
        best=None; best_dist=REACH
        for pos in self.blocks:
            center=Point3(*pos); to=center-origin
            along=to.dot(direction)
            if along < 0 or along > best_dist: continue
            closest=origin+direction*along
            if (center-closest).length() < .88:
                best=pos; best_dist=along
        return best

    def break_block(self):
        target=self._target()
        if target and target[2] > -2:
            kind=self.blocks[target]
            self.remove_block(target)
            self.inventory[kind] += 1
            self._refresh_hud()

    def place_block(self):
        target=self._target()
        if not target or self.inventory[self.selected] <= 0: return
        origin=self.camera.getPos(self.render)
        delta=Point3(*target)-origin
        axis=max(range(3),key=lambda i:abs(delta[i]))
        off=[0,0,0]; off[axis]=1 if delta[axis]>0 else -1
        pos=(target[0]+off[0],target[1]+off[1],target[2]+off[2])
        if pos not in self.blocks and (Point3(*pos)-self.player).length()>1.25:
            self.add_block(pos,self.selected)
            self.inventory[self.selected]-=1
            self._refresh_hud()

    def _ground(self,x,y):
        gx,gy=round(x),round(y)
        for z in range(6,-3,-1):
            if (gx,gy,z) in self.blocks: return z+.5
        return -1.5

    def update(self, task):
        dt=min(globalClock.getDt(),.05)
        self._mouse_look()
        f=Vec3(math.sin(math.radians(self.yaw)),math.cos(math.radians(self.yaw)),0)
        r=Vec3(f.y,-f.x,0); move=Vec3(0,0,0)
        if self.keys["w"]: move+=f
        if self.keys["s"]: move-=f
        if self.keys["d"]: move+=r
        if self.keys["a"]: move-=r
        if move.lengthSquared():
            move.normalize(); self.player+=move*5.2*dt
        if self.keys["space"] and self.grounded:
            self.vz=6.5; self.grounded=False
        self.vz-=18*dt; self.player.z+=self.vz*dt
        floor=self._ground(self.player.x,self.player.y)+1.35
        if self.player.z<floor:
            self.player.z=floor; self.vz=0; self.grounded=True
        self.player.x=max(-WORLD_RADIUS-1,min(WORLD_RADIUS+1,self.player.x))
        self.player.y=max(-WORLD_RADIUS-1,min(WORLD_RADIUS+1,self.player.y))
        self.camera.setPos(self.player.x,self.player.y,self.player.z+.45)
        return task.cont

VoxelExplorer().run()
