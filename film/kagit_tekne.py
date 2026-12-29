"""
Film sahnesi denemesi: gece denizinde fenerli kâğıt tekne, altında açılan dev göz.

    /opt/studyo/ortam/bin/python film/kagit_tekne.py --cikti cikti/tekne --kareler 1,70,120
    /opt/studyo/ortam/bin/python film/kagit_tekne.py --cikti cikti/tekne
    /opt/studyo/ortam/bin/python film/film_montaj.py cikti/tekne --video cikti/tekne.mp4
"""
import argparse
import math
import os

import bpy

FPS, KARE = 24, 120
UYANIS = 62  # gözün açıldığı kare
STUDYO = os.environ.get("STUDYO", "/opt/studyo")


def mat(ad, **deger):
    m = bpy.data.materials.new(ad)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    for k, v in deger.items():
        b.inputs[k.replace("_", " ")].default_value = v
    return m, b


def anahtar(hedef, yol, noktalar):
    for kare, deger in noktalar:
        setattr(hedef, yol, deger)
        hedef.keyframe_insert(yol, frame=kare)


def ag(ad, koseler, yuzler, malzeme):
    m = bpy.data.meshes.new(ad)
    m.from_pydata(koseler, [], yuzler)
    o = bpy.data.objects.new(ad, m)
    m.materials.append(malzeme)
    bpy.context.collection.objects.link(o)
    return o


def deniz():
    bpy.ops.mesh.primitive_plane_add(size=1)
    o = bpy.context.object
    d = o.modifiers.new("deniz", "OCEAN")
    d.geometry_mode, d.repeat_x, d.repeat_y = "GENERATE", 3, 3
    d.resolution = d.viewport_resolution = 14
    d.spatial_size, d.wave_scale, d.choppiness = 26, 0.32, 0.9
    d.wind_velocity, d.wave_scale_min = 7, 0.02
    anahtar(d, "time", [(1, 2.0), (KARE, 5.2)])
    m, b = mat("su", Base_Color=(0.002, 0.008, 0.014, 1), Roughness=0.07, IOR=1.33)
    n, l = m.node_tree.nodes, m.node_tree.links
    # Derindeki göz: karanlık gözbebeği, parlak halka, yöne bağlı gürültüyle iris lifleri
    def dugum(tur, islem=None):
        d_ = n.new(tur)
        if islem:
            d_.operation = islem
        return d_

    geo = dugum("ShaderNodeNewGeometry")
    duz = dugum("ShaderNodeVectorMath", "MULTIPLY")
    duz.inputs[1].default_value = (1, 1, 0)
    uzak, yon = dugum("ShaderNodeVectorMath", "LENGTH"), dugum("ShaderNodeVectorMath", "NORMALIZE")
    lif, rampa, lif_rampa = dugum("ShaderNodeTexNoise"), dugum("ShaderNodeValToRGB"), dugum("ShaderNodeValToRGB")
    kenar, oran = dugum("ShaderNodeMath", "MULTIPLY_ADD"), dugum("ShaderNodeMath", "DIVIDE")
    carp = dugum("ShaderNodeMix")
    carp.data_type, carp.blend_type = "RGBA", "MULTIPLY"
    carp.inputs[0].default_value = 1
    lif.inputs["Scale"].default_value, lif.inputs["Detail"].default_value = 11, 4
    l.new(geo.outputs["Position"], duz.inputs[0])
    l.new(duz.outputs[0], uzak.inputs[0])
    l.new(duz.outputs[0], yon.inputs[0])
    l.new(yon.outputs[0], lif.inputs["Vector"])
    l.new(lif.outputs[0], lif_rampa.inputs[0])
    lif_rampa.color_ramp.elements[0].position = 0.38
    lif_rampa.color_ramp.elements[0].color = (0.10, 0.10, 0.10, 1)
    lif_rampa.color_ramp.elements[1].position = 0.66
    l.new(lif.outputs[0], kenar.inputs[0])
    kenar.inputs[1].default_value = 0.45
    l.new(uzak.outputs["Value"], kenar.inputs[2])
    l.new(kenar.outputs[0], oran.inputs[0])
    anahtar(oran.inputs[1], "default_value", [(UYANIS, 2.2), (UYANIS + 14, 3.3), (KARE, 3.4)])
    e = rampa.color_ramp.elements
    e[0].position, e[0].color = 0.36, (0, 0, 0, 1)
    e[1].position, e[1].color = 1.0, (0, 0, 0, 1)
    for poz, renk in ((0.40, (0.75, 0.95, 0.45, 1)), (0.50, (0.06, 0.62, 0.50, 1)),
                      (0.80, (0.0, 0.20, 0.26, 1)), (0.90, (0.0, 0.03, 0.05, 1))):
        e.new(poz).color = renk
    l.new(oran.outputs[0], rampa.inputs[0])
    l.new(rampa.outputs[0], carp.inputs[6])
    l.new(lif_rampa.outputs[0], carp.inputs[7])
    l.new(carp.outputs[2], b.inputs["Emission Color"])
    # Göz kapağı gibi: bir kez kırpışarak açılır
    anahtar(b.inputs["Emission Strength"], "default_value",
            [(UYANIS, 0.0), (UYANIS + 5, 1.1), (UYANIS + 9, 0.15), (UYANIS + 20, 1.7), (KARE, 1.9)])
    o.data.materials.append(m)


def tekne():
    kagit, _ = mat("kagit", Base_Color=(0.85, 0.80, 0.70, 1), Roughness=0.85, Transmission_Weight=0.0)
    # Katlanmış kâğıt tekne: iki ucu sivri gövde + ortada üçgen yelken katı
    k = [(-1.0, 0, .55), (1.0, 0, .55), (0, -.42, .34), (0, .42, .34), (-.55, 0, -.08), (.55, 0, -.08),
         (0, 0, .95), (-.42, 0, .2), (.42, 0, .2)]
    g = ag("tekne", k, [(0, 4, 2), (4, 5, 2), (5, 1, 2), (0, 3, 4), (4, 3, 5), (5, 3, 1), (7, 8, 6)], kagit)
    s = g.modifiers.new("kalinlik", "SOLIDIFY")
    s.thickness = 0.018
    fener, _ = mat("fener", Emission_Color=(1.0, 0.42, 0.10, 1), Emission_Strength=30)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07, location=(0.30, -0.12, 0.50))
    f = bpy.context.object
    f.data.materials.append(fener)
    f.parent = g
    bpy.ops.object.light_add(type="POINT", location=(0.30, -0.16, 0.62))
    i = bpy.context.object
    i.data.color, i.data.shadow_soft_size, i.parent = (1.0, 0.45, 0.14), 0.08, g
    anahtar(i.data, "energy", [(k_, 26 + 5 * math.sin(k_ * 1.7)) for k_ in range(1, KARE + 1, 5)])
    for kare in range(1, KARE + 1, 6):
        t = kare / FPS
        sars = max(0.0, 1 - abs(kare - UYANIS - 8) / 18)
        g.location.z = -0.16 + 0.07 * math.sin(1.5 * t) + 0.12 * sars
        g.rotation_euler = (0.07 * math.sin(1.3 * t) + 0.10 * sars, 0.08 * math.sin(1.7 * t + 1), 0.45 + 0.05 * t)
        g.keyframe_insert("location", frame=kare)
        g.keyframe_insert("rotation_euler", frame=kare)
    return g


def kamera(hedef):
    c = bpy.data.objects.new("kamera", bpy.data.cameras.new("kamera"))
    bpy.context.collection.objects.link(c)
    bos = bpy.data.objects.new("bakis", None)
    bpy.context.collection.objects.link(bos)
    t = c.constraints.new("TRACK_TO")
    t.target, t.track_axis, t.up_axis = bos, "TRACK_NEGATIVE_Z", "UP_Y"
    c.data.lens = 40
    c.data.dof.use_dof, c.data.dof.focus_object, c.data.dof.aperture_fstop = True, hedef, 1.2
    # Yakın plandan başla, ışık belirince yükselip ölçeği göster
    anahtar(c, "location", [(1, (0.6, -4.6, 0.9)), (UYANIS - 6, (0.35, -4.0, 1.0)), (KARE, (0.0, -7.6, 11.4))])
    anahtar(bos, "location", [(1, (0, 0, 0.75)), (UYANIS - 6, (0, 0, 0.6)), (KARE, (0, 0.6, 0.0))])
    bpy.context.scene.camera = c


def ortam():
    w = bpy.data.worlds.new("gece")
    bpy.context.scene.world = w
    w.use_nodes = True
    n, l = w.node_tree.nodes, w.node_tree.links
    g = n.new("ShaderNodeTexEnvironment")
    g.image = bpy.data.images.load(f"{STUDYO}/modeller/hdri/kloppenheim_02.hdr")
    ton = n.new("ShaderNodeMix")
    ton.data_type, ton.blend_type = "RGBA", "MULTIPLY"
    ton.inputs[0].default_value = 1
    ton.inputs[7].default_value = (0.35, 0.55, 1.0, 1)
    l.new(g.outputs[0], ton.inputs[6])
    l.new(ton.outputs[2], n["Background"].inputs[0])
    n["Background"].inputs[1].default_value = 0.16


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", required=True)
    p.add_argument("--kareler", help="yalnız bu kareler, ör. 1,70,120")
    p.add_argument("--ornek", type=int, default=24)
    a = p.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_denoising, s.cycles.denoiser = a.ornek, True, "OPENIMAGEDENOISE"
    s.cycles.max_bounces = 4
    s.render.resolution_x, s.render.resolution_y = 540, 960
    s.render.fps, s.frame_start, s.frame_end = FPS, 1, KARE
    s.render.use_motion_blur = False
    s.render.use_persistent_data = True
    s.view_settings.view_transform = "AgX"
    ortam()
    deniz()
    kamera(tekne())
    kok = os.path.abspath(a.cikti)
    os.makedirs(kok, exist_ok=True)
    for k in ([int(x) for x in a.kareler.split(",")] if a.kareler else range(1, KARE + 1)):
        yol = f"{kok}/k{k:04d}.png"
        if not a.kareler and os.path.exists(yol):
            continue
        s.frame_set(k)
        s.render.filepath = yol
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
