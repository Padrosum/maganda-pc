# Gösterge ve garaj arayüzü: web sürümünün renkleri (tebeşir, sodyum sarısı,
# kırmızı bölge) ve Barlow Condensed yazı tipi. Kadran _draw ile çizilir.
class_name Hud
extends Control

const CHALK := Color("#eef0f6")
const DUSK := Color("#b9b6ad")
const SODIUM := Color("#ffd400")
const REDLINE := Color("#ff4d5e")
const GLASS := Color(0.055, 0.055, 0.063, 0.78)
const LINE := Color(0.933, 0.941, 0.965, 0.22)

var f_med: FontFile = load("res://fonts/BarlowCondensed-Medium.ttf")
var f_bold: FontFile = load("res://fonts/BarlowCondensed-SemiBold.ttf")

var mode := "garage"
var kmh := 0
var gear := 1
var rpm01 := 0.0
var red01 := 0.9
var reverse := false
var drift := 0.0
var wheelie := 0.0
var bike: Dictionary = {}
var index := 0
var total := 1
var toast_text := ""
var toast_sub := ""
var toast_t := 0.0
var fps := 0
var quality := ""


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func toast(title: String, sub := "") -> void:
	toast_text = title
	toast_sub = sub
	toast_t = 2.6


func _process(dt: float) -> void:
	if toast_t > 0.0:
		toast_t -= dt
	queue_redraw()


func _text(font: Font, pos: Vector2, s: String, size: int, col: Color, align := HORIZONTAL_ALIGNMENT_LEFT, width := -1.0) -> void:
	draw_string(font, pos, s, align, width, size, col)


func _panel(r: Rect2) -> void:
	draw_rect(r, GLASS)
	draw_rect(r, LINE, false, 1.0)


func _draw() -> void:
	var vs := get_viewport_rect().size
	if mode == "ride":
		_draw_ride(vs)
	elif mode == "garage":
		_draw_garage(vs)
	elif mode == "pause":
		_draw_ride(vs)
		draw_rect(Rect2(Vector2.ZERO, vs), Color(0, 0, 0, 0.45))
		_text(f_bold, Vector2(0, vs.y * 0.42), "DURAKLATILDI", 72, CHALK, HORIZONTAL_ALIGNMENT_CENTER, vs.x)
		_text(f_med, Vector2(0, vs.y * 0.42 + 52), "Esc devam · G garaj · Q çıkış", 28, DUSK, HORIZONTAL_ALIGNMENT_CENTER, vs.x)
	if toast_t > 0.0:
		var a := clampf(toast_t / 0.3, 0.0, 1.0)
		var w := 520.0
		var r := Rect2(vs.x / 2 - w / 2, 28, w, 74 if toast_sub != "" else 50)
		draw_rect(r, Color(GLASS, GLASS.a * a))
		draw_rect(Rect2(r.position, Vector2(4, r.size.y)), Color(SODIUM, a))
		_text(f_bold, r.position + Vector2(0, 36), toast_text, 30, Color(CHALK, a), HORIZONTAL_ALIGNMENT_CENTER, w)
		if toast_sub != "":
			_text(f_med, r.position + Vector2(0, 62), toast_sub, 20, Color(DUSK, a), HORIZONTAL_ALIGNMENT_CENTER, w)


func _draw_ride(vs: Vector2) -> void:
	# sol üst: marka ve tuşlar
	_text(f_bold, Vector2(24, 40), "MAGANDA MOTORİÇE", 26, CHALK)
	_text(f_med, Vector2(24, 64), bike.get("name", ""), 20, SODIUM)
	draw_rect(Rect2(14, vs.y - 48, 760, 34), Color(GLASS, 0.55))
	_text(f_med, Vector2(24, vs.y - 24), "W/↑ gaz · S/↓ fren · A D dön · Boşluk ön kaldır · Shift kaydır · R yerine koy · Esc menü", 18, Color(DUSK, 0.8))
	_text(f_med, Vector2(vs.x - 240, 30), "F2 grafik: %s · %d fps" % [quality, fps], 16, Color(DUSK, 0.7), HORIZONTAL_ALIGNMENT_RIGHT, 216)
	# sağ alt: kadran
	var c := Vector2(vs.x - 190, vs.y - 150)
	var R := 120.0
	var a0 := PI * 0.75
	var a1 := PI * 2.25
	draw_circle(c, R + 18, GLASS)
	draw_arc(c, R, a0, a1, 64, LINE, 10.0, true)
	var ar := a0 + (a1 - a0) * red01
	draw_arc(c, R, ar, a1, 24, Color(REDLINE, 0.55), 10.0, true)
	var av := a0 + (a1 - a0) * clampf(rpm01, 0.0, 1.0)
	draw_arc(c, R, a0, av, 64, REDLINE if rpm01 > red01 else SODIUM, 10.0, true)
	for i in 11:
		var t := float(i) / 10.0
		var ang := a0 + (a1 - a0) * t
		var d := Vector2(cos(ang), sin(ang))
		draw_line(c + d * (R - 18), c + d * (R - 8), CHALK if t < red01 else REDLINE, 2.0, true)
	_text(f_bold, c + Vector2(-R, 22), str(kmh), 84, CHALK, HORIZONTAL_ALIGNMENT_CENTER, R * 2)
	_text(f_med, c + Vector2(-R, 52), "km/s", 22, DUSK, HORIZONTAL_ALIGNMENT_CENTER, R * 2)
	var gtxt := "R" if reverse else str(gear)
	var gr := Rect2(c + Vector2(-22, -96), Vector2(44, 44))
	draw_rect(gr, Color(0, 0, 0, 0.35))
	draw_rect(gr, SODIUM if not reverse else REDLINE, false, 2.0)
	_text(f_bold, gr.position + Vector2(0, 36), gtxt, 34, CHALK, HORIZONTAL_ALIGNMENT_CENTER, 44)
	if drift > 0.3:
		_text(f_bold, c + Vector2(-R - 160, -R + 10), "KAYMA", 34, Color(SODIUM, clampf(drift, 0, 1)))
	if wheelie > 0.4:
		_text(f_bold, c + Vector2(-R - 160, -R + 46), "ÖN KALDIRMA %.1f sn" % wheelie, 28, Color(CHALK, 0.9))


func _draw_garage(vs: Vector2) -> void:
	_text(f_bold, Vector2(48, 92), "MAGANDA", 88, CHALK)
	_text(f_bold, Vector2(48, 168), "MOTORİÇE", 88, SODIUM)
	_text(f_med, Vector2(52, 204), "Padrosia · Altay · PC sürümü", 24, DUSK)
	if bike.is_empty():
		return
	var r := Rect2(48, vs.y - 420, 440, 330)
	_panel(r)
	draw_rect(Rect2(r.position, Vector2(6, r.size.y)), Color(bike.get("color", "#ffd400")))
	_text(f_med, r.position + Vector2(28, 40), "%d / %d · %s" % [index + 1, total, bike.kind], 22, DUSK)
	_text(f_bold, r.position + Vector2(28, 96), bike.name, 56, CHALK)
	_text(f_med, r.position + Vector2(28, 132), "%d cc · %d bg · %d kg" % [bike.cc, bike.hp, bike.kg], 24, CHALK)
	var y := 176.0
	for pair in Bikes.ratings(bike):
		_text(f_med, r.position + Vector2(28, y), pair[0], 20, DUSK)
		var bar := Rect2(r.position + Vector2(150, y - 14), Vector2(250, 10))
		draw_rect(bar, Color(1, 1, 1, 0.1))
		draw_rect(Rect2(bar.position, Vector2(bar.size.x * pair[1], bar.size.y)), SODIUM)
		y += 36.0
	draw_rect(Rect2(36, vs.y - 80, 720, 46), GLASS)
	_text(f_med, Vector2(48, vs.y - 48), "← → motor seç   ·   Enter sür   ·   F2 grafik: %s   ·   F11 tam ekran   ·   Q çıkış" % quality, 24, CHALK)
