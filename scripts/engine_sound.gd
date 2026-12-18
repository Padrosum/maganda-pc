# Motor sesi sentezlenir (dosya yok), web/src/audio.js'in karşılığı. Her motor
# tipinin ateşleme düzeni bir çevrim (iki devir, 720°) dalgasına darbe olarak
# yazılır; dalga devirle orantılı hızda okunur, gaza göre açılan alçak geçiren
# süzgeçten geçer. Rüzgâr: bant geçiren süzülmüş gürültü, hızın karesiyle.
class_name EngineSound
extends AudioStreamPlayer

const FIRING := {
	"vtwin": [0, 315], "single": [0], "scooter": [0], "twin": [0, 180],
	"i4": [0, 180, 360, 540], "v4": [0, 90, 290, 380],
}
const LEN := 2048
const RATE := 44100.0

var type := ""
var table := PackedFloat32Array()
var phase := 0.0
var pb: AudioStreamGeneratorPlayback
# hedefler ve yumuşatılmış değerler
var cps_t := 20.0
var cps := 20.0
var cut_t := 800.0
var cut := 800.0
var gain_t := 0.0
var gain := 0.0
var wind_t := 0.0
var wind := 0.0
var windf_t := 300.0
var windf := 300.0
var thump_amp := 0.0
var thump_lp := 0.0
var thump_k := 0.02
var thump_decay := 0.999
var master := 0.9
# süzgeç durumları (RBJ biquad)
var _lp := [0.0, 0.0, 0.0, 0.0]
var _bp := [0.0, 0.0, 0.0, 0.0]


func _ready() -> void:
	var gen := AudioStreamGenerator.new()
	gen.mix_rate = RATE
	gen.buffer_length = 0.1
	stream = gen
	volume_db = -2.0
	play()
	pb = get_stream_playback()
	if type == "":
		set_engine("vtwin")


func set_engine(t: String) -> void:
	if t == type:
		return
	type = t
	var pulses: Array = FIRING.get(t, FIRING.vtwin)
	var width := 0.0042 if t == "scooter" else (0.0025 if t == "vtwin" or t == "single" else (0.0018 if t == "twin" else 0.0009))
	table.resize(LEN)
	for i in LEN:
		var ph := float(i) / LEN
		var v := -0.25
		for k in pulses.size():
			var x: float = ph - pulses[k] / 720.0
			x -= roundf(x)
			v += exp(-(x * x) / width) * (0.8 if k % 2 else 0.95)
		table[i] = v + (randf() - 0.5) * 0.06


## rpm: devir, load: 0..1 gaz, speed: m/s
func update_engine(rpm: float, load: float, spd: float) -> void:
	cps_t = (rpm / 60.0 / 2.0) * (1.45 if type == "scooter" else 1.0)
	var bright := 0.15 if type == "vtwin" else (0.22 if type == "scooter" else 0.32)
	cut_t = 420.0 + load * 1500.0 + rpm * bright
	gain_t = 0.13 + load * 0.13
	var w := minf(1.0, spd / 75.0)
	wind_t = w * w * 0.35
	windf_t = 300.0 + w * 1400.0


func shift() -> void:
	gain = 0.06


func thump(strength := 0.5) -> void:
	thump_amp = maxf(thump_amp, 0.5 * strength)
	var fc := 180.0 + strength * 300.0
	thump_k = 1.0 - exp(-TAU * fc / RATE)
	thump_decay = exp(-1.0 / ((0.25 + strength * 0.4) * RATE / 6.0))


func mute(on: bool) -> void:
	master = 0.0 if on else 0.9


static func _coef_lp(fc: float, q: float) -> Array:
	var w0 := TAU * clampf(fc, 30.0, 18000.0) / RATE
	var al := sin(w0) / (2.0 * q)
	var cw := cos(w0)
	var a0 := 1.0 + al
	return [((1.0 - cw) / 2.0) / a0, (1.0 - cw) / a0, ((1.0 - cw) / 2.0) / a0, (-2.0 * cw) / a0, (1.0 - al) / a0]


static func _coef_bp(fc: float, q: float) -> Array:
	var w0 := TAU * clampf(fc, 30.0, 18000.0) / RATE
	var al := sin(w0) / (2.0 * q)
	var cw := cos(w0)
	var a0 := 1.0 + al
	return [al / a0, 0.0, -al / a0, (-2.0 * cw) / a0, (1.0 - al) / a0]


func _process(dt: float) -> void:
	if pb == null:
		return
	var n := pb.get_frames_available()
	if n <= 0:
		return
	# blok başına yumuşatma (setTargetAtTime yaklaşımı)
	cps += (cps_t - cps) * minf(1.0, dt / 0.04)
	cut += (cut_t - cut) * minf(1.0, dt / 0.06)
	gain += (gain_t - gain) * minf(1.0, dt / 0.08)
	wind += (wind_t - wind) * minf(1.0, dt / 0.2)
	windf += (windf_t - windf) * minf(1.0, dt / 0.2)
	var lc := _coef_lp(cut, 2.5)
	var bc := _coef_bp(windf, 0.6)
	var inc := cps * LEN / RATE
	var buf := PackedVector2Array()
	buf.resize(n)
	var l0: float = _lp[0]
	var l1: float = _lp[1]
	var l2: float = _lp[2]
	var l3: float = _lp[3]
	var b0: float = _bp[0]
	var b1: float = _bp[1]
	var b2: float = _bp[2]
	var b3: float = _bp[3]
	var c0: float = lc[0]
	var c1: float = lc[1]
	var c2: float = lc[2]
	var c3: float = lc[3]
	var c4: float = lc[4]
	var k0: float = bc[0]
	var k2: float = bc[2]
	var k3: float = bc[3]
	var k4: float = bc[4]
	var ph := phase
	var g := gain * master
	var wg := wind * master
	for i in n:
		var ip := int(ph)
		var fr := ph - ip
		var x: float = table[ip & 2047] * (1.0 - fr) + table[(ip + 1) & 2047] * fr
		ph += inc
		if ph >= LEN:
			ph -= LEN
		# alçak geçiren (Direct Form I)
		var y: float = c0 * x + c1 * l0 + c2 * l1 - c3 * l2 - c4 * l3
		l1 = l0
		l0 = x
		l3 = l2
		l2 = y
		# rüzgâr
		var nz := randf() * 2.0 - 1.0
		var wy: float = k0 * nz + k2 * b1 - k3 * b2 - k4 * b3
		b1 = b0
		b0 = nz
		b3 = b2
		b2 = wy
		# darbe (yere inme, bordür, çarpma)
		var th := 0.0
		if thump_amp > 0.001:
			thump_lp += ((randf() * 2.0 - 1.0) - thump_lp) * thump_k
			th = thump_lp * thump_amp * 3.0
			thump_amp *= thump_decay
		var s := y * g + wy * wg + th * master
		buf[i] = Vector2(s, s)
	phase = ph
	_lp = [l0, l1, l2, l3]
	_bp = [b0, b1, b2, b3]
	pb.push_buffer(buf)
