# Şehir: binalara, katı eşyalara ve ağaçlara çarpışma (city.json, web/src/city.js),
# kameranın binalara girmemesi. Zemin yüksekliği web'deki elle yazılmış Ground
# yerine Godot'da yol/kaldırım/arazi ağlarına aşağı ışın atılarak bulunur.
class_name City
extends RefCounted

const CELL := 24.0
const GROUND_MESHES := ["Road", "Sidewalk", "Terrain", "OuterRoads", "ViewRoads", "Grass", "Lots", "GoldPlaza", "StartLine"]
const STEP_UP := 0.45 # bundan yüksek basamak duvar gibi kaydırır
const SURF := {"Road": "asphalt", "OuterRoads": "asphalt", "ViewRoads": "asphalt", "StartLine": "asphalt", "Lots": "asphalt",
	"Sidewalk": "sidewalk", "GoldPlaza": "sidewalk", "Grass": "grass", "Terrain": "dirt"}


class RectGrid:
	var rects: Array
	var cells := {}

	func _init(rs: Array) -> void:
		rects = rs
		for i in rects.size():
			var r: Array = rects[i]
			for gx in range(floori(r[0] / CELL), floori(r[2] / CELL) + 1):
				for gz in range(floori(r[1] / CELL), floori(r[3] / CELL) + 1):
					var k := gx * 73856 + gz
					if not cells.has(k):
						cells[k] = []
					cells[k].append(i)

	func near(x: float, z: float) -> Array:
		return cells.get(floori(x / CELL) * 73856 + floori(z / CELL), [])

	func inside(x: float, z: float, pad := 0.0):
		for i in near(x, z):
			var r: Array = rects[i]
			if x > r[0] - pad and x < r[2] + pad and z > r[1] - pad and z < r[3] + pad:
				return r
		return null


var data: Dictionary
var walls: RectGrid
var hard: RectGrid
var trees: RectGrid
var world: World3D
var surf := "asphalt"
var water := -2.6
var _surf_of := {} # collider RID -> yüzey


func _init(d: Dictionary) -> void:
	data = d
	walls = RectGrid.new(d.walls)
	var cf: Array = d.get("solid_curb", [])
	var hs := []
	for i in d.solids.size():
		if i >= cf.size() or not cf[i]:
			hs.append(d.solids[i])
	hard = RectGrid.new(hs)
	var ts := []
	for t in d.get("trees", []):
		ts.append([t[0] - t[2], t[1] - t[2], t[0] + t[2], t[1] + t[2], t[0], t[1], t[2]])
	trees = RectGrid.new(ts)
	water = d.get("terrain", {}).get("water", -2.6)


## Şehir sahnesindeki zemin ağlarına çarpışma gövdesi ekler (yalnız ışın için).
func build_ground(city_scene: Node3D, w: World3D) -> void:
	world = w
	for name in GROUND_MESHES:
		var n := city_scene.find_child(name, true, false)
		if n is MeshInstance3D:
			var body := StaticBody3D.new()
			body.collision_layer = 1
			body.collision_mask = 0
			var cs := CollisionShape3D.new()
			cs.shape = (n as MeshInstance3D).mesh.create_trimesh_shape()
			body.add_child(cs)
			n.add_child(body)
			_surf_of[body.get_instance_id()] = SURF.get(name, "asphalt")


## Zemin yüksekliği (m); yoksa NAN. ref: aranacak yükseklik (bunun 1,6 m üstünden atılır)
func ground_at(x: float, z: float, ref := 0.0) -> float:
	var ss := world.direct_space_state
	var q := PhysicsRayQueryParameters3D.create(Vector3(x, ref + 1.6, z), Vector3(x, ref - 30.0, z), 1)
	var hit := ss.intersect_ray(q)
	if hit.is_empty():
		# yukarıdan bir daha dene (yokuş aşağı hızla inilirken)
		q = PhysicsRayQueryParameters3D.create(Vector3(x, ref + 60.0, z), Vector3(x, ref - 60.0, z), 1)
		hit = ss.intersect_ray(q)
		if hit.is_empty():
			return NAN
	surf = _surf_of.get(hit.collider_id, "asphalt")
	return hit.position.y


static func _push_out(rect: Array, x: float, z: float, r: float):
	var x0: float = rect[0]
	var z0: float = rect[1]
	var x1: float = rect[2]
	var z1: float = rect[3]
	var cs := [[x0, z0, 1, 1], [x1, z0, -1, 1], [x1, z1, -1, -1], [x0, z1, 1, -1]]
	var corner = null
	for k in 4:
		var rc: float = rect[4 + k] if rect.size() > 4 + k else 0.0
		if rc <= 0.0:
			continue
		var cc: Array = cs[k]
		var ox: float = cc[0] + cc[2] * rc
		var oz: float = cc[1] + cc[3] * rc
		if (x - ox) * cc[2] < 0 and (z - oz) * cc[3] < 0:
			corner = [ox, oz, rc]
			break
	var nx := 0.0
	var nz := 0.0
	if corner != null:
		var dx: float = x - corner[0]
		var dz: float = z - corner[1]
		var d := maxf(sqrt(dx * dx + dz * dz), 1e-6)
		if d >= corner[2] + r:
			return null
		nx = dx / d
		nz = dz / d
		x = corner[0] + nx * (corner[2] + r)
		z = corner[1] + nz * (corner[2] + r)
	else:
		var dl := x - (x0 - r)
		var dr := x1 + r - x
		var dt := z - (z0 - r)
		var db := z1 + r - z
		var m := minf(minf(dl, dr), minf(dt, db))
		if m == dl:
			x = x0 - r
			nx = -1.0
		elif m == dr:
			x = x1 + r
			nx = 1.0
		elif m == dt:
			z = z0 - r
			nz = -1.0
		else:
			z = z1 + r
			nz = 1.0
	return {"x": x, "z": z, "nx": nx, "nz": nz}


## Binalar, katı eşyalar ve ağaçlar engeldir. Dönüş: null ya da {x, z, nx, nz, kind}
func collide_bike(x: float, z: float, r := 0.45):
	var hit = null
	for pass_i in 2:
		var h = null
		var kind := ""
		var w = walls.inside(x, z, r)
		if w != null:
			h = _push_out(w, x, z, r)
			kind = "building"
		if h == null:
			var s = hard.inside(x, z, r)
			if s != null:
				h = _push_out(s, x, z, r)
				kind = "prop"
		if h == null:
			for i in trees.near(x, z):
				var t: Array = trees.rects[i]
				var dx: float = x - t[4]
				var dz: float = z - t[5]
				var d := sqrt(dx * dx + dz * dz)
				var rr: float = t[6] + r
				if d < rr:
					var nx := dx / d if d > 1e-6 else 1.0
					var nz := dz / d if d > 1e-6 else 0.0
					h = {"x": t[4] + nx * rr, "z": t[5] + nz * rr, "nx": nx, "nz": nz}
					kind = "tree"
					break
		if h == null:
			break
		x = h.x
		z = h.z
		h.kind = kind
		hit = h
	return hit


## (ax, az)'den (bx, bz)'ye giden kamera ilk binada durur: 0..1 oranı
func clamp_camera(ax: float, az: float, bx: float, bz: float) -> float:
	var steps := 12
	for i in range(1, steps + 1):
		var k := float(i) / steps
		if walls.inside(ax + (bx - ax) * k, az + (bz - az) * k, 0.6) != null:
			return float(i - 1) / steps
	return 1.0
