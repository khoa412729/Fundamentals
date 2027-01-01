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
var born: Array[float] = []
var hold := 0.0
var throttle := 0.0
var pitch_rate := 0.0
var previous_pitch := 0.0
var impact_at := Vector2.ZERO
var shot_index := 0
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
        hold = config.impact_hold
        impact_at = zone.position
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
    # Hold the pilot only. The camera, light impulse and debris keep moving.
    hold = move_toward(hold, 0, dt)
    if hold == 0:
        hit = move_toward(hit, 0, dt * 2.9)
    pulse = move_toward(pulse, 0, dt * 2.1)
    var axis := Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down")
    var boost := Input.is_action_pressed("ui_accept")
    throttle = lerpf(throttle, 1.0 if boost and not done() else 0.0, 1 - exp(-10 * dt))
    if not done() and hold == 0:
        var speed: float = config.speed * (1.5 if boost else 1.0)
        if axis.x:
            heading = 1 if axis.x > 0 else -1
        if hit < .74:
            ship.velocity = ship.velocity.move_toward(axis * speed, config.acceleration * dt)
        ship.move_and_slide()
        ship.position = ship.position.clamp(Vector2(40, 82), Vector2(distance + 130, 470))
    # Accelerate the pitch response on sharp turns, damp small corrections.
    var pitch: float = .38 * ship.velocity.y / config.speed if not done() else 0.
    pitch_rate = lerpf(pitch_rate, (pitch - previous_pitch) / dt, 1 - exp(-7 * dt))
    previous_pitch = pitch
    tilt = lerpf(tilt, pitch, 1 - exp(-(7 + 3 * absf(pitch_rate)) * dt))
    var exhaust := ship.position + Vector2(-23 * heading, 0).rotated(tilt * heading)
    if not wake.is_empty() and (exhaust - wake[0]).x * heading < -20:
        # A reversal swaps the nozzle side. Never connect a line through the hull.
        wake.clear()
        born.clear()
    if not done() and (wake.is_empty() or exhaust.distance_to(wake[0]) >= 3):
        wake.push_front(exhaust)
        born.push_front(elapsed)
    while not born.is_empty() and elapsed - born.back() >= config.trail_seconds:
        wake.pop_back()
        born.pop_back()
    if sprite:
        sprite.flip_h = heading < 0
        sprite.rotation = tilt * heading
        sprite.frame = int(elapsed * config.fps) % sprite.hframes
    track(dt, boost)
    ui.queue_redraw()
    queue_redraw()

func shot(x: float) -> Vector3:
    # Smooth positional cuts are reversible when a pilot flies back for a relay.
    var cues: Array = config.shots
    if cues.is_empty():
        return Vector3(.52, 1, 0)
    while shot_index + 1 < cues.size() and x >= cues[shot_index + 1][0]:
        shot_index += 1
    while shot_index > 0 and x < cues[shot_index][0]:
        shot_index -= 1
    var a: Array = cues[shot_index]
    var current := Vector3(a[1], a[2], a[3])
    if shot_index + 1 == cues.size():
        return current
    var b: Array = cues[shot_index + 1]
    return current.lerp(Vector3(b[1], b[2], b[3]), smoothstep(a[0], b[0], x))

func track(dt: float, boost: bool):
    var cue := shot(ship.position.x)
    var lens := cue.y * (.96 if boost and not done() else 1.0)
    var blend := 1 - exp(-5 * dt)
    rig.zoom = rig.zoom.lerp(Vector2.ONE * lens, blend)
    var z := rig.zoom.x
    var target := ship.position.x + ship.velocity.x * cue.x
    var delta_x := target - rig.position.x
    var desired := target - clampf(delta_x, -56/z, 56/z)
    var edge := 480/z
    desired = clampf(desired, edge, maxf(edge, distance + 352 - edge))
    # Bound the pilot in screen space, below the HUD even on tight framings.
    var center := Vector2(desired, 270 + cue.z + (ship.position.y - 270)*.19)
    rig.position = rig.position.lerp(center, blend).clamp(
        ship.position - Vector2(412, 198)/z, ship.position + Vector2(412, 168)/z)
    rig.offset = Vector2(sin(143 * elapsed), cos(173 * elapsed)) * 11 * hit * hit / z
    sky.set_shader_parameter("pan", rig.position.x - 480)
    sky.set_shader_parameter("glare", pulse * pulse)

func polygon(points: Array, color: Color):
    var corners := PackedVector2Array()
    for i in range(0, points.size(), 2):
        corners.append(Vector2(points[i], points[i + 1]))
    draw_colored_polygon(corners, color)

func terrain():
    var x := rig.position.x
    var extent := 530.0 / rig.zoom.x
    for layer in 3:
        var shade: Color = [Color("b65b67"), Color("743f61"), Color("382648")][layer]
        var width := 160 - 27 * layer
        var pan := x * (.055 + layer * .12)
        var first := floori((pan - extent - width) / width)
        for i in range(first, first + ceili(2 * extent / width) + 3):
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
    var floor_x := x - extent
    draw_rect(Rect2(floor_x,500,extent*2,540/rig.zoom.y), Color("1a1932"))
    for i in range(floori(floor_x/67), ceili((x+extent)/67)):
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
        if zone.visible and absf(zone.position.x - rig.position.x) < 530 / rig.zoom.x + 50:
            marker(zone)
    for i in range(1,wake.size()):
        var weight: float = 1 - (elapsed - born[i]) / config.trail_seconds
        draw_line(wake[i-1],wake[i],Color(teal,.74*weight),(5 + 4*throttle)*weight,true)
        if throttle > .01:
            draw_line(wake[i-1],wake[i],Color(Color.WHITE,throttle*weight),2*weight,true)
    if hit > 0:
        var flare := hit * hit
        draw_circle(impact_at, 42 * flare, Color("ffb85c", .55 * flare))
        for ray in 6:
            var direction := Vector2.from_angle(ray * TAU/6 + .32)
            draw_line(impact_at + direction * (1-hit) * 80,
                impact_at + direction * ((1-hit)*80 + 35*flare), Color("ffe492", hit), 2)
    if pulse > 0:
        draw_arc(ship.position, 24 + (1-pulse)*82, 0, TAU, 64, Color(teal,pulse), 2)
    if not sprite:
        var compression := .23 * hit - .09 * pulse
        draw_set_transform(ship.position, tilt * heading,
            Vector2(heading * (1 - compression), 1 + compression))
        var ink := Color("141837")
        var light := Color.WHITE.lerp(red,hit)
        # A pair of retracting stabilisers closes behind the thrust command.
        for side in [-1, 1]:
            var sweep := 11*throttle + 5*hit
            polygon([-4,side*9, -34-sweep,side*(27-sweep*.55), -26,side*6],ink)
            polygon([-13,side*11, -30-sweep,side*(23-sweep*.5), -26,side*9],teal)
        polygon([-38,-23,-8,-14,5,-16,33,-3,41,3,-3,13,-35,22,-20,4],ink)
        polygon([-31,-18,-5,-10,3,-13,32,1,4,6,-15,3],light)
        polygon([-26,16,-12,0,30,2,0,10],Color("afbdea"))
        polygon([-12,0,1,-10,19,-4,9,0],ink)
        polygon([-7,-1,1,-8,14,-4,7,-2],teal)
        polygon([-24,0,-43-14*throttle-5*sin(elapsed*49),-3,-25,-6],teal)
        polygon([-23,-6,-11,-5,-17,4,-24,3],ink)
        draw_set_transform(Vector2.ZERO)
    if hit > .0:
        var radius := 34 + (1-hit)*58
        draw_arc(ship.position, radius, 0, TAU, 64, Color("351632", hit), 7, true)
        draw_arc(ship.position, radius, 0, TAU, 64, Color(red, hit), 3, true)
        for sector in 4:
            var start := sector*PI/2 + .7*hit
            draw_arc(ship.position, radius, start, start+.55, 14, Color("fff3cc", hit), 3, true)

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
