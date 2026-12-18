# Akan trafik (web/src/traffic.js): araçlar şerit grafiğinde ilerler (city.json segs),
# kavşakta rastgele yön seçer. Takip IDM (akıllı sürücü modeli); öndeki araç,
# kırmızı ışık ve yoldaki motor engel sayılır. Her kavşakta tek kol yeşildir.
# Çizim: araç türü × yüzey başına bir MultiMesh (renk örnek başına).
class_name Traffic
extends Node3D

const TYPES := [["sedan", 0.32], ["hatch", 0.25], ["suv", 0.18], ["taxi", 0.15], ["van", 0.1]]
const PAINTS := ["#e9e9e6", "#b9bcc0", "#151618", "#3b3f45", "#6e0f14", "#14284f", "#1f3b2c", "#c9b99a", "#8a8f96"]
const PAINT_OF := {"taxi": ["#f2b705"], "van": ["#e9e9e6", "#d8d2c2", "#b9bcc0"]}
const GREEN := 8.0
const YELLOW := 2.5
const ALLRED := 1.5
const PHASE := GREEN + YELLOW + ALLRED
const IDM := {"a": 1.8, "b": 3.0, "s0": 2.2, "T": 1.25}
const IDM_M := {"a": 3.0, "b": 4.0, "s0": 1.2, "T": 0.6} # maganda: sert kalkış, yakın takip
const GLOW := ["#b026ff", "#00e5ff", "#39ff14", "#ff2bd6"]
const LOOK := 55.0
const TAIL_ON := Color(2.4, 0.1, 0.05)
const TAIL_OFF := Color(0.8, 0.03, 0.02)
const LAMP_ON := [Color(2.2, 0.12, 0.06), Color(2.2, 1.15, 0.1), Color(0.12, 2.0, 0.65)]
const LAMP_OFF := [Color(0.12, 0.02, 0.02), Color(0.12, 0.08, 0.01), Color(0.02, 0.1, 0.04)]

var segs: Array = []
var nodes: Array
var signals: Array
var sig_state := PackedInt32Array()
var lamps: MultiMeshInstance3D
var kinds := {}
var cars: Array = []
var t := 0.0
var rng := RandomNumberGenerator.new()
var events: Array = []
var glow_mm: MultiMeshInstance3D
var far_dist := 900.0


func setup(data: Dictionary, cars_scene: Node3D, count: int) -> void:
	rng.seed = 42
	for s in data.segs:
		var cum := [0.0]
		var pts: Array = s.pts
		for i in range(1, pts.size()):
			cum.append(cum[i - 1] + Vector2(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]).length())
		var seg: Dictionary = s.duplicate()
		seg.cum = cum
		seg.len = cum[cum.size() - 1]
		segs.append(seg)
	nodes = data.nodes
	_build_meshes(cars_scene, count)
	_build_glow(count)
	_build_signals(data.signals)
	spawn_all(count)


# ---------- Işıklar ----------
## 0 kırmızı, 1 sarı, 2 yeşil
func light(node_id: int, approach: int) -> int:
	var n: Dictionary = nodes[node_id]
	if not n.lit:
		return 2
	var k: int = n.approaches.size()
	var tt := fmod(t + n.offset, k * PHASE)
	var idx := int(tt / PHASE)
	var u := tt - idx * PHASE
	if int(n.approaches[idx]) != approach:
		return 0
	return 2 if u < GREEN else (1 if u < GREEN + YELLOW else 0)


func _build_signals(sig: Array) -> void:
	signals = sig
	var mesh := SphereMesh.new()
	mesh.radius = 0.12
	mesh.height = 0.24
	mesh.radial_segments = 12
	mesh.rings = 6
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.vertex_color_use_as_albedo = true
	mesh.material = mat
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = mesh
	mm.instance_count = sig.size() * 3
	for i in sig.size():
		var s: Dictionary = sig[i]
		var b := Basis(Vector3.UP, s.yaw)
		for k in 3:
			mm.set_instance_transform(i * 3 + k, Transform3D(b, Vector3(s.p[0], s.p[1] + 0.32 - k * 0.32, s.p[2])))
			mm.set_instance_color(i * 3 + k, Color(0.05, 0.05, 0.05))
	lamps = MultiMeshInstance3D.new()
	lamps.multimesh = mm
	lamps.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(lamps)
	sig_state.resize(sig.size())
	sig_state.fill(-1)


func _update_signals() -> void:
	var mm := lamps.multimesh
	for i in signals.size():
		var s: Dictionary = signals[i]
		var st := light(int(s.node), int(s.approach))
		if st == sig_state[i]:
			continue
		sig_state[i] = st
		for k in 3:
			mm.set_instance_color(i * 3 + k, LAMP_ON[k] if k == st else LAMP_OFF[k])


# ---------- Araç ağları ----------
func _build_meshes(scene: Node3D, count: int) -> void:
	for tp in TYPES:
		var name: String = tp[0]
		var root: Node3D = scene.find_child("Car_" + name, true, false)
		var ud: Dictionary = root.get_meta("extras") if root.has_meta("extras") else {}
		kinds[name] = {"parts": _build_set(root, count), "n": 0,
			"length": ud.get("length", 4.5), "width": ud.get("width", 1.9)}


## Her yüzey ayrı MultiMesh: boya örnek rengini, stop lambası frene göre renk alır.
func _build_set(root: Node3D, count: int) -> Array:
	var out := []
	var inv := root.global_transform.affine_inverse() if root.is_inside_tree() else Transform3D.IDENTITY
	var stack := [[root, Transform3D.IDENTITY]]
	while stack.size():
		var e: Array = stack.pop_back()
		var n: Node3D = e[0]
		var xf: Transform3D = e[1]
		for c in n.get_children():
			if c is Node3D:
				stack.append([c, xf * c.transform])
		if not (n is MeshInstance3D):
			continue
		var src: Mesh = (n as MeshInstance3D).mesh
		for si in src.get_surface_count():
			var mat: Material = src.surface_get_material(si)
			var mn: String = mat.resource_name if mat else ""
			var role := "plain"
			if mn.begins_with("Car_Paint"):
				role = "paint"
			elif mn.begins_with("Car_Head"):
				role = "head"
			elif mn.begins_with("Car_Tail"):
				role = "tail"
			elif mn.begins_with("Taxi_Sign"):
				role = "sign"
			var am := ArrayMesh.new()
			am.add_surface_from_arrays(src.surface_get_primitive_type(si), src.surface_get_arrays(si))
			var m2: Material = mat
			if role == "paint":
				var pm: BaseMaterial3D = mat.duplicate()
				pm.albedo_color = Color.WHITE
				pm.vertex_color_use_as_albedo = true
				m2 = pm
			elif role != "plain":
				var um := StandardMaterial3D.new()
				um.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
				um.vertex_color_use_as_albedo = true
				m2 = um
			am.surface_set_material(0, m2)
			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.use_colors = true
			mm.mesh = am
			mm.instance_count = maxi(1, count)
			mm.visible_instance_count = 0
			var mmi := MultiMeshInstance3D.new()
			mmi.multimesh = mm
			mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if role == "paint" or role == "plain" else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(mmi)
			var c0 := Color.WHITE
			if role == "head":
				c0 = Color(1.5, 1.4, 1.2)
			elif role == "sign":
				c0 = Color(1.4, 1.1, 0.5)
			out.append({"mm": mm, "role": role, "rel": xf, "c0": c0})
	return out


func _build_glow(count: int) -> void:
	# maganda alt neonu: aracın altında yere düşen renkli ışık
	var img := Image.create(64, 64, false, Image.FORMAT_RGBA8)
	for y in 64:
		for x in 64:
			var d := Vector2(x - 31.5, y - 31.5).length() / 32.0
			var a := clampf(1.0 - d, 0.0, 1.0)
			img.set_pixel(x, y, Color(1, 1, 1, a * a))
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	mat.albedo_texture = ImageTexture.create_from_image(img)
	mat.vertex_color_use_as_albedo = true
	mat.no_depth_test = false
	var pl := PlaneMesh.new()
	pl.size = Vector2(3.4, 6.2)
	pl.material = mat
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = pl
	mm.instance_count = maxi(1, count)
	mm.visible_instance_count = 0
	glow_mm = MultiMeshInstance3D.new()
	glow_mm.multimesh = mm
	glow_mm.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(glow_mm)


# ---------- Yerleştirme ----------
func spawn_all(count: int, avoid = null) -> void:
	cars.clear()
	var lanes := []
	for i in segs.size():
		if segs[i].has("node") and segs[i].len > 20.0:
			lanes.append(i)
	var guard := 0
	while cars.size() < count and guard < count * 40:
		guard += 1
		var si: int = lanes[rng.randi() % lanes.size()]
		var seg: Dictionary = segs[si]
		var s: float = 6.0 + rng.randf() * (seg.len - 12.0)
		var clash := false
		for c in cars:
			if c.seg == si and absf(c.s - s) < 14.0:
				clash = true
				break
		if clash:
			continue
		var p := pos_at(seg, s)
		if avoid != null and Vector2(p[0] - avoid[0], p[1] - avoid[1]).length() < 35.0:
			continue
		var r := rng.randf()
		var type: String = TYPES[0][0]
		for tp in TYPES:
			r -= tp[1]
			if r <= 0.0:
				type = tp[0]
				break
		var kind: Dictionary = kinds[type]
		var pal: Array = PAINT_OF.get(type, PAINTS)
		var color := Color(pal[rng.randi() % pal.size()])
		var maganda := type != "van" and rng.randf() < 0.2
		if maganda:
			color = Color(["#0d0d0f", "#f2f2f2", "#b30000", "#101830"][rng.randi() % 4])
		var car := {"type": type, "seg": si, "s": s, "v": seg.speed * (0.5 + rng.randf() * 0.4), "next": -1,
			"len": kind.length, "width": kind.width, "x": p[0], "z": p[1], "yaw": atan2(-p[2], -p[3]), "brake": false,
			"color": color, "cautious": (1.25 + rng.randf() * 0.2) if maganda else (0.85 + rng.randf() * 0.3),
			"maganda": maganda, "glow": Color(GLOW[rng.randi() % GLOW.size()]), "horn_cool": rng.randf() * 4.0, "blocked": 0.0}
		car.next = choose_next(si)
		cars.append(car)


func choose_next(si: int) -> int:
	var nx: Array = segs[si].next
	if nx.is_empty():
		return -1
	if nx.size() == 1:
		return int(nx[0])
	var weights := []
	var tot := 0.0
	for id in nx:
		var w := 2.0 if int(segs[int(id)].get("turn", 1)) == 0 else 1.0
		weights.append(w)
		tot += w
	var r := rng.randf() * tot
	for i in nx.size():
		r -= weights[i]
		if r <= 0.0:
			return int(nx[i])
	return int(nx[nx.size() - 1])


## [x, z, tx, tz]
func pos_at(seg: Dictionary, s: float) -> Array:
	var pts: Array = seg.pts
	var cum: Array = seg.cum
	var i := 1
	while i < cum.size() - 1 and cum[i] < s:
		i += 1
	var a: Array = pts[i - 1]
	var b: Array = pts[i]
	var den: float = cum[i] - cum[i - 1]
	if den == 0.0:
		den = 1.0
	var tt := clampf((s - cum[i - 1]) / den, 0.0, 1.0)
	return [a[0] + (b[0] - a[0]) * tt, a[1] + (b[1] - a[1]) * tt, b[0] - a[0], b[1] - a[1]]


# ---------- Benzetim ----------
func step(dt: float, bike: Bike, ride_active: bool, cam_pos: Vector3) -> void:
	t += dt
	events.clear()
	_update_signals()
	var by_seg := {}
	for c in cars:
		if not by_seg.has(c.seg):
			by_seg[c.seg] = []
		by_seg[c.seg].append(c)
	var bp := bike.object.position
	for c in cars:
		var seg: Dictionary = segs[c.seg]
		var gap := INF
		var lv := 0.0
		var by_bike := false
		# önündeki en yakın araç (yol boyu)
		for o in by_seg.get(c.seg, []):
			if o == c or o.s <= c.s:
				continue
			var d: float = o.s - c.s - (o.len + c.len) / 2.0
			if d < gap:
				gap = d
				lv = o.v
		var rest: float = seg.len - c.s
		if c.next >= 0:
			for o in by_seg.get(c.next, []):
				var d: float = seg.len + o.s - c.s - (o.len + c.len) / 2.0
				if d < gap:
					gap = d
					lv = o.v
			var n2: Array = segs[c.next].next
			if n2.size() == 1:
				for o in by_seg.get(int(n2[0]), []):
					var d: float = seg.len + segs[c.next].len + o.s - c.s - (o.len + c.len) / 2.0
					if d < gap:
						gap = d
						lv = o.v
		# kırmızı ışık: dur çizgisi (maganda sarıda durmaz)
		var st := 2
		if seg.has("node"):
			st = light(int(seg.node), int(seg.approach))
			var to_line: float = rest - c.len / 2.0 - 0.3
			var rush: bool = c.maganda and c.v > 8.0 and to_line < c.v * 1.2
			if st == 0 or (st == 1 and not rush and c.v * c.v / (2.0 * 3.5) < to_line + 1.0):
				if to_line < gap:
					gap = maxf(0.01, to_line)
					lv = 0.0
		# motor yoldaysa engel
		if ride_active and absf(bp.x - c.x) < LOOK and absf(bp.z - c.z) < LOOK:
			var fx := -sin(c.yaw)
			var fz := -cos(c.yaw)
			var dx: float = bp.x - c.x
			var dz: float = bp.z - c.z
			var along := dx * fx + dz * fz
			var lat := absf(dx * fz - dz * fx)
			var d := maxf(0.01, along - c.len / 2.0 - 1.2) if (along > 0.0 and along < 45.0 and lat < 1.9) else INF
			d = minf(d, _bike_on_path(c, bp.x, bp.z))
			if d < gap:
				gap = d
				lv = maxf(0.0, bike.speed * cos(bike.yaw - c.yaw))
				by_bike = d < 14.0
		var v0: float = seg.speed * c.cautious
		if c.next >= 0:
			var vn: float = segs[c.next].speed * c.cautious
			v0 = minf(v0, sqrt(vn * vn + 2.0 * 2.2 * maxf(0.0, rest - 2.0)))
		var P: Dictionary = IDM_M if c.maganda else IDM
		var s_star: float = P.s0 + maxf(0.0, c.v * P.T + (c.v * (c.v - lv)) / (2.0 * sqrt(P.a * P.b)))
		var acc: float = P.a * (1.0 - pow(c.v / maxf(v0, 0.1), 4) - (pow(s_star / maxf(gap, 0.1), 2) if gap < 200.0 else 0.0))
		acc = clampf(acc, -9.0, P.a)
		c.horn_cool -= dt
		c.blocked = (c.blocked + dt) if (by_bike and c.v < 3.0) else 0.0
		if c.horn_cool <= 0.0 and (c.blocked > (0.7 if c.maganda else 2.2) or (c.maganda and st == 2 and c.v < 1.0 and randf() < dt * 0.5)):
			events.append({"x": c.x, "z": c.z, "maganda": c.maganda})
			c.horn_cool = 2.5 if c.maganda else 5.0
		c.brake = acc < -0.6 or c.v < 0.3
		c.v = maxf(0.0, c.v + acc * dt)
		c.s += c.v * dt
		while c.s > segs[c.seg].len:
			if c.next < 0:
				c.s = segs[c.seg].len
				c.v = 0.0
				break
			c.s -= segs[c.seg].len
			c.seg = c.next
			c.next = choose_next(c.seg)
		var p := pos_at(segs[c.seg], c.s)
		c.x = p[0]
		c.z = p[1]
		var yw := atan2(-p[2], -p[3])
		c.yaw += wrapf(yw - c.yaw, -PI, PI) * minf(1.0, dt * 10.0)
	_draw(cam_pos)


func _bike_on_path(c: Dictionary, bx: float, bz: float) -> float:
	var seg: Dictionary = segs[c.seg]
	var s: float = c.s
	var off := 0.0
	var next: int = c.next
	var d := 1.0
	while d < 40.0:
		var ss := s + d - off
		if ss > seg.len:
			if next < 0:
				break
			off += seg.len - s
			s = 0.0
			seg = segs[next]
			next = int(seg.next[0]) if seg.next.size() == 1 else -1
			ss = d - off
			if ss > seg.len:
				break
		var p := pos_at(seg, ss)
		if (p[0] - bx) * (p[0] - bx) + (p[1] - bz) * (p[1] - bz) < 1.9 * 1.9:
			return maxf(0.01, d - c.len / 2.0 - 1.2)
		d += 1.5
	return INF


func _draw(cam: Vector3) -> void:
	var far2 := far_dist * far_dist
	var counts := {}
	for k in kinds:
		counts[k] = 0
	var ng := 0
	for c in cars:
		if (c.x - cam.x) * (c.x - cam.x) + (c.z - cam.z) * (c.z - cam.z) > far2:
			continue
		var idx: int = counts[c.type]
		counts[c.type] = idx + 1
		var xf := Transform3D(Basis(Vector3.UP, c.yaw), Vector3(c.x, 0.0, c.z))
		if c.maganda:
			glow_mm.multimesh.set_instance_transform(ng, Transform3D(xf.basis, Vector3(c.x, 0.04, c.z)))
			glow_mm.multimesh.set_instance_color(ng, Color(c.glow, 0.75))
			ng += 1
		for e in kinds[c.type].parts:
			var mm: MultiMesh = e.mm
			mm.set_instance_transform(idx, xf * e.rel)
			match e.role:
				"paint":
					mm.set_instance_color(idx, c.color)
				"tail":
					mm.set_instance_color(idx, TAIL_ON if c.brake else TAIL_OFF)
				_:
					mm.set_instance_color(idx, e.c0)
	glow_mm.multimesh.visible_instance_count = ng
	for k in kinds:
		for e in kinds[k].parts:
			e.mm.visible_instance_count = counts[k]


# ---------- Motorla etkileşim ----------
## Motor bir araca girdiyse dışarı it; dönüş: {x, z, nx, nz, car: [vx, vz]} ya da null
func collide(x: float, z: float, r := 0.4):
	for c in cars:
		var dx: float = x - c.x
		var dz: float = z - c.z
		if dx * dx + dz * dz > 16.0:
			continue
		var fx := -sin(c.yaw)
		var fz := -cos(c.yaw)
		var lz := dx * fx + dz * fz
		var lx := dx * -fz + dz * fx
		var hl: float = c.len / 2.0 + r
		var hw: float = c.width / 2.0 + r
		if absf(lz) > hl or absf(lx) > hw:
			continue
		var pl := hl - absf(lz)
		var pw := hw - absf(lx)
		var nx: float
		var nz: float
		if pw < pl:
			var s := signf(lx) if lx != 0.0 else 1.0
			nx = -fz * s
			nz = fx * s
			x += nx * pw
			z += nz * pw
		else:
			var s := signf(lz) if lz != 0.0 else 1.0
			nx = fx * s
			nz = fz * s
			x += nx * pl
			z += nz * pl
		return {"x": x, "z": z, "nx": nx, "nz": nz, "car": [fx * c.v, fz * c.v], "kind": "car"}
	return null
