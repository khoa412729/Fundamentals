extends SceneTree

const Impact = preload("res://impact.gd")

func _initialize():
    for sample in [[-1.0,0.0],[0.0,0.0],[0.12,1.0],[0.24,-0.18],[0.42,0.0],[1.0,0.0]]:
        if not is_equal_approx(Impact.sample(sample[0]), sample[1]):
            push_error("Unexpected impact value at " + str(sample[0]))
            quit(1)
            return
    print("Impact envelope verified")
    quit()
