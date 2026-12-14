from rehouse import *


def trajectory(s, k=1):
    # Steadicam to crane on the upper gallery.
    V0 = [
        [
            (83.93, -19.60, 8.82),
            (83.74, -18.85, 8.98),
            (83.17, -17.72, 9.74),
            (82.28, -15.89, 11.50),
            (81.76, -12.37, 13.79),
        ],
        [
            (83.91, -19.15, 8.676),
            (83.79, -18.60, 8.91),
            (83.1, -17.89, 9.63),
            (82.22, -15.52, 11.6),
            (81.7, -12.48, 13.9),
        ],
        [
            (83.93, -18.53, 8.798),
            (83.82, -18.31, 8.96),
            (83.54, -17.8, 9.73),
            (82.43, -15.67, 11.05),
            (81.91, -12.24, 12.87),
        ],
    ][k]
    aim0 = [
        [
            (72.0, -17.2, 9.317),
            (73.0, -16.17, 9.65),
            (67.1, -10.2, 12.24),
            (65.0, -3.0, 15.65),
            (65.0, 0.17, 16.91),
        ],
        [
            (73.0, -17.0, 9.03),
            (73.1, -16.804, 9.26),
            (70.0, -12.71, 11.26),
            (65.0, -2.48, 15.87),
            (65.0, 0.0, 16.81),
        ],
        [
            (71.0, -16.94, 8.963),
            (73.2, -16.476, 9.19),
            (68.0, -10.71, 12.63),
            (65.0, -2.48, 15.37),
            (65.0, 0.0, 17.14),
        ],
    ][k]
    focal = [
        [42.0, 41.0, 39.0, 39.0, 41.0],
        [43.0, 40.0, 38.0, 36.0, 40.0],
        [35.8, 35.0, 35.0, 36.0, 36.0],
    ][k]
    focus = [10.098, 8.245, 9.5, 16.74, 20.95]
    for i, f in enumerate([877, 916, 955, 994, 1032]):
        aim(s, V0[i], aim0[i], focal[i], focus[i], [1.66, 1.735, 2.42, 2.65, 2.62][i], f)


def curves(o):
    if not o.animation_data:
        return
    for layer in o.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    yield fc


def smooth_camera(s):
    for o in [s.camera, s.camera.data]:
        for fc in curves(o):
            for k in fc.keyframe_points:
                if 877 <= k.co.x <= 1032:
                    k.interpolation = "BEZIER"
                    k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
            fc.update()
