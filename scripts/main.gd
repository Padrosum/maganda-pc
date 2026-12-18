# Maganda Motoriçe PC — ana döngü: garaj, sürüş, çarpışma, zemin, kamera, trafik, ses.
# Web sürümündeki (web/src/main.js) sürüş adımının Godot karşılığı.
extends Node3D

const CRASH_WALL := 8.5
const CRASH_CAR := 6.5
const BASE_FOV := 62.0
const CAR_COUNT := 85
const HIT_TEXT := {"building": "Binaya çarptın", "prop": "Çarptın", "tree": "Ağaca çarptın", "edge": "Yol bitti"}

var city: City
var city_data: Dictionary
var track: Dictionary
var traffic: Traffic
var bike: Bike
var bike_id := "zx6r"
var bike_index := 0
var engine: EngineSound
var hud: Hud
var cam: Camera3D
var sun: DirectionalLight3D
var env: Environment
const QUALITY := ["Düşük", "Orta", "Yüksek"]
var quality := 1
var mode := "garage"
var spawn := Vector3.ZERO
var spawn_yaw := 0.0

var cam_pos := Vector3.ZERO
var cam_look := Vector3.ZERO
var cam_yaw := 0.0
var wheelie_cam := 0.0
var shake := 0.0
var kick := 0.0
var snap := true
var ground_pitch := 0.0
var was_curb := false
var surface := "asphalt"
var garage_t := 0.0
var free_yaw := 0.0
var free_pitch := 0.0
var free_idle := 9.0
var zoom := 1.0
var smoke_test := 0.0 # --smoke: otomatik sürüş testi (sn)
var smoke_log := []
var shots_dir := "" # --shots=<klasör>: garaj + sürüş kareleri kaydedip çıkar
var _shot_t := 0.0
var _shot_i := 0


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	if "--smoke" in args:
		smoke_test = 25.0
	for a in args:
		if a.begins_with("--shots="):
			shots_dir = a.substr(8)
	_load_data()
	_build_world()
	cam = Camera3D.new()
	cam.fov = BASE_FOV
	cam.near = 0.1
	cam.far = 4500.0
	add_child(cam)
	engine = EngineSound.new()
	add_child(engine)
	var layer := CanvasLayer.new()
	add_child(layer)
	hud = Hud.new()
	layer.add_child(hud)
	hud.total = Bikes.LIST.size()
	var cfg := ConfigFile.new()
	if cfg.load("user://ayar.cfg") == OK:
		quality = clampi(cfg.get_value("grafik", "kalite", 1), 0, 2)
		bike_index = posmod(cfg.get_value("oyun", "motor", 0), Bikes.LIST.size())
	_apply_quality()
	_select_bike(bike_index)
	if smoke_test > 0.0:
		_start_ride()


func _load_data() -> void:
	city_data = JSON.parse_string(FileAccess.get_file_as_string("res://assets/city.json"))
	track = JSON.parse_string(FileAccess.get_file_as_string("res://assets/track.json"))
	var sp: Array = track.spawn.position
	spawn = Vector3(sp[0], sp[1], sp[2])
	spawn_yaw = track.spawn.yaw


func _build_world() -> void:
	# Gökyüzü ve ışık: web'deki alacakaranlık (ufuk #e0916a, tepe #1d2452), ACES, sis
	env = Environment.new()
	var sky := Sky.new()
	var sm := ProceduralSkyMaterial.new()
	sm.sky_top_color = Color("#1d2452")
	sm.sky_horizon_color = Color("#e0916a")
	sm.ground_horizon_color = Color("#7c4f86")
	sm.ground_bottom_color = Color("#2a2030")
	sm.sun_angle_max = 8.0
	sky.sky_material = sm
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	# web'deki yarıküre ışığı (#a0a8e6 / #3a2520, 0,7) yerine renkli ortam ışığı
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#a0a8e6").lerp(Color("#3a2520"), 0.25)
	env.ambient_light_energy = 1.35
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 1.25
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_EXPONENTIAL
	env.fog_density = 0.0011
	env.fog_light_color = Color("#e0916a").lerp(Color("#5b4a6e"), 0.45)
	env.fog_sky_affect = 0.25
	env.glow_enabled = true
	env.glow_intensity = 0.6
	env.glow_bloom = 0.05
	env.glow_hdr_threshold = 1.2
	env.ssao_enabled = true
	env.ssao_radius = 1.2
	env.ssao_intensity = 1.6
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	sun = DirectionalLight3D.new()
	sun.light_color = Color("#ffb27c")
	sun.light_energy = 2.2
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 160.0
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	var sd := Vector3(-0.55, 0.16, 0.82).normalized()
	add_child(sun)
	sun.look_at_from_position(sd * 100.0, Vector3.ZERO, Vector3.UP)

	var city_scene: Node3D = load("res://assets/city.glb").instantiate()
	add_child(city_scene)
	city = City.new(city_data)
	city.build_ground(city_scene, get_world_3d())

	traffic = Traffic.new()
	add_child(traffic)
	var cars_scene: Node3D = load("res://assets/cars.glb").instantiate()
	traffic.setup(city_data, cars_scene, CAR_COUNT)
	cars_scene.free()


func _select_bike(i: int) -> void:
	bike_index = posmod(i, Bikes.LIST.size())
	var spec: Dictionary = Bikes.LIST[bike_index]
	bike_id = spec.id
	if bike:
		bike.object.queue_free()
	var scene: Node3D = load("res://assets/%s.glb" % bike_id).instantiate()
	bike = Bike.new(scene, spec)
	add_child(bike.object)
	bike.place(spawn.x, spawn.z, spawn_yaw)
	engine.set_engine(spec.phys.engine)
	hud.bike = spec
	hud.index = bike_index
	snap = true
	_follow_ground(0.0)


func _save() -> void:
	var cfg := ConfigFile.new()
	cfg.set_value("grafik", "kalite", quality)
	cfg.set_value("oyun", "motor", bike_index)
	cfg.save("user://ayar.cfg")


## Düşük: tümleşik ekran kartı; Yüksek: ayrık ekran kartı
func _apply_quality() -> void:
	var vp := get_viewport()
	var q := quality
	vp.msaa_3d = Viewport.MSAA_2X if q == 2 else Viewport.MSAA_DISABLED
	vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED if q == 2 else Viewport.SCREEN_SPACE_AA_FXAA
	vp.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR if q == 0 else Viewport.SCALING_3D_MODE_BILINEAR
	vp.scaling_3d_scale = 0.75 if q == 0 else 1.0
	env.ssao_enabled = q == 2
	env.glow_enabled = q >= 1
	RenderingServer.directional_shadow_atlas_set_size([2048, 4096, 8192][q], true)
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS if q == 2 else DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_max_distance = [70.0, 120.0, 180.0][q]
	traffic.far_dist = [350.0, 600.0, 900.0][q]
	hud.quality = QUALITY[q]


func _start_ride() -> void:
	_save()
	mode = "ride"
	bike.place(spawn.x, spawn.z, spawn_yaw)
	_follow_ground(0.0)
	traffic.spawn_all(CAR_COUNT, [spawn.x, spawn.z])
	snap = true
	hud.toast("ALTAY", "Hoş geldiniz · Nüfus 120.000")


# ---------- Girdi ----------
func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo:
		var k: int = e.physical_keycode
		if k == KEY_F2:
			quality = (quality + 1) % 3
			_apply_quality()
			_save()
			hud.toast("Grafik: " + QUALITY[quality])
			return
		if k == KEY_F11:
			var fs := DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_MAXIMIZED if fs else DisplayServer.WINDOW_MODE_FULLSCREEN)
			return
		match mode:
			"garage":
				if k == KEY_LEFT or k == KEY_A:
					_select_bike(bike_index - 1)
				elif k == KEY_RIGHT or k == KEY_D:
					_select_bike(bike_index + 1)
				elif k == KEY_ENTER or k == KEY_KP_ENTER or k == KEY_SPACE:
					_start_ride()
				elif k == KEY_Q:
					get_tree().quit()
			"ride":
				if k == KEY_ESCAPE:
					mode = "pause"
					engine.mute(true)
				elif k == KEY_R:
					_respawn_here(true)
				elif k == KEY_C:
					zoom = 1.0 if zoom > 1.2 else 1.45
			"pause":
				if k == KEY_ESCAPE:
					mode = "ride"
					engine.mute(false)
				elif k == KEY_G:
					mode = "garage"
					engine.mute(false)
					bike.place(spawn.x, spawn.z, spawn_yaw)
					_follow_ground(0.0)
					snap = true
				elif k == KEY_Q:
					get_tree().quit()
	elif e is InputEventMouseMotion and mode == "ride" and Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT):
		free_yaw = wrapf(free_yaw - e.relative.x * 0.006, -PI, PI)
		free_pitch = clampf(free_pitch + e.relative.y * 0.004, -0.35, 0.9)
		free_idle = 0.0
	elif e is InputEventMouseButton and e.pressed and mode == "ride":
		if e.button_index == MOUSE_BUTTON_WHEEL_UP:
			zoom = maxf(0.7, zoom - 0.08)
		elif e.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			zoom = minf(2.2, zoom + 0.08)


func _key(a: int, b: int) -> bool:
	return Input.is_physical_key_pressed(a) or Input.is_physical_key_pressed(b)


var _steer := 0.0
func _read_input(dt: float) -> Dictionary:
	if smoke_test > 0.0:
		return _smoke_input(dt)
	var l := _key(KEY_A, KEY_LEFT)
	var r := _key(KEY_D, KEY_RIGHT)
	var want := (1.0 if l else 0.0) - (1.0 if r else 0.0)
	# klavye direksiyonu yumuşak: tam sapma ~0,12 sn'de
	_steer = move_toward(_steer, want, dt * (9.0 if want != 0.0 else 7.0))
	var gp := 0.0
	var gb := 0.0
	if Input.get_connected_joypads().size():
		var ax := Input.get_joy_axis(0, JOY_AXIS_LEFT_X)
		if absf(ax) > 0.12:
			_steer = -ax
		gp = Input.get_joy_axis(0, JOY_AXIS_TRIGGER_RIGHT)
		gb = Input.get_joy_axis(0, JOY_AXIS_TRIGGER_LEFT)
	return {
		"gas": maxf(gp, 1.0 if _key(KEY_W, KEY_UP) else 0.0),
		"brake": maxf(gb, 1.0 if _key(KEY_S, KEY_DOWN) else 0.0),
		"steer": _steer,
		"lift": 1.0 if Input.is_physical_key_pressed(KEY_SPACE) else 0.0,
		"drift": 1.0 if Input.is_physical_key_pressed(KEY_SHIFT) else 0.0,
	}


# ---------- Ana adım ----------
func _process(dt: float) -> void:
	dt = minf(dt, 0.05)
	if shots_dir != "":
		_shots(dt)
	hud.fps = int(Engine.get_frames_per_second())
	if mode == "garage":
		garage_t += dt
		bike.update(dt, {"gas": 0.0, "brake": 0.0, "steer": 0.0})
		engine.update_engine(bike.rpm, 0.0, 0.0)
		traffic.step(dt, bike, false, cam.global_position)
		_garage_camera(dt)
	elif mode == "ride":
		var t0 := Time.get_ticks_usec()
		_ride_step(dt)
		var t1 := Time.get_ticks_usec()
		traffic.step(dt, bike, true, cam.global_position)
		var t2 := Time.get_ticks_usec()
		_ride_camera(dt)
		if smoke_test > 0.0:
			_prof[0] += t1 - t0
			_prof[1] += t2 - t1
			_prof[2] += Time.get_ticks_usec() - t2
			_prof[3] += 1
	_update_hud()
	# gölge kaskadı motoru izlesin
	sun.global_position = bike.object.position + Vector3(-0.55, 0.16, 0.82).normalized() * 60.0


func _ride_step(dt: float) -> void:
	var input := _read_input(dt)
	var p := bike.object.position
	var prev := Vector3(p.x, p.y, p.z)
	bike.update(dt, input)
	for ev in bike.events:
		if ev is String:
			match ev:
				"shift":
					engine.shift()
				"land":
					engine.thump(0.6)
					kick = maxf(kick, 0.8)
				"crash":
					engine.thump(1.0)
		elif ev is Dictionary and ev.has("wheelie") and ev.wheelie > 1.0:
			hud.toast("Ön kaldırma %.1f sn" % ev.wheelie, "%d m" % int(ev.dist))
		elif ev is Dictionary and ev.has("drift") and ev.drift > 1.2:
			hud.toast("Kayma %.1f sn" % ev.drift)
	if bike.crashed > 1.6:
		_respawn_here(false)
		return
	# Binalar, ağaçlar, katı eşyalar ve trafikteki araçlar: dışarı it, yana kaydır
	p = bike.object.position
	var wall = null
	var offs := [0.0, 1.6, -1.6] if bike.car else [0.0]
	for o in offs:
		var fx: float = -sin(bike.yaw) * o
		var fz: float = -cos(bike.yaw) * o
		var qx: float = p.x + fx
		var qz: float = p.z + fz
		var h = city.collide_bike(qx, qz, bike.radius)
		if h == null:
			h = traffic.collide(qx, qz, bike.radius - 0.05)
		if h != null:
			h.x -= fx
			h.z -= fz
			wall = h
			break
	# Zemin: yol/arazi yoksa, duvar gibi yüksek basamak ya da derin suysa yol biter
	if wall == null:
		var gy := city.ground_at(p.x, p.z, prev.y)
		if _blocked(gy, prev.y):
			var mv := Vector2(p.x - prev.x, p.z - prev.z)
			var ml := maxf(mv.length(), 1e-5)
			wall = {"x": prev.x, "z": prev.z, "nx": -mv.x / ml, "nz": -mv.y / ml, "kind": "edge"}
			# eksen boyunca kaydırmayı dene
			if absf(mv.x) > 1e-4 and not _blocked(city.ground_at(p.x, prev.z, prev.y), prev.y):
				wall = {"x": p.x, "z": prev.z, "nx": 0.0, "nz": -signf(mv.y), "kind": "edge"}
			elif absf(mv.y) > 1e-4 and not _blocked(city.ground_at(prev.x, p.z, prev.y), prev.y):
				wall = {"x": prev.x, "z": p.z, "nx": -signf(mv.x), "nz": 0.0, "kind": "edge"}
	if wall != null:
		p.x = wall.x
		p.z = wall.z
		bike.object.position = p
		if bike.speed > 2.0 and bike.crashed <= 0.0:
			var vx := -sin(bike.yaw) * bike.speed * bike.dir()
			var vz := -cos(bike.yaw) * bike.speed * bike.dir()
			var rx := vx
			var rz := vz
			if wall.has("car"):
				rx -= wall.car[0]
				rz -= wall.car[1]
			var close: float = -(rx * wall.nx + rz * wall.nz)
			var lim := CRASH_CAR if wall.has("car") else CRASH_WALL
			if smoke_test > 0.0 and close > lim and wall.kind != "edge":
				smoke_log.append("çarpma %s %.1f m/s @ %.0f,%.0f" % [wall.kind, close, p.x, p.z])
			if wall.kind != "edge" and not bike.car and close > lim and smoke_test <= 0.0:
				bike.crash("car" if wall.has("car") else "wall")
				engine.thump(1.0)
				kick = 1.5
				hud.toast("Araca çarptın" if wall.has("car") else HIT_TEXT.get(wall.kind, "Çarptın"), "Yavaşla; R ile yola koy")
			else:
				bike.hit_wall(-wall.nz, wall.nx)
				if close > 3.0:
					engine.thump(clampf(close / 12.0, 0.2, 0.8))
					kick = maxf(kick, 0.5)
	_follow_ground(dt)
	engine.update_engine(bike.rpm, bike.throttle, bike.speed)


func _blocked(gy: float, ref: float) -> bool:
	return is_nan(gy) or gy - ref > City.STEP_UP or gy < city.water - 0.45


func _respawn_here(to_road: bool) -> void:
	var p := bike.object.position
	var y := bike.yaw
	if to_road:
		# R: en yakın yol şeridine, şeridin yönünde koy
		var best := INF
		var bp := Vector3(spawn.x, 0, spawn.z)
		var by := spawn_yaw
		for s in traffic.segs:
			var pts: Array = s.pts
			for i in range(0, pts.size() - 1):
				var d := Vector2(pts[i][0] - p.x, pts[i][1] - p.z).length_squared()
				if d < best:
					best = d
					bp = Vector3(pts[i][0], 0, pts[i][1])
					by = atan2(-(pts[i + 1][0] - pts[i][0]), -(pts[i + 1][1] - pts[i][1]))
		p = bp
		y = by
	bike.place(p.x, p.z, y)
	for i in 3:
		var h = city.collide_bike(p.x, p.z, bike.radius + 0.3)
		if h == null:
			h = traffic.collide(p.x, p.z, bike.radius + 0.5)
		if h == null:
			break
		p.x = h.x
		p.z = h.z
	bike.object.position = Vector3(p.x, p.y, p.z)
	_follow_ground(0.0)
	snap = true


# ---------- Zemin: yokuş, bordür, yüzey ----------
func _follow_ground(dt: float) -> void:
	var p := bike.object.position
	var fx := -sin(bike.yaw)
	var fz := -cos(bike.yaw)
	var y := city.ground_at(p.x, p.z, p.y)
	if is_nan(y):
		y = p.y - 0.02
	surface = city.surf
	bike.rough = 1.0 if (surface == "dirt" or surface == "grass") else 0.0
	var y_f := city.ground_at(p.x + fx * 0.8, p.z + fz * 0.8, y)
	var y_b := city.ground_at(p.x - fx * 0.8, p.z - fz * 0.8, y)
	if is_nan(y_f) or absf(y_f - y) > 0.6:
		y_f = y
	if is_nan(y_b) or absf(y_b - y) > 0.6:
		y_b = y
	var g := clampf((y_f - y_b) / 1.6, -0.4, 0.4)
	bike.grade = 0.0 if bike.crashed > 0.0 else g
	p.y = maxf(y, (y_f + y_b) / 2.0) + 0.02
	bike.object.position = p
	if dt <= 0.0:
		ground_pitch = atan(g)
	else:
		ground_pitch += (atan(g) - ground_pitch) * minf(1.0, dt * 14.0)
	bike.object.rotation.x = 0.0 if bike.crashed > 0.0 else ground_pitch
	var on_curb := surface == "sidewalk" or surface == "grass"
	if mode == "ride" and bike.crashed <= 0.0 and on_curb != was_curb and bike.speed > 2.0:
		kick = maxf(kick, 0.3 + bike.speed / 25.0)
		engine.thump(minf(0.8, 0.25 + bike.speed / 30.0))
		bike.susp = -0.06 if on_curb else 0.04
	was_curb = on_curb
	if surface == "grass" and bike.speed > 3.0:
		kick = maxf(kick, 0.05 + bike.speed / 140.0)
	if surface == "dirt" and bike.speed > 3.0:
		kick = maxf(kick, 0.06 + bike.speed / 120.0)


# ---------- Kamera ----------
func _garage_camera(dt: float) -> void:
	var p := bike.object.position
	var ang := spawn_yaw + 2.4 + sin(garage_t * 0.15) * 0.5
	var dist := 8.5 if bike.car else 5.4
	var target := Vector3(p.x + sin(ang) * dist, p.y + 1.15, p.z + cos(ang) * dist)
	# arayüz solda: motoru ekranın sağ yarısına al
	var right := Vector3(cos(ang), 0, -sin(ang))
	var look := p + Vector3(0, 0.75, 0) - right * (1.6 if bike.car else 0.9)
	cam_pos = target if snap else cam_pos.lerp(target, 1.0 - exp(-dt * 3.0))
	cam_look = look if snap else cam_look.lerp(look, 1.0 - exp(-dt * 3.0))
	snap = false
	cam.global_position = cam_pos
	cam.look_at(cam_look, Vector3.UP)
	cam.fov = 48.0


func _ride_camera(dt: float) -> void:
	var p := bike.object.position
	var gy := p.y
	if bike.crashed > 0.0:
		cam_look = cam_look.lerp(p + Vector3(0, 0.6, 0), 1.0 - exp(-dt * 6.0))
		kick *= exp(-dt * 6.0)
		cam.global_position = cam_pos
		cam.look_at(cam_look, Vector3.UP)
		return
	var d := wrapf(bike.yaw - cam_yaw, -PI, PI)
	cam_yaw = bike.yaw if snap else cam_yaw + d * (1.0 - exp(-dt * 5.5))
	var fx := -sin(cam_yaw)
	var fz := -cos(cam_yaw)
	var s01 := minf(1.0, bike.speed / 45.0)
	# serbest kamera (sağ tık + fare): bırakılınca, motor gidiyorsa arkaya döner
	free_idle += dt
	if free_idle > 2.5 and bike.speed > 2.0:
		var k := 1.0 - exp(-dt * 1.8)
		free_yaw -= free_yaw * k
		free_pitch -= free_pitch * k
	var fcw := minf(1.0, (absf(free_yaw) + absf(free_pitch)) * 2.5)
	var oy := cam_yaw + free_yaw
	var ofx := -sin(oy)
	var ofz := -cos(oy)
	var cpi := cos(free_pitch)
	var spi := sin(free_pitch)
	var back := (4.6 + s01 * 1.6) * zoom * (1.55 if bike.car else 1.0)
	var lift := bike.pitch * 0.9
	wheelie_cam += ((1.0 if bike.pitch > 0.08 else 0.0) - wheelie_cam) * (1.0 if snap else 1.0 - exp(-dt * 2.5))
	var side := wheelie_cam * 1.6
	var hb := back * cpi * (1.0 - wheelie_cam * 0.2)
	var cx := p.x - ofx * hb - ofz * side
	var cz := p.z - ofz * hb + ofx * side
	var cgc := city.ground_at(cx, cz, gy)
	if is_nan(cgc):
		cgc = gy
	var cg := maxf(gy, cgc)
	var tgt := Vector3(cx, maxf(cg + 1.7 + (0.7 if bike.car else 0.0) + s01 * 0.35 - wheelie_cam * 0.55 + spi * back, cgc + 0.45), cz)
	cam_pos = tgt if snap else cam_pos.lerp(tgt, 1.0 - exp(-dt * 8.0))
	var lgy := city.ground_at(p.x + fx * 6.0, p.z + fz * 6.0, gy)
	if is_nan(lgy):
		lgy = gy
	var look := Vector3(p.x + fx * 6.0, lgy + 0.95 + lift, p.z + fz * 6.0)
	if fcw > 0.0:
		look = look.lerp(Vector3(p.x, gy + 0.9, p.z), fcw)
	cam_look = look if snap else cam_look.lerp(look, 1.0 - exp(-dt * 10.0))
	snap = false
	# kamera binaya girmesin: motordan kameraya ilk duvarda dur
	var kc := city.clamp_camera(p.x, p.z, cam_pos.x, cam_pos.z)
	if kc < 1.0:
		cam_pos.x = p.x + (cam_pos.x - p.x) * kc
		cam_pos.z = p.z + (cam_pos.z - p.z) * kc
	shake += dt * 30.0
	kick *= exp(-dt * 6.0)
	var amp := s01 * s01 * 0.02 + kick * 0.08
	cam.global_position = cam_pos + Vector3(sin(shake * 0.9) * amp * 0.6, sin(shake * 1.3) * amp, 0)
	cam.look_at(cam_look, Vector3.UP)
	cam.fov += (BASE_FOV + s01 * 14.0 - cam.fov) * minf(1.0, dt * 3.0)
	cam.rotate_object_local(Vector3.FORWARD, -bike.lean * 0.22)


func _update_hud() -> void:
	hud.mode = mode
	hud.kmh = int(round(bike.speed * 3.6))
	hud.gear = bike.gear
	hud.reverse = bike.reverse
	var P: Dictionary = bike.phys
	hud.rpm01 = clampf(bike.rpm / (P.redline * 1.02), 0.0, 1.05)
	hud.red01 = 0.92 / 1.02
	hud.drift = bike.drift
	hud.wheelie = bike.wheelie_time


# ---------- Duman testi: otomatik sürüş (godot -- --smoke) ----------
var _smoke_t := 0.0
var _prof := [0, 0, 0, 0]
func _smoke_input(dt: float) -> Dictionary:
	_smoke_t += dt
	smoke_test -= dt
	if smoke_test <= 0.0:
		var p := bike.object.position
		print("SMOKE bitti: konum %.1f,%.1f,%.1f hız %.1f km/s vites %d çarpma %d" % [p.x, p.y, p.z, bike.speed * 3.6, bike.gear, smoke_log.size()])
		for l in smoke_log:
			print("  ", l)
		print("SMOKE fps ", Engine.get_frames_per_second())
		var n: int = maxi(1, _prof[3])
		print("SMOKE ms/kare: sürüş %.2f · trafik %.2f · kamera %.2f" % [_prof[0] / 1000.0 / n, _prof[1] / 1000.0 / n, _prof[2] / 1000.0 / n])
		get_tree().quit()
	var st := sin(_smoke_t * 0.6) * 0.5 if _smoke_t > 6.0 else 0.0
	return {"gas": 1.0 if _smoke_t < 18.0 else 0.0, "brake": 1.0 if _smoke_t > 18.0 else 0.0, "steer": st,
		"lift": 1.0 if (_smoke_t > 3.0 and _smoke_t < 4.5) else 0.0, "drift": 0.0}


# ---------- Ekran görüntüsü testi ----------
const SHOT_PLAN := [[2.5, "garaj"], [3.0, "@ride"], [5.5, "surus_kalkis"], [11.0, "surus_hiz"], [15.0, "surus_viraj"], [19.0, "surus_fren"]]
func _shots(dt: float) -> void:
	_shot_t += dt
	if _shot_i >= SHOT_PLAN.size():
		get_tree().quit()
		return
	var e: Array = SHOT_PLAN[_shot_i]
	if _shot_t < e[0]:
		return
	_shot_i += 1
	if e[1] == "@ride":
		smoke_test = 40.0
		_start_ride()
		return
	print("PERF fps %d · süreç %.2f ms · çizim çağrısı %d" % [Engine.get_frames_per_second(), Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0, Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)])
	var img := get_viewport().get_texture().get_image()
	img.save_jpg("%s/%s.jpg" % [shots_dir, e[1]], 0.85)
	print("SHOT ", e[1])
