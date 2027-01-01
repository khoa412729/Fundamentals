# Test the actual animated, embedded GLB in Godot 4 without creating a project.
# godot --headless --script art_form_test.gd -- gantry /path/to/mechanism.glb
extends SceneTree

func _initialize() -> void:
    call_deferred("check")

func check() -> void:
    var args := OS.get_cmdline_user_args()
    var custom := args.size() == 4 and args[0] in ["bone", "node"]
    if not custom and (args.size() != 2 or args[0] not in ["pilot", "courier", "gantry"]):
        push_error("Pass pilot, courier or gantry and GLB, or node/bone GLB NAME EXPECTED_SECONDS")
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
    var payload := model.find_child(args[2] if custom else "Pendant", true, false) as Node3D
    if args[0] in ["pilot","courier","bone"]:
        if skeletons.size() != 1 or not meshes.any(func(mesh): return mesh.skin != null):
            quit(1)
            return
        wrist = skeletons[0].find_bone(args[2] if custom else "hand.L")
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
    if custom and (not args[3].is_valid_float() or not is_equal_approx(duration, args[3].to_float())):
        push_error("Unexpected duration " + str(duration))
        quit(1)
        return
    var rotation := 0.0
    var initial := Quaternion.IDENTITY
    for t in [0.0, 0.25, 0.5, 0.75]:
        player.seek(t * duration, true)
        var pose: Transform3D
        if wrist >= 0:
            pose = skeletons[0].get_bone_global_pose(wrist)
        else:
            pose = payload.global_transform
        if t == 0:
            first = pose.origin
            initial = pose.basis.get_rotation_quaternion()
        rotation = maxf(rotation, initial.angle_to(pose.basis.get_rotation_quaternion()))
        distance = maxf(distance, first.distance_to(pose.origin))
    print(JSON.stringify({"assembly":args[0], "clip":clips[0],
           "seconds":duration, "travel":distance, "radians":rotation, "meshes":meshes.size()}))
    quit(0 if distance > 0 or (custom and rotation > 0) else 1)
