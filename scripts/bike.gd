# Maganda Motoriçe PC — motor: arcade ama fiziğe dayalı sürüş + görsel bağlantı.
# web/src/bike.js'in GDScript karşılığı (pmg 2026-12-17, ba258a8).
#
# Direksiyon girdisi hedef YATIŞ açısını verir; yatış sönümlü bir yayla hedefe
# gider, dönüş hızı yatıştan çıkar: ω = g·tan(φ)/v. Düşük hızda gidon
# geometrisine (ω = v·tan(δ)/L) geçilir. Ön kaldırma arka aks çevresinde tork
# dengesiyle; denge açısını aşan motor devrilir. ATV/araba (quad) yatmaz,
# yanal tutunmayla sınırlı döner.
class_name Bike
extends RefCounted

const G := 9.81
const DEG := PI / 180.0
const GEAR_TOP := [0.36, 0.52, 0.66, 0.79, 0.9, 1.0]
const LAYERS := ["Steer_L", "Steer_R", "Lean_L", "Lean_R", "Tuck", "FootDown_L", "Wheelie"]

var spec: Dictionary
var phys: Dictionary
var object := Node3D.new() # konum + yön (+ yokuş eğimi rotation.x)
var lean_node := Node3D.new()
var pitch_node := Node3D.new()
var model: Node3D

var quad := false
var car := false
var offroad := false
var scooter := false
var wheel_f: Node3D
var wheels_f: Array = []
var wheel_r: Node3D
var steer_node: Node3D
var steer_q0: Quaternion
var knuckles: Array = []
var radius := 0.45
var wheelbase := 1.4
var r_f := 0.3
var r_r := 0.32
var steer_max := 28.0 * DEG
var max_lean := 0.0
var assist := true
var gear_top: Array = []
var drag := 0.0

var anim_tree: AnimationTree
var layer_on := {}

# durum
var speed := 0.0
var yaw := 0.0
var yaw_rate := 0.0
var steer := 0.0
var lean := 0.0
var lean_vel := 0.0
var pitch := 0.0
var pitch_vel := 0.0
var susp := 0.0
var foot_down := 1.0
var gear_idx := 0
var gear := 1
var shift_t := 0.0
var wetness := 0.0
var rpm := 0.0
var throttle := 0.0
var accel := 0.0
var crashed := 0.0
var crash_reason := ""
var wheelie_time := 0.0
var wheelie_dist := 0.0
var events: Array = []
var th_b := 0.0
var grade := 0.0
var rough := 0.0
var reverse := false
var rev_hold := 0.0
var lat_g := 0.0
var drift := 0.0
var slip := 0.0
var drift_hold := 0.0
var drift_boost := 0.0
var grip_lean := 1.0
var scrub := 0.0
var roll := 0.0
var roll_vel := 0.0


static func _smooth(a: float, b: float, x: float) -> float:
	var t := clampf((x - a) / (b - a), 0.0, 1.0)
	return t * t * (3.0 - 2.0 * t)


static func _tq(r: float) -> float:
	return 0.74 + 0.26 * sin(PI * clampf(r, 0.0, 1.0) * 0.95)


func _init(scene: Node3D, bike_spec: Dictionary) -> void:
	spec = bike_spec
	phys = spec.phys
	object.add_child(lean_node)
	lean_node.add_child(pitch_node)
	model = scene
	pitch_node.add_child(model)

	var root: Node3D = null
	for c in model.get_children():
		if c.has_meta("extras") and c.get_meta("extras").has("pmg"):
			root = c
	var ud: Dictionary = root.get_meta("extras") if root else {}
	quad = ud.get("quad", 0) != 0
	car = ud.get("car", 0) != 0
	offroad = spec.get("offroad", false)
	scooter = spec.get("scooter", false)
	if quad:
		knuckles = [_find("Knuckle_L"), _find("Knuckle_R")]
		wheels_f = [_find("Wheel_FL"), _find("Wheel_FR")]
		wheel_f = wheels_f[0]
	else:
		wheel_f = _find("Wheel_Front")
		wheels_f = [wheel_f]
	wheel_r = _find("Wheel_Rear")
	steer_node = _find("Steer")
	steer_q0 = steer_node.quaternion
	radius = ud.get("collide_r", 0.62 if quad else 0.45)
	wheelbase = ud.get("wheelbase", 1.4)
	r_f = ud.get("wheel_radius_front", 0.3)
	r_r = ud.get("wheel_radius_rear", 0.32)
	steer_max = ud.get("steer_max_deg", 28.0) * DEG
	pitch_node.position = Vector3(0, 0, wheelbase / 2.0)
	model.position = Vector3(0, 0, -wheelbase / 2.0)
	_dim_lamps(model)
	_setup_anim()

	max_lean = phys.maxLean * DEG
	for f in GEAR_TOP:
		gear_top.append(f * phys.top)
	var top_drive: float = phys.accel * _tq(0.97) * pow(gear_top[0] / gear_top[5], 0.75)
	drag = (top_drive - 0.25) / (phys.top * phys.top)
	reset()


func _find(n: String) -> Node3D:
	var o := model.find_child(n, true, false)
	assert(o != null, "modelde %s yok" % n)
	return o


func _dim_lamps(n: Node) -> void:
	# Farlar göz almasın
	if n is MeshInstance3D:
		var mi := n as MeshInstance3D
		for i in mi.mesh.get_surface_count():
			var m := mi.mesh.surface_get_material(i)
			if m is BaseMaterial3D and m.resource_name.begins_with("Lamp_"):
				var d: BaseMaterial3D = m.duplicate()
				d.emission_energy_multiplier *= 0.45
				mi.set_surface_override_material(i, d)
	for c in n.get_children():
		_dim_lamps(c)


func _setup_anim() -> void:
	var player: AnimationPlayer = model.find_child("AnimationPlayer", true, false)
	if player == null:
		return
	var ride := player.get_animation("Ride")
	if ride:
		ride.loop_mode = Animation.LOOP_LINEAR
	# three'deki eklemeli katmanlar burada sıralı Blend2 zinciri: her klip tam poz
	# (Ride + fark) olduğu için lerp(Ride, klip, w) ≈ Ride + w·fark.
	var bt := AnimationNodeBlendTree.new()
	var a := AnimationNodeAnimation.new()
	a.animation = &"Ride"
	bt.add_node(&"ride", a)
	var prev := &"ride"
	for name in LAYERS:
		if not player.has_animation(name):
			continue
		var an := AnimationNodeAnimation.new()
		an.animation = StringName(name)
		var bl := AnimationNodeBlend2.new()
		bl.filter_enabled = false
		bt.add_node(StringName("a_" + name), an)
		bt.add_node(StringName("b_" + name), bl)
		bt.connect_node(StringName("b_" + name), 0, prev)
		bt.connect_node(StringName("b_" + name), 1, StringName("a_" + name))
		prev = StringName("b_" + name)
		layer_on[name] = true
	bt.connect_node(&"output", 0, prev)
	anim_tree = AnimationTree.new()
	anim_tree.tree_root = bt
	player.get_parent().add_child(anim_tree)
	anim_tree.anim_player = anim_tree.get_path_to(player)
	anim_tree.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	anim_tree.active = true


func _w(name: String, v: float) -> void:
	if layer_on.has(name):
		anim_tree.set("parameters/b_%s/blend_amount" % name, clampf(v, 0.0, 1.0))


func reset() -> void:
	speed = 0.0
	yaw_rate = 0.0
	steer = 0.0
	lean = 0.0
	lean_vel = 0.0
	pitch = 0.0
	pitch_vel = 0.0
	susp = 0.0
	foot_down = 1.0
	gear_idx = 0
	gear = 1
	shift_t = 0.0
	wetness = 0.0
	rpm = phys.idle
	throttle = 0.0
	accel = 0.0
	crashed = 0.0
	wheelie_time = 0.0
	wheelie_dist = 0.0
	events.clear()
	th_b = balance_angle()
	grade = 0.0
	rough = 0.0
	reverse = false
	rev_hold = 0.0
	lat_g = 0.0
	drift = 0.0
	slip = 0.0
	drift_hold = 0.0
	drift_boost = 0.0
	grip_lean = 1.0
	scrub = 0.0
	roll = 0.0
	roll_vel = 0.0


func dir() -> float:
	return -1.0 if reverse else 1.0


func balance_angle() -> float:
	return atan(phys.cgB / phys.cgH)


func place(x: float, z: float, y_: float) -> void:
	reset()
	object.position = Vector3(x, 0.02, z)
	yaw = y_
	object.rotation = Vector3(0, y_, 0)
	lean_node.rotation = Vector3.ZERO
	pitch_node.rotation = Vector3.ZERO


## input: {gas, brake, steer, lift, drift}
func update(dt: float, input: Dictionary) -> void:
	events.clear()
	if crashed > 0.0:
		_crash_step(dt)
		return
	if reverse:
		_reverse_step(dt, input)
		return
	if speed < 0.3 and input.brake > 0.5 and input.gas < 0.1:
		rev_hold += dt
		if rev_hold > 0.45:
			reverse = true
			speed = 0.0
			events.append("reverse")
			_reverse_step(dt, input)
			return
	else:
		rev_hold = 0.0

	# ---------------- Boylamsal ----------------
	var P := phys
	var v := speed
	var gas: float = input.gas
	var brake: float = input.brake
	var g := gear_idx
	if shift_t > 0.0:
		shift_t -= dt
	var r: float = v / gear_top[g]
	if r > 0.97 and g < 5 and gas > 0.2 and shift_t <= 0.0:
		g += 1
		shift_t = 0.14
		events.append("shift")
	elif g > 0 and v < gear_top[g - 1] * 0.62:
		g -= 1
		events.append("downshift")
	gear_idx = g
	gear = g + 1
	r = v / gear_top[g]

	var drive := 0.0
	if shift_t <= 0.0 and r < 1.0:
		drive = gas * P.accel * _tq(r) * pow(gear_top[0] / gear_top[g], 0.75)
	var wet_grip := 1.0 - 0.14 * wetness
	var brake_a: float = brake * P.brake * wet_grip * (0.5 if pitch > 0.05 else 1.0)

	# ---------------- Ön kaldırma ----------------
	var lift: float = input.get("lift", 0.0)
	var h: float = P.cgH
	var b: float = P.cgB * (1.0 - 0.12 * lift)
	var thb := atan(b / h)
	var c := cos(pitch)
	var sn := sin(pitch)
	var hT := b * sn + h * c
	var bT := b * c - h * sn
	var a_eq := (G * bT) / hT if hT > 0.05 else 0.0
	var pop := 4.2 * lift * maxf(0.0, 1.0 - pitch / 0.35) if gas > 0.3 else 0.0
	var a_pitch := drive
	if assist and (lift > 0.1 or pitch > 0.0):
		var hold := (thb - 0.2) * (0.55 + 0.45 * lift) if lift > 0.1 else 0.0
		a_pitch = maxf(0.0, minf(drive, a_eq + 16.0 * (hold - pitch) - 5.0 * pitch_vel))
	elif lift < 0.1 and pitch <= 0.0:
		a_pitch = minf(drive, 0.9 * a_eq)
	drive = a_pitch
	var inertia := (b * b + h * h) * 1.15
	var alpha := (a_pitch * hT + pop - G * bT - brake_a * 0.6 * hT) / inertia
	if pitch <= 0.0 and alpha < 0.0:
		alpha = 0.0
	pitch_vel += alpha * dt
	pitch_vel *= 1.0 - minf(1.0, 1.2 * dt)
	pitch += pitch_vel * dt
	if pitch <= 0.0:
		if pitch_vel < -1.4:
			events.append("land")
		pitch = 0.0
		pitch_vel = maxf(0.0, pitch_vel)
	th_b = thb
	if pitch > thb + 0.1 and not quad:
		_crash("loop")
		return
	var air := pitch > 0.06
	if air:
		wheelie_time += dt
		wheelie_dist += speed * dt
	elif wheelie_time > 0.0:
		if wheelie_time > 0.4:
			events.append({"wheelie": wheelie_time, "dist": wheelie_dist})
		wheelie_time = 0.0
		wheelie_dist = 0.0

	var engine_brake := 0.5 + 1.4 * minf(1.0, r) if (gas < 0.05 and v > 1.0) else 0.0
	var rough_r := rough * ((0.25 + 0.001 * v * v) if (quad or offroad) else (0.8 + 0.006 * v * v))
	var drift_drag := drift * (3.0 + 0.06 * v + 4.5 * absf(slip)) + scrub * (1.2 + 0.09 * v)
	var exit_boost := 2.4 if (drift_boost > 0.0 and gas > 0.4) else 0.0
	if drift_boost > 0.0:
		drift_boost = maxf(0.0, drift_boost - dt)
	var resist := drag * v * v + (0.25 if v > 0.1 else 0.0) + engine_brake + rough_r + drift_drag
	accel = drive + exit_boost - resist - brake_a - G * grade
	speed = maxf(0.0, v + accel * dt)
	if speed < 0.05 and gas < 0.05:
		speed = 0.0

	var idle: float = P.idle
	var red: float = P.redline
	var rpm_t: float = idle + (red - idle) * minf(1.02, r + drift * gas * 0.14)
	if g == 0 and r < 0.35:
		rpm_t = maxf(rpm_t, idle + gas * (red - idle) * 0.42)
	if r >= 1.0 and gas > 0.2:
		rpm_t = red * (0.97 + 0.03 * randf())
	rpm += (rpm_t - rpm) * minf(1.0, 12.0 * dt)
	throttle += (gas - throttle) * minf(1.0, 8.0 * dt)

	# ---------------- Yatış, dönüş, kayma ----------------
	var vs := speed
	var wet := wetness
	var st: float = input.steer
	var want_drift: bool = input.get("drift", 0.0) > 0.5 and vs > (5.5 - 1.2 * wet) and not air and (absf(st) > 0.08 or drift > 0.25)
	var prev_drift := drift
	drift += ((1.0 if want_drift else 0.0) - drift) * minf(1.0, (7.0 if want_drift else 6.0) * dt)
	if want_drift:
		drift_hold += dt
	else:
		if prev_drift > 0.4 and drift_hold > 0.35 and gas > 0.4 and vs > 8.0:
			drift_boost = 0.28
			events.append("driftExit")
			if drift_hold >= 0.45:
				events.append({"drift": drift_hold, "speed": vs})
		drift_hold = 0.0

	if quad:
		_quad_turn(dt, input, vs, air)
		_move(dt)
		_visuals(dt, input)
		return
	var lean_auth := _smooth(1.5, 9.0, vs)
	var drift_lean := 1.0 + 0.14 * drift
	grip_lean = (1.0 - 0.16 * wet) * (1.0 - rough * (0.04 if offroad else 0.22))
	var target := st * max_lean * grip_lean * lean_auth * drift_lean
	if air:
		target *= 0.35
	var w: float = P.agility * (1.0 + 0.35 * drift) * (1.0 - 0.25 * _smooth(30.0, 80.0, vs))
	var lean_acc := w * w * (target - lean) - 2.0 * 0.92 * w * lean_vel
	lean_vel += lean_acc * dt
	lean += lean_vel * dt

	var v1 := maxf(vs, 0.5)
	var yaw_lean := (G * tan(lean)) / v1
	var yaw_kin := (vs * tan(st * steer_max)) / wheelbase
	var yr := lerpf(yaw_kin, yaw_lean, _smooth(2.0, 7.0, vs))
	if drift > 0.01:
		var kick := st * 0.95 * drift * _smooth(5.0, 16.0, vs)
		yr = yr * (1.0 + 0.52 * drift) + kick
	if air:
		yr *= 0.4
	var cap := 2.4 + 1.05 * drift
	yr = clampf(yr, -cap, cap)
	yaw_rate = yr
	yaw += yr * dt

	var slip_t := 0.0
	if drift > 0.02:
		slip_t = signf(yr if yr != 0.0 else st) * (0.20 + 0.24 * minf(1.0, absf(st))) * (1.0 + 0.18 * wet) * drift * _smooth(5.0, 14.0, vs)
	slip += (slip_t - slip) * minf(1.0, (8.0 if drift > 0.05 else 7.5) * dt)

	var d_high := atan((yr * wheelbase) / v1) - lean_vel * 0.05 - slip * 0.6
	var d_low := st * steer_max
	var d_vis := lerpf(d_low, d_high, _smooth(1.0, 6.0, vs))
	steer += (clampf(d_vis, -steer_max, steer_max) - steer) * minf(1.0, 12.0 * dt)

	var susp_t := clampf(accel * 0.0035, -0.05, 0.03)
	susp += (susp_t - susp) * minf(1.0, 6.0 * dt)

	_move(dt)
	_visuals(dt, input)


func _quad_turn(dt: float, input: Dictionary, vs: float, air: bool) -> void:
	var P := phys
	var wet := wetness
	var st: float = input.steer
	var steer_mul := 1.0 + 0.42 * drift
	var kv := vs / (8.0 + 6.0 * drift)
	var d_eff := (st * steer_max * steer_mul) / (1.0 + kv * kv)
	var want := (vs * tan(d_eff)) / wheelbase
	if drift > 0.01:
		want += st * 0.85 * drift * _smooth(5.0, 16.0, vs)
	var grip: float = P.get("grip", 0.78) * (1.0 - 0.18 * wet) * (1.0 - rough * (0.05 if (offroad or (quad and not car)) else 0.2)) * (1.0 + 0.06 * minf(1.0, input.brake))
	var lat_max := (grip + 0.55 * drift) * G
	var target := want
	var excess := 0.0
	if vs > 0.5:
		var cap := lat_max / vs
		if absf(want) > cap:
			excess = minf(1.0, (absf(want) - cap) / cap)
		target = clampf(want, -cap, cap)
	scrub += ((0.0 if drift > 0.3 else excess) - scrub) * minf(1.0, 8.0 * dt)
	if air:
		target *= 0.4
	var resp: float = P.get("yawResp", 9.0) * (1.0 + 0.8 * drift) * (1.0 + 0.6 * _smooth(4.0, 0.0, vs))
	yaw_rate += (target - yaw_rate) * minf(1.0, resp * dt)
	yaw += yaw_rate * dt
	var slip_scale := 1.25 if car else 1.05
	var slip_t := 0.0
	if drift > 0.02:
		slip_t = signf(yaw_rate if yaw_rate != 0.0 else st) * (0.24 + 0.28 * minf(1.0, absf(st))) * slip_scale * drift * _smooth(5.0, 14.0, vs)
	slip += (slip_t - slip) * minf(1.0, (8.0 if drift > 0.05 else 7.0) * dt)
	var lat := (vs * yaw_rate) / G
	lat_g += (lat - lat_g) * minf(1.0, 6.0 * dt)
	var roll_k: float = P.get("roll", 0.08)
	var rw := 7.0 if car else 10.0
	var rz := 0.45 if car else 0.7
	var roll_acc := rw * rw * (-lat_g * roll_k - roll) - 2.0 * rz * rw * roll_vel
	roll_vel += roll_acc * dt
	roll += roll_vel * dt
	lean = roll
	lean_vel = 0.0
	var d_vis := st * steer_max - slip * 0.55
	steer += (clampf(d_vis, -steer_max, steer_max) - steer) * minf(1.0, 12.0 * dt)
	var sk := 0.0045 if car else 0.003
	var susp_t := clampf(accel * sk, -0.055 if car else -0.04, 0.03)
	susp += (susp_t - susp) * minf(1.0, (5.0 if car else 6.0) * dt)


func _reverse_step(dt: float, input: Dictionary) -> void:
	var vmax := 4.5 if quad else 2.0
	var push: float = input.brake * (3.2 if quad else 1.6)
	var a: float = (push if speed < vmax else 0.0) - input.gas * phys.brake * 0.6 - (0.8 if speed > 0.05 else 0.0)
	if speed > 0.05 or input.brake > 0.5:
		a += G * grade
	accel = -a
	speed = clampf(speed + a * dt, 0.0, vmax * 1.6)
	if input.gas > 0.2 and speed < 0.15:
		reverse = false
		speed = 0.0
		rev_hold = 0.0
	if speed < 0.05 and input.brake < 0.1:
		speed = 0.0
	var s: float = input.steer * steer_max
	yaw_rate = (-speed * tan(s)) / wheelbase
	yaw += yaw_rate * dt
	steer += (s - steer) * minf(1.0, 12.0 * dt)
	lean -= lean * minf(1.0, 6.0 * dt)
	roll = lean
	roll_vel = 0.0
	lean_vel = 0.0
	lat_g = 0.0
	scrub = 0.0
	pitch = maxf(0.0, pitch - dt)
	pitch_vel = 0.0
	gear_idx = 0
	gear = 1
	var rpm_t: float = phys.idle * (1.1 + input.brake * (0.9 if quad else 0.1))
	rpm += (rpm_t - rpm) * minf(1.0, 8.0 * dt)
	throttle += ((input.brake * 0.4 if quad else 0.0) - throttle) * minf(1.0, 8.0 * dt)
	_move(dt)
	_visuals(dt, input)


func _move(dt: float) -> void:
	var v := speed * dir()
	object.rotation.y = yaw + slip
	object.position.x += -sin(yaw) * v * dt
	object.position.z += -cos(yaw) * v * dt


func _visuals(dt: float, input: Dictionary) -> void:
	var stop := 0.0 if quad else (1.0 if reverse else maxf(0.0, 1.0 - speed / 2.5))
	lean_node.rotation.z = lean * (1.0 - stop) + 5.0 * DEG * stop
	pitch_node.rotation.x = pitch
	model.rotation.x = 0.0 if pitch > 0.02 else susp
	var sv := speed * dir()
	var spin_r := sv / r_r + (throttle * 4.0 if pitch > 0.02 else 0.0)
	for wf in wheels_f:
		wf.rotate_object_local(Vector3.RIGHT, -(sv / r_f) * dt)
	wheel_r.rotate_object_local(Vector3.RIGHT, -spin_r * dt)
	steer_node.quaternion = steer_q0 * Quaternion(Vector3.UP, steer)
	if quad:
		for k in knuckles:
			k.rotation.y = steer * 0.9

	var s := steer / steer_max
	var l := clampf(lat_g * 1.3, -1.0, 1.0) if quad else lean / max_lean
	var foot_t := 0.0 if quad else (1.0 if (reverse or speed < 0.8) else 0.0)
	foot_down += (foot_t - foot_down) * minf(1.0, 5.0 * dt)
	var ride := 1.0 - foot_down
	if anim_tree:
		_w("Steer_L", maxf(0.0, s) * (1.0 - absf(l)))
		_w("Steer_R", maxf(0.0, -s) * (1.0 - absf(l)))
		_w("Lean_L", maxf(0.0, l) * ride)
		_w("Lean_R", maxf(0.0, -l) * ride)
		var wh := minf(1.0, pitch / 0.35)
		_w("Tuck", throttle * minf(1.0, speed / 25.0) * ride * (1.0 - wh))
		_w("FootDown_L", foot_down)
		_w("Wheelie", wh)
		anim_tree.advance(dt * (0.6 + minf(1.0, speed / 30.0)))


## Dış çarpma (bina, araç): motor yere yatar, kayarak durur.
func crash(reason: String) -> void:
	if crashed > 0.0:
		return
	_crash(reason)
	speed *= 0.35
	yaw_rate = 0.0


func _crash(reason: String) -> void:
	crashed = 1e-3
	reverse = false
	crash_reason = reason
	events.append("crash")


func _crash_step(dt: float) -> void:
	crashed += dt
	speed *= exp(-2.2 * dt)
	if crash_reason == "loop":
		pitch_vel += 6.0 * dt
		pitch = minf(1.75, pitch + pitch_vel * dt)
	if not car:
		lean += ((1.0 if lean >= 0.0 else -1.0) * 80.0 * DEG - lean) * minf(1.0, 4.0 * dt)
	_move(dt)
	lean_node.rotation.z = lean
	pitch_node.rotation.x = pitch
	if anim_tree:
		anim_tree.advance(0.0)


## Bariyer/duvar teması: duvara dik hız kaybolur, motor duvar boyunca kayar.
func hit_wall(tx: float, tz: float) -> void:
	var track_yaw := atan2(-tx, -tz)
	var d := wrapf(track_yaw - yaw, -PI, PI)
	if absf(d) > PI / 2.0:
		d -= signf(d) * PI
	var impact := absf(sin(d))
	speed *= maxf(0.3, 1.0 - impact * 1.4)
	yaw += d * 0.85
	yaw_rate *= 0.3
	lean_vel *= 0.4
	drift *= 0.3
	slip *= 0.3
	events.append("hit")
