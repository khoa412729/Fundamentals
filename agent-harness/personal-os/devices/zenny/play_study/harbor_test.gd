extends SceneTree

var test
var capture := false
var failures := 0

func _initialize():
    call_deferred("play")

func check(ok: bool, reason: String):
    if not ok:
        push_error(reason)
        failures += 1

func key(code: Key):
    var event := InputEventKey.new()
    event.keycode = code
    event.pressed = true
    root.push_input(event)
    event.pressed = false
    root.push_input(event)

func snapshot(name: String):
    if not capture: return
    await RenderingServer.frame_post_draw
    var path := "res://" + name + ".png"
    check(not FileAccess.file_exists(path) and root.get_texture().get_image().save_png(path) == OK, name)

func play():
    capture = "--capture" in OS.get_cmdline_user_args()
    test = load("res://harbor.tscn").instantiate()
    root.add_child(test)
    if not test.get_script() or not test.config.has("levels"):
        quit(1)
        return
    current_scene = test
    await process_frame
    await snapshot("embark")
    var stages: Array = test.config.levels
    for n in stages.size():
        var route: String = stages[n].route
        check(test.level == n and test.history.size() == 1, "stage transition")
        key(test.KEYS.find_key(route[0]))
        check(test.history.size() == 2, "first move")
        key(KEY_Z)
        check(test.history.size() == 1, "undo")
        check(not test.restore([n,"?"]) and test.history.size() == 1, "bad save")
        check(test.restore([n,route[0]]) and test.history.size() == 2, "restore")
        key(KEY_R)
        for i in route.length():
            key(test.KEYS.find_key(route[i]))
            check(test.history.size() == i+2, "dock %s" % i)
            if capture:
                for frame in 4: await process_frame
                if i == route.length()/2: await snapshot("crossing-%d" % n)
        check(test.won(), "finish")
        if capture:
            for frame in 11: await process_frame
            await snapshot("port-%d" % n)
        key(KEY_ENTER)
    print("Harbor ", "passed" if failures == 0 else "failed", "  charts ", stages.size())
    test.get_node("Pickup").stop()
    test.get_node("Warning").stop()
    test.queue_free()
    await process_frame
    if DisplayServer.get_name() == "headless": OS.delay_msec(100)
    quit(1 if failures else 0)
