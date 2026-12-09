package com.gemblade.skies;

import java.util.*;

/** V2 immutable logical rig. Rest coordinates are provisional, not approved artwork anchors. */
public final class HybridModularRig {
    public static final String ROOT="hybrid_rig/v2/";
    public static final int WIDTH=482, HEIGHT=498;
    public enum Joint {
        ROOT(null,307,350), PELVIS(ROOT,307,333), SPINE(PELVIS,307,258),
        CHEST(SPINE,307,195), NECK(CHEST,307,167), HEAD(NECK,307,106),
        R_SHOULDER(CHEST,260,195), R_ELBOW(R_SHOULDER,237,242),
        R_WRIST(R_ELBOW,220,280), R_GRIP(R_WRIST,217,298),
        L_SHOULDER(CHEST,350,195), L_ELBOW(L_SHOULDER,377,244),
        L_WRIST(L_ELBOW,394,280), L_GRIP(L_WRIST,395,300),
        R_HIP(PELVIS,278,333), R_KNEE(R_HIP,264,387), R_ANKLE(R_KNEE,247,452),
        L_HIP(PELVIS,345,333), L_KNEE(L_HIP,350,387), L_ANKLE(L_KNEE,369,450),
        CAPE_ROOT(CHEST,307,177), CAPE_MID(CAPE_ROOT,255,259), CAPE_TIP(CAPE_MID,226,356);
        public final Joint parent; public final double x,y;
        Joint(Joint p,double x,double y){parent=p;this.x=x;this.y=y;}
    }
    public static final class Transform {
        public final double x,y,radians;
        Transform(double x,double y,double radians){this.x=x;this.y=y;this.radians=radians;}
        Transform child(double dx,double dy,double angle){
            double c=Math.cos(radians),s=Math.sin(radians);
            return new Transform(x+c*dx-s*dy,y+s*dx+c*dy,radians+angle);
        }
    }
    /** Forward kinematics, local rotations in radians. No IK or mesh deformation yet. */
    public static Map<Joint,Transform> solve(Map<Joint,Double> rotations,double rootX,double rootY){
        Objects.requireNonNull(rotations);
        if(!Double.isFinite(rootX)||!Double.isFinite(rootY))throw new IllegalArgumentException("root");
        EnumMap<Joint,Transform> result=new EnumMap<>(Joint.class);
        for(Joint j:Joint.values()){
            double a=rotations.getOrDefault(j,0.0);
            if(!Double.isFinite(a))throw new IllegalArgumentException("angle");
            Transform tr=j.parent==null?new Transform(j.x+rootX,j.y+rootY,a):
                result.get(j.parent).child(j.x-j.parent.x,j.y-j.parent.y,a);
            result.put(j,tr);
        }
        return Collections.unmodifiableMap(result);
    }
    public enum Region {
        CAPE_BACK(EquipmentCatalog.Slot.CAPE,Joint.CAPE_ROOT,false),
        BODY(EquipmentCatalog.Slot.ARMOR,Joint.PELVIS,true),
        LOWER_LEGS(EquipmentCatalog.Slot.BOOTS,Joint.R_KNEE,true),
        HEAD(EquipmentCatalog.Slot.HEADGEAR,Joint.NECK,true),
        WEAPON(EquipmentCatalog.Slot.WEAPON,Joint.R_GRIP,false),
        CAPE_FRONT(EquipmentCatalog.Slot.CAPE,Joint.NECK,false),
        HANDS(EquipmentCatalog.Slot.GLOVES,Joint.R_WRIST,true);
        public final EquipmentCatalog.Slot slot; public final Joint anchor; public final boolean replacement;
        Region(EquipmentCatalog.Slot slot,Joint anchor,boolean replacement){this.slot=slot;this.anchor=anchor;this.replacement=replacement;}
    }
    public enum Pose { RELAXED, GRIP }
    public static final class Module {
        public final Region region; public final String itemId,path; public final Pose pose;
        Module(Region region,String itemId,Pose pose){
            this.region=region;this.itemId=itemId;this.pose=pose;
            this.path=ROOT+region.name().toLowerCase(Locale.ROOT)+"/"+(itemId==null?"neutral":itemId)
                +(region==Region.HANDS?"_"+pose.name().toLowerCase(Locale.ROOT):"")+".webp";
        }
    }
    private static final Set<String> REQUIRED=manifest();
    private static Set<String> manifest(){
        Set<String> paths=new TreeSet<>();
        for(Region r:Region.values()){
            if(r.replacement){
                paths.add(new Module(r,null,Pose.RELAXED).path);
                if(r==Region.HANDS)paths.add(new Module(r,null,Pose.GRIP).path);
            }
            for(EquipmentCatalog.Item i:EquipmentCatalog.items())if(i.slot==r.slot){
                paths.add(new Module(r,i.id,Pose.RELAXED).path);
                if(r==Region.HANDS)paths.add(new Module(r,i.id,Pose.GRIP).path);
            }
        }
        return Collections.unmodifiableSet(paths);
    }
    public static Set<String> requiredModules(){return REQUIRED;}
    /** Each replacement region chooses ONE module, never bare body + armor on top. */
    public static List<Module> select(EquipmentCatalog.State state){
        Objects.requireNonNull(state);
        Pose pose=state.equipped(EquipmentCatalog.Slot.WEAPON)==null?Pose.RELAXED:Pose.GRIP;
        List<Module> modules=new ArrayList<>(7);
        for(Region r:Region.values()){
            String id=state.equipped(r.slot);
            if(id==null&&!r.replacement)continue;
            modules.add(new Module(r,id,r==Region.HANDS?pose:Pose.RELAXED));
        }
        return Collections.unmodifiableList(modules);
    }
    /** No production V2 renderer until independent art, bindings and visual QA exist. */
    public static boolean releaseReady(){return false;}
    private static void check(boolean ok,String msg){if(!ok)throw new AssertionError(msg);}
    private static void near(double a,double b,String msg){check(Math.abs(a-b)<1e-8,msg);}
    private static void verify(EquipmentCatalog.State state,Set<String> seen){
        List<Module> m=select(state);EnumSet<Region> regions=EnumSet.noneOf(Region.class);
        for(Module p:m){
            check(regions.add(p.region),"duplicate region");
            check(Objects.equals(p.itemId,state.equipped(p.region.slot)),"wrong item");
            check(REQUIRED.contains(p.path),"unknown module");
            check(p.path.startsWith(ROOT),"legacy fallback");
            if(p.region==Region.HANDS)check(p.pose==(state.equipped(EquipmentCatalog.Slot.WEAPON)==null?Pose.RELAXED:Pose.GRIP),"hand pose");
            seen.add(p.path);
        }
        for(Region r:Region.values())check(regions.contains(r)==(r.replacement||state.equipped(r.slot)!=null),"missing or extra region");
    }
    private static int enumerate(EquipmentCatalog.State state,EquipmentCatalog.Slot[] slots,int n,List<List<String>> options,Set<String> seen){
        if(n==slots.length){verify(state,seen);return 1;}
        int count=0;
        for(String id:options.get(n))count+=enumerate(id==null?state.unequip(slots[n]):state.equip(slots[n],id),slots,n+1,options,seen);
        return count;
    }
    public static void main(String[] args){
        Map<Joint,Transform> rest=solve(Collections.emptyMap(),0,0);
        check(rest.size()==23,"joint count");
        for(Joint j:Joint.values()){near(rest.get(j).x,j.x,"bind x");near(rest.get(j).y,j.y,"bind y");}
        Map<Joint,Transform> moved=solve(Collections.singletonMap(Joint.R_WRIST,Math.PI/2),10,20);
        near(moved.get(Joint.R_WRIST).x,230,"wrist x");near(moved.get(Joint.R_WRIST).y,300,"wrist y");
        near(moved.get(Joint.R_GRIP).x,212,"grip x");near(moved.get(Joint.R_GRIP).y,297,"grip y");
        near(moved.get(Joint.L_GRIP).x,405,"unrelated joint x");near(moved.get(Joint.L_GRIP).y,320,"unrelated joint y");
        EquipmentCatalog.State state=EquipmentCatalog.beginner();
        for(EquipmentCatalog.Item i:EquipmentCatalog.items())state=state.grant(i.id);
        List<List<String>> options=new ArrayList<>();
        for(EquipmentCatalog.Slot slot:EquipmentCatalog.Slot.values()){
            List<String> ids=new ArrayList<>();ids.add(null);
            for(EquipmentCatalog.Item i:EquipmentCatalog.items())if(i.slot==slot)ids.add(i.id);
            options.add(ids);
        }
        Set<String> seen=new HashSet<>();
        int count=enumerate(state,EquipmentCatalog.Slot.values(),0,options,seen);
        check(count==196608&&REQUIRED.size()==59&&seen.equals(REQUIRED),"coverage");
        int transitions=0;
        for(EquipmentCatalog.Slot slot:EquipmentCatalog.Slot.values())for(String a:options.get(slot.ordinal()))for(String b:options.get(slot.ordinal())){
            EquipmentCatalog.State before=a==null?state.unequip(slot):state.equip(slot,a);
            EquipmentCatalog.State after=b==null?before.unequip(slot):before.equip(slot,b);
            verify(EquipmentCatalog.State.decode(after.encode()),seen);
            check(after.owned().equals(before.owned()),"lost ownership");
            for(EquipmentCatalog.Slot other:EquipmentCatalog.Slot.values())if(other!=slot)
                check(Objects.equals(before.equipped(other),after.equipped(other)),"unrelated slot");
            transitions++;
        }
        check(transitions==356&&!releaseReady(),"transitions or release gate");
        System.out.println("Hybrid rig PASS joints=23 modules=59 combinations=196608 slot_transitions=356 release_ready=false");
    }
}
