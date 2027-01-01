extends Node2D

@onready var ship: CharacterBody2D = $Ship
@onready var rig: Camera2D = $Rig
@onready var ui: Node2D = $HUD/Readout
@onready var sky: ShaderMaterial = $Backdrop/Sky.material

var config: Dictionary
var teal: Color
var red: Color
var zones: Array[Area2D] = []
var collected := 0
var hull: int
var elapsed := 0.0
var pulse := 0.0
var hit := 0.0
var heading := 1
var tilt := 0.0
var distance := 0.0
var wake: Array[Vector2] = []
var sprite: Sprite2D

func _ready():
    config = JSON.parse_string(FileAccess.get_file_as_string("res://flight.json"))
    hull = config.hull
    teal = Color(config.signal)
    red = Color(config.danger)
    for key in ["zenith", "horizon"]:
        sky.set_shader_parameter(key, Color(config[key]))
    for point in config.relays:
        place(point, false)
    for point in config.mines:
        place(point, true)
    $Relay.stream = load("res://relay.wav")
    $Impact.stream = load("res://impact.wav")
    if ResourceLoader.exists("res://ship.png"):
        sprite = Sprite2D.new()
        sprite.texture = load("res://ship.png")
        sprite.hframes = config.frames
        sprite.scale = Vector2.ONE * 60 * sprite.hframes / sprite.texture.get_width()
        ship.add_child(sprite)
    ui.draw.connect(hud)

func place(point: Array, mine: bool):
    var zone := Area2D.new()
    zone.position = Vector2(point[0], point[1])
    var shape := CircleShape2D.new()
    shape.radius = 23 if mine else 21
    var collider := CollisionShape2D.new()
    collider.shape = shape
    zone.add_child(collider)
    zone.set_meta("mine", mine)
    zone.body_entered.connect(contact.bind(zone, mine))
    add_child(zone)
    zones.append(zone)
    distance = maxf(distance, zone.position.x)

func done() -> bool:
    return hull <= 0 or collected == config.relays.size()

func contact(body: Node2D, zone: Area2D, mine: bool):
    if body != ship or done() or not zone.visible:
        return
    if mine:
        hull -= 1
        hit = 1.0
        ship.velocity = (ship.position - zone.position).normalized() * 345.0
        $Impact.play()
    else:
        collected += 1
        pulse = 1.0
        $Relay.play()
    zone.hide()
    zone.set_deferred("monitoring", false)
    burst(zone.position, red if mine else teal)

func burst(at: Vector2, accent: Color):
    var sparks := CPUParticles2D.new()
    sparks.position = at
    sparks.one_shot = true
    sparks.amount = 38
    sparks.lifetime = .56
    sparks.explosiveness = 1.0
    sparks.spread = 180.0
    sparks.initial_velocity_min = 42
    sparks.initial_velocity_max = 239
    sparks.gravity = Vector2(0, 210)
    sparks.scale_amount_min = 2
    sparks.scale_amount_max = 5
    sparks.color_ramp = Gradient.new()
    sparks.color_ramp.colors = PackedColorArray([Color.WHITE, accent, Color(accent, 0)])
    sparks.color_ramp.offsets = PackedFloat32Array([0, .3, 1])
    sparks.finished.connect(sparks.queue_free)
    add_child(sparks)
    sparks.emitting = true

func _unhandled_key_input(event: InputEvent):
    if event.is_pressed() and event.keycode == KEY_R and not event.echo:
        get_tree().reload_current_scene()

func _physics_process(dt: float):
    elapsed += dt
    hit = move_toward(hit, 0, dt * 2.9)
    pulse = move_toward(pulse, 0, dt * 2.1)
    var axis := Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down")
    var boost := Input.is_action_pressed("ui_accept")
    if not done():
        var speed: float = config.speed * (1.5 if boost else 1.0)
        if axis.x:
            heading = 1 if axis.x > 0 else -1
        if hit < .74:
            ship.velocity = ship.velocity.move_toward(axis * speed, config.acceleration * dt)
        ship.move_and_slide()
        ship.position = ship.position.clamp(Vector2(40, 82), Vector2(distance + 130, 470))
    tilt = lerp(tilt, .38 * ship.velocity.y / config.speed, 1 - exp(-9 * dt))
    wake.push_front(ship.position - Vector2(19 * heading, 0))
    if wake.size() > 17:
        wake.pop_back()
    if sprite:
        sprite.flip_h = heading < 0
        sprite.rotation = tilt * heading
        sprite.frame = int(elapsed * config.fps) % sprite.hframes
    track(dt, boost)
    ui.queue_redraw()
    queue_redraw()

func track(dt: float, boost: bool):
    # Lead with velocity. Keep the camera still for small steering corrections.
    var target := ship.position.x + ship.velocity.x * .52
    var delta_x := target - rig.position.x
    var desired := target - clampf(delta_x, -56, 56)
    desired = clampf(desired, 480, maxf(480, distance - 128))
    rig.position.x = lerpf(rig.position.x, desired, 1 - exp(-5 * dt))
    rig.offset = Vector2(sin(143 * elapsed), cos(173 * elapsed)) * 11 * hit * hit
    var zoom := .96 if boost and not done() else 1.0
    rig.zoom = rig.zoom.lerp(Vector2.ONE * zoom, 1 - exp(-5 * dt))
    sky.set_shader_parameter("pan", rig.position.x - 480)

func polygon(points: Array, color: Color):
    var corners := PackedVector2Array()
    for i in range(0, points.size(), 2):
        corners.append(Vector2(points[i], points[i + 1]))
    draw_colored_polygon(corners, color)

func terrain():
    var x := rig.position.x
    for layer in 3:
        var shade: Color = [Color("b65b67"), Color("743f61"), Color("382648")][layer]
        var width := 160 - 27 * layer
        var pan := x * (.055 + layer * .12)
        var first := floori((pan - 660) / width)
        for i in range(first, first + ceili(1320.0 / width) + 1):
            var h := 360 + 56 * layer + sin(i * 25.85 + layer + config.seed) * 58
            var left := x - pan + i * width
            draw_set_transform(Vector2(left,h))
            var crag := sin(i * 13.52 + layer * 2.57 + config.seed)
            polygon([-87,320, -37,74, -20,56+14*crag, 19,0, 49,3, 65+13*crag,35,
                93,54-15*crag, width+91,320], shade)
            polygon([65+13*crag,35,93,54-15*crag,81,128], shade.darkened(.10))
            polygon([-26,61,19,0,49,3,19,9], shade.lightened(.16))
            if layer > 0 and i % 4 == layer:
                # Crane and service cabins. Avoid crowding every depth plane.
                draw_rect(Rect2(-12,-10,75,43),shade)
                draw_rect(Rect2(14,-31,26,28),shade)
                for j in 6:
                    if j != 3:
                        draw_rect(Rect2(j*11-6,-6,6,3), Color("ffcb83"))
                draw_line(Vector2(20,-64),Vector2(30,-80),shade,2)
                draw_line(Vector2(30,-80),Vector2(58,-73),shade,2)
                draw_line(Vector2(30,0),Vector2(30,-85),shade,3)
                draw_line(Vector2(30,-74),Vector2(69,-73),shade,3)
                draw_line(Vector2(30,-74),Vector2(54,-59),shade,2)
                draw_line(Vector2(66,-72),Vector2(66,-28),shade,1)
                draw_circle(Vector2(30,-84),2,Color("ffe8a0"))
                draw_rect(Rect2(20,-30,24,34),shade)
                draw_rect(Rect2(61,-32,10,8),shade)
                draw_rect(Rect2(17,-26,17,4), Color("e99266"))
    draw_set_transform(Vector2.ZERO)
    # Near-black dock in the foreground, with an amber hazard strip.
    var floor_x := x - 550
    draw_rect(Rect2(floor_x,500,1100,120), Color("1a1932"))
    for i in range(floori(floor_x/67), ceili((x+550)/67)):
        draw_rect(Rect2(67*i,500,64,3), Color("a95554"))
        draw_rect(Rect2(67*i,505,11,2), Color("e58852"))

func marker(zone: Area2D):
    var danger: bool = zone.get_meta("mine")
    var accent := red if danger else teal
    var t := elapsed + zone.position.x
    draw_set_transform(zone.position, t * (.35 if danger else .68))
    for i in 4:
        draw_circle(Vector2.ZERO, 50 - 6*i, Color(accent,.054))
    if danger:
        for k in 8:
            draw_set_transform(zone.position, t * .35 + k * TAU / 8)
            polygon([-9,-14, 0,-32, 9,-14], Color("361b37"))
            polygon([-4,-20, 0,-30, 4,-20], accent)
    else:
        for k in 3:
            draw_arc(Vector2.ZERO, 26 + sin(t*3)*3, k*TAU/3, k*TAU/3+1.44, 18, teal, 2, true)
    draw_set_transform(zone.position)
    draw_circle(Vector2.ZERO,19,Color("181635"))
    draw_arc(Vector2.ZERO,17,0,TAU,32,accent,2.5,true)
    if danger:
        for d in [-1,1]:
            draw_line(Vector2(-6,6*d),Vector2(6,-6*d),accent,4,true)
    else:
        polygon([0,-11, 8,0, 0,11, -8,0], teal)
        polygon([0,-11, 0,11, -8,0], Color.WHITE)
    draw_set_transform(Vector2.ZERO)

func _draw():
    if not is_node_ready():
        return
    terrain()
    for zone in zones:
        if zone.visible and absf(zone.position.x - rig.position.x) < 580:
            marker(zone)
    for i in range(1,wake.size()):
        var weight := 1 - float(i)/wake.size()
        draw_line(wake[i-1],wake[i],Color(teal,.74*weight),6*weight,true)
    if pulse > 0:
        draw_arc(ship.position, 24 + (1-pulse)*82, 0, TAU, 64, Color(teal,pulse), 2)
    if not sprite:
        var compression := .23 * hit - .09 * pulse
        draw_set_transform(ship.position, tilt * heading,
            Vector2(heading * (1 - compression), 1 + compression))
        var ink := Color("141837")
        var light := Color.WHITE.lerp(red,hit)
        polygon([-38,-23,-8,-14,5,-16,33,-3,41,3,-3,13,-35,22,-20,4],ink)
        polygon([-31,-18,-5,-10,3,-13,32,1,4,6,-15,3],light)
        polygon([-26,16,-12,0,30,2,0,10],Color("afbdea"))
        polygon([-12,0,1,-10,19,-4,9,0],ink)
        polygon([-7,-1,1,-8,14,-4,7,-2],teal)
        polygon([-24,0,-43-5*sin(elapsed*49),-3,-25,-6],teal)
        polygon([-23,-6,-11,-5,-17,4,-24,3],ink)
        draw_set_transform(Vector2.ZERO)
    if hit > .0:
        draw_arc(ship.position, 34 + (1-hit)*58, 0, TAU, 64, Color(red,hit),4)

func label_at(x: int, y: int, text: String, size: int, color: Color):
    ui.draw_string(ThemeDB.fallback_font, Vector2(x,y), text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, color)

func hud():
    var ink := Color("13122fe6")
    var white := Color("fff4db")
    ui.draw_rect(Rect2(0,0,960,54),ink)
    ui.draw_string(ThemeDB.fallback_font, Vector2(26,34), config.title,
        HORIZONTAL_ALIGNMENT_LEFT, 226, 19, white)
    var bar_width := 18
    if config.hull * bar_width > 96:
        label_at(850,34,"HP %d" % hull,17,red)
    else:
        for i in config.hull:
            ui.draw_rect(Rect2(925-bar_width*i,21,13,12),red if i<hull else Color("43304a"))
    label_at(675,34,"RELAYS   %02d   /   %02d" % [collected,config.relays.size()],17,teal)
    # Track remaining targets offscreen even when the pilot doubles back.
    var span := distance + 130.0
    ui.draw_line(Vector2(273,27),Vector2(623,27),Color("574268"),2)
    for zone in zones:
        if zone.visible and not zone.get_meta("mine"):
            ui.draw_circle(Vector2(273+350*zone.position.x/span,27),4,teal)
    ui.draw_rect(Rect2(271+350*ship.position.x/span,18,4,18),white)
    label_at(24,529,"ARROWS   steer        SPACE   boost        R   restart",14,white)
    label_at(614,529,"Collect diamonds",14,teal)
    label_at(791,529,"Dodge mines",14,red.lightened(.35))
    if done():
        ui.draw_rect(Rect2(287,202,386,122),ink)
        label_at(327,257,"LINK RESTORED" if hull > 0 else "SIGNAL LOST",32,white)
        label_at(329,293,"Press R to fly again",18,teal)
