package com.gemblade.skies;
import java.util.*;

/** Absolute layer selection from current state. No previous outfit or Beginner fallback. */
public final class EquipmentReplacementPlan {
    public static final String ROOT="replacement_rig/v1/";
    public static final String BASE=ROOT+"base_neutral.webp";
    public static final String APPROVAL=ROOT+"approved-v1.txt";
    public static final String APPROVAL_TEXT="approved independent replacement rig v1";
    public static final class Layer {
        public final EquipmentCatalog.Slot slot; // null is neutral body or bare hands
        public final String itemId,path;
        private Layer(EquipmentCatalog.Slot slot,String itemId,String path){this.slot=slot;this.itemId=itemId;this.path=path;}
    }
    private final List<Layer> layers;
    public EquipmentReplacementPlan(EquipmentCatalog.State state){
        Objects.requireNonNull(state);
        List<Layer> list=new ArrayList<>();
        boolean armed=state.equipped(EquipmentCatalog.Slot.WEAPON)!=null;
        add(list,state,EquipmentCatalog.Slot.CAPE,"");
        list.add(new Layer(null,null,BASE));
        add(list,state,EquipmentCatalog.Slot.ARMOR,"");
        add(list,state,EquipmentCatalog.Slot.BOOTS,"");
        add(list,state,EquipmentCatalog.Slot.HEADGEAR,"");
        add(list,state,EquipmentCatalog.Slot.WEAPON,"");
        add(list,state,EquipmentCatalog.Slot.CAPE,"_front");
        String pose=armed?"_grip":"_relaxed";
        if(state.equipped(EquipmentCatalog.Slot.GLOVES)==null)
            list.add(new Layer(null,null,ROOT+"hands"+pose+".webp"));
        else add(list,state,EquipmentCatalog.Slot.GLOVES,pose);
        layers=Collections.unmodifiableList(list);
    }
    private static void add(List<Layer> out,EquipmentCatalog.State state,EquipmentCatalog.Slot slot,String suffix){
        String id=state.equipped(slot);if(id==null)return;
        EquipmentCatalog.Item item=EquipmentCatalog.item(id);
        if(item==null||item.slot!=slot)throw new IllegalArgumentException("Bad slot "+slot);
        out.add(new Layer(slot,id,ROOT+"items/"+id+suffix+".webp"));
    }
    public List<Layer> layers(){return layers;}
    public static Set<String> requiredImages(){
        Set<String> paths=new TreeSet<>();
        paths.add(BASE);paths.add(ROOT+"hands_grip.webp");paths.add(ROOT+"hands_relaxed.webp");
        for(EquipmentCatalog.Item item:EquipmentCatalog.items()){
            String prefix=ROOT+"items/"+item.id;
            if(item.slot==EquipmentCatalog.Slot.GLOVES){paths.add(prefix+"_grip.webp");paths.add(prefix+"_relaxed.webp");}
            else {
                paths.add(prefix+".webp");
                if(item.slot==EquipmentCatalog.Slot.CAPE)paths.add(prefix+"_front.webp");
            }
        }
        return Collections.unmodifiableSet(paths);
    }
    private static void check(boolean b,String s){if(!b)throw new AssertionError(s);}
    private static EquipmentCatalog.State select(EquipmentCatalog.State s,EquipmentCatalog.Slot slot,String id){
        return id==null?s.unequip(slot):s.grant(id).equip(slot,id);
    }
    private static void verify(EquipmentCatalog.State s){
        EquipmentReplacementPlan p=new EquipmentReplacementPlan(s);
        EnumSet<EquipmentCatalog.Slot> seen=EnumSet.noneOf(EquipmentCatalog.Slot.class);
        int bases=0,bareHands=0,capeFront=0;
        for(Layer layer:p.layers){
            check(layer.path.startsWith(ROOT),"legacy fallback");
            check(requiredImages().contains(layer.path),"unregistered asset");
            if(layer.slot==null){if(layer.path.equals(BASE))bases++;else bareHands++;continue;}
            check(layer.itemId.equals(s.equipped(layer.slot)),"wrong item");
            if(layer.slot==EquipmentCatalog.Slot.CAPE&&layer.path.endsWith("_front.webp")){
                check(seen.contains(EquipmentCatalog.Slot.CAPE),"front without back");capeFront++;continue;
            }
            check(seen.add(layer.slot),"duplicate item slot");
        }
        check(bases==1,"neutral base");
        check(capeFront==(s.equipped(EquipmentCatalog.Slot.CAPE)==null?0:1),"cape paired layers");
        check(bareHands==(s.equipped(EquipmentCatalog.Slot.GLOVES)==null?1:0),"bare hand selection");
        for(EquipmentCatalog.Slot slot:EquipmentCatalog.Slot.values())
            check(seen.contains(slot)==(s.equipped(slot)!=null),"empty slot fallback "+slot);
        Layer last=p.layers.get(p.layers.size()-1);
        check(last.path.endsWith(s.equipped(EquipmentCatalog.Slot.WEAPON)==null?"_relaxed.webp":"_grip.webp"),"hand pose");
    }
    private static EquipmentCatalog.State set(EquipmentCatalog.State s,EquipmentCatalog.SetType type){
        for(EquipmentCatalog.Slot slot:EquipmentCatalog.Slot.values()){
            EquipmentCatalog.Item item=EquipmentCatalog.item(type.id+"_"+slot.name().toLowerCase(Locale.ROOT));
            s=select(s,slot,item==null?null:item.id);
        }
        return s;
    }
    public static void main(String[] args){
        EquipmentCatalog.State initial=EquipmentCatalog.beginner();int transitions=0,sets=0;
        for(EquipmentCatalog.Slot slot:EquipmentCatalog.Slot.values()){
            List<String> options=new ArrayList<>();options.add(null);
            for(EquipmentCatalog.Item item:EquipmentCatalog.items())if(item.slot==slot)options.add(item.id);
            for(String a:options)for(String b:options){
                EquipmentCatalog.State old=select(initial,slot,a),next=select(old,slot,b);
                String encoded=next.encode();
                verify(old);verify(next);verify(EquipmentCatalog.State.decode(encoded));
                check(Objects.equals(next.equipped(slot),b),"replacement");
                if(a!=null)check(next.owned().contains(a),"unequipped item lost");
                for(EquipmentCatalog.Slot other:EquipmentCatalog.Slot.values())if(other!=slot)
                    check(Objects.equals(old.equipped(other),next.equipped(other)),"other slot modified");
                check(encoded.equals(next.encode()),"mutated state");
                transitions++;
            }
        }
        for(EquipmentCatalog.SetType a:EquipmentCatalog.SetType.values())for(EquipmentCatalog.SetType b:EquipmentCatalog.SetType.values()){
            EquipmentCatalog.State next=set(set(initial,a),b);verify(next);
            check(new EquipmentAppearance(next).completeSet()==b,"full set replacement");sets++;
        }
        EquipmentCatalog.State empty=initial;
        for(EquipmentCatalog.Slot slot:EquipmentCatalog.Slot.values())empty=empty.unequip(slot);
        verify(empty);check(new EquipmentReplacementPlan(empty).layers.size()==2,"empty outfit");
        verify(set(empty,EquipmentCatalog.SetType.CLOTH));
        check(transitions==356&&sets==49&&requiredImages().size()==57,"coverage");
        System.out.println("Equipment replacement contract PASS slot_transitions=356 full_set_transitions=49 empty=true required_images=57");
    }
}
