import unreal, json, math
DIR="/Game/Test"; MAP=DIR+"/L_GiantMoves"; SEQ=DIR+"/S_GiantMoves"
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
seq=unreal.load_asset(SEQ) if EAL.does_asset_exist(SEQ) else unreal.AssetToolsHelpers.get_asset_tools().create_asset("S_GiantMoves",DIR,unreal.LevelSequence,unreal.LevelSequenceFactoryNew())
while seq.get_bindings(): next(b for b in seq.get_bindings() if not (b.get_parent() and b.get_parent().is_valid())).remove()
for t in list(seq.get_tracks()): seq.remove_track(t)
F=unreal.FrameNumber; seq.set_display_rate(unreal.FrameRate(30,1)); cuts=seq.add_track(unreal.MovieSceneCameraCutTrack); BIG=1.15
stone=paint("Stone",(.09,.088,.085)); box("Floor",(0,0,-10),(3000,3600,20),stone); box("Back",(0,-1750,450),(3000,40,940),wall); box("SideA",(-1200,0,450),(40,3600,940),wall); box("SideB",(1200,0,450),(40,3600,940),wall)
spawn(unreal.PlayerStart,"Away",(0,6000,200)); box("AwayFloor",(0,6000,0),(400,400,20),stone)      # else the player's empty ball stands in the middle
for x in (-820,820):
    for y in (-700,-150,400): box(f"Pillar{x}{y}",(x,y,430),(110,110,900),stone,cyl)
rect("Key",(620,620,760),(0,60,200),15000,4200,220,260); rect("Fill",(-700,500,330),(0,60,160),2600,6800,400,400); rect("Rim",(-420,-680,640),(0,60,260),13000,7800,120,380); rect("Wash",(500,-500,700),(-200,-900,300),5000,5200,300,300); rect("Far",(420,-900,760),(-60,-1350,150),11000,4600,300,300); rect("FarRim",(-700,-1600,700),(-60,-1000,200),8000,7800,200,300)
g=spawn(unreal.SkeletalMeshActor,"Giant",(0,0,0)); g.skeletal_mesh_component.set_skeletal_mesh_asset(unreal.load_asset("/Game/Characters/Giant/SKM_Giant")); g.set_actor_scale3d(V(BIG,BIG,BIG))
him=spawn(unreal.load_asset("/Game/Characters/Elias/BP_Elias").generated_class(),"Man",(165,440,0),(0,161,0)); body=[c for c in him.get_components_by_class(unreal.SkeletalMeshComponent) if c.get_name()=="Body"][0]
idle=unreal.load_asset("/Game/Characters/Elias/Anims/Acts/KIdle"); fr=0; PRE=12; log=[]
def track(owner,comp):
    b=seq.add_possessable(owner); c=seq.add_possessable(comp); c.set_parent(b); return b,c.add_track(unreal.MovieSceneSkeletalAnimationTrack)
def put(t,a,b,anim,rate=1):
    s=t.add_section(); p=s.get_editor_property("params"); p.set_editor_property("animation",anim); w=p.get_editor_property("play_rate"); w.set_fixed_play_rate(rate); p.set_editor_property("play_rate",w); s.set_editor_property("params",p); s.set_range(a,b)
(bg,tg),(bm,tm)=track(g,g.skeletal_mesh_component),track(him,body); place=bg.add_track(unreal.MovieScene3DTransformTrack).add_section(); pc=place.get_all_channels()
# clip, where he starts, camera, looks at, lens, frame the ground shakes (from the clip's beats)
SHOTS=json.load(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())+"AnimFbx/giant/shots.json"))
for k,d in enumerate(SHOTS):
    clip=unreal.load_asset("/Game/Characters/Giant/Anims/G_"+d["clip"]); n=int(round(clip.get_play_length()*30)); loc,look,fov=d["cam"],d["look"],d["fov"]; put(tg,fr,fr+PRE,clip,.001); put(tg,fr+PRE,fr+PRE+n,clip)
    for c,x in zip(pc[:9],(*d["at"],0,0,d.get("yaw",0),BIG,BIG,BIG)): c.add_key(F(fr),float(x),interpolation=unreal.MovieSceneKeyInterpolation.CONSTANT)
    cam=spawn(unreal.CameraActor,f"Cam{k}",loc); cam.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(V(*loc),V(*look)),False); cam.camera_component.set_editor_property("field_of_view",fov); cam.camera_component.set_editor_property("constrain_aspect_ratio",False)
    cm=seq.add_possessable(cam); st_=cm.add_track(unreal.MovieScene3DTransformTrack).add_section(); st_.set_range(fr,fr+PRE+n); ch=st_.get_all_channels(); q=unreal.MathLibrary.find_look_at_rotation(V(*loc),V(*look))
    for f in range(fr,fr+PRE+n):
        if d.get("follow"): q=unreal.MathLibrary.find_look_at_rotation(V(*loc),V(*d["follow"][min(max(f-fr-PRE,0),len(d["follow"])-1)]))
        x=[loc[0],loc[1],loc[2],q.roll,q.pitch,q.yaw]
        for at,hard in d["shake"]:
            u=f-fr-PRE-at; e=hard*math.exp(-u/6)*(u>=0); x=[x[0],x[1],x[2]-7*e*math.cos(u*2.4),x[3]+.9*e*math.sin(u*1.9),x[4]+1.1*e*math.cos(u*2.7),x[5]+.5*e*math.sin(u*2.2)]
        for c,v in zip(ch[:6],x): c.add_key(F(f),float(v),interpolation=unreal.MovieSceneKeyInterpolation.LINEAR)
    s=cuts.add_section(); s.set_range(fr,fr+PRE+n); s.set_camera_binding_id(seq.get_binding_id(cm)); log.append(f"{d['clip']} {fr+PRE} {fr+PRE+n}"); fr+=PRE+n
place.set_range(0,fr+10); put(tm,0,fr,idle); seq.set_playback_start(0); seq.set_playback_end(fr+10)
pp=spawn(unreal.PostProcessVolume,"Post",(0,0,0)); pp.set_editor_property("unbound",True); st=pp.get_editor_property("settings")
for a,b in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL,auto_exposure_apply_physical_camera_exposure=False,auto_exposure_bias=-4.4,vignette_intensity=.3,bloom_intensity=.2,motion_blur_amount=.35).items(): st.set_editor_property("override_"+a,True); st.set_editor_property(a,b)
pp.set_editor_property("settings",st)
ls=spawn(unreal.LevelSequenceActor,"Play",(0,0,0)); ls.set_sequence(seq); ps=ls.get_editor_property("playback_settings"); ps.set_editor_property("auto_play",True); ls.set_editor_property("playback_settings",ps)
EAL.save_loaded_asset(seq); les.save_current_level(); "\n".join(log+[str(fr)])
