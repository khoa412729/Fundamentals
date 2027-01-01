extends Node2D

const Impact = preload("res://impact.gd")
var contact: Vector2
var foot: Vector2
var actor: Texture2D
var time := -1.0
var capture := false

func _ready():
    if ResourceLoader.exists("res://actor.png"):
        actor = load("res://actor.png")
    if actor == null:
        var raster := Image.load_from_file("res://actor.png")
        if raster == null or raster.is_empty():
            get_tree().quit(1)
            return
        actor = ImageTexture.create_from_image(raster)
    var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://scene.json"))
    contact = Vector2(data.anchors.contact[0], data.anchors.contact[1])
    foot = Vector2(data.anchors.foot[0], data.anchors.foot[1])
    capture = "--capture" in OS.get_cmdline_user_args()
    if capture:
        capture_frames()

func capture_frames():
    set_process(false)
    for label in ["idle", "impact", "rebound"]:
        time = -1.0 if label == "idle" else (0.12 if label == "impact" else 0.24)
        queue_redraw()
        await RenderingServer.frame_post_draw
        var path: String = "res://" + label + ".png"
        if FileAccess.file_exists(path) or get_viewport().get_texture().get_image().save_png(path) != OK:
            get_tree().quit(1)
            return
    get_tree().quit()

func _unhandled_input(event):
    if not capture and event.is_action_pressed("ui_accept"):
        time = 0.0

func _process(delta):
    if time >= 0.0:
        time += delta
        if time > 0.65:
            time = -1.0
        queue_redraw()

func _draw():
    var ground := 414.0
    var k := Impact.sample(time)
    draw_rect(Rect2(0,0,800,480), Color("122439"))
    for x in range(0, 800, 100):
        draw_rect(Rect2(x,0,3,ground),Color("22394d"))
    draw_rect(Rect2(0,ground,800,66),Color("31445a"))
    draw_line(Vector2(0,ground), Vector2(800,ground),Color("75c8bc"),3)
    draw_line(Vector2(520,0),Vector2(520,62),Color("7391a1"),4)
    draw_rect(Rect2(456,60,128,9),Color("ffedb2"))
    draw_colored_polygon(PackedVector2Array([Vector2(456,69), Vector2(584,69),
        Vector2(758,ground),Vector2(264,ground)]),Color(1,.84,.48,.08))
    var h := 284.0 - 18.0*k
    var ratio := float(actor.get_width()) / actor.get_height()
    var w := (284.0 + 6.0*k) * ratio
    var origin := Vector2(328 + (contact.x-.5)*290*ratio, ground + (contact.y-foot.y)*266)
    draw_texture_rect(actor,Rect2(328-w/2,ground-h*foot.y,w,h),false)
    draw_rect(Rect2(origin.x,origin.y+8,216,ground-origin.y-8),Color("445a6b"))
    draw_rect(Rect2(origin.x-8,origin.y,231,10),Color("82a9b8"))
    if time >= 0.12:
        var age := time - 0.12
        draw_circle(origin, 24*maxf(k,0),Color("fff4bd"))
        for i in range(26):
            var v := Vector2.from_angle(-2.74 + 2.6 * fmod(i*.618,1.0)) * (150 + (i*73)%310)
            var tip := origin + v*age + Vector2.DOWN*550*age*age
            if age > 0 and tip.y < ground:
                draw_line(tip,tip-v*minf(.032,age),Color(1,.66,.23,1-age/.53),2.5,true)
