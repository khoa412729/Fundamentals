extends RefCounted

static func sample(time: float, peak: float = 0.12, release: float = 0.24, settle: float = 0.42, rebound: float = 0.18) -> float:
    if time <= 0.0 or time >= settle:
        return 0.0
    if time < peak:
        return smoothstep(0.0, peak, time)
    if time < release:
        return lerpf(1.0, -rebound, smoothstep(peak, release, time))
    return lerpf(-rebound, 0.0, smoothstep(release, settle, time))
