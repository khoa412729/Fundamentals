extends Node3D
# Charts are solved walks. Generate the board from the walk but accept any solution.
const STEP = {"U": Vector2i.UP, "D": Vector2i.DOWN, "L": Vector2i.LEFT, "R": Vector2i.RIGHT}
const KEYS = {KEY_UP:"U", KEY_DOWN:"D", KEY_LEFT:"L", KEY_RIGHT:"R",
              KEY_W:"U", KEY_S:"D", KEY_A:"L", KEY_D:"R"}
const SEA = """
shader_type spatial;
render_mode unshaded;
uniform vec3 deep : source_color;
uniform vec3 light : source_color;
uniform float drift;
void fragment() {
    vec2 p = (UV - 0.5) * 80.0;
    float ripple = sin(p.y * 6.0 + drift + sin(p.x * 1.8));
    ripple += sin(p.x * 0.8 + p.y * 11.0 - drift + cos(2.0 * p.x + drift));
    float seam = smoothstep(1.72, 1.87, ripple);
    float fade = smoothstep(0.08, 0.51, length(UV-0.5));
    ALBEDO = mix(mix(light, deep, 0.62 + 0.15 * floor(ripple)) +
        seam * vec3(0.04,0.07,0.08), deep, fade);
}
"""

var config: Dictionary
var board := {}
var history: Array[Vector2i] = []
var finish: Vector2i
var level := 0
var motion := true
var chart_hash: String
var warm: Color
var accent: Color
var message := ""
var travel: Tween
var clock := 0.0
var sea := ShaderMaterial.new()
var palette := {}
var links: Node3D
var lamp: OmniLight3D
var beam: Node3D
@onready var ui: Node2D = $HUD/Readout

func _ready():
    var raw := FileAccess.get_file_as_string("res://flight.json")
    config = JSON.parse_string(raw)
    chart_hash = raw.sha256_text()
    warm = Color(config.signal)
    accent = Color(config.danger)
    motion = config.motion
    sea.shader = Shader.new()
    sea.shader.code = SEA
    sea.set_shader_parameter("deep", Color(config.zenith))
    sea.set_shader_parameter("light", Color(config.horizon))
    $Sea.material_override = sea
    $Pickup.stream = load("res://relay.wav")
    $Warning.stream = load("res://impact.wav")
    ui.draw.connect(hud)
    boat()
    start(0)

func shape(parent: Node3D, mesh: PrimitiveMesh, at: Vector3, tint: Color, glow := false) -> MeshInstance3D:
    var part := MeshInstance3D.new()
    var key := Vector2i(tint.to_rgba32(), int(glow))
    if not palette.has(key):
        var mat := StandardMaterial3D.new()
        mat.albedo_color = tint
        if glow:
            mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
        palette[key] = mat
    part.mesh = mesh
    part.material_override = palette[key]
    parent.add_child(part)
    part.position = at
    return part

func tube(parent, at, bottom, top, h, tint, glow := false, sides := 12):
    var mesh := CylinderMesh.new()
    mesh.top_radius = top
    mesh.bottom_radius = bottom
    mesh.height = h
    mesh.radial_segments = sides
    return shape(parent, mesh, at, tint, glow)

func block(parent, at, size, tint, glow := false):
    var mesh := BoxMesh.new()
    mesh.size = size
    return shape(parent, mesh, at, tint, glow)

func boat():
    var ink := Color("162239")
    var ivory := Color("fff2cc")
    tube($Ferry, Vector3(0,.12,0),.17,.22,.18,accent,false,8).scale.z = 1.66
    tube($Ferry, Vector3(0,.216,0),.21,.21,.04,ivory,false,8).scale.z = 1.66
    block($Ferry, Vector3(0,.31,.04), Vector3(.24,.19,.28), ink)
    block($Ferry, Vector3(0,.35,.04), Vector3(.25,.07,.29),warm,true)
    block($Ferry, Vector3(0,.41,.04), Vector3(.32,.055,.35),accent)
    tube($Ferry, Vector3(0,.44,.17),.05,.05,.26,ink)
    tube($Ferry, Vector3(0,.57,.17),.055,.055,.05,accent,true)
    tube($Ferry, Vector3(0,.3,-.24),.035,.035,.12,ivory,true)
    lamp = OmniLight3D.new()
    lamp.light_color = warm
    lamp.omni_range = 1.65
    lamp.light_energy = .55
    $Ferry.add_child(lamp)
    lamp.position.y = .7

func lighthouse(at: Vector3):
    var post := Node3D.new()
    $Board.add_child(post)
    post.position = at
    var ivory := Color("faedd3")
    tube(post,Vector3(0,.24,0),.21,.16,.5,ivory)
    tube(post,Vector3(0,.58,0),.16,.13,.2,accent)
    tube(post,Vector3(0,.71,0),.25,.25,.06,ivory)
    tube(post,Vector3(0,.86,0),.14,.14,.24,warm,true)
    tube(post,Vector3(0,1.06,0),.24,0,.18,accent)
    for i in 6:
        tube(post, Vector3(.145*cos(i*TAU/6),.86,.145*sin(i*TAU/6)),.015,.015,.24,ivory)

    beam = Node3D.new()
    post.add_child(beam)
    beam.position.y = .86
    var cone := CylinderMesh.new()
    cone.top_radius = .04
    cone.bottom_radius = .54
    cone.height = 2.2
    var rays := MeshInstance3D.new()
    rays.mesh = cone
    var mist := StandardMaterial3D.new()
    mist.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
    mist.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    mist.albedo_color = Color(warm,.12)
    rays.material_override = mist
    beam.add_child(rays)
    rays.rotation.z = PI/2
    rays.position.x = 1.1

func reef(at: Vector3, radius: float):
    # Paired rocks and pale surf around the perimeter leave the waterway clear.
    var cove := Node3D.new()
    $Board.add_child(cove)
    cove.position = at
    cove.scale = Vector3.ONE * radius
    tube(cove,Vector3(0,-.295/radius,0),.63,.63,.01,Color("548a9b"),true,9).scale.x = 1.27
    tube(cove,Vector3(0,-.28/radius,0),.57,.57,.01,Color("275973"),true,9).scale.x = 1.3
    tube(cove,Vector3(0,-.21,0),.49,.18,.68,Color("354367"),false,6).rotation.z = -.23
    tube(cove,Vector3(.39,-.28,.18),.34,.09,.69,Color("25385a"),false,5).rotation.z = .21

func tile(at: Vector3) -> Node3D:
    var dock := Node3D.new()
    $Board.add_child(dock)
    dock.position = at
    tube(dock,Vector3(0,-.19,0),.34,.42,.31,Color("263449"),false,8)
    tube(dock,Vector3(0,-.08,0),.43,.43,.05,Color("6293aa"),false,8)
    tube(dock,Vector3(0,-.02,0),.41,.4,.08,Color("417183"),false,8)
    tube(dock,Vector3(0,.028,0),.22,.22,.015,Color("163749"),true,8)
    var pin = tube(dock,Vector3(0,.13,0),.1,0,.20,Color("e8fbfb"),true,4)
    pin.name = "Pin"
    var ring = tube(dock,Vector3(0,.047,0),.215,.215,.02,warm,true,8)
    ring.name = "Lit"
    return dock

func spot(cell: Vector2i) -> Vector3:
    return Vector3(cell.x, 0, cell.y)

func start(index: int):
    level = index
    if travel: travel.kill()
    for child in $Board.get_children(): child.queue_free()
    board.clear()
    history.assign([Vector2i.ZERO])
    var cell := Vector2i.ZERO
    board[cell] = tile(spot(cell))
    var bounds := Rect2i(cell, Vector2i.ONE)
    for direction in config.levels[level].route:
        cell += STEP[direction]
        bounds = bounds.merge(Rect2i(cell, Vector2i.ONE))
        board[cell] = tile(spot(cell))
    finish = cell
    lighthouse(spot(finish))
    var center := spot(bounds.position) + spot(bounds.size - Vector2i.ONE) * .5
    # Project the entire footprint onto camera up. Reserve HUD and tower clearance.
    var span := maxf(bounds.size.x*.83+1.2, bounds.size.y*1.19 + bounds.size.x*.36 + 1.1)
    center.y = .36
    var lateral := Vector3(.95,0,-.29).normalized()
    var depth := Vector3(.29,0,.95).normalized()
    for side in [-1,1]:
        var offset: Vector3 = lateral * span * .73 * side
        reef(center + offset - depth*span*.16*side - Vector3.UP*.36, span*.19)
        reef(center + offset - depth*span*.28*side - Vector3.UP*.36 - lateral*side*span*.11, span*.084)
        reef(center + offset + depth*span*.24*side - Vector3.UP*.36, span*.11)
    $Camera.size = span
    $Camera.far = span * 6
    $Camera.position = center + Vector3(.29, 1.55, .95) * span
    $Camera.look_at(center)
    $Sea.position = center - Vector3.UP*.67
    $Sea.scale = Vector3.ONE * span * 2.8
    $Ferry.rotation.y = 0
    $Ferry.position = spot(Vector2i.ZERO)
    message = ""
    refresh()

func won() -> bool:
    return history.size() == board.size() and history.back() == finish

func valid(cell: Vector2i) -> bool:
    return board.has(cell) and cell not in history and (cell != finish or history.size() == board.size()-1)

func refresh():
    if links: links.queue_free()
    links = Node3D.new()
    $Board.add_child(links)
    for cell in board:
        board[cell].get_node("Pin").visible = cell not in history and cell != finish
        board[cell].get_node("Lit").visible = cell in history or cell == finish
    for i in range(1,history.size()):
        var a := spot(history[i-1])
        var b := spot(history[i])
        block(links,(a+b)*.5+Vector3.UP*.04, (a-b).abs()+Vector3(.11,.025,.11), warm,true)
    if won():
        message = "Harbor lit   /   Enter to sail on" if level+1 < config.levels.size() else "Safe passage   /   Enter to replay"
    elif not STEP.values().any(func(d): return valid(history.back()+d)):
        message = "Stranded   /   Z to undo"
    ui.queue_redraw()

func move(next: Vector2i, undo := false):
    if travel and travel.is_running(): travel.kill()
    var target := spot(next)
    if next == finish: target += (spot(history.back()) - target) * .55
    $Ferry.rotation.y = Vector3.FORWARD.signed_angle_to((target - spot(history.back())).normalized(),Vector3.UP)
    if motion:
        travel = create_tween().set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)
        travel.tween_property($Ferry,"position",target,.18)
    else:
        $Ferry.position = target
    if undo:
        history.pop_back()
    else:
        history.append(next)
        $Pickup.pitch_scale = 1.45 if won() else 1.0
        $Pickup.play()
    message = ""
    refresh()

func attempt(direction: String):
    var next: Vector2i = history.back() + STEP[direction]
    if valid(next):
        move(next)
    elif not won():
        $Warning.play()
        message = "Light every dock first" if next == finish else "No crossing   /   Z to undo"
        ui.queue_redraw()

func save_name() -> String:
    return "user://harbor-" + chart_hash + ".json"

func save_trip():
    var route := ""
    for i in range(1, history.size()):
        route += STEP.find_key(history[i] - history[i-1])
    var file := FileAccess.open(save_name(), FileAccess.WRITE)
    if file:
        file.store_string(JSON.stringify([level,route]))
        file.close()
    message = "Passage saved" if file else "Cannot save"
    ui.queue_redraw()

func restore(data: Variant) -> bool:
    if not data is Array or data.size() != 2 or not data[1] is String: return false
    if typeof(data[0]) not in [TYPE_INT, TYPE_FLOAT] or data[0] != int(data[0]) or data[0] < 0 or data[0] >= config.levels.size(): return false
    var route: String = config.levels[int(data[0])].route
    var docks := {Vector2i.ZERO:true}
    var end := Vector2i.ZERO
    for direction in route:
        end += STEP[direction]
        docks[end] = true
    var trip: Array[Vector2i] = [Vector2i.ZERO]
    for direction in data[1]:
        if not STEP.has(direction): return false
        var next: Vector2i = trip.back() + STEP[direction]
        if not docks.has(next) or next in trip or (next == end and trip.size() != route.length()): return false
        trip.append(next)
    start(int(data[0]))
    history = trip
    $Ferry.position = spot(history.back())
    if won(): $Ferry.position += (spot(history[-2])-spot(finish))*.55
    refresh()
    return true

func _unhandled_key_input(event: InputEvent):
    if not event.is_pressed() or event.echo: return
    if KEYS.has(event.keycode):
        attempt(KEYS[event.keycode])
    elif event.keycode == KEY_Z and history.size() > 1:
        move(history[-2], true)
    elif event.keycode == KEY_R:
        start(level)
    elif event.keycode == KEY_ENTER and won():
        start((level+1) % config.levels.size())
    elif event.keycode == KEY_M:
        motion = not motion
        ui.queue_redraw()
    elif event.keycode == KEY_F5:
        save_trip()
    elif event.keycode == KEY_F9:
        if not FileAccess.file_exists(save_name()) or not restore(JSON.parse_string(FileAccess.get_file_as_string(save_name()))):
            message = "No valid saved passage"
            ui.queue_redraw()

func _process(delta):
    if motion:
        clock += delta
        beam.rotation.y = clock*.56
        $Ferry.rotation.z = 0.09 * sin(clock*3)
        lamp.light_energy = .55 + .15*sin(clock*4)
        sea.set_shader_parameter("drift", clock * .6)

func label_at(x, y, text, size, tint, width):
    ui.draw_string(ThemeDB.fallback_font, Vector2(x,y),text,HORIZONTAL_ALIGNMENT_LEFT,width,size,tint)

func hud():
    var ink := Color("0b172bfa")
    var ivory := Color("eff8ec")
    ui.draw_rect(Rect2(0,0,960,60),ink)
    label_at(26,38,config.title,22,warm,268)
    label_at(315,36,"%02d    /    %s" % [level+1,config.levels[level].name],18,ivory,403)
    label_at(756,36,"DOCKS    %02d   /   %02d" % [history.size(),board.size()],17,warm,186)
    ui.draw_rect(Rect2(0,466,960,74),ink)
    label_at(26,495,"Visit each dock once. Reach the lighthouse last." if message == "" else message,18,ivory,878)
    label_at(26,523,"WASD or arrows   Sail        Z   Undo        R   Retry        F5 / F9   Save / load        M   Motion " + ("on" if motion else "off"),15,Color("a7d0db"),901)
