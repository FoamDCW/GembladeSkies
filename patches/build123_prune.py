"""Remove only superseded Character Creation WebP variants from the delivery tree.
The authoring repository and patch inputs are not changed. Fail closed on references.
"""
from pathlib import Path
import hashlib,json,re,sys
if sys.argv[1]=='--verify-apk':
    out=Path(sys.argv[2]);apk=Path(sys.argv[3])
    report=json.loads((out/'resource-prune.json').read_text())
    names=set(re.findall(r'\bdrawable/([A-Za-z0-9_]+)\b',(out/'apk-resources.txt').read_text()))
    assert names,'No drawable names in aapt2 dump'
    removed={r['resource'] for r in report['removed']}
    active=set(report['active_character_webp'])
    assert not removed&names,sorted(removed&names)
    assert active<=names,sorted(active-names)
    verified={'apk_bytes':apk.stat().st_size,'apk_sha256':hashlib.sha256(apk.read_bytes()).hexdigest(),'removed_absent':len(removed),'active_present':len(active),'apk_resource_table_verified':True}
    (out/'apk-resource-verification.json').write_text(json.dumps(verified,indent=2)+'\n')
    print('BUILD123 APK resource table PASS',verified)
    sys.exit(0)
root=Path(sys.argv[1]); out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
res=root/'app/src/main/res';art=res/'drawable-nodpi'
# Explicit historical files reviewed in Build 122, not a generic resource shrinker.
obsolete='''character114_back character114_play character114_start_atlas character114_start_balanced character114_start_compact character115_back character115_banner character115_environment character115_heading character115_panel character115_play character115_start_atlas character115_start_balanced character115_start_compact character70_back character70_banner character70_panel character70_play character70_stage character71_environment character71_hero character71_stage character72_banner character72_hero character72_panel character73_environment character73_play character73_stage character74_blink character74_hero character75_panel character75_play character77_back character77_banner character78_back character78_banner character78_play character78_start_atlas character78_start_balanced character78_start_compact character79_starter_blink character79_starter_hero character80_starter_blink character80_starter_hero character82_stage character118_environment character119_environment character120_environment character121_environment character124_environment character125_environment character_creation_back character_creation_blink character_creation_environment character_creation_hero character_creation_platform character_creation_play character_creation_start_atlas character_creation_start_balanced character_creation_start_compact'''.split()
active='''character116_back character116_banner character116_play character116_start_atlas character116_start_balanced character116_start_compact character117_heading character117_panel character118_stage character126_environment character81_beginner_blink character81_beginner_hero character82_boot_reflection'''.split()
assert len(obsolete)==len(set(obsolete)) and not set(obsolete)&set(active)
texts={p:p.read_text(encoding='utf-8') for p in (root/'app/src').rglob('*') if p.is_file() and p.suffix in ('.java','.kt','.xml','.json','.html','.js','.css','.txt','.properties','.gradle')}
# No runtime string lookup in this codebase; re-review if one is introduced.
assert not any(re.search(r'\bgetIdentifier\s*\(',s) for s in texts.values()),'Dynamic Android resource lookup requires review'
for n in obsolete:
    for p,s in texts.items():assert not re.search(r'\b'+re.escape(n)+r'\b',s),(n,str(p))
for n in active:
    assert (art/(n+'.webp')).is_file(),n
    assert any(re.search(r'\b'+re.escape(n)+r'\b',s) for s in texts.values()),n
files={art/(n+'.webp') for n in obsolete};assert all(p.is_file() for p in files)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
protected={p:sha(p) for p in res.rglob('*') if p.is_file() and p not in files}
records=[{'path':str(p.relative_to(root)),'resource':p.stem,'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(files)]
for p in files:p.unlink()
assert all(not p.exists() for p in files)
assert all(sha(p)==h for p,h in protected.items())
report={'removed_count':len(records),'removed_source_bytes':sum(r['bytes'] for r in records),'removed':records,'active_character_webp':active,'retained_resource_count':len(protected),'retained_resources_sha256_unchanged':True,'original_repository_assets_preserved':True,'visual_change':False,'apk_verified':False}
(out/'resource-prune.json').write_text(json.dumps(report,indent=2)+'\n')
(root/'RESOURCE_PRUNE_123.json').write_text(json.dumps(report,indent=2)+'\n')
print('BUILD123 PASS removed_count=%d removed_source_bytes=%d retained_resources=%d'%(len(records),report['removed_source_bytes'],len(protected)))
