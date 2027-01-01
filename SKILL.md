---
name: hair-from-image
description: Dựng khối tóc 3D cách điệu (stylized, dạng lọn) thành file .blend từ ảnh tham chiếu kiểu tóc, kèm ảnh preview nhiều góc. Dùng skill này khi người dùng gửi ảnh tóc và muốn tạo, tái tạo, chỉnh sửa hoặc ốp tóc vào đầu nhân vật trong Blender, kể cả khi họ chỉ nói "làm tóc như hình này", "hair mesh", "tóc game", "tóc anime 3D". Không dùng cho tóc sợi thật (particle hay hair curves tả thực).
---

# Dựng tóc 3D dạng lọn từ ảnh tham chiếu

## 1. Đầu vào và đầu ra
**Cần có:** ảnh tóc (tốt nhất đủ 4 góc: trước, 3/4, nghiêng, sau).
**Tùy chọn:** file đầu `.blend` của người dùng, màu tóc, độ dài, mục đích (render hoặc game).
Góc nào ảnh không có thì tự suy luận và **nói rõ đó là suy luận**.
Chỉ hỏi lại khi không có ảnh. Các thiếu sót khác: tự giả định và ghi ra.

**Giao:** `character_hair.blend` (object `Hair`) và `preview_hair.png` (trước, 3/4, sau, nghiêng).
Người dùng không yêu cầu đầu nhân vật thì dùng đầu ma-nơ-canh tối màu chỉ để preview, không lưu vào file.

## 2. Đọc ảnh trước khi viết code
Ghi ra bảng ngắn:

| Yếu tố | Cần xác định | Mẫu đã làm |
|---|---|---|
| Đường ngôi | vị trí, độ lệch | gần giữa, lệch 9° |
| Mái | hướng rủ, điểm thấp nhất | tách chữ V ngược, chạm ngang mắt |
| Hai bên | che tai bao nhiêu | che một phần |
| Gáy | dài tới đâu, đuôi ra sao | tới nửa cổ, đuôi nhọn so le |
| Lọn | to hay mảnh, số lớp | lọn vừa, dẹt, 3 lớp |
| Chất liệu | màu, độ bóng | tím mận, bóng mờ |

Nếu ảnh có chữ ký hoặc watermark: làm theo **phong cách**, không sao chép 1:1, không chép chữ ký, và nhắc người dùng về quyền sử dụng.

## 3. Hệ tọa độ
- Z hướng lên, mặt nhìn về -Y. Mắt ở z = 0, đỉnh đầu z ≈ 1.19, cằm z ≈ -1.0.
- Mỗi điểm dẫn là `(az, el, off)`:
  - `az`: góc quanh đầu. 0 = trước mặt, 90 = phía +X, 180 = sau gáy.
  - `el`: góc cao. 90 = đỉnh đầu, số âm = dưới ngang tai.
  - `off`: khoảng nổi khỏi da đầu.
- Cách này làm tóc tự bám theo mọi hình đầu.

## 4. Quy tắc thiết kế
1. **Một lọn = một đường cong + một tiết diện dẹt.** Đường cong đi qua 4 điểm dẫn (gốc, hai điểm thân, đuôi).
2. **Tiết diện** có lưng lồi, một rãnh chạy dọc và bụng nông. Rãnh này tạo cảm giác được điêu khắc.
3. **Gốc hẹp, giữa phình, đuôi nhọn.** Độ dày bằng khoảng 0.28 bề rộng.
4. **Độ phồng:** gốc `off` 0.03–0.08, thân 0.17–0.27, đuôi 0.14–0.24.
5. **Xếp lớp từ trong ra ngoài:** lớp nền, gáy, sau trên, đỉnh, hai bên, mái, lọn bay.
6. **Lọn chồng nhau** khoảng 1/3 đến 1/2 bề rộng.
7. **Phá đều:** lệch ngẫu nhiên vài độ, dùng seed cố định để dựng lại được.
8. **Phân cấp kích thước:** lọn chính 0.20–0.31, lọn phụ 0.10–0.20, lọn bay ≈ 0.11.
9. **Lớp nền** là vỏ mỏng che da đầu, mép phải mỏng dần để không lộ thành dải băng trên trán.
10. **Tránh gợn sóng:** góc `el` phải giảm đều từ gốc tới đuôi, `off` không đổi đột ngột, `az` của hai điểm liền nhau không lệch quá khoảng 30°.

## 5. Quy trình
1. Đọc ảnh, lập bảng ở mục 2.
2. Chuẩn bị môi trường: `bpy` 4.5 trên Python 3.11 (`uv venv -p 3.11 v && uv pip install -p v/bin/python "bpy==4.5.*" numpy pillow`).
3. Lưu đoạn code ở mục 6 thành `hair.py`, **chỉnh phần KIỂU TÓC** theo bảng.
4. Chạy `v/bin/python hair.py thu_muc_ra [dau.blend]` (object đầu tên `Head`, đúng hệ tọa độ mục 3).
5. Mở ảnh preview, so cạnh ảnh mẫu theo mục 7.
6. Sửa và render lại, thường 1–2 vòng. Sau đó giao file.

## 6. Code chuẩn

```python
import bpy, bmesh, numpy as np, math, random, sys, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image

OUT=os.path.abspath(sys.argv[1] if len(sys.argv)>1 else '.'); os.makedirs(OUT,exist_ok=True)
HEAD=os.path.abspath(sys.argv[2]) if len(sys.argv)>2 else None
random.seed(7)
if HEAD:
    bpy.ops.wm.open_mainfile(filepath=HEAD); head=bpy.data.objects['Head']
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    # ma-nơ-canh: z, y trước, y sau, nửa bề ngang
    T=np.array([[-1,-.62,-.45,.03],[-.88,-.74,0,.28],[-.6,-.775,.42,.53],[-.22,-.745,.8,.69],
      [0,-.735,.93,.725],[.45,-.8,1,.775],[.72,-.72,.93,.725],[.95,-.55,.76,.59],[1.08,-.35,.55,.43],[1.19,.08,.14,.03]])
    V=[];F=[];M=64;R=48
    for i,z in enumerate(np.linspace(-1,1.19,R)):
        f,b,w=(np.interp(z,T[:,0],T[:,k]) for k in (1,2,3)); c=(f+b)/2; d=(b-f)/2
        for j in range(M):
            a=2*math.pi*j/M; s,co=math.sin(a),-math.cos(a); n=2.35 if co<0 else 2.05
            V.append((w*math.copysign(abs(s)**(2/n),s), c+d*math.copysign(abs(co)**(2/n),co), z))
    for i in range(R-1):
        for j in range(M):
            a=i*M+j; q=i*M+(j+1)%M; F.append((a,q,q+M,a+M))
    F+= [tuple(range(M))[::-1], tuple((R-1)*M+j for j in range(M))]
    me=bpy.data.meshes.new('Head'); me.from_pydata(V,[],F); me.shade_smooth()
    head=bpy.data.objects.new('Head',me); bpy.context.collection.objects.link(head)

bvh=BVHTree.FromObject(head,bpy.context.evaluated_depsgraph_get())
C=Vector((0,.1,.15))
def pos(az,el,off):
    a,e=math.radians(az),math.radians(el)
    d=Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))
    hit=bvh.ray_cast(C,d); r=hit[3] if hit[0] else 1.0
    return C+d*(min(r,.96 if el<-5 else 1.12)+off)   # bỏ qua tai và cổ
def catmull(P,n):
    P=[P[0]]+P+[P[-1]]; m=len(P)-3; out=[]
    for i in range(n):
        s=i/(n-1)*m; k=min(int(s),m-1); t=s-k
        p0,p1,p2,p3=[np.array(q,float) for q in P[k:k+4]]
        out.append(.5*(2*p1+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t**3))
    return out

verts=[];faces=[]
SEC=[(-1,0),(-.6,.75),(-.18,1),(.05,.62),(.35,.95),(.75,.6),(1,0),(.45,-.35),(-.45,-.35)]
def lock(ctrl,width,N=30):
    width*=1.25; thick=width*.28
    pts=[pos(*c) for c in catmull(ctrl,N)]; base=len(verts); M=len(SEC)
    for i,p in enumerate(pts[:-1]):
        t=i/(N-1); Tg=(pts[i+1]-pts[max(i-1,0)]).normalized()
        side=Tg.cross((p-C).normalized()).normalized(); nrm=side.cross(Tg).normalized()
        k=min(1,.3+t*3.2)*max(0,1-t**2.3)**.9
        for u,v in SEC: verts.append(p+side*(u*width*k)+nrm*(v*thick*k))
    verts.append(pts[-1]); tip=len(verts)-1; R=N-1
    for i in range(R-1):
        for j in range(M):
            a=base+i*M+j; b=base+i*M+(j+1)%M; faces.append((a,b,b+M,a+M))
    for j in range(M): faces.append((base+(R-1)*M+j,base+(R-1)*M+(j+1)%M,tip))
    faces.append(tuple(base+j for j in range(M))[::-1])
j=lambda a: random.uniform(-a,a)

# ===== KIỂU TÓC (chỉnh phần này theo ảnh) =====
PART=9                     # độ lệch đường ngôi
COLOR=(.105,.038,.085,1)   # màu tuyến tính
ROUGH=.42
def hairline(az):          # góc thấp nhất của lớp nền
    a=abs((az+180)%360-180)
    return float(np.interp(a,[0,30,55,75,100,130,180],[66,58,38,17,5,-20,-28]))
# gáy
for az in range(105,260,14):
    lock([(az+j(4),22,.03),(az+j(4),-5,.11),(az+j(6),-26,.09),(az+j(9),-43+j(6),.14+j(.05))],.17)
# sau trên
for az in range(100,265,18):
    lock([(180+(az-180)*.45,72,.04),(az,42,.15),(az+j(5),10,.17),(az+j(8),-20+j(9),.16+j(.05))],.23)
# đỉnh
for az in range(95,270,25):
    lock([(180+(az-180)*.2,86,.05),(az+j(6),62,.21),(az+j(8),33,.19),(az+j(10),10+j(8),.20+j(.05))],.20)
for s in (-1,1):
    # hai bên
    def L(ctrl,w): lock([(s*a+j(2),e+j(2),o) for a,e,o in ctrl],w)
    L([(150,74,.05),(122,42,.19),(110,8,.22),(116,-27,.17)],.21)
    L([(115,78,.05),(95,48,.20),(91,14,.23),(98,-23,.21)],.21)
    L([(80,80,.05),(73,50,.20),(75,18,.23),(77,-17,.23)],.20)
    L([(100,68,.06),(68,40,.17),(62,12,.19),(63,-27,.15)],.14)
    L([(130,55,.05),(108,28,.15),(96,2,.19),(90,-28,.19)],.14)
# mái rẽ ngôi
for s in (-1,1):
    def Fr(ctrl,w): lock([(PART+s*a+j(1.5),e+j(1.5),o) for a,e,o in ctrl],w)
    Fr([(1,75,.04),(10,62,.22),(25,44,.25),(42,21,.21),(46,0,.17)],.17)
    Fr([(5,79,.04),(24,64,.24),(42,43,.27),(54,20,.24),(62,-9,.22)],.20)
    Fr([(12,83,.04),(45,66,.23),(61,44,.25),(68,18,.25),(78,-7,.27)],.20)
    Fr([(2,73,.05),(9,60,.21),(19,48,.23),(27,34,.20),(27,19,.17)],.085)
    Fr([(30,85,.04),(70,68,.20),(84,42,.23),(90,19,.20),(99,2,.24)],.17)
# lọn bay
for az,el in ((135,12),(225,8),(85,2),(272,-2),(160,-12),(205,-14)):
    lock([(az,el+30,.09),(az+j(6),el+8,.23),(az+j(12),el-14,.27)],.085,N=18)
# ===== HẾT PHẦN KIỂU TÓC =====

# lớp nền
NA,NE=96,30; base=len(verts)
for i in range(NA):
    az=i*360/NA
    for k in range(NE):
        t=k/(NE-1); verts.append(pos(az,hairline(az)+(89.5-hairline(az))*t,.002+.065*min(1,t*3)))
for i in range(NA):
    for k in range(NE-1):
        a=base+i*NE+k; b=base+((i+1)%NA)*NE+k; faces.append((a,b,b+1,a+1))
top=len(verts); verts.append(pos(0,90,.065))
for i in range(NA): faces.append((base+i*NE+NE-1,base+((i+1)%NA)*NE+NE-1,top))

me=bpy.data.meshes.new('Hair'); me.from_pydata(verts,[],faces); me.update()
bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(52))
def mat(name,color,rough,spec=.5):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=color; b.inputs['Roughness'].default_value=rough
    b.inputs['Specular IOR Level'].default_value=spec; return m
me.materials.append(mat('Hair_Mat',COLOR,ROUGH))
hair=bpy.data.objects.new('Hair',me); bpy.context.collection.objects.link(hair)
sub=hair.modifiers.new('Smooth','SUBSURF'); sub.levels=1; sub.render_levels=2

# ===== preview 4 góc =====
for o in list(bpy.context.scene.collection.all_objects):
    if o not in (head,hair): o.hide_render=True
head.data.materials.clear(); head.data.materials.append(mat('Dummy',(.006,.003,.008,1),1,.1))
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=40; sc.cycles.use_denoising=True
sc.render.resolution_x,sc.render.resolution_y=500,560; sc.view_settings.view_transform='Standard'
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
w.node_tree.nodes['Background'].inputs['Color'].default_value=(.16,.16,.17,1)
def obj(name,data):
    o=bpy.data.objects.new(name,data); sc.collection.objects.link(o); return o
lights=[]
for nm,off,h,e,size in (('Key',-40,3,230,2.5),('Fill',50,.5,70,4),('Rim',150,2.5,200,2)):
    l=bpy.data.lights.new(nm,'AREA'); l.energy=e; l.size=size; lights.append((obj(nm,l),off,h))
cam=bpy.data.cameras.new('Cam'); cam.type='ORTHO'; cam.ortho_scale=3.0; co=obj('Cam',cam); sc.camera=co
sheet=Image.new('RGB',(2000,560))
for i,(az,el) in enumerate(((0,3),(-40,8),(180,8),(-90,5))):
    a,e=math.radians(az),math.radians(el)
    d=Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))
    co.location=Vector((0,.05,.05))+d*10; co.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
    for o,off,h in lights:
        b=math.radians(az+off); p=Vector((5*math.sin(b),-5*math.cos(b),h))
        o.location=p; o.rotation_euler=(-p).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=os.path.join(OUT,f'_v{i}.png'); bpy.ops.render.render(write_still=True)
    sheet.paste(Image.open(sc.render.filepath),(i*500,0)); os.remove(sc.render.filepath)
sheet.save(os.path.join(OUT,'preview_hair.png'))

# lưu file chỉ có tóc (xóa mọi object khác sau khi render)
for o in list(bpy.data.objects):
    if o!=hair: bpy.data.objects.remove(o)
bpy.ops.outliner.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'character_hair.blend'))
```

## 7. Kiểm tra trước khi giao
- [ ] Bóng tổng thể (silhouette) giống mẫu ở cả 4 góc.
- [ ] Đường ngôi, hình dạng mái và độ che tai đúng bảng phân tích.
- [ ] Không hở da đầu, không lộ viền lớp nền.
- [ ] Không lọn nào xuyên vào mặt, mắt hay tai.
- [ ] Không gợn sóng hoặc thắt nút (xem quy tắc 10).
- [ ] Nêu trung thực các điểm còn khác mẫu.

## 8. Cách chỉnh theo phản hồi
| Phản hồi | Chỉnh |
|---|---|
| Tóc xẹp | tăng `off` phần thân 0.03–0.05 |
| Lọn mảnh, lởm chởm | tăng hệ số `width*=1.25`, bớt lọn bay |
| Tóc dài hơn | giảm `el` ở điểm đuôi, thêm một điểm dẫn |
| Đổi ngôi | đổi `PART` |
| Lộ viền ở trán | tăng góc `hairline` phía trước |
| Đổi màu | đổi `COLOR`, `ROUGH` |

## 9. Giới hạn
- Phù hợp nhất với tóc ngắn đến ngang vai, dạng lọn. Tóc xoăn, tết, buộc cần thêm kiểu đường cong riêng.
- Tóc thấp hơn cằm không bám được bằng `(az, el, off)`; cần dùng điểm tọa độ XYZ.
- Lưới gồm các lọn chồng lên nhau, chưa có UV. Dùng cho game cần tối ưu thêm.
