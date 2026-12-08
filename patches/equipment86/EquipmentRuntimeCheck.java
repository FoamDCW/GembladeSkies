package com.gemblade.skies;
import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.BitmapFactory;
import java.io.InputStream;
/** Debug-only isolated Android storage test, never touches the player's profile. */
final class EquipmentRuntimeCheck {
    private static void check(boolean ok,String label){if(!ok)throw new AssertionError(label);}
    static void run(Context c){
        if(!BuildConfig.DEBUG)throw new IllegalStateException("Debug only");
        SharedPreferences p=c.getSharedPreferences("equipment_qa_isolated",Context.MODE_PRIVATE);
        try{
            check(p.edit().clear().commit(),"clear");
            EquipmentStore a=new EquipmentStore(p),b=new EquipmentStore(p);
            check(a.load()==null&&!a.grant("red_dragon_weapon"),"uninitialized");
            check(!a.saveCharacterName("x")&&a.load()==null,"invalid name");
            check(a.saveCharacterName("HeroOne"),"create");
            String starter=EquipmentCatalog.beginner().encode();
            check(a.load().encode().equals(starter),"starter");
            check(!b.equip(EquipmentCatalog.Slot.WEAPON,"red_dragon_weapon"),"unowned");
            check(!b.grant("cloth_headgear")&&!b.equip(null,"cloth_weapon"),"invalid slot/item");
            check(a.load().encode().equals(starter),"rejected mutation preserved");
            check(a.grant("red_dragon_weapon")&&b.equip(EquipmentCatalog.Slot.WEAPON,"red_dragon_weapon"),"mixed equip");
            check(!b.equip(EquipmentCatalog.Slot.BOOTS,"red_dragon_weapon"),"wrong slot");
            String mixed=b.load().encode();
            check(a.saveCharacterName("HeroOne")&&b.saveCharacterName("HeroTwo"),"rename");
            check(new EquipmentStore(p).load().encode().equals(mixed),"persist after rename");
            check(a.grant("red_dragon_weapon")&&a.load().owned().size()==6,"duplicate grant");
            check(b.unequip(EquipmentCatalog.Slot.WEAPON)&&a.load().equipped(EquipmentCatalog.Slot.WEAPON)==null,"unequip");
            check(a.load().owned().contains("red_dragon_weapon"),"unequip retains ownership");
            for(EquipmentCatalog.Item item:EquipmentCatalog.items())if(item.set==EquipmentCatalog.SetType.RED_DRAGON)
                check(a.grant(item.id)&&b.equip(item.slot,item.id),"full special set");
            check(EquipmentCatalog.RED_DRAGON_PREVIEW.equals(new EquipmentAppearance(a.load()).catalogCompositePreview()),"red preview");
            check(p.edit().putString(EquipmentStore.KEY,"broken").commit(),"inject malformed");
            check(!a.saveCharacterName("HeroThree")&&!b.grant("cloth_weapon")&&!b.unequip(EquipmentCatalog.Slot.WEAPON),"reject corrupt");
            check(p.getString(EquipmentStore.KEY,"").equals("broken")&&p.getString("name","").equals("HeroTwo"),"preserve corrupt bytes");
            check(p.edit().putInt(EquipmentStore.KEY,42).commit(),"inject wrong type");
            check(!a.saveCharacterName("HeroThree")&&!b.equip(EquipmentCatalog.Slot.WEAPON,"cloth_weapon")&&p.getInt(EquipmentStore.KEY,0)==42,"preserve wrong type");
            check(p.edit().remove(EquipmentStore.KEY).putString("name","LegacyHero").commit(),"legacy setup");
            check(a.saveCharacterName("LegacyHero")&&b.load().encode().equals(starter),"legacy migration");
            check(EquipmentCatalog.Slot.values().length==6,"six slots");
            check(starter.startsWith("2|")&&starter.split("\\|",-1)[2].split(",",-1).length==6,"v2 schema");
            String legacy="1|"+mixed.substring(2)+",-";
            check(p.edit().putString(EquipmentStore.KEY,legacy).putString("name","LegacyHero").commit(),"legacy v1 mixed setup");
            check(a.load().encode().equals(mixed),"v1 read retains mixed gear");
            check(b.saveCharacterName("LegacyHero"),"unchanged name migrates v1");
            check(p.getString(EquipmentStore.KEY,"").equals(mixed),"v2 persisted without item loss");
            check(p.edit().putString(EquipmentStore.KEY,legacy).commit(),"legacy no-op setup");
            check(a.grant("red_dragon_weapon")&&p.getString(EquipmentStore.KEY,"").equals(mixed),"no-op mutation migrates");
            String bad=legacy.substring(0,legacy.length()-1)+"red_dragon_weapon";
            check(p.edit().putString(EquipmentStore.KEY,bad).commit(),"bad legacy setup");
            check(!b.saveCharacterName("LegacyHero")&&!a.grant("cloth_weapon")&&p.getString(EquipmentStore.KEY,"").equals(bad),"reject nonempty removed slot without overwrite");
            int icons=0;
            for(EquipmentCatalog.Item item:EquipmentCatalog.items()){
                verifyImage(c,item.icon,192,192);icons++;
            }
            verifyImage(c,EquipmentCatalog.RED_DRAGON_PREVIEW,0,0);
            check(icons==40,"icon count");
            HeroWeaponRenderer.runDebugCheck(c);
        }finally{check(p.edit().clear().commit(),"cleanup");}
        android.util.Log.i("GembladeEquipmentQA","PASS isolated=true icons=40 red_preview=true mixed=true rename=true invalid=true migration=true slots=6 schema=2 legacy_v1=true");
    }
    private static void verifyImage(Context c,String path,int w,int h){
        try(InputStream stream=c.getAssets().open(path)){
            BitmapFactory.Options options=new BitmapFactory.Options();options.inJustDecodeBounds=true;
            BitmapFactory.decodeStream(stream,null,options);
            check(options.outWidth>0&&options.outHeight>0,"decode "+path);
            check(w==0||(options.outWidth==w&&options.outHeight==h),"size "+path);
        }catch(java.io.IOException e){throw new AssertionError(path,e);}
    }
}
