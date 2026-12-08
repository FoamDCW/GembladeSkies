package com.gemblade.skies;
import java.util.*;

public final class EquipmentCatalog {
    public enum Slot { WEAPON, ARMOR, HEADGEAR, CAPE, GLOVES, BOOTS }
    public enum SetType {
        CLOTH("cloth","Beginner",1), LEATHER("leather","Common",2),
        IRON("iron","Rare",3), MITHRIL("mithril","Epic",4),
        DRAGON("dragon","Legendary",5), CRYSTAL_KNIGHT("crystal_knight","Special",0),
        RED_DRAGON("red_dragon","Special",0);
        public final String id,rarity;public final int tier;
        SetType(String id,String rarity,int tier){this.id=id;this.rarity=rarity;this.tier=tier;}
    }
    public static final class Item {
        public final String id,icon;public final SetType set;public final Slot slot;
        private Item(SetType set,Slot slot){
            this.set=set;this.slot=slot;id=set.id+"_"+slot.name().toLowerCase(Locale.ROOT);
            icon="equipment/"+id+".webp";
        }
    }
    private static final Map<String,Item> ITEMS;
    static {
        Map<String,Item> m=new LinkedHashMap<>();
        for(SetType s:SetType.values())for(Slot slot:Slot.values()){
            if(slot==Slot.HEADGEAR&&(s==SetType.CLOTH||s==SetType.LEATHER))continue;
            Item item=new Item(s,slot);m.put(item.id,item);
        }
        ITEMS=Collections.unmodifiableMap(m);
    }
    public static Collection<Item> items(){return ITEMS.values();}
    public static Item item(String id){return ITEMS.get(id);}
    public static final String RED_DRAGON_PREVIEW="equipment/red_dragon_hero.webp";
    public static final class State {
        private final SortedSet<String> owned;
        private final EnumMap<Slot,String> equipped;
        private State(Collection<String> ids,Map<Slot,String> slots){
            owned=new TreeSet<>(ids);equipped=new EnumMap<>(Slot.class);equipped.putAll(slots);
            for(String id:owned)if(item(id)==null)throw new IllegalArgumentException("Unknown item");
            for(Map.Entry<Slot,String> e:equipped.entrySet()){
                Item i=item(e.getValue());
                if(i==null||i.slot!=e.getKey()||!owned.contains(i.id))throw new IllegalArgumentException("Invalid equipped item");
            }
        }
        public Set<String> owned(){return Collections.unmodifiableSet(owned);}
        public String equipped(Slot slot){return equipped.get(slot);}
        public State grant(String id){
            if(item(id)==null)throw new IllegalArgumentException("Unknown item");
            Set<String> ids=new TreeSet<>(owned);ids.add(id);return new State(ids,equipped);
        }
        public State equip(Slot slot,String id){
            Item i=item(id);
            if(i==null||i.slot!=slot||!owned.contains(id))throw new IllegalArgumentException("Not owned or wrong slot");
            EnumMap<Slot,String> next=new EnumMap<>(equipped);next.put(slot,id);return new State(owned,next);
        }
        public State unequip(Slot slot){EnumMap<Slot,String> next=new EnumMap<>(equipped);next.remove(slot);return new State(owned,next);}
        public String encode(){
            StringBuilder s=new StringBuilder("2|").append(String.join(",",owned)).append("|");
            for(Slot slot:Slot.values()){if(slot.ordinal()!=0)s.append(",");String id=equipped.get(slot);s.append(id==null?"-":id);}
            return s.toString();
        }
        public static State decode(String raw){
            if(raw==null)throw new IllegalArgumentException("Missing equipment data");
            String[] a=raw.split("\\|",-1);
            if(a.length!=3||(!a[0].equals("1")&&!a[0].equals("2")))throw new IllegalArgumentException("Unknown equipment schema");
            String[] slots=a[2].split(",",-1);
            if(a[0].equals("1")){
                // The removed seventh slot never had a valid catalog item.
                if(slots.length!=7||!slots[6].equals("-"))throw new IllegalArgumentException("Invalid legacy slots");
                slots=Arrays.copyOf(slots,6);
            }
            if(slots.length!=Slot.values().length)throw new IllegalArgumentException("Invalid slots");
            Set<String> owned=new TreeSet<>();if(!a[1].isEmpty())for(String id:a[1].split(",",-1))if(!owned.add(id))throw new IllegalArgumentException("Duplicate item");
            EnumMap<Slot,String> equipped=new EnumMap<>(Slot.class);
            for(Slot s:Slot.values())if(!slots[s.ordinal()].equals("-"))equipped.put(s,slots[s.ordinal()]);
            return new State(owned,equipped);
        }
    }
    public static State beginner(){
        Set<String> ids=new TreeSet<>();EnumMap<Slot,String> e=new EnumMap<>(Slot.class);
        for(Item i:items())if(i.set==SetType.CLOTH){ids.add(i.id);e.put(i.slot,i.id);}
        return new State(ids,e);
    }
    private static void check(boolean ok){if(!ok)throw new AssertionError("equipment check");}
    private static void rejects(Runnable r){try{r.run();throw new AssertionError("Expected rejection");}catch(IllegalArgumentException expected){}}
    public static void main(String[] args){
        check(Slot.values().length==6&&items().size()==40);State s=beginner();check(s.owned().size()==5);
        check(s.equipped(Slot.HEADGEAR)==null);
        for(Item i:items())check(i.icon.equals("equipment/"+i.id+".webp"));
        check(State.decode(s.encode()).encode().equals(s.encode()));
        rejects(()->s.equip(Slot.WEAPON,"red_dragon_weapon"));
        State mixed=s.grant("red_dragon_weapon").equip(Slot.WEAPON,"red_dragon_weapon");
        check(mixed.owned().size()==6&&mixed.equipped(Slot.ARMOR).equals("cloth_armor"));
        check(mixed.grant("red_dragon_weapon").encode().equals(mixed.encode()));
        check(State.decode(mixed.encode()).equipped(Slot.WEAPON).equals("red_dragon_weapon"));
        rejects(()->mixed.equip(Slot.BOOTS,"red_dragon_weapon"));rejects(()->s.grant("cloth_headgear"));
        rejects(()->State.decode("invalid"));check(mixed.unequip(Slot.WEAPON).equipped(Slot.WEAPON)==null);
        String v1="1|"+mixed.encode().substring(2)+",-";
        check(State.decode(v1).encode().equals(mixed.encode()));
        rejects(()->State.decode(v1.substring(0,v1.length()-1)+"red_dragon_weapon"));
        rejects(()->State.decode("2|"+mixed.encode().substring(2)+",-"));
        rejects(()->State.decode("1|"+mixed.encode().substring(2)));
        rejects(()->State.decode("3|"+mixed.encode().substring(2)));
        for(Item item:items()){
            State state=s.grant(item.id).equip(item.slot,item.id);
            check(State.decode("1|"+state.encode().substring(2)+",-").encode().equals(state.encode()));
        }
        System.out.println("Equipment catalog PASS: slots=6 items=40 sets=7 legacy migration and validation");
    }
}
