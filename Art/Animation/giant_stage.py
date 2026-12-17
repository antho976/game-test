import unreal, json, math
DIR="/Game/Test"; MAP=DIR+"/L_Giant"; SEQ=DIR+"/S_Giant"
EAL=unreal.EditorAssetLibrary; les=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); eas=unreal.get_editor_subsystem(unreal.EditorActorSubsystem); V=unreal.Vector
if EAL.does_asset_exist(MAP): les.load_level(MAP); [eas.destroy_actor(a) for a in eas.get_all_level_actors() if a.get_actor_label().startswith("TM_")]
else: les.new_level(MAP)
W=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(); W.get_world_settings().set_editor_property("default_game_mode", unreal.GameModeBase)
def spawn(c,label,loc,rot=(0,0,0)):
    a=eas.spawn_actor_from_class(c,V(*loc),unreal.Rotator(roll=rot[2],pitch=rot[0],yaw=rot[1])); a.set_actor_label("TM_"+label); return a
cube,cyl,mat=[unreal.load_asset("/Engine/BasicShapes/"+n) for n in ("Cube","Cylinder","BasicShapeMaterial")]
def paint(name,c):
    p=DIR+"/MI_"+name
    if not EAL.does_asset_exist(p):
        m=unreal.AssetToolsHelpers.get_asset_tools().create_asset("MI_"+name,DIR,unreal.MaterialInstanceConstant,unreal.MaterialInstanceConstantFactoryNew()); m.set_editor_property("parent",mat); unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(m,"Color",unreal.LinearColor(*c)); EAL.save_loaded_asset(m)
    return unreal.load_asset(p)
wall,wood,tin=paint("Wall",(.16,.15,.14)),paint("Wood",(.12,.065,.035)),paint("Tin",(.35,.06,.04))
def box(label,loc,size,m,mesh=cube):
    a=spawn(unreal.StaticMeshActor,label,loc); c=a.static_mesh_component; c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_static_mesh(mesh); c.set_material(0,m); a.set_actor_scale3d(V(*[s/100 for s in size])); return a
def rect(label,loc,at,lumens,kelvin,w,h):
    a=spawn(unreal.RectLight,label,loc); a.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(V(*loc),V(*at)),False); c=a.rect_light_component; c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_editor_property("intensity_units",unreal.LightUnits.LUMENS)
    c.set_intensity(lumens); c.set_editor_property("use_temperature",True); c.set_temperature(kelvin); c.set_source_width(w); c.set_source_height(h); c.set_attenuation_radius(3500); c.set_editor_property("barn_door_angle",88)

import sys
seq=unreal.load_asset(SEQ) if EAL.does_asset_exist(SEQ) else unreal.AssetToolsHelpers.get_asset_tools().create_asset("S_Giant",DIR,unreal.LevelSequence,unreal.LevelSequenceFactoryNew())
while seq.get_bindings(): next(b for b in seq.get_bindings() if not (b.get_parent() and b.get_parent().is_valid())).remove()
for t in list(seq.get_tracks()): seq.remove_track(t)
F=unreal.FrameNumber; seq.set_display_rate(unreal.FrameRate(30,1)); cuts=seq.add_track(unreal.MovieSceneCameraCutTrack); BIG=1.15
stone=paint("Stone",(.09,.088,.085)); box("Floor",(0,0,-10),(3000,3600,20),stone); box("Back",(0,-900,450),(3000,40,940),wall); box("SideA",(-1200,0,450),(40,3600,940),wall); box("SideB",(1200,0,450),(40,3600,940),wall)
spawn(unreal.PlayerStart,"Away",(0,6000,200)); box("AwayFloor",(0,6000,0),(400,400,20),stone)      # else the player's empty ball stands in the middle
for x in (-820,820):
    for y in (-700,-150,400): box(f"Pillar{x}{y}",(x,y,430),(110,110,900),stone,cyl)
rect("Key",(620,620,760),(0,60,200),15000,4200,220,260); rect("Fill",(-700,500,330),(0,60,160),2600,6800,400,400); rect("Rim",(-420,-680,640),(0,60,260),13000,7800,120,380); rect("Wash",(500,-500,700),(-200,-900,300),5000,5200,300,300)
g=spawn(unreal.SkeletalMeshActor,"Giant",(0,0,0)); g.skeletal_mesh_component.set_skeletal_mesh_asset(unreal.load_asset("/Game/Characters/Giant/SKM_Giant")); g.set_actor_scale3d(V(BIG,BIG,BIG))
him=spawn(unreal.load_asset("/Game/Characters/Elias/BP_Elias").generated_class(),"Man",(165,440,0),(0,161,0)); body=[c for c in him.get_components_by_class(unreal.SkeletalMeshComponent) if c.get_name()=="Body"][0]
clip=unreal.load_asset("/Game/Characters/Giant/Anims/G_attack"); n=int(round(clip.get_play_length()*30)); idle=unreal.load_asset("/Game/Characters/Elias/Anims/Acts/KIdle"); fr=0; PRE=20
def track(owner,comp):
    b=seq.add_possessable(owner); c=seq.add_possessable(comp); c.set_parent(b); return c.add_track(unreal.MovieSceneSkeletalAnimationTrack)
def put(t,a,b,anim,rate=1):
    s=t.add_section(); p=s.get_editor_property("params"); p.set_editor_property("animation",anim); w=p.get_editor_property("play_rate"); w.set_fixed_play_rate(rate); p.set_editor_property("play_rate",w); s.set_editor_property("params",p); s.set_range(a,b)
tg,tm=track(g,g.skeletal_mesh_component),track(him,body); log=[]
for k,(loc,look,fov) in enumerate((((0,930,115),(0,0,325),76),((1050,290,135),(0,130,235),66))):
    put(tg,fr,fr+PRE,clip,.001); put(tg,fr+PRE,fr+PRE+n,clip); cam=spawn(unreal.CameraActor,f"Cam{k}",loc); cam.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(V(*loc),V(*look)),False); cam.camera_component.set_editor_property("field_of_view",fov); cam.camera_component.set_editor_property("constrain_aspect_ratio",False)
    cm=seq.add_possessable(cam); st_=cm.add_track(unreal.MovieScene3DTransformTrack).add_section(); st_.set_range(fr,fr+PRE+n); ch=st_.get_all_channels(); q=unreal.MathLibrary.find_look_at_rotation(V(*loc),V(*look)); hit=fr+PRE+90      # the ground shakes when he lands: hard, then gone in half a second
    for f in range(fr,fr+PRE+n):
        e=math.exp(-(f-hit)/6)*(f>=hit); [c.add_key(F(f),float(x),interpolation=unreal.MovieSceneKeyInterpolation.LINEAR) for c,x in zip(ch[:6],(loc[0],loc[1],loc[2]-7*e*math.cos((f-hit)*2.4),q.roll+.9*e*math.sin((f-hit)*1.9),q.pitch+1.1*e*math.cos((f-hit)*2.7),q.yaw+.5*e*math.sin((f-hit)*2.2)))]
    s=cuts.add_section(); s.set_range(fr,fr+PRE+n); s.set_camera_binding_id(seq.get_binding_id(cm)); log.append(f"shot {k} {fr+PRE} {fr+PRE+n}"); fr+=PRE+n
put(tm,0,fr,idle); seq.set_playback_start(0); seq.set_playback_end(fr+10)
pp=spawn(unreal.PostProcessVolume,"Post",(0,0,0)); pp.set_editor_property("unbound",True); st=pp.get_editor_property("settings")
for a,b in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL,auto_exposure_apply_physical_camera_exposure=False,auto_exposure_bias=-4.4,vignette_intensity=.3,bloom_intensity=.2,motion_blur_amount=.35).items(): st.set_editor_property("override_"+a,True); st.set_editor_property(a,b)
pp.set_editor_property("settings",st)
ls=spawn(unreal.LevelSequenceActor,"Play",(0,0,0)); ls.set_sequence(seq); ps=ls.get_editor_property("playback_settings"); ps.set_editor_property("auto_play",True); ls.set_editor_property("playback_settings",ps)
EAL.save_loaded_asset(seq); les.save_current_level(); "\n".join(log+[str(fr)])
