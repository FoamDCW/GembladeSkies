package com.gemblade.skies;
import android.content.SharedPreferences;

public final class EquipmentStore {
    public static final String KEY="equipment_v1";
    private final SharedPreferences prefs;
    public EquipmentStore(SharedPreferences prefs){this.prefs=prefs;}
    public EquipmentCatalog.State load(){
        String raw=prefs.getString(KEY,null);
        return raw==null?null:EquipmentCatalog.State.decode(raw);
    }
    // Same atomic preference transaction as name creation; never resets existing gear.
    public boolean saveCharacterName(String name){
        if(!CharacterName.valid(name))return false;
        try {
            EquipmentCatalog.State state=load();
            boolean created=state==null;
            if(created)state=EquipmentCatalog.beginner();
            if(!prefs.edit().putString("name",name).putString(KEY,state.encode()).commit())return false;
            android.util.Log.i("GembladeEquipment","profile_saved starter_initialized="+created+" owned="+state.owned().size());
            return true;
        } catch(IllegalArgumentException|ClassCastException invalid){return false;}
    }
    public boolean grant(String id){
        EquipmentCatalog.State s=load();return s!=null&&prefs.edit().putString(KEY,s.grant(id).encode()).commit();
    }
    public boolean equip(EquipmentCatalog.Slot slot,String id){
        EquipmentCatalog.State s=load();return s!=null&&prefs.edit().putString(KEY,s.equip(slot,id).encode()).commit();
    }
    public boolean unequip(EquipmentCatalog.Slot slot){
        EquipmentCatalog.State s=load();return s!=null&&prefs.edit().putString(KEY,s.unequip(slot).encode()).commit();
    }
}
