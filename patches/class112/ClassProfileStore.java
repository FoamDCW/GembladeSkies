package com.gemblade.skies;
import android.content.Context;
import android.content.SharedPreferences;
import java.util.Objects;

/** Persist level and name; class is derived, not independently editable. */
public final class ClassProfileStore {
    public static final String KEY="class_level";
    private static final String RETIRED_KEY="equipment_v1";
    private static final Object LOCK=new Object();
    private final SharedPreferences prefs;
    public ClassProfileStore(SharedPreferences prefs){this.prefs=Objects.requireNonNull(prefs);}
    private int readLevel(){int level=prefs.getInt(KEY,1);if(level<1)throw new IllegalArgumentException("invalid level");return level;}
    public int level(){synchronized(LOCK){return readLevel();}}
    public ClassProgression.HeroClass currentClass(){return ClassProgression.ACTIVE.atLevel(level());}
    /** Preserve name and existing valid level; discard obsolete item data without decoding it. */
    public boolean migrate(){synchronized(LOCK){try{
        boolean named=CharacterName.valid(prefs.getString("name",""));
        if(prefs.contains(KEY))readLevel();
        if(!prefs.contains(RETIRED_KEY)&&(!named||prefs.contains(KEY)))return true;
        SharedPreferences.Editor edit=prefs.edit().remove(RETIRED_KEY);
        if(named&&!prefs.contains(KEY))edit.putInt(KEY,1);
        return edit.commit();
    }catch(IllegalArgumentException|ClassCastException e){return false;}}}
    public boolean saveCharacterName(String name){
        if(name==null||!CharacterName.valid(name))return false;
        synchronized(LOCK){try{
            int level=readLevel();
            if(name.equals(prefs.getString("name",""))&&prefs.contains(KEY)&&!prefs.contains(RETIRED_KEY))return true;
            return prefs.edit().putString("name",name).putInt(KEY,level).remove(RETIRED_KEY).commit();
        }catch(IllegalArgumentException|ClassCastException e){return false;}}
    }
    /** Intended for the future trusted XP/level system; not called by any player UI yet. */
    public boolean advanceToLevel(int next){synchronized(LOCK){try{
        if(!CharacterName.valid(prefs.getString("name",""))||!prefs.contains(KEY)||next<readLevel())return false;
        return next==readLevel()||prefs.edit().putInt(KEY,next).commit();
    }catch(IllegalArgumentException|ClassCastException e){return false;}}}
    private static void check(boolean b){if(!b)throw new AssertionError("class profile check");}
    static void runDebugCheck(Context c){
        if(!BuildConfig.DEBUG)throw new AssertionError("debug only");
        SharedPreferences p=c.getSharedPreferences("class112_qa_isolated",Context.MODE_PRIVATE);
        try{
            check(p.edit().clear().commit());ClassProfileStore s=new ClassProfileStore(p);
            check(s.migrate()&&!p.contains(KEY)&&!s.advanceToLevel(2));
            check(s.saveCharacterName("ClassAudit")&&s.level()==1&&s.currentClass()==ClassProgression.HeroClass.BEGINNER);
            check(s.advanceToLevel(12)&&!s.advanceToLevel(11)&&!s.advanceToLevel(0));
            check(s.saveCharacterName("ClassRename")&&new ClassProfileStore(p).level()==12);
            check(p.edit().putString(RETIRED_KEY,"obsolete").commit()&&s.migrate()&&!p.contains(RETIRED_KEY)&&s.level()==12);
            check(p.edit().clear().putString("name","OldHero").putString(RETIRED_KEY,"invalid legacy data").commit());
            check(s.migrate()&&s.level()==1&&p.contains(KEY)&&!p.contains(RETIRED_KEY)&&p.getString("name","").equals("OldHero"));
            check(s.migrate()&&!s.saveCharacterName("!")&&s.level()==1);
            check(p.edit().putInt(KEY,-1).commit()&&!s.saveCharacterName("OldHero")&&!s.migrate());
        }finally{check(p.edit().clear().commit());}
        android.util.Log.i("GembladeClassQA","PASS fresh=true rename=true monotonic=true migration=true invalid_rejected=true active_classes=1");
    }
}
