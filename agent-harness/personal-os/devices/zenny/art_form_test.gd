# Test the actual animated, embedded GLB in Godot 4 without creating a project.
# godot --headless --script art_form_test.gd -- gantry /path/to/mechanism.glb
extends SceneTree

func _initialize() -> void:
    call_deferred("check")

func check() -> void:
    var args := OS.get_cmdline_user_args()
    if args.size() != 2 or args[0] not in ["pilot", "courier", "gantry"]:
        push_error("Pass pilot, courier or gantry and the absolute path to its generated GLB")
        quit(1)
        return
    GLTFDocument.register_gltf_document_extension(GLTFDocumentExtensionConvertImporterMesh.new())
    var document := GLTFDocument.new()
    var state := GLTFState.new()
    var err := document.append_from_file(args[1], state)
    if err != OK:
        push_error(error_string(err))
        quit(1)
        return
    var model := document.generate_scene(state)
    if not model:
        quit(1)
        return
    root.add_child(model)
    var players := model.find_children("*", "AnimationPlayer", true, false)
    var meshes := model.find_children("*", "MeshInstance3D", true, false)
    if players.size() != 1 or meshes.is_empty():
        quit(1)
        return
    var player: AnimationPlayer = players[0]
    var clips := player.get_animation_list()
    if clips.size() != 1:
        quit(1)
        return
    var skeletons := model.find_children("*", "Skeleton3D", true, false)
    var wrist := -1
    var payload := model.find_child("Pendant", true, false) as Node3D
    if args[0] in ["pilot","courier"]:
        if skeletons.size() != 1 or not meshes[0].skin:
            quit(1)
            return
        wrist = skeletons[0].find_bone("hand.L")
        if wrist < 0:
            quit(1)
            return
    elif not payload:
        quit(1)
        return
    player.play(clips[0])
    if args[0] == "courier":
        var skin := meshes[0] as MeshInstance3D
        var blink := skin.find_blend_shape_by_name("Blink")
        if blink < 0 or skin.get_blend_shape_count() != 3:
            quit(1)
            return
        player.seek(0, true)
        var open := skin.get_blend_shape_value(blink)
        player.seek(13.0 * player.current_animation_length / 80, true)
        if skin.get_blend_shape_value(blink) - open < 0.95:
            quit(1)
            return
        print("Verified animated courier blink")
    var distance := 0.0
    var first := Vector3.ZERO
    var duration := player.current_animation_length
    for t in [0.0, 0.25, 0.5, 0.75]:
        player.seek(t * duration, true)
        var p: Vector3
        if wrist >= 0:
            p = skeletons[0].get_bone_global_pose(wrist).origin
        else:
            p = payload.global_position
        if t == 0:
            first = p
        distance = maxf(distance, first.distance_to(p))
    print(JSON.stringify({"assembly":args[0], "clip":clips[0],
           "seconds":duration, "travel":distance, "meshes":meshes.size()}))
    quit(0 if distance > 0 else 1)
