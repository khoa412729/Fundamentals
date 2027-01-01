extends SceneTree
## In a fresh Godot project after --import. Pass GLB filenames from the project root.

func inspect(path: String) -> Dictionary:
    var packed := load("res://" + path) as PackedScene
    if packed == null:
        return {"error": "Unable to import " + path}
    var model := packed.instantiate()
    root.add_child(model)
    var nodes := model.find_children("*", "", true, false)
    nodes.append(model)
    var meshes := 0
    var materials := {}
    var clips := {}
    var missing: Array[String] = []
    for node in nodes:
        if node is MeshInstance3D and node.mesh:
            meshes += 1
            for i in node.mesh.get_surface_count():
                var mat := node.get_active_material(i) as BaseMaterial3D
                if mat:
                    var textures := {}
                    for map in ["albedo", "roughness", "metallic", "normal"]:
                        var texture := mat.get(map + "_texture") as Texture2D
                        if texture:
                            textures[map] = str(texture.get_size())
                    materials[mat.resource_name] = textures
        if node is AnimationPlayer:
            var origin := node.get_node(node.root_node)
            for clip in node.get_animation_list():
                var anim: Animation = node.get_animation(clip)
                clips[clip] = {"tracks": anim.get_track_count(), "seconds": anim.length}
                for track in anim.get_track_count():
                    var key: NodePath = anim.track_get_path(track)
                    if not origin.has_node(NodePath(key.get_concatenated_names())):
                        missing.append(str(key))
    model.free()
    return {"model": path, "meshes": meshes, "materials": materials, "clips": clips,
            "missing_nodes": missing}

func _initialize():
    call_deferred("run")

func run():
    var ok := not OS.get_cmdline_user_args().is_empty()
    for path in OS.get_cmdline_user_args():
        if path != path.get_file() or path.get_extension().to_lower() != "glb":
            ok = false
            continue
        var result := inspect(path)
        print(JSON.stringify(result))
        if result.has("error") or result.meshes == 0 or not result.missing_nodes.is_empty():
            ok = false
    quit(0 if ok else 1)
