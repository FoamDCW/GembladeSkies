package com.gemblade.skies;
import android.content.SharedPreferences;
import java.util.Objects;

public final class EquipmentStore {
    public static final String KEY="equipment_v1";
    // All instances in the single application process share this lock.
    private static final Object LOCK=new Object();
    private final SharedPreferences prefs;
    public EquipmentStore(SharedPreferences prefs){this.prefs=Objects.requireNonNull(prefs);}
    private EquipmentCatalog.State read(){
        String raw=prefs.getString(KEY,null);
        return raw==null?null:EquipmentCatalog.State.decode(raw);
    }
    /** Null means not initialized; malformed persisted data throws, never silently resets. */
    public EquipmentCatalog.State load(){synchronized(LOCK){return read();}}
    public boolean saveCharacterName(String name){
        if(name==null||!CharacterName.valid(name))return false;
        synchronized(LOCK){
            try {
                EquipmentCatalog.State state=read();
                boolean created=state==null;
                if(created)state=EquipmentCatalog.beginner();
                // Check even when the name is unchanged; do not rewrite valid unchanged data.
                if(!created&&name.equals(prefs.getString("name",""))&&state.encode().equals(prefs.getString(KEY,null)))return true;
                if(!prefs.edit().putString("name",name).putString(KEY,state.encode()).commit())return false;
                android.util.Log.i("GembladeEquipment","profile_saved starter_initialized="+created+" owned="+state.owned().size());
                return true;
            }catch(IllegalArgumentException|ClassCastException invalid){return false;}
        }
    }
    private interface Mutation { EquipmentCatalog.State apply(EquipmentCatalog.State state); }
    private boolean change(Mutation mutation){
        synchronized(LOCK){
            try{
                EquipmentCatalog.State before=read();
                if(before==null)return false;
                String old=prefs.getString(KEY,null),next=mutation.apply(before).encode();
                return old.equals(next)||prefs.edit().putString(KEY,next).commit();
            }catch(IllegalArgumentException|ClassCastException invalid){return false;}
        }
    }
    public boolean grant(String id){return id!=null&&change(s->s.grant(id));}
    public boolean equip(EquipmentCatalog.Slot slot,String id){return slot!=null&&id!=null&&change(s->s.equip(slot,id));}
    public boolean unequip(EquipmentCatalog.Slot slot){return slot!=null&&change(s->s.unequip(slot));}
}
