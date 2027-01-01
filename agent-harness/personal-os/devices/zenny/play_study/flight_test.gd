extends SceneTree

var flight
var capture := false
var failed := false
var notes := {}
var path := [Vector2(425, 253), Vector2(600, 332), Vector2(826, 376),
    Vector2(990, 376), Vector2(1180, 330), Vector2(1224, 164),
    Vector2(1224, 355), Vector2(1600, 355), Vector2(1770, 355),
    Vector2(1800, 200), Vector2(1980, 200)]

func _initialize():
    call_deferred("run")

func check(ok: bool, reason: String):
    if not ok:
        failed = true
        push_error(reason)

func snapshot(label: String):
    if capture:
        await RenderingServer.frame_post_draw
        var file := "res://" + label + ".png"
        check(not FileAccess.file_exists(file) and root.get_texture().get_image().save_png(file) == OK, file)

func steer(direction: Vector2):
    for key in ["ui_left", "ui_right", "ui_up", "ui_down"]:
        Input.action_release(key)
    if absf(direction.x) > .04:
        Input.action_press("ui_left" if direction.x < 0 else "ui_right", absf(direction.x))
    if absf(direction.y) > .04:
        Input.action_press("ui_up" if direction.y < 0 else "ui_down", absf(direction.y))

func run():
    capture = "--capture" in OS.get_cmdline_user_args()
    flight = load("res://flight.tscn").instantiate()
    root.add_child(flight)
    current_scene = flight
    await process_frame
    await snapshot("launch")
    if "--preview" in OS.get_cmdline_user_args():
        if not flight.get_script() or not flight.config.has("relays"):
            quit(1)
            return
        var origin: Vector2 = flight.ship.position
        steer(Vector2.RIGHT)
        for frame in 30: await physics_frame
        steer(Vector2.ZERO)
        await snapshot("pilot")
        check(flight.ship.position != origin or flight.done(), "no movement")
        print("Pilot ", "failed" if failed else "passed", "  position ", flight.ship.position)
        flight.get_node("Relay").stop()
        flight.get_node("Impact").stop()
        flight.queue_free()
        await process_frame
        if DisplayServer.get_name() == "headless": OS.delay_msec(100)
        quit(1 if failed else 0)
        return
    var close_up := false
    var held := false
    var pilot_safe := true
    # Navigate with real input actions and physics. Deliberately strike one mine.
    var index := 0
    for i in 1200:
        if flight.done() or index == path.size():
            break
        var delta: Vector2 = path[index] - flight.ship.position
        if delta.length() < 24 or (index == 1 and flight.hull < 3):
            index += 1
            continue
        steer(delta.normalized())
        if index == 4:
            Input.action_press("ui_accept")
        else:
            Input.action_release("ui_accept")
        await physics_frame
        var screen: Vector2 = (flight.ship.position - flight.rig.position - flight.rig.offset) * flight.rig.zoom + Vector2(480,270)
        pilot_safe = pilot_safe and Rect2(40,80,880,395).has_point(screen)
        held = held or flight.hold > 0
        close_up = close_up or flight.rig.zoom.x > 1.08
        if flight.get_node("Relay").playing:
            notes.pickup = true
        if flight.get_node("Impact").playing:
            notes.impact = true
        if flight.collected == 1 and flight.pulse < .65 and not notes.has("relay"):
            notes.relay = true
            await snapshot("pickup")
        if flight.hit > 0 and not notes.has("recoil"):
            notes.recoil = flight.ship.velocity.x < 0
        if flight.hit > 0 and flight.hit < .6 and not notes.has("spark"):
            notes.spark = true
            await snapshot("impact")
        if index == 4 and flight.throttle > .40 and flight.rig.position.x > 480 and flight.rig.zoom.x < .98 and not notes.has("lead"):
            notes.lead = true
            await snapshot("boost")
    steer(Vector2.ZERO)
    Input.action_release("ui_accept")
    for event in ["pickup", "impact", "relay", "recoil", "spark", "lead"]:
        check(notes.get(event, false), event)
    check(flight.done() and flight.hull == 2, "win after one collision")
    for i in maxi(45, ceili((flight.config.trail_seconds + .1) * 60)):
        await physics_frame
    if "--signal-test" in OS.get_cmdline_user_args():
        check(held and close_up and pilot_safe, "camera, framing and contact hold")
        var reverse: Vector3 = flight.shot(820)
        check(is_equal_approx(flight.shot(168).y, 1.06), "reverse cue")
        check(reverse.is_equal_approx(flight.shot(820)), "reversible cue")
    check(flight.wake.is_empty(), "timed wake expiry")
    await snapshot("finish")
    print("Flight ", "failed" if failed else "passed", "  ", notes, "  hull ", flight.hull, "  relays ",flight.collected)
    flight.get_node("Relay").stop()
    flight.get_node("Impact").stop()
    flight.queue_free()
    await process_frame
    # With --fixed-fps the simulator can outrun the audio driver. Drain its final mix.
    if DisplayServer.get_name() == "headless":
        OS.delay_msec(100)
    quit(1 if failed else 0)
