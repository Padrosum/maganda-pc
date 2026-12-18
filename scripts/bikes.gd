# Motor kataloğu: web/src/bikes.js'ten üretildi (adlar yayın için sansürlü).
class_name Bikes
extends RefCounted

const LIST := [
	{"id": "zx6r", "name": "Z*-6R", "kind": "Supersport", "color": "#62b51f", "cc": 636, "hp": 130, "kg": 196, "phys": {"top": 72, "accel": 9.0, "brake": 13, "agility": 7.4, "maxLean": 50, "cgB": 0.66, "cgH": 0.62, "redline": 16000, "idle": 1300, "engine": "i4"}},
	{"id": "zx4rr", "name": "Z*-4RR", "kind": "Supersport", "color": "#7fd13b", "cc": 399, "hp": 77, "kg": 189, "phys": {"top": 61, "accel": 7.6, "brake": 12.5, "agility": 8.0, "maxLean": 50, "cgB": 0.65, "cgH": 0.6, "redline": 16000, "idle": 1500, "engine": "i4"}},
	{"id": "mt25", "name": "M*-25", "kind": "Naked", "color": "#3d63e6", "cc": 249, "hp": 35, "kg": 169, "phys": {"top": 46, "accel": 5.0, "brake": 11.5, "agility": 8.6, "maxLean": 45, "cgB": 0.64, "cgH": 0.62, "redline": 13000, "idle": 1400, "engine": "twin"}},
	{"id": "mt07", "name": "M*-07", "kind": "Naked", "color": "#00c4d4", "cc": 689, "hp": 73, "kg": 184, "code": true, "price": 450, "phys": {"top": 61, "accel": 8.8, "brake": 12.5, "agility": 8.2, "maxLean": 47, "cgB": 0.65, "cgH": 0.63, "redline": 10500, "idle": 1250, "engine": "twin"}},
	{"id": "panigale", "name": "Pan*gale V4", "kind": "Superbike", "color": "#e2243c", "cc": 1103, "hp": 215, "kg": 191, "phys": {"top": 83, "accel": 10.8, "brake": 14, "agility": 7.2, "maxLean": 52, "cgB": 0.68, "cgH": 0.63, "redline": 15500, "idle": 1400, "engine": "v4"}},
	{"id": "r1", "name": "Y*F-R1M", "kind": "Superbike", "color": "#1246d6", "cc": 998, "hp": 200, "kg": 201, "code": true, "price": 900, "phys": {"top": 84, "accel": 10.7, "brake": 14.0, "agility": 7.4, "maxLean": 52, "cgB": 0.67, "cgH": 0.63, "redline": 14500, "idle": 1300, "engine": "v4"}},
	{"id": "s1000rr", "name": "S 1000 R*", "kind": "Superbike", "color": "#d81b2a", "cc": 999, "hp": 210, "kg": 197, "code": true, "price": 1100, "phys": {"top": 85, "accel": 11.0, "brake": 14.2, "agility": 7.5, "maxLean": 52, "cgB": 0.67, "cgH": 0.63, "redline": 14600, "idle": 1300, "engine": "i4"}},
	{"id": "h2r", "name": "N*nja H2R", "kind": "Pist Hyperbike", "color": "#4ae024", "cc": 998, "hp": 310, "kg": 216, "code": true, "price": 1800, "phys": {"top": 96, "accel": 11.8, "brake": 14.5, "agility": 6.8, "maxLean": 51, "cgB": 0.7, "cgH": 0.63, "redline": 14500, "idle": 1300, "engine": "i4"}},
	{"id": "hayabusa", "name": "Hay*busa", "kind": "Hyperbike", "color": "#d8d4cc", "cc": 1340, "hp": 187, "kg": 264, "phys": {"top": 83, "accel": 10.2, "brake": 13, "agility": 5.6, "maxLean": 46, "cgB": 0.76, "cgH": 0.6, "redline": 11000, "idle": 1100, "engine": "i4"}},
	{"id": "cross", "name": "CR* 450", "kind": "Cross (Arazi)", "color": "#e0241c", "cc": 449, "hp": 58, "kg": 112, "offroad": true, "phys": {"top": 44, "accel": 8.6, "brake": 11.5, "agility": 8.8, "maxLean": 46, "cgB": 0.6, "cgH": 0.68, "redline": 11500, "idle": 1600, "engine": "single"}},
	{"id": "bluebird", "name": "Bl*ebird 50", "kind": "Retro Scooter", "color": "#58b4e6", "cc": 50, "hp": 5, "kg": 92, "scooter": true, "phys": {"top": 24, "accel": 4.4, "brake": 9.5, "agility": 8.4, "maxLean": 36, "cgB": 0.68, "cgH": 0.56, "redline": 8200, "idle": 1700, "engine": "scooter"}},
	{"id": "xmax", "name": "X-M*x 250", "kind": "Maxi Scooter", "color": "#4a78c8", "cc": 249, "hp": 23, "kg": 181, "scooter": true, "phys": {"top": 40, "accel": 6.0, "brake": 11.0, "agility": 7.4, "maxLean": 40, "cgB": 0.72, "cgH": 0.57, "redline": 8800, "idle": 1500, "engine": "scooter"}},
	{"id": "chopper", "name": "Chopper", "kind": "Cruiser", "color": "#d2452e", "cc": 1450, "hp": 70, "kg": 290, "phys": {"top": 47, "accel": 6.2, "brake": 10, "agility": 4.6, "maxLean": 34, "cgB": 0.8, "cgH": 0.6, "redline": 5600, "idle": 850, "engine": "vtwin"}},
	{"id": "atv", "name": "ATV 450", "kind": "Arazi (ATV)", "color": "#d99a0b", "cc": 449, "hp": 42, "kg": 175, "quad": true, "phys": {"top": 30, "accel": 7.4, "brake": 10.5, "agility": 6, "maxLean": 36, "cgB": 0.56, "cgH": 0.64, "redline": 10500, "idle": 1500, "engine": "single", "grip": 0.85, "yawResp": 11, "roll": 0.07}},
	{"id": "gs1200", "name": "GS 1200", "kind": "Macera (Adventure)", "color": "#1d4fa0", "cc": 1254, "hp": 136, "kg": 249, "code": true, "price": 850, "phys": {"top": 63, "accel": 7.8, "brake": 12, "agility": 6.0, "maxLean": 44, "cgB": 0.74, "cgH": 0.66, "redline": 9000, "idle": 1000, "engine": "twin"}},
	{"id": "impala", "name": "İmpala '67", "kind": "Klasik (1967)", "color": "#a8b2c2", "cc": 5700, "hp": 250, "kg": 1650, "quad": true, "car": true, "code": true, "price": 1500, "phys": {"top": 50, "accel": 5.6, "brake": 9, "agility": 5, "maxLean": 30, "cgB": 1.5, "cgH": 0.55, "redline": 5200, "idle": 650, "engine": "vtwin", "grip": 0.74, "yawResp": 4.8, "roll": 0.13}},
	{"id": "cabrio", "name": "Cabrio", "kind": "Üstü açık", "color": "#c41a1a", "cc": 3000, "hp": 340, "kg": 1500, "quad": true, "car": true, "code": true, "price": 2200, "phys": {"top": 68, "accel": 8.4, "brake": 11, "agility": 6, "maxLean": 30, "cgB": 1.25, "cgH": 0.5, "redline": 7000, "idle": 800, "engine": "i4", "grip": 0.98, "yawResp": 7.5, "roll": 0.06}},
]


static func by_id(id: String) -> Dictionary:
	for b in LIST:
		if b.id == id:
			return b
	return LIST[0]


## Garajdaki çubuklar için 0..1 puanlar
static func ratings(b: Dictionary) -> Array:
	var p: Dictionary = b.phys
	var q: bool = b.get("quad", false)
	var c := func(x: float) -> float: return clampf(x, 0.08, 1.0)
	var viraj: float
	if q:
		viraj = c.call((p.get("grip", 0.78) - 0.55) / 0.5 + (p.get("yawResp", 9.0) - 4.0) / 20.0)
	else:
		viraj = c.call(((p.maxLean - 30.0) / 22.0) * 0.55 + ((p.agility - 4.0) / 4.8) * 0.45)
	return [
		["Hız", c.call(p.top / 94.0)],
		["İvme", c.call((p.accel - 3.5) / 8.3)],
		["Viraj", viraj],
		["Ön kaldırma", 0.08 if q else c.call((p.accel * p.cgH) / (9.81 * p.cgB) - 0.15)],
	]
