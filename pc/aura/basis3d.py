import math, os, sys, time
import bpy
import netz as N
from netz import V


def grafikkarte():
    """Schaltet die Grafikkarte ein, wenn es eine gibt (OptiX, sonst CUDA). Sonst rechnet der Prozessor."""
    p = bpy.context.preferences.addons["cycles"].preferences
    for typ in ("OPTIX", "CUDA"):
        try:
            p.compute_device_type = typ
            p.get_devices()
        except (TypeError, ValueError, RuntimeError):
            continue
        if any(d.type == typ for d in p.devices):
            for d in p.devices:
                d.use = d.type == typ
            return typ
    return None


def neu(b=720, h=1280, proben=10, faeden=4, look="Khronos PBR Neutral"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module="cycles")
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    c = s.cycles
    c.samples, c.use_denoising, c.use_light_tree = proben, True, True
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces, c.transmission_bounces = 3, 1, 1, 12, 1
    c.sample_clamp_indirect, c.sample_clamp_direct = 4.0, 12.0
    c.caustics_reflective = c.caustics_refractive = False
    c.use_adaptive_sampling, c.adaptive_threshold, c.adaptive_min_samples = True, 0.06, 5
    s.render.use_persistent_data = True
    s.render.compositor_device = "CPU"
    s.render.resolution_x, s.render.resolution_y = b, h
    s.view_settings.view_transform = look
    s.view_settings.look = "None"
    if os.environ.get("AURA_GPU"):
        c.device = "GPU" if grafikkarte() else "CPU"
        c.denoiser = "OPENIMAGEDENOISE"
        c.denoising_use_gpu = True
    else:
        s.render.threads_mode, s.render.threads = "FIXED", faeden
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.compression = 15
    s.render.use_motion_blur = False
    k = bpy.data.cameras.new("k")
    o = bpy.data.objects.new("k", k)
    s.collection.objects.link(o)
    s.camera = o
    k.clip_end = 900
    return s


def kamera(von, nach, mm=45, rolle=0.0, scharf=None, blende=0.0):
    s = bpy.context.scene
    o = s.camera
    von, nach = V(von), V(nach)
    o.location = von
    q = (von - nach).to_track_quat("Z", "Y")
    o.rotation_euler = (q @ N.Matrix.Rotation(math.radians(rolle), 3, "Z").to_quaternion()).to_euler()
    o.data.lens = mm
    o.data.sensor_fit = "VERTICAL"
    o.data.sensor_height = 36
    o.data.dof.use_dof = blende > 0
    if blende:
        o.data.dof.focus_distance = (scharf if isinstance(scharf, (int, float)) else (von - V(scharf or nach)).length)
        o.data.dof.aperture_fstop = blende


def bild(pfad):
    s = bpy.context.scene
    s.render.filepath = pfad
    t = time.time()
    bpy.ops.render.render(write_still=True)
    return time.time() - t
