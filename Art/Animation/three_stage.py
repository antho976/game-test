import unreal, json, math
DIR="/Game/Test"; MAP=DIR+"/L_Moves"; SEQ=DIR+"/S_Moves"
EAL=unreal.EditorAssetLibrary; les=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); eas=unreal.get_editor_subsystem(unreal.EditorActorSubsystem); V=unreal.Vector
if EAL.does_asset_exist(MAP): les.load_level(MAP); [eas.destroy_actor(a) for a in eas.get_all_level_actors() if a.get_actor_label().startswith("TM_")]
else: les.new_level(MAP)
bottle=json.load(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())+"AnimFbx/new/bottle.json"))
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
    c.set_intensity(lumens); c.set_editor_property("use_temperature",True); c.set_temperature(kelvin); c.set_source_width(w); c.set_source_height(h); c.set_attenuation_radius(1300); c.set_editor_property("barn_door_angle",88)
seq=unreal.load_asset(SEQ) if EAL.does_asset_exist(SEQ) else unreal.AssetToolsHelpers.get_asset_tools().create_asset("S_Moves",DIR,unreal.LevelSequence,unreal.LevelSequenceFactoryNew())
while seq.get_bindings(): next(b for b in seq.get_bindings() if not (b.get_parent() and b.get_parent().is_valid())).remove()
for t in list(seq.get_tracks()): seq.remove_track(t)
FPS=30; PRE=20; seq.set_display_rate(unreal.FrameRate(FPS,1)); cuts=seq.add_track(unreal.MovieSceneCameraCutTrack); fr=0; log=[]; F=unreal.FrameNumber
def key(ch,f,v): ch.add_key(F(int(f)),float(v),interpolation=unreal.MovieSceneKeyInterpolation.LINEAR)
CAM=dict(Talk=((118,205,132),(6,-26,97),46),Reach=((255,235,150),(6,24,103),52),Hit=((115,400,140),(0,20,97),58))
for k,name in enumerate(("TalkOld","TalkNew","ReachOld","ReachNew","HitOld","HitNew")):
    kind=name[:-3]; X=k*3000
    at=lambda p: (p[0]+X,p[1],p[2])
    box(f"Floor{k}",at((0,0,-5)),(1100,1100,10),wall); box(f"Back{k}",at((0,-420,200)),(1100,10,420),wall); box(f"Side{k}",at((-420,0,200)),(10,1100,420),wall)
    rect(f"Key{k}",at((190,230,245)),at((0,0,110)),1500,4300,110,140); rect(f"Fill{k}",at((-250,200,160)),at((0,0,105)),380,6500,180,220); rect(f"Rim{k}",at((-160,-260,250)),at((0,0,120)),1100,7600,60,170); rect(f"Wash{k}",at((260,-150,300)),at((-60,-420,120)),500,5000,120,120)
    cls=unreal.load_asset("/Game/Characters/Elias/BP_Elias").generated_class(); him=spawn(cls,f"Him{k}",at((0,0,0))); body=[c for c in him.get_components_by_class(unreal.SkeletalMeshComponent) if c.get_name()=="Body"][0]
    if kind=="Talk":
        box(f"Top{k}",at((0,32,72)),(130,84,4),wood); [box(f"Leg{k}{i}",at((x,y,35)),(6,6,70),wood) for i,(x,y) in enumerate(((-58,-4),(58,-4),(-58,68),(58,68)))]
        box(f"Seat{k}",at((0,-48,42)),(44,42,4),wood); box(f"Rest{k}",at((0,-72,72)),(44,3,40),wood); [box(f"CL{k}{i}",at((x,y,20)),(4,4,40),wood) for i,(x,y) in enumerate(((-19,-30),(19,-30),(-19,-68),(19,-68)))]
    can=None
    if kind=="Reach":
        tr=bottle[name]; z=tr[0][2]-5.5; box(f"Top{k}",at((0,74,z-2)),(130,70,4),wood); [box(f"Leg{k}{i}",at((x,y,(z-4)/2)),(6,6,z-4),wood) for i,(x,y) in enumerate(((-58,45),(58,45),(-58,103),(58,103)))]
        can=box(f"Can{k}",at(tr[0][:3]),(7,7,11),tin,cyl)
    anim=unreal.load_asset(f"/Game/Characters/Elias/Anims/Acts/T{name}"); n=int(round(anim.get_play_length()*FPS)); start,end=fr,fr+PRE+n
    hb=seq.add_possessable(him); bb=seq.add_possessable(body); bb.set_parent(hb)
    t=bb.add_track(unreal.MovieSceneSkeletalAnimationTrack)
    for a,b,rate in ((start,start+PRE,.001),(start+PRE,end,1)):
        s=t.add_section(); p=s.get_editor_property("params"); p.set_editor_property("animation",anim); w=p.get_editor_property("play_rate"); w.set_fixed_play_rate(rate); p.set_editor_property("play_rate",w); s.set_editor_property("params",p); s.set_range(a,b)
    if can:
        cb=seq.add_possessable(can); ct=cb.add_track(unreal.MovieScene3DTransformTrack); s=ct.add_section(); s.set_range(0,end); ch=s.get_all_channels(); last=None
        for f,v in enumerate(tr):
            rot=unreal.MathLibrary.make_rot_from_zx(V(*v[3:6]),V(*v[6:9])); e=[rot.roll,rot.pitch,rot.yaw]
            if last: e=[a+360*round((b-a)/360) for a,b in zip(e,last)]
            last=e
            for c,x in zip(ch[:6],[v[0]+X,v[1],v[2],*e]): key(c,start+PRE+f,x)
        for c,x in zip(ch[6:9],(.07,.07,.11)): key(c,0,x)
    loc,look,fov=CAM[kind]; cam=spawn(unreal.CameraActor,f"Cam{k}",at(loc)); cam.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(V(*at(loc)),V(*at(look))),False); cam.camera_component.set_editor_property("field_of_view",fov); cam.camera_component.set_editor_property("constrain_aspect_ratio",False)
    cm=seq.add_possessable(cam); s=cuts.add_section(); s.set_range(start,end); s.set_camera_binding_id(seq.get_binding_id(cm)); log.append(f"{name} {start+PRE} {end}"); fr=end
seq.set_playback_start(0); seq.set_playback_end(fr+10)
pp=spawn(unreal.PostProcessVolume,"Post",(0,0,0)); pp.set_editor_property("unbound",True); st=pp.get_editor_property("settings")
for a,b in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL,auto_exposure_apply_physical_camera_exposure=False,auto_exposure_bias=-4.4,vignette_intensity=.2,bloom_intensity=.2,motion_blur_amount=.35).items(): st.set_editor_property("override_"+a,True); st.set_editor_property(a,b)
pp.set_editor_property("settings",st)
ls=spawn(unreal.LevelSequenceActor,"Play",(0,0,0)); ls.set_sequence(seq); ps=ls.get_editor_property("playback_settings"); ps.set_editor_property("auto_play",True); ls.set_editor_property("playback_settings",ps)
EAL.save_loaded_asset(seq); les.save_current_level(); "\n".join(log+[str(fr)])
