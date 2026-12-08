package com.gemblade.skies;
import java.util.*;
/** Actual equipped slots, never a guessed full-set look for mixed or incomplete equipment. */
public final class EquipmentAppearance {
    private final Map<EquipmentCatalog.Slot,EquipmentCatalog.Item> layers;
    private final EquipmentCatalog.SetType completeSet;
    public EquipmentAppearance(EquipmentCatalog.State state){
        Objects.requireNonNull(state);
        EnumMap<EquipmentCatalog.Slot,EquipmentCatalog.Item> actual=new EnumMap<>(EquipmentCatalog.Slot.class);
        for(EquipmentCatalog.Slot slot:EquipmentCatalog.Slot.values()){
            String id=state.equipped(slot);
            if(id!=null)actual.put(slot,EquipmentCatalog.item(id));
        }
        layers=Collections.unmodifiableMap(actual);
        EquipmentCatalog.SetType match=null;
        for(EquipmentCatalog.SetType set:EquipmentCatalog.SetType.values()){
            boolean exact=true;
            for(EquipmentCatalog.Slot slot:EquipmentCatalog.Slot.values()){
                EquipmentCatalog.Item expected=EquipmentCatalog.item(set.id+"_"+slot.name().toLowerCase(Locale.ROOT));
                if(actual.get(slot)!=expected){exact=false;break;}
            }
            if(exact){match=set;break;}
        }
        completeSet=match;
    }
    public Map<EquipmentCatalog.Slot,EquipmentCatalog.Item> equippedItems(){return layers;}
    public EquipmentCatalog.SetType completeSet(){return completeSet;}
    /** Only this composite preview is currently shipped as a catalog asset.
     * Null is deliberate: no inaccurate composite for mixed sets or missing artwork. */
    public String catalogCompositePreview(){
        return completeSet==EquipmentCatalog.SetType.RED_DRAGON?EquipmentCatalog.RED_DRAGON_PREVIEW:null;
    }
    private static void check(boolean value){if(!value)throw new AssertionError("Equipment appearance");}
    public static void main(String[] args){
        int count=0;
        for(EquipmentCatalog.SetType set:EquipmentCatalog.SetType.values()){
            EquipmentCatalog.State state=EquipmentCatalog.beginner();
            for(EquipmentCatalog.Slot slot:EquipmentCatalog.Slot.values())state=state.unequip(slot);
            for(EquipmentCatalog.Item item:EquipmentCatalog.items())if(item.set==set)state=state.grant(item.id).equip(item.slot,item.id);
            EquipmentAppearance a=new EquipmentAppearance(state);
            check(a.completeSet()==set);count++;
            check(a.equippedItems().size()==(set.tier==1||set.tier==2?5:6));count++;
            check((a.catalogCompositePreview()!=null)==(set==EquipmentCatalog.SetType.RED_DRAGON));count++;
            for(EquipmentCatalog.Item item:a.equippedItems().values()){check(item.set==set&&item.id.equals(state.equipped(item.slot)));count++;}
            EquipmentAppearance incomplete=new EquipmentAppearance(state.unequip(EquipmentCatalog.Slot.WEAPON));
            check(incomplete.completeSet()==null&&incomplete.catalogCompositePreview()==null);count++;
        }
        EquipmentCatalog.State mixed=EquipmentCatalog.beginner().grant("red_dragon_weapon").equip(EquipmentCatalog.Slot.WEAPON,"red_dragon_weapon");
        EquipmentAppearance a=new EquipmentAppearance(mixed);
        check(a.completeSet()==null&&a.catalogCompositePreview()==null);count++;
        check(a.equippedItems().get(EquipmentCatalog.Slot.WEAPON).id.equals("red_dragon_weapon"));count++;
        check(a.equippedItems().get(EquipmentCatalog.Slot.ARMOR).id.equals("cloth_armor"));count++;
        System.out.println("Equipment appearance PASS checks="+count);
    }
}
