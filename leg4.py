# 古いパソコンの場合，つぎの2行が必要
from panda3d.core import loadPrcFileData
loadPrcFileData("", "load-display pandadx9")

# 四足歩行
from enum import Enum
from os.path import basename
import math
import cmath
from math import sin, cos, pi
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from direct.gui.DirectGui import OnscreenText
from direct.showbase.ShowBase import ShowBase
from direct.showbase.ShowBaseGlobal import globalClock

from panda3d.core import (
    PandaNode,
    NodePath,
    CardMaker,
    WindowProperties,
    Point3,
    Vec3,
    TextNode,
    Quat,
    Geom,
    GeomNode,
    GeomTriangles,
    GeomVertexData,
    GeomVertexFormat,
    GeomVertexWriter,
    AmbientLight,
    DirectionalLight,
    Vec4,
)


def make_cylinder(radius=1.0, height=2.0, slices=32):
    format = GeomVertexFormat.getV3n3()
    vdata = GeomVertexData("cylinder", format, Geom.UHStatic)

    vertex = GeomVertexWriter(vdata, "vertex")
    normal = GeomVertexWriter(vdata, "normal")

    # Side vertices (top and bottom for each slice)
    for i in range(slices + 1):
        ang = 2.0 * pi * i / slices
        x = radius * cos(ang)
        y = radius * sin(ang)
        nx, ny, nz = cos(ang), sin(ang), 0.0
        # top
        vertex.addData3(x, y, height / 2.0)
        normal.addData3(nx, ny, nz)
        # bottom
        vertex.addData3(x, y, -height / 2.0)
        normal.addData3(nx, ny, nz)

    tris = GeomTriangles(Geom.UHStatic)

    # Side triangles
    for i in range(slices):
        top0 = i * 2
        bot0 = i * 2 + 1
        top1 = (i + 1) * 2
        bot1 = (i + 1) * 2 + 1
        tris.addVertices(top0, bot0, bot1)
        tris.addVertices(top0, bot1, top1)

    # Top cap center
    top_center_index = vdata.getNumRows()
    vertex.addData3(0.0, 0.0, height / 2.0)
    normal.addData3(0.0, 0.0, 1.0)

    # Top cap triangles (fan)
    for i in range(slices):
        v_i = i * 2
        v_next = (i + 1) * 2
        tris.addVertices(top_center_index, v_next, v_i)

    # Bottom cap center
    bottom_center_index = vdata.getNumRows()
    vertex.addData3(0.0, 0.0, -height / 2.0)
    normal.addData3(0.0, 0.0, -1.0)

    # Bottom cap triangles (fan)
    for i in range(slices):
        v_i = i * 2 + 1
        v_next = (i + 1) * 2 + 1
        # order such that normal points down
        tris.addVertices(bottom_center_index, v_i, v_next)

    geom = Geom(vdata)
    geom.addPrimitive(tris)

    node = GeomNode("cylinder")
    node.addGeom(geom)
    return NodePath(node)


def make_cube(size=1.0):
    format = GeomVertexFormat.getV3n3()
    vdata = GeomVertexData("cube", format, Geom.UHStatic)

    vertex = GeomVertexWriter(vdata, "vertex")
    normal = GeomVertexWriter(vdata, "normal")
    tris = GeomTriangles(Geom.UHStatic)

    h = size / 2.0
    faces = [
        # +X
        ([(h, -h, -h), (h, h, -h), (h, h, h), (h, -h, h)], (1.0, 0.0, 0.0)),
        # -X
        ([(-h, h, -h), (-h, -h, -h), (-h, -h, h), (-h, h, h)], (-1.0, 0.0, 0.0)),
        # +Y
        ([(-h, h, -h), (h, h, -h), (h, h, h), (-h, h, h)], (0.0, 1.0, 0.0)),
        # -Y
        ([(h, -h, -h), (-h, -h, -h), (-h, -h, h), (h, -h, h)], (0.0, -1.0, 0.0)),
        # +Z
        ([(-h, -h, h), (h, -h, h), (h, h, h), (-h, h, h)], (0.0, 0.0, 1.0)),
        # -Z
        ([(-h, h, -h), (h, h, -h), (h, -h, -h), (-h, -h, -h)], (0.0, 0.0, -1.0)),
    ]

    for verts, n in faces:
        start = vdata.getNumRows()
        for x, y, z in verts:
            vertex.addData3(x, y, z)
            normal.addData3(*n)
        tris.addVertices(start, start + 1, start + 2)
        tris.addVertices(start, start + 2, start + 3)

    geom = Geom(vdata)
    geom.addPrimitive(tris)

    node = GeomNode("cube")
    node.addGeom(geom)
    return NodePath(node)

#window
class Window:
    def __init__(self, title):
        self.props = WindowProperties()
        self.props.setTitle(title)
        self.props.setSize(800, 600)
        base.win.requestProperties(self.props)
        base.setBackgroundColor(0.1, 0.1, 0.3) 

# class Cylinder(NodePath):
#     def __init__(self):
#         super().__init__()
#         self.reparentTo(base.render)
#         model = make_cylinder(radius=1.0, height=2.0, slices=48)
#         model.setColor(Vec4(0.4, 0.7, 0.9, 1.0))
#         model.reparentTo(self)

#第１，２リンク
class Box(NodePath): # 脚のパーツ（縦2、横1、奥行1の直方体を下方向に1.0移動）
    def __init__(self):
        super().__init__(PandaNode("box"))
        self.reparentTo(base.render)
        # 立方体をコード内で生成
        model = make_cube()
        model.setName("boxModel")
        model.setScale(0.2, 0.2, 2)
        model.setPos(0, 0, -1.0) 
        model.reparentTo(self)
        # 上端に小さな円筒を追加（トップの中心に配置）
        cyl = make_cylinder(radius=0.2, height=0.4, slices=24)
        cyl.setPos(0, 0, 0)
        cyl.setR(90)
        cyl.setColor(Vec4(0.8, 0.8, 0.9, 1.0))
        cyl.setTwoSided(True)
        cyl.reparentTo(self)


#第３リンク
class Box2(NodePath): # 脚のパーツ（縦2、横1、奥行1の直方体を下方向に1.0移動）
    def __init__(self):
        super().__init__(PandaNode("box"))
        self.reparentTo(base.render)
        # 立方体をコード内で生成
        model = make_cube()
        model.setName("boxModel")
        model.setScale(0.2, 0.2, 1)
        model.setPos(0, 0, -0.5) 
        model.reparentTo(self)
        # 上端に小さな円筒を追加（トップの中心に配置）
        cyl = make_cylinder(radius=0.2, height=0.4, slices=24)
        cyl.setPos(0, 0, 0)
        cyl.setR(90)
        cyl.setColor(Vec4(0.8, 0.8, 0.9, 1.0))
        cyl.setTwoSided(True)
        cyl.reparentTo(self)
        # box モデルは z=-1.0 にオフセットされており、スケール後のトップは z=0 なのでそこに置く
        # 上端に小さな円筒を追加（トップの中心に配置）
        cy2 = make_cylinder(radius=0.2, height=0.4, slices=24)
        cy2.setPos(0, 0, -1)
        cy2.setR(90)
        cy2.setColor(Vec4(0.8, 0.8, 0.9, 1.0))
        cy2.setTwoSided(True)
        cy2.reparentTo(self)


class leg(NodePath):
    def __init__(self, x, y, h, name_prefix):
        super().__init__(PandaNode("leg"))
        self.reparentTo(base.render) 
        # self.cyl = Cylinder()
        self.upper = Box() #第一リンク（大腿部）を作成
        self.upper.setPos(x, y, h) #位置を設定
        self.upper.setColor(1, 0, 0) #赤色に設定
        self.upper.reparentTo(self) #大腿部を股関節に接続

        self.middle = Box() # 第二リンクを作成    
        self.middle.setPos(0, 0, -2.0) #位置を設定 
        self.middle.setColor(0, 1, 0) #
        self.middle.reparentTo(self.upper)   # 第二リンクを膝関節に接続

        self.lower = Box2()
        self.lower.setPos(0, 0, -2.0) #位置を設定
        self.lower.setColor(0, 0, 1)
        self.lower.reparentTo(self.middle)

    
#座標空間
class Space(Enum):
    MODEL = 0
    WORLD = 1

#床の生成
class Ground(NodePath):
    def __init__(self):
        super().__init__(PandaNode("ground"))
        self.reparentTo(base.render)
        model = NodePath(PandaNode("groundModel"))
        card2 = CardMaker("card2")
        size = 2
        half = size / 2
        card2.setFrame(-half, half, -half, half)
        max_card = 50
        for y in range(max_card):
            for x in range(max_card):
                g = model.attachNewNode(card2.generate())
                g.setP(-90)
                g.setPos((x - max_card / 2) * size, (y - max_card / 2) * size, 0)
        # テクスチャを使わず一様な黄色にする
        model.flattenStrong()
        model.setColor(Vec4(1.0, 1.0, 0.0, 1.0))
        # 表示を両面表示にして、下から見たときに透けないようにする
        model.setTwoSided(True)
        model.setPos(0, 30, 0)
        model.reparentTo(self)



#配置：四脚の設置
class Scene:
    def __init__(self):
        # 関節（付け根）の高さ
        joint_h = 4.75
        # 前後の幅、左右の幅
        forward = 2.5
        side = 1.5

        # --- 四脚の生成と配置 ---
        self.leg_FR = leg(side, forward, joint_h, 'leg_FR')
        self.leg_FL = leg(-side, forward, joint_h, 'leg_FL')
        self.leg_BR = leg(side, -forward, joint_h, 'leg_BR')
        self.leg_BL = leg(-side, -forward, joint_h, 'leg_BL')

        # 床   
        self.ground = Ground()
        self.ground.setPos(0, 0, 0)


class RotateAroundDemo(ShowBase):
    def __init__(self):
        super().__init__()
        self.disableMouse()
        

        self.wind = Window(basename(__file__))
        self.scene = Scene()

        self.mu = 1.0
        self.a1 = 3*math.pi
        self.a2 = 3*math.pi+1/(2*math.sqrt(2))
        self.a3 = 3*math.pi-1/(2*math.sqrt(2))
        self.a4 = 3*math.pi
        self.b = 0
        # self.h = 0.05  # 時間の刻み幅
        
        self.k12 = -0.5
        self.k23 = 0.5
        self.k34 = -0.5
        
        self.Z1 = complex(0.1, 0.1) # 初期状態
        self.Z2 = complex(0, 2) # 初期状態
        self.Z3 = complex(0.1, -6) # 初期状態
        self.Z4 = complex(-2, -4) # 初期状態

        # 固定刻み時間（秒）
        self.deltaT = 0.01
        self._sim_time = 0.0
        self._accumulator = 0.0
        # 位相記録用
        self.times = []
        self.phase1 = []
        self.phase2 = []
        self.phase3 = []
        self.phase4 = []
        # 位相差記録用
        self.delta12 = []
        self.delta23 = []
        self.delta34 = []
        self.taskMgr.add(self.update, "update")

    def update(self, task): # 固定刻み時間でシミュレーションを実行
        dt = globalClock.getDt()
        self._accumulator += dt
        while self._accumulator >= self.deltaT:
            self._simulate_step(self.deltaT)
            self._accumulator -= self.deltaT
        return task.cont

    def _simulate_step(self, dt): # シミュレーションの1ステップ分を実行
        self._sim_time += dt
        # # カメラ位置を見えやすい位置に設定
        # if self._sim_time < 5.0:
        self.camera.setPos(20*math.cos(self._sim_time*0.3), 20*math.sin(self._sim_time*0.3), 
                                        0.1+0.2*math.sin(self._sim_time*0.3))
        # else:
        #     self.camera.setP(60)
        #     self.camera.setPos(0, 0, -20) 

        self.camera.lookAt(0, 0, 1)

        # print(dt, self._sim_time)

        z_prev1 = self.Z1
        z_prev2 = self.Z2
        z_prev3 = self.Z3
        z_prev4 = self.Z4
        
        dzdt1 = (1 + self.a1*1j) * z_prev1 - abs(z_prev1) ** 2 * z_prev1 + self.k12 * (z_prev2 - z_prev1)    #zの変化率dzdtを計算
        self.Z1 = z_prev1 + dzdt1 * dt
        henkaku1 = cmath.phase(self.Z1)  #複素数の偏角を取得
        angle1 = math.sin(henkaku1) * 30

        dzdt2 = (1 + self.a2*1j) * z_prev2 - abs(z_prev2) ** 2 * z_prev2 + self.k12 * (z_prev1 - z_prev2) + self.k23 * (z_prev3 - z_prev2)      #zの変化率dzdtを計算
        self.Z2 = z_prev2 + dzdt2 * dt
        henkaku2 = cmath.phase(self.Z2)  #複素数の偏角を取得
        angle2 = math.sin(henkaku2) * 30

        dzdt3 = (1 + self.a3*1j) * z_prev3 - abs(z_prev3) ** 2 * z_prev3 + self.k23 * (z_prev2 - z_prev3) + self.k34 * (z_prev4 - z_prev3)      #zの変化率dzdtを計算
        self.Z3 = z_prev3 + dzdt3 * dt
        henkaku3 = cmath.phase(self.Z3)  #複素数の偏角を取得
        angle3 = math.sin(henkaku3) * 30

        dzdt4 = (1 + self.a4*1j) * z_prev4 - abs(z_prev4) ** 2 * z_prev4 + self.k34 * (z_prev3 - z_prev4)     #zの変化率dzdtを計算
        self.Z4 = z_prev4 + dzdt4 * dt
        henkaku4 = cmath.phase(self.Z4)  #複素数の偏角を取得
        angle4 = math.sin(henkaku4) * 30

        phase1 = henkaku1
        phase2 = henkaku2
        phase3 = henkaku3
        phase4 = henkaku4

        # 位相差を計算して、負なら 2*pi を足して正にする
        d12 = phase1 - phase2
        if d12 < 0:
            d12 += 2 * math.pi
        d23 = phase2 - phase3
        if d23 < 0:
            d23 += 2 * math.pi
        d34 = phase3 - phase4
        if d34 < 0:
            d34 += 2 * math.pi

        self.times.append(self._sim_time)
        self.phase1.append(phase1)
        self.phase2.append(phase2)
        self.phase3.append(phase3)
        self.phase4.append(phase4)
        self.delta12.append(d12)
        self.delta23.append(d23)
        self.delta34.append(d34)

        # 20秒に到達したら位相差をプロット保存して終了する
        if self._sim_time >= 20.0:
            try:
                plt.figure(figsize=(10,6))
                plt.plot(self.times, self.delta12, label='delta12')
                plt.plot(self.times, self.delta23, label='delta23')
                plt.plot(self.times, self.delta34, label='delta34')
                plt.xlabel('Time (s)')
                plt.ylabel('Phase difference (rad)')
                plt.title('Delta12/23/34 0-20s')
                plt.legend()
                plt.tight_layout()
                output = 'deltas_0_20.png'
                plt.savefig(output)
                print('Saved', output)
            except Exception as e:
                print('Error saving plot:', e)
            self.userExit()
            return

        # 脚の関節角度を設定
        self.scene.leg_FL.upper.setP( 10*math.sin(phase1) -27)
        self.scene.leg_FL.middle.setP(20* math.sin(phase1+math.pi/2) +43)
        self.scene.leg_FL.lower.setP(40*math.sin(phase1-math.pi/2) -45)

        self.scene.leg_FR.upper.setP(10* math.sin(phase2)  -27)
        self.scene.leg_FR.middle.setP(20* math.sin(phase2+math.pi/2)  +43)
        self.scene.leg_FR.lower.setP(40* math.sin(phase2-math.pi/2)  -45)

        self.scene.leg_BL.upper.setP(15* math.sin(phase3)  + 10)
        self.scene.leg_BL.middle.setP(25* math.sin(phase3 - 3*math.pi/4) -40)
        self.scene.leg_BL.lower.setP(15* math.sin(phase3)  +40)

        self.scene.leg_BR.upper.setP(15* math.sin(phase4)  +10)
        self.scene.leg_BR.middle.setP(25* math.sin(phase4- 3*math.pi/4)  -40)
        self.scene.leg_BR.lower.setP( 15* math.sin(phase4)  +40)

app = RotateAroundDemo()
app.run()