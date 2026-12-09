"""Supplemental UI QA for the exact Build 56 APK; no runtime source changes."""
from pathlib import Path
import os, re, subprocess, sys, time, xml.etree.ElementTree as ET
CHARACTER_ENABLED=os.environ.get('GEMBLADE_CHARACTER')=='1'
REFERENCE_ENABLED=os.environ.get('GEMBLADE_CHARACTER_REFERENCE')=='1'

PKG='com.gemblade.skies'
OUT=Path('qa-evidence'); OUT.mkdir(exist_ok=True)
def adb(*a): return subprocess.check_output(['adb',*a],stderr=subprocess.STDOUT,timeout=45)
def shell(*a): return adb('shell',*a)
def log(tag): return adb('logcat','-b','main','-d','-s',tag+':I','*:S')
def process_id():
    pid=shell('pidof',PKG).strip()
    assert pid, 'Game process missing'
    return pid
def loader_starts():
    return (log('GembladeLoad').count(b'begin generation='),log('GembladeGameLoad').count(b'begin generation='))
def save(name,data): (OUT/name).write_bytes(data)
def shot(name): save(name+'.png',adb('exec-out','screencap','-p'))
def poll(fn,label,seconds=25):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        result=fn()
        if result: return result
        time.sleep(.4)
    raise AssertionError(label)
def ui(tag):
    shell('rm','-f','/sdcard/gemblade-qa.xml')
    shell('uiautomator','dump','/sdcard/gemblade-qa.xml')
    data=adb('exec-out','cat','/sdcard/gemblade-qa.xml')
    save(tag+'.xml',data)
    nodes=[n.attrib for n in ET.fromstring(data).iter('node')]
    # Recover only confirmed Pixel Launcher ANR; retain evidence, never suppress a game error.
    title=next((n for n in nodes if n.get('package')=='android' and n.get('resource-id')=='android:id/alertTitle' and n.get('text')=="Pixel Launcher isn't responding"),None)
    close=next((n for n in nodes if n.get('package')=='android' and n.get('resource-id')=='android:id/aerr_close' and n.get('text')=='Close app' and n.get('clickable')=='true'),None)
    if title and close and REFERENCE_ENABLED:
        events=adb('logcat','-b','events','-d')
        last=shell('dumpsys','activity','lastanr')
        assert b'com.google.android.apps.nexuslauncher' in last,'Unconfirmed launcher ANR'
        assert not any(PKG.encode() in l and (b'am_anr' in l or b'am_crash' in l) for l in events.splitlines()),'Game ANR/crash before launcher recovery'
        recoveries=list(OUT.glob('launcher-anr-*.xml'))
        if len(recoveries)>=2:raise AssertionError('Repeated launcher ANR')
        prefix='launcher-anr-'+str(len(recoveries)+1)
        save(prefix+'.xml',data);save(prefix+'-lastanr.txt',last);save(prefix+'-events.txt',events);shot(prefix)
        tap(close)
        return []
    return nodes
def node(tag,predicate):
    def find():
        try: return next((n for n in ui(tag) if predicate(n)),None)
        except (ET.ParseError,subprocess.CalledProcessError): return None
    return poll(find,'Missing UI node '+tag)
def text(label,tag): return node(tag,lambda n:n.get('text')==label and n.get('package')==PKG)
def byid(id,tag): return node(tag,lambda n:n.get('resource-id')==PKG+':id/'+id)
def center(n):
    l,t,r,b=map(int,re.findall(r'\d+',n['bounds']))
    assert r>l and b>t,n
    return (l+r)//2,(t+b)//2
def tap(n):
    x,y=center(n);shell('input','tap',str(x),str(y));time.sleep(.35)
def slider(label,tag,fraction):
    n=node(tag,lambda n:n.get('content-desc')==label and n.get('class')=='android.widget.SeekBar')
    l,t,r,b=map(int,re.findall(r'\d+',n['bounds']))
    shell('input','tap',str(round(l+(r-l)*fraction)),str((t+b)//2));time.sleep(.35)
    return node(tag+'-value',lambda n:re.fullmatch(re.escape(label)+r' \d+%',n.get('text','')) is not None)
def prefs():
    raw=adb('exec-out','run-as',PKG,'cat','shared_prefs/title_preferences.xml')
    return {n.get('name'):n.get('value') for n in ET.fromstring(raw)}
def launch(*extra):
    shell('am','start','-W','-f','0x10200000','-a','android.intent.action.MAIN','-c','android.intent.category.LAUNCHER','-n',PKG+'/.MainActivity',*extra)
def cold(*extra):
    shell('am','force-stop',PKG)
    shell('run-as',PKG,'mkdir','-p','files')
    shell('run-as',PKG,'rm','-f','files/capture_initial_done','files/capture_game_done')
    adb('logcat','-b','main','-c')
    launch(*extra)
def acknowledge(stage): shell('run-as',PKG,'touch','files/capture_'+stage+'_done')
def haptic_rows(): return re.findall(rb'control=(\w+) enabled=(true|false) dispatched=(true|false)',log('GembladeHaptic'))
def assert_haptic(control,enabled,delivered):
    assert (control.encode(),str(enabled).lower().encode(),str(delivered).lower().encode()) in haptic_rows(),control
def open_settings(tag): tap(byid('settings',tag+'-open'));text('ตั้งค่า',tag+'-heading')
def close_settings(tag,save_changes=False):
    tap(text('บันทึก' if save_changes else 'ยกเลิก',tag+'-action'));byid('start_game',tag+'-title')
def toggle(label,tag,desired):
    n=text(label,tag+'-before')
    if n.get('checked')!=str(desired).lower():tap(n)
    assert text(label,tag+'-after').get('checked')==str(desired).lower(),label
def memory_snapshot(tag):
    import json
    pid=process_id()
    raw=shell('dumpsys','meminfo',PKG)
    save(tag+'-meminfo.txt',raw)
    pss=re.search(rb'TOTAL PSS:\s*(\d+)',raw) or re.search(rb'(?m)^\s*TOTAL\s+(\d+)\s+',raw)
    rss=re.search(rb'TOTAL RSS:\s*(\d+)',raw)
    assert pss and int(pss.group(1))>0,'No process PSS in dumpsys meminfo'
    assert process_id()==pid,'Process restarted during memory sample'
    data={'pid':pid.decode(),'pss_kib':int(pss.group(1)),'rss_kib':int(rss.group(1)) if rss else None}
    save(tag+'-memory.json',json.dumps(data,indent=2).encode())
    return data
def assert_auto_entry(tag):
    text('สร้างตัวละคร',tag+'-automatic-heading')
    assert not any(n.get('text')=='ตกลง' for n in ui(tag+'-auto-no-confirm')),tag+' unexpected confirmation'
    data=log('GembladeGameLoad')
    completed=re.findall(rb'complete_100 generation=(\d+) confirmation=false',data)
    transitions=re.findall(rb'auto_transition generation=(\d+) confirmation=false',data)
    assert completed and completed==transitions and len(set(transitions))==len(transitions),tag+' missing or duplicate auto transition'
    save(tag+'-game-auto.txt',data)
def return_after_confirmation(tag):
    assert_auto_entry(tag)
    if CHARACTER_ENABLED:
        text('สร้างตัวละคร',tag+'-character-heading')
        node(tag+'-character-field',lambda n:n.get('class')=='android.widget.EditText' and n.get('content-desc')=='กรอกชื่อตัวละคร')
        if REFERENCE_ENABLED:
            node(tag+'-character-random',lambda n:n.get('content-desc')=='สุ่ม' and n.get('clickable')=='true')
            text('เริ่มเล่น',tag+'-character-confirm')
            text('ตั้งชื่อตัวละคร',tag+'-character-name-title')
            text('กฎการตั้งชื่อ',tag+'-character-rules')
            text('ความยาว 3 – 16 ตัวอักษร',tag+'-character-length')
            text('ภาษาไทย อังกฤษ และตัวเลข (0–9)',tag+'-character-alphabet')
            assert b'opened dedicated_reference_scene=true' in log('GembladeCharacter'),'Not the dedicated screen'
            fit=re.findall(rb'safe width=(\d+) height=(\d+) viewport=(\d+) keyboard=false logo=(\d+),(\d+) play=(\d+),(\d+)',log('GembladeCharacterLayout'))
            assert fit,'No measured safe viewport geometry'
            w,h,viewport,lt,lb,pt,pb=map(int,fit[-1])
            assert h==viewport and 0<lt<lb<pt<pb<=h,('Unsafe viewport',fit[-1])
            save(tag+'-safe-layout.txt',log('GembladeCharacterLayout'))
            art=log('GembladeCharacterArt')
            bounds=re.findall(rb'fidelity63 width=(\d+) height=(\d+) hero_top=([\d.]+) hero_bottom=([\d.]+) static_layer=separate',art)
            assert bounds,'No separate static layer or measured hero geometry'
            aw,ah,top,bottom=bounds[-1]
            assert int(aw)==w and int(ah)==h and 303<=float(top)<float(bottom)<=840,('Unsafe hero bounds',bounds[-1])
            assert b'fidelity64 dedicated_controls=9 native=true stage=65,704,799,851' in art,'Missing Build 64 native control integration'
            assert b'fidelity65 material_bevels=true text_fit=true' in art,'Missing Build 65 materials integration'
            assert b'fidelity66 stage=72,711,792,853 adaptive_atlas=true' in art,'Missing Build 66 stage integration'
            assert b'fidelity67 relief=true contact_shadow=true enhanced_gold=true' in art,'Missing Build 67 material integration'
            assert b'fidelity68 stage_crest=true localized_armor=true explicit_retirement=true' in art,'Missing Build 68 lifecycle/art integration'
            assert b'fidelity69 stage_glints=true material_relief=true lifecycle_preserved=true' in art,'Missing Build 69 integration'
            assert b'fidelity70 rendered_assets=5 native=true previous_fx=true' in art,'Missing new rendered material integration'
            assert b'fidelity71 painted_scene=true restored_stage=true cleaned_hero=true landmarks_preserved=true' in art,'Missing Build 71 painted layers'
            assert b'fidelity72 curved_banner=true contour_refined=true style_cache=true clipped_scene=true' in art,'Missing Build 72 integration'
            assert b'fidelity73 uniform_sky=true luminous_stage=true crystal_light=true' in art,'Missing Build 73 integration'
            assert b'fidelity81 beginner_cloth=true tier=1 user_art=true hero=482x498 blink=90x44 boot_anchor=488 cape=left' in art,'Missing verified Tier 01 Beginner Cloth hero integration'
            assert b'fidelity75 panel=814x631 crystal=389x146 native=true enlarged_hero=true stage=72,705,792,852' in art,'Missing Build 75 verified native artwork'
            assert b'fidelity77 heading_material=true secondary_material=true stage=62,705,802,852 logo_original=true' in art,'Missing Build 77 control artwork'
            assert b'fidelity78 curved_gold=true hero_height_limit=460 crystal_specular=true' in art,'Missing Build 78 art'
            assert b'fidelity82 stage_light=true boot_reflection=true bounded_ambient=true beginner_unchanged=true' in art,'Missing Build 82 reflection integration'
            dirty=re.findall(rb'ambient82 width=(\d+) height=(\d+) dirty_bottom=(\d+)',art)
            assert dirty,'Missing ambient redraw bounds'
            dw,dh,db=map(int,dirty[-1])
            assert (dw,dh)==(w,h) and db==(dh*860+1535)//1536 and 0<db<dh,('Unexpected ambient dirty rectangle',dirty[-1])
            save(tag+'-hero-bounds.txt',art)
        else:
            text('สุ่ม',tag+'-character-random')
            text('ยืนยัน',tag+'-character-confirm')
        if REFERENCE_ENABLED:
            motion=prefs().get('motion','true')=='true'
            if motion:
                poll(lambda:b'rendered cycle=' in log('GembladeCharacterBlink'),'No rendered character blink',8)
                poll(lambda:b'closed cycle=' in log('GembladeCharacterBlink'),'No fully closed eyelid frame',12)
                save(tag+'-blink.txt',log('GembladeCharacterBlink'))
            else:
                assert b'rendered cycle=' not in log('GembladeCharacterBlink'),'Blink rendered with Motion disabled'
            mem_before=memory_snapshot(tag+'-before-fx')
            before=log('GembladeCharacterStart')
            tap(node(tag+'-effect-random',lambda n:n.get('content-desc')=='สุ่ม' and n.get('clickable')=='true'))
            tap(text('เริ่มเล่น',tag+'-effect-start'))
            if motion: shot(tag+'-start-effect')
            text('บันทึกตัวละครแล้ว',tag+'-effect-saved')
            raw=adb('exec-out','run-as',PKG,'cat','shared_prefs/character_profile.xml')
            profile={n.get('name'):n.text for n in ET.fromstring(raw)}
            assert profile.get('equipment_v1')=='2|cloth_armor,cloth_boots,cloth_cape,cloth_gloves,cloth_weapon|cloth_weapon,cloth_armor,-,cloth_cape,cloth_gloves,cloth_boots','Starter equipment missing or unexpected item granted'
            save(tag+'-equipment-profile.xml',raw)
            after=log('GembladeCharacterStart')
            assert after.count(b'started motion=')==before.count(b'started motion=')+1,'Missing or duplicate start effect'
            assert (b'started motion='+str(motion).lower().encode()) in after,'Motion preference ignored'
            results=re.findall(rb'completed cancelled=false frames=(\d+) elapsed_ms=(\d+)',after)
            assert results,'No successful effect completion'
            frames,elapsed=map(int,results[-1])
            if motion: assert frames>0 and elapsed>=750,('Animation did not render or finished early',frames,elapsed)
            else: assert frames==0,('Motion disabled but frames drawn',frames)
            timing=re.findall(rb'timing first_frame_ms=(\d+) max_gap_ms=(\d+) frames=(\d+)',after)
            assert timing and int(timing[-1][2])==frames,'Missing animation timing data'
            assert b'scheduler=vsync_guarded duration_ms=780' in after,'Missing guarded vsync scheduler'
            assert b'scheduler74=restored_vsync_callback' in after,'Missing restored guarded vsync callback'
            assert b'fidelity78 gold_bloom=true sword_pixels_preserved=true' in after,'Missing enhanced FX'
            assert b'home_locked=true' in after,'Home gate not preserved'
            ready=re.findall(rb'atlas_ready cells=32 cell=(\d+)x(\d+) native_button=true bytes=(\d+) tier=(\d+) width=(\d+)',after)
            assert ready,'Missing adaptive independent FX atlas'
            aw,ah,allocated,tier,button_width=map(int,ready[-1])
            expected_tier=0 if button_width<=300 else 1 if button_width<=520 else 2
            expected_sizes=[(240,106),(320,142),(389,172)]
            assert tier==expected_tier and (aw,ah)==expected_sizes[tier],('Wrong atlas tier',ready[-1])
            assert allocated==aw*ah*32*4,('Unexpected decoded atlas bytes',allocated)
            assert allocated<=389*172*32*4
            if tag.startswith('tier-compact-'):assert tier==0,('Expected compact runtime tier',ready[-1])
            if tag.startswith('tier-full-'):assert tier==2,('Expected full runtime tier',ready[-1])
            if tag=='game-return':assert tier==1,('Expected balanced runtime tier',ready[-1])
            save(tag+'-atlas-memory.txt',after)
            atlas=re.findall(rb'atlas_result distinct=(\d+) cells=32',after)
            assert atlas and (0<int(atlas[-1])<=min(32,frames) if motion else int(atlas[-1])==0),'Atlas frame evidence invalid'
            save(tag+'-character-start-effect.txt',after)
            if motion:
                # Three repetitions with the same persisted name and viewport.
                # Report variation, rather than asserting a speedup from one run.
                for attempt in range(2):
                    prev=log('GembladeCharacterStart')
                    completed=prev.count(b'completed cancelled=false')
                    tap(text('เริ่มเล่น',tag+'-benchmark-'+str(attempt)))
                    poll(lambda:log('GembladeCharacterStart').count(b'completed cancelled=false')>completed,'Repeat FX did not complete',8)
                    text('บันทึกตัวละครแล้ว',tag+'-benchmark-saved-'+str(attempt))
                benchmark=log('GembladeCharacterStart')
                rows=re.findall(rb'completed cancelled=false frames=(\d+) elapsed_ms=(\d+)',benchmark)[-3:]
                gaps=re.findall(rb'timing first_frame_ms=(\d+) max_gap_ms=(\d+) frames=(\d+)',benchmark)[-3:]
                cells=re.findall(rb'atlas_result distinct=(\d+) cells=32',benchmark)[-3:]
                assert len(rows)==len(gaps)==len(cells)==3
                assert all(int(f)>0 and int(ms)>=750 for f,ms in rows)
                assert all(0<int(c)<=min(32,int(row[0])) for c,row in zip(cells,rows))
                from statistics import median
                data={'runs':[(int(f),int(ms),int(first),int(gap),int(c)) for (f,ms),(first,gap,_),c in zip(rows,gaps,cells)],'columns':['draws','elapsed_ms','first_frame_ms','max_gap_ms','distinct_atlas_cells']}
                data['median']=[median(x) for x in zip(*data['runs'])]
                work=log('GembladeCharacterArt')
                counts=re.findall(rb'fx_scene_work draws=(\d+) rejected=(\d+)',work)[-3:]
                assert len(counts)==3,'Missing scene workload evidence'
                data['scene_work']=[{'draws':int(d),'clip_rejects':int(r)} for d,r in counts]
                save(tag+'-fx-scene-work.txt',work)
                data['comparison_distinct_cells']={'build70':{0:31,1:30,2:27}[tier],
                                                   'build71':{0:31,1:21,2:22}[tier],
                                                   'build72':{0:30,1:22,2:24}[tier],
                                                   'build73':{0:25,1:17,2:17}[tier],
                                                   'build74':{0:30,1:21,2:23}[tier],
                                                   'build75':{0:29,1:21,2:23}[tier],
                                                   'build76':{0:30,1:26,2:27}[tier],
                                                   'build77':{0:29,1:22,2:24}[tier],
                                                   'build78':{0:31,1:21,2:23}[tier],
                                                   'build81':{0:31,1:21,2:23}[tier],
                                                   'build82':data['median'][4]}
                data['atlas']={'tier':tier,'cell':[aw,ah],'bytes':allocated,'full_bytes':389*172*32*4,'button_width':button_width}
                data['process_memory_before']=mem_before
                data['process_memory_after']=memory_snapshot(tag+'-after-fx')
                assert data['process_memory_before']['pid']==data['process_memory_after']['pid'],'Process changed during benchmark'
                import json
                save(tag+'-fx-benchmark.json',json.dumps(data,indent=2).encode())
                save(tag+'-fx-benchmark-log.txt',benchmark)
        back=text('กลับ',tag+'-character-back')
        shot(tag+'-character')
        tap(back)
    byid('start_game',tag+'-title')
def main():
    time.sleep(30)
    adb('install','-r',sys.argv[1]);shell('pm','clear',PKG)
    shell('settings','put','system','haptic_feedback_enabled','1')
    shell('settings','put','global','animator_duration_scale','1')
    adb('logcat','-b','events','-c')
    shell('wm','size','1080x2400')
    # Resource Loading: hold only using the existing bounded debug capture handshake.
    initial_extra=('--ez','capture_loading','true','--ez','capture_game_loading','true')
    cold(*initial_extra,'--ez','test_equipment_runtime','true')
    poll(lambda:b'PASS isolated=true icons=40 red_preview=true mixed=true rename=true invalid=true migration=true slots=6 schema=2 legacy_v1=true' in log('GembladeEquipmentQA'),'Android equipment persistence self-test',360)
    save('EQUIPMENT_RUNTIME_RESULT.txt',log('GembladeEquipmentQA'))
    poll(lambda:b'PASS weapons=7 unequipped=true face_unchanged=true unsupported_rejected=true' in log('GembladeWeaponQA'),'Android weapon compositor self-test',30)
    save('WEAPON_RUNTIME_RESULT.txt',log('GembladeWeaponQA'))
    for variant in ('none','cloth','leather','iron','mithril','dragon','crystal_knight','red_dragon'):
        save('weapon85-'+variant+'.png',adb('exec-out','run-as',PKG,'cat','cache/weapon85_qa/'+variant+'.png'))
    shell('run-as',PKG,'rm','-r','cache/weapon85_qa')
    poll(lambda:b'PASS headgear=5 combinations=40 unchanged_below_y111=true no_headgear_exact=true unsupported_rejected=true' in log('GembladeHeadgearQA'),'Android headgear compositor self-test',45)
    save('HEADGEAR_RUNTIME_RESULT.txt',log('GembladeHeadgearQA'))
    for variant in ('iron','mithril','crystal_knight','dragon','red_dragon','red_dragon_mixed','none'):
        save('headgear87-'+variant+'.png',adb('exec-out','run-as',PKG,'cat','cache/headgear87_qa/'+variant+'.png'))
    shell('run-as',PKG,'rm','-r','cache/headgear87_qa')
    poll(lambda:b'PASS armor_variants=7 combinations=14 protected_pixels=true exact_cloth=true unsupported_rejected=true' in log('GembladeArmorQA'),'Android armor compositor self-test',60)
    save('ARMOR_RUNTIME_RESULT.txt',log('GembladeArmorQA'))
    for variant in ('cloth','leather','iron','mithril','dragon','crystal_knight','red_dragon','red_dragon_mixed'):
        save('armor88-'+variant+'.png',adb('exec-out','run-as',PKG,'cat','cache/armor88_qa/'+variant+'.png'))
    shell('run-as',PKG,'rm','-r','cache/armor88_qa')
    poll(lambda:b'PASS cape_variants=7 combinations=16 protected_pixels=true exact_cloth=true sway_pose=true unsupported_rejected=true' in log('GembladeCapeQA'),'Android cape compositor self-test',60)
    save('CAPE_RUNTIME_RESULT.txt',log('GembladeCapeQA'))
    for variant in ('cloth','leather','iron','mithril','dragon','crystal_knight','red_dragon','red_dragon_mixed','red_dragon_sway','none'):
        save('cape89-'+variant+'.png',adb('exec-out','run-as',PKG,'cat','cache/cape89_qa/'+variant+'.png'))
    shell('run-as',PKG,'rm','-r','cache/cape89_qa')
    poll(lambda:b'PASS glove_variants=7 combinations=21 protected_pixels=true grip_unchanged=true exact_cloth=true unsupported_rejected=true' in log('GembladeGloveQA'),'Android glove compositor self-test',60)
    save('GLOVE_RUNTIME_RESULT.txt',log('GembladeGloveQA'))
    for variant in ('cloth','leather','iron','mithril','dragon','crystal_knight','red_dragon','red_dragon_mixed','red_dragon_unarmed'):
        save('glove90-'+variant+'.png',adb('exec-out','run-as',PKG,'cat','cache/glove90_qa/'+variant+'.png'))
    shell('run-as',PKG,'rm','-r','cache/glove90_qa')
    poll(lambda:b'PASS boot_variants=7 combinations=21 protected_pixels=true exact_cloth=true unsupported_rejected=true' in log('GembladeBootQA'),'Android boot compositor self-test',60)
    save('BOOT_RUNTIME_RESULT.txt',log('GembladeBootQA'))
    for variant in ('cloth','leather','iron','mithril','dragon','crystal_knight','red_dragon','red_dragon_mixed','red_dragon_unarmed'):
        save('boot91-'+variant+'.png',adb('exec-out','run-as',PKG,'cat','cache/boot91_qa/'+variant+'.png'))
    shell('run-as',PKG,'rm','-r','cache/boot91_qa')
    poll(lambda:b'PASS full_sets=7 mixed_sets=7 items=40 exact_cloth=true state_unchanged=true' in log('GembladeOutfitQA'),'Android full outfit self-test',60)
    save('OUTFIT_RUNTIME_RESULT.txt',log('GembladeOutfitQA'))
    for variant in ('cloth','leather','iron','mithril','dragon','crystal_knight','red_dragon'):
        for mode in ('full','mixed'):
            name=mode+'-'+variant+'.png'
            save('outfit92-'+name,adb('exec-out','run-as',PKG,'cat','cache/outfit92_qa/'+name))
    shell('run-as',PKG,'rm','-r','cache/outfit92_qa')
    poll(lambda:b'PASS full_sets=7 mixed_sets=7 protected_pixels=true alpha_unchanged=true exact_cloth=true' in log('GembladeMaterialQA'),'Android material refinement self-test',60)
    save('MATERIAL_RUNTIME_RESULT.txt',log('GembladeMaterialQA'))
    for variant in ('cloth','leather','iron','mithril','dragon','crystal_knight','red_dragon'):
        for mode in ('full','mixed'):
            name=mode+'-'+variant+'.png'
            save('material93-'+name,adb('exec-out','run-as',PKG,'cat','cache/material93_qa/'+name))
    shell('run-as',PKG,'rm','-r','cache/material93_qa')
    poll(lambda:b'PASS logical_replacement=true legacy_overlay_rejected=true release_ready=false' in log('GembladeReplacementQA'),'Android strict replacement contract',60)
    save('REPLACEMENT_CONTRACT_RESULT.txt',log('GembladeReplacementQA'))
    poll(lambda:b'PASS independent_base=true hand_poses=2 legacy_gate_closed=true' in log('GembladeNeutralDraftQA'),'Android neutral draft diagnostic',60)
    save('NEUTRAL_DRAFT_RUNTIME_RESULT.txt',log('GembladeNeutralDraftQA'))
    for pose in ('grip','relaxed'):
        save('neutral96-'+pose+'.png',adb('exec-out','run-as',PKG,'cat','cache/neutral96_qa/'+pose+'.png'))
    shell('run-as',PKG,'rm','-r','cache/neutral96_qa')
    poll(lambda:b'PASS subsets=32 history_independent=true no_legacy_fallback=true release_ready=false' in log('GembladeStarterDraftQA'),'Android starter removal draft',60)
    save('STARTER_DRAFT_RUNTIME_RESULT.txt',log('GembladeStarterDraftQA'))
    for n in ('full','empty','remove-weapon','remove-armor','remove-cape','remove-gloves','remove-boots'):
        save('starter97-'+n+'.png',adb('exec-out','run-as',PKG,'cat','cache/starter97_qa/'+n+'.png'))
    shell('run-as',PKG,'rm','-r','cache/starter97_qa')
    poll(lambda:b'PASS persisted_states=32 single_slot_pairs=80 re_equip=5 outside_mask_unchanged=true release_ready=false' in log('GembladeStarterAuditQA'),'Android persisted starter removal audit',120)
    save('STARTER_AUDIT_RUNTIME_RESULT.txt',log('GembladeStarterAuditQA'))
    poll(lambda:b'PASS candidates=7 states=16 transitions=64 pixel_pairs=128 release_ready=false' in log('GembladeGloveSetsQA'),'Android independent relaxed glove replacements',120)
    save('GLOVE_SETS_RUNTIME_RESULT.txt',log('GembladeGloveSetsQA'))
    for s in ('bare','cloth','leather','iron','mithril','dragon','crystal_knight','red_dragon'):
        save('glove105-'+s+'.png',adb('exec-out','run-as',PKG,'cat','cache/glove105_qa/'+s+'.png'))
    shell('run-as',PKG,'rm','-r','cache/glove105_qa')
    poll(lambda:b'PASS states=16 glove_pairs=128 pose_pairs=8 release_ready=false' in log('GembladeGripSetsQA'),'Android gripping glove replacement candidates',120)
    save('GRIP_SETS_RUNTIME_RESULT.txt',log('GembladeGripSetsQA'))
    for s in ('bare','cloth','leather','iron','mithril','dragon','crystal_knight','red_dragon'):
        for pose in ('grip','relaxed'):
            name=s+'-'+pose+'.png'
            save('grip106-'+name,adb('exec-out','run-as',PKG,'cat','cache/grip106_qa/'+name))
    shell('run-as',PKG,'rm','-r','cache/grip106_qa')
    poll(lambda:b'PASS weapon_candidates=7 states=64 weapon_pairs=512 release_ready=false' in log('GembladeWeaponSetsQA'),'Android independent weapon matrix',120)
    save('WEAPON_SETS_RUNTIME_RESULT.txt',log('GembladeWeaponSetsQA'))
    for s in ('bare','cloth','leather','iron','mithril','dragon','crystal_knight','red_dragon'):
        save('weapon107-'+s+'.png',adb('exec-out','run-as',PKG,'cat','cache/weapon107_qa/'+s+'.png'))
    shell('run-as',PKG,'rm','-r','cache/weapon107_qa')
    poll(lambda:b'PASS candidates=7 states=16 boot_pairs=128 exposed_lower_leg=0 release_ready=false' in log('GembladeBootSetsQA'),'Android independent boot matrix',120)
    save('BOOT_SETS_RUNTIME_RESULT.txt',log('GembladeBootSetsQA'))
    for s in ('bare','cloth','leather','iron','mithril','dragon','crystal_knight','red_dragon'):
        save('boot108-'+s+'.png',adb('exec-out','run-as',PKG,'cat','cache/boot108_qa/'+s+'.png'))
    shell('run-as',PKG,'rm','-r','cache/boot108_qa')
    poll(lambda:b'PASS candidates=5 states=12 headgear_pairs=72 release_ready=false' in log('GembladeHeadgearSetsQA'),'Android independent headgear matrix',120)
    save('HEADGEAR_SETS_RUNTIME_RESULT.txt',log('GembladeHeadgearSetsQA'))
    for s in ('bare','iron','mithril','dragon','crystal_knight','red_dragon'):
        save('headgear109-'+s+'.png',adb('exec-out','run-as',PKG,'cat','cache/headgear109_qa/'+s+'.png'))
    shell('run-as',PKG,'rm','-r','cache/headgear109_qa')
    poll(lambda:b'capture_ready step=18' in log('GembladeLoad'),'initial capture marker')
    text('กำลังโหลดทรัพยากร...','lifecycle-resource')
    poll(lambda:b'frame=1 phase_ms=' in log('GembladeResourceFx'),'resource animation')
    shot('resource-before-home')
    def background_loading(tag,extra,label,stage):
        pid=process_id();starts=loader_starts()
        before=log(tag)
        shell('input','keyevent','KEYCODE_HOME')
        poll(lambda:log(tag).count(b'stopped frames=')>before.count(b'stopped frames='),stage+' did not stop')
        stopped=log(tag);time.sleep(3)
        assert log(tag)==stopped,stage+' continued logging in background'
        launch(*extra)
        text(label,stage+'-resumed')
        poll(lambda:log(tag).count(b'resumed phase_ms=')>stopped.count(b'resumed phase_ms='),stage+' did not resume')
        resumed=log(tag)
        old_phase=re.findall(rb'stopped frames=\d+ phase_ms=(\d+)',stopped)
        new_phase=re.findall(rb'resumed phase_ms=(\d+)',resumed)
        assert old_phase and new_phase and old_phase[-1]==new_phase[-1],stage+' phase restarted or jumped'
        assert process_id()==pid and loader_starts()==starts,stage+' restarted instead of resuming'
        shot(stage+'-after-home')
        save(stage+'-lifecycle.txt',resumed)
    background_loading('GembladeResourceFx',initial_extra,'กำลังโหลดทรัพยากร...','resource')
    acknowledge('initial')
    byid('start_game','lifecycle-title')
    # Title: observe periodic render samples; none should accumulate while backgrounded.
    poll(lambda:b'redraw_hz=' in log('GembladeRender'),'title render sample',20)
    title_pid=process_id();title_starts=loader_starts()
    shell('input','keyevent','KEYCODE_HOME');time.sleep(1)
    paused=log('GembladeRender');time.sleep(7)
    assert log('GembladeRender')==paused,'title render samples continued in background'
    launch(*initial_extra);byid('start_game','title-resumed')
    poll(lambda:log('GembladeRender').count(b'redraw_hz=')>paused.count(b'redraw_hz='),'title did not resume',20)
    assert process_id()==title_pid and loader_starts()==title_starts,'title restarted instead of resuming'
    save('title-lifecycle.txt',log('GembladeRender'))
    # Haptics enabled/disabled for both sliders and audio checkboxes.
    open_settings('haptic-enabled')
    toggle('การสั่นตอบสนอง','haptic-on',True)
    tap(text('เพลงพื้นหลัง','enabled-music'));tap(text('เสียงปุ่ม','enabled-sound'))
    slider('ระดับเสียงเพลง','enabled-bgm',.23);slider('ระดับเสียงเอฟเฟกต์','enabled-sfx',.82)
    for key in ('music_check','sound_check','music_slider','sound_slider'):assert_haptic(key,True,True)
    toggle('การสั่นตอบสนอง','haptic-off',False)
    tap(text('เพลงพื้นหลัง','disabled-music'));tap(text('เสียงปุ่ม','disabled-sound'))
    slider('ระดับเสียงเพลง','disabled-bgm',.76);slider('ระดับเสียงเอฟเฟกต์','disabled-sfx',.25)
    for key in ('music_check','sound_check','music_slider','sound_slider'):assert_haptic(key,False,False)
    toggle('การสั่นตอบสนอง','haptic-restore',True)
    close_settings('haptic-save',True);baseline=prefs()
    open_settings('cancel')
    tap(text('เพลงพื้นหลัง','cancel-music'));slider('ระดับเสียงเพลง','cancel-volume',.35)
    close_settings('cancel');assert prefs()==baseline,'Cancel changed saved settings'
    save('haptic-enabled-disabled.txt',log('GembladeHaptic'))
    # Capture actual held-button artwork. Screenshots are visual evidence only;
    # no assertion of the exact scale from a different pressed-state raster.
    info_button=byid('game_info','press-before');x,y=center(info_button)
    shot('press-idle')
    hold=subprocess.Popen(['adb','shell','input','swipe',str(x),str(y),str(x),str(y),'3500'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    try:
        time.sleep(.65)
        assert hold.poll() is None,'Input hold ended before screenshot'
        shot('press-held')
    finally:
        hold_output,_=hold.communicate(timeout=15)
        save('press-command.txt',hold_output)
    assert hold.returncode==0,'Held input command failed'
    tap(text('ปิด','press-info-close'))
    byid('game_info','press-released');time.sleep(.3);shot('press-released')
    # Game Loading lifecycle, including gate and back navigation.
    tap(byid('start_game','game-start'))
    poll(lambda:b'capture_ready step=2' in log('GembladeGameLoad'),'game capture marker')
    text('กำลังโหลดทรัพยากร...','game-before-home')
    poll(lambda:b'frame=1 phase_ms=' in log('GembladeGameFx'),'game animation')
    background_loading('GembladeGameFx',initial_extra,'กำลังโหลดทรัพยากร...','game')
    # Finish the actual load in the background; transition only when foreground.
    previous=log('GembladeGameLoad').count(b'auto_transition generation=')
    shell('input','keyevent','KEYCODE_HOME')
    time.sleep(1)
    acknowledge('game')
    poll(lambda:b'auto_deferred_background generation=' in log('GembladeGameLoad'),'Completion did not defer in background')
    assert log('GembladeGameLoad').count(b'auto_transition generation=')==previous
    launch(*initial_extra)
    return_after_confirmation('game-return')
    # Motion OFF: persisted; no loading or title motion scheduler logs on cold launch.
    open_settings('motion-off');toggle('เอฟเฟกต์เคลื่อนไหว','motion-off-toggle',False);close_settings('motion-off-save',True)
    assert prefs()['motion']=='false'
    for w,h in ((864,1536),(1080,2340),(1080,2400)):
        size=f'{w}x{h}';shell('wm','size',size);cold(*initial_extra)
        poll(lambda:b'capture_ready step=18' in log('GembladeLoad'),size+' initial capture')
        text('กำลังโหลดทรัพยากร...',size+'-resource');shot(size+'-resource')
        time.sleep(3)
        resource_off=log('GembladeResourceFx')
        assert not any(marker in resource_off for marker in (b'resumed phase_ms=',b'frame=1 phase_ms=',b'cadence_ms=')),size+' resource motion with off preference'
        acknowledge('initial');byid('start_game',size+'-title');shot(size+'-title')
        open_settings(size+'-settings');shot(size+'-settings')
        for label in ('เพลงพื้นหลัง','เสียงปุ่ม','เอฟเฟกต์เคลื่อนไหว','การสั่นตอบสนอง','บันทึก','ยกเลิก'):text(label,size+'-settings-'+str(len(label)))
        close_settings(size+'-settings-close')
        tap(byid('game_info',size+'-info'));text('ปิด',size+'-info-close');shot(size+'-info');tap(text('ปิด',size+'-info-action'))
        # Title emits a sample only after five seconds of drawing. Observe beyond
        # that window with focus on Title, not while a dialog covers it.
        byid('start_game',size+'-motion-off-title');time.sleep(8)
        assert b'redraw_hz=' not in log('GembladeRender'),size+' title motion with off preference'
        tap(byid('start_game',size+'-game-start'))
        poll(lambda:b'capture_ready step=2' in log('GembladeGameLoad'),size+' game capture')
        text('กำลังโหลดทรัพยากร...',size+'-game-loading');shot(size+'-game-loading')
        time.sleep(3)
        game_off=log('GembladeGameFx')
        assert not any(marker in game_off for marker in (b'resumed phase_ms=',b'frame=1 phase_ms=',b'cadence_ms=')),size+' game motion with off preference'
        acknowledge('game');return_after_confirmation(size+'-title-return')
        for tag in ('GembladeResourceFx','GembladeRender','GembladeGameFx'):save(size+'-'+tag+'.txt',log(tag))
    # Real Compact and Full atlas coverage with Motion ON, not a debug override.
    # Existing three portrait screenshots and Motion OFF assertions stay intact.
    if REFERENCE_ENABLED:
        open_settings('tier-motion-restore')
        toggle('เอฟเฟกต์เคลื่อนไหว','tier-motion-on',True)
        close_settings('tier-motion-save',True)
        assert prefs()['motion']=='true'
        for tier_name,w,h in (('compact',640,1138),('full',1280,2276)):
            tag='tier-'+tier_name+'-'+str(w)+'x'+str(h)
            shell('wm','size',str(w)+'x'+str(h))
            cold(*initial_extra)
            poll(lambda:b'capture_ready step=18' in log('GembladeLoad'),tag+' resource ready')
            acknowledge('initial')
            tap(byid('start_game',tag+'-start'))
            poll(lambda:b'capture_ready step=2' in log('GembladeGameLoad'),tag+' game ready')
            acknowledge('game')
            assert_auto_entry(tag)
            return_after_confirmation(tag)
        import json
        evidence=[json.loads((OUT/(tag+'-fx-benchmark.json')).read_text()) for tag in
                  ('game-return','tier-compact-640x1138','tier-full-1280x2276')]
        assert {item['atlas']['tier'] for item in evidence}=={0,1,2},'Not all adaptive tiers exercised'
        save('ATLAS_ALL_TIERS_RESULT.json',json.dumps(evidence,indent=2).encode())
        # Observational comparison with previously recorded Build 67/68 medians.
        # No unpaired emulator benchmark is treated as a device FPS certificate.
        previous={0:[30,24],1:[22,16],2:[23,16]}
        comparison=[]
        for item in evidence:
            tier=item['atlas']['tier']
            distinct=item['median'][4]
            comparison.append({'tier':tier,'build67_distinct':previous[tier][0],
                               'build68_distinct':previous[tier][1],'build69_distinct':distinct,
                               'change_vs_build68':distinct-previous[tier][1],
                               'median_elapsed_ms':item['median'][1],
                               'median_first_frame_ms':item['median'][2],
                               'median_max_gap_ms':item['median'][3]})
        save('FX_PACING_COMPARISON.json',json.dumps(comparison,indent=2).encode())
        shell('wm','size','1080x2400')
    # Same-process, same-viewport character re-entry soak. Capture actual PSS/RSS
    # from the title after each exit; do not force GC or claim PSS proves no leak.
    if REFERENCE_ENABLED:
        import json
        shell('wm','size','1080x2400')
        cold(*initial_extra)
        poll(lambda:b'capture_ready step=18' in log('GembladeLoad'),'soak initial ready')
        acknowledge('initial')
        byid('start_game','soak-title-baseline')
        assert prefs()['motion']=='true'
        time.sleep(4)
        pid=process_id()
        baseline=memory_snapshot('soak-baseline')
        cycles=[]
        for i in range(1,21):
            tag='soak-'+str(i)
            assert process_id()==pid,'Process changed before re-entry'
            shell('run-as',PKG,'rm','-f','files/capture_game_done')
            gates=log('GembladeGameLoad').count(b'capture_ready step=2')
            retired=log('GembladeCharacterMemory').count(b'references=0')
            tap(byid('start_game',tag+'-start'))
            poll(lambda:log('GembladeGameLoad').count(b'capture_ready step=2')>gates,tag+' game loading ready')
            acknowledge('game')
            assert_auto_entry(tag)
            text('สร้างตัวละคร',tag+'-heading')
            active=memory_snapshot(tag+'-character')
            assert active['pid']==baseline['pid']
            completed=log('GembladeCharacterStart').count(b'completed cancelled=false')
            tap(node(tag+'-random',lambda n:n.get('content-desc')=='สุ่ม' and n.get('clickable')=='true'))
            tap(text('เริ่มเล่น',tag+'-play'))
            poll(lambda:log('GembladeCharacterStart').count(b'completed cancelled=false')>completed,tag+' FX completion',10)
            text('บันทึกตัวละครแล้ว',tag+'-saved')
            ep=adb('exec-out','run-as',PKG,'cat','shared_prefs/character_profile.xml')
            equipment=next(n.text for n in ET.fromstring(ep) if n.get('name')=='equipment_v1')
            assert equipment=='2|cloth_armor,cloth_boots,cloth_cape,cloth_gloves,cloth_weapon|cloth_weapon,cloth_armor,-,cloth_cape,cloth_gloves,cloth_boots','Starter equipment changed on re-entry'
            if i%2:
                tap(text('กลับ',tag+'-back'))
            else:
                shell('input','keyevent','KEYCODE_BACK')
            byid('start_game',tag+'-title')
            poll(lambda:log('GembladeCharacterMemory').count(b'references=0')==retired+1,tag+' owned resource retirement')
            records=re.findall(rb'retired scene_bytes=(\d+) atlas_bytes=(\d+) references=0',log('GembladeCharacterMemory'))
            assert records,tag+' retirement evidence missing'
            scene_bytes,atlas_bytes=map(int,records[-1])
            assert scene_bytes>=6564400+482*64*4 and atlas_bytes==5816320,('Unexpected retired character allocation',scene_bytes,atlas_bytes)
            time.sleep(2)
            idle=memory_snapshot(tag+'-title-idle')
            assert idle['pid']==baseline['pid'] and process_id()==pid,tag+' changed process'
            cycles.append({'cycle':i,'back':'native' if i%2 else 'system','character':active,'title_after_exit':idle,'released_reference_bytes':{'scene':scene_bytes,'atlas':atlas_bytes}})
            # Preserve partial evidence if a later cycle fails.
            save('CHARACTER_REENTRY_MEMORY_PARTIAL.json',json.dumps({'baseline_title':baseline,'cycles':cycles},indent=2).encode())
            if i in (5,10,15,20):
                time.sleep(3)
                cycles[-1]['checkpoint_title']=memory_snapshot(tag+'-checkpoint')
                assert cycles[-1]['checkpoint_title']['pid']==baseline['pid']
        # Observe detached effects without counting unrelated active title rendering.
        before_blink=log('GembladeCharacterBlink')
        before_fx=log('GembladeCharacterStart')
        time.sleep(8)
        assert log('GembladeCharacterBlink')==before_blink,'Character blink continued after retirement'
        assert log('GembladeCharacterStart')==before_fx,'Character FX continued after retirement'
        settled=memory_snapshot('soak-settled')
        assert settled['pid']==baseline['pid']
        assert len(cycles)==20,'Incomplete 20-cycle soak'
        from statistics import median
        early=[c['title_after_exit']['pss_kib'] for c in cycles[5:10]]
        late=[c['title_after_exit']['pss_kib'] for c in cycles[15:20]]
        report={'viewport':'1080x2400','baseline_title':baseline,'cycles':cycles,'settled_title':settled,
                'completed_cycles':len(cycles),'early_warm_median_pss_kib':median(early),
                'late_warm_median_pss_kib':median(late),'late_minus_early_median_pss_kib':median(late)-median(early),
                'post_warmup_pss_change_kib':cycles[-1]['title_after_exit']['pss_kib']-cycles[1]['title_after_exit']['pss_kib'],
                'settled_pss_change_from_baseline_kib':settled['pss_kib']-baseline['pss_kib'],
                'note':'Reference retirement and PID continuity checked; PSS/RSS observational, not proof of no leaks.'}
        save('CHARACTER_REENTRY_MEMORY_RESULT.json',json.dumps(report,indent=2).encode())
        save('CHARACTER_REENTRY_RETIREMENT.txt',log('GembladeCharacterMemory'))
    # Retry both failure UIs, and return with Back (actual normal reload, no mock APK).
    cold('--ez','test_initial_retry','true','--ez','test_game_retry','true')
    text('โหลดทรัพยากรไม่สำเร็จ','resource-retry-heading');shot('resource-retry')
    tap(text('ลองใหม่','resource-retry'));byid('start_game','resource-retry-return')
    tap(byid('start_game','game-retry-start'));text('โหลดทรัพยากรไม่สำเร็จ','game-retry-heading');shot('game-retry')
    tap(text('ลองใหม่','game-retry'));assert_auto_entry('game-retry')
    assert_haptic('resource_retry',True,True);assert_haptic('game_retry',True,True)
    shell('input','keyevent','KEYCODE_BACK');byid('start_game','back-from-game')
    save('retry-haptic.txt',log('GembladeHaptic'))
    events=adb('logcat','-b','events','-d');save('events.txt',events)
    assert not any(PKG.encode() in l and (b'am_anr' in l or b'am_crash' in l) for l in events.splitlines()),'game crash or ANR'
    if CHARACTER_ENABLED:
        (OUT/'CHARACTER_LAYOUT_RESULT.txt').write_text('PASS: name creation reachable, native name field and three controls visible, screenshots captured, Back returns to title at all three portrait sizes. Visual acceptance separate.\n')
    (OUT/'SUPPLEMENTAL_QA_RESULT.txt').write_text('PASS: exact Build 56 APK; additional four enabled and disabled haptic controls; cancel preserves settings; resource/title/game background-resume; motion-off all three at 3 sizes; settings/info/loading/gate screenshots at 3 sizes; both retry views and Back. Not physical haptic or display FPS certification.\n')
try: main()
finally:
    for name,args in [('final-logcat.txt',('logcat','-d')),('final-events.txt',('logcat','-b','events','-d'))]:
        try: save(name,adb(*args))
        except Exception: pass
    try: shell('wm','size','reset')
    except Exception: pass
