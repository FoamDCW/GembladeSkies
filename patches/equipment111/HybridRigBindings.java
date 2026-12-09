package com.gemblade.skies;
import java.util.*;
import static com.gemblade.skies.HybridModularRig.Joint.*;
import static com.gemblade.skies.HybridModularRig.Region.*;
/** Rigid part bind-space mapping, not a renderer. Mesh weights and IK pending. */
public final class HybridRigBindings {
    public enum Part {
        HEAD_PART(HybridModularRig.Region.HEAD,NECK), TORSO(BODY,CHEST), PELVIS_PART(BODY,PELVIS),
        RIGHT_UPPER_ARM(BODY,R_SHOULDER), RIGHT_FOREARM(BODY,R_ELBOW),
        LEFT_UPPER_ARM(BODY,L_SHOULDER), LEFT_FOREARM(BODY,L_ELBOW),
        RIGHT_THIGH(BODY,R_HIP), LEFT_THIGH(BODY,L_HIP),
        RIGHT_SHIN(LOWER_LEGS,R_KNEE), RIGHT_FOOT(LOWER_LEGS,R_ANKLE),
        LEFT_SHIN(LOWER_LEGS,L_KNEE), LEFT_FOOT(LOWER_LEGS,L_ANKLE),
        RIGHT_HAND(HANDS,R_WRIST), LEFT_HAND(HANDS,L_WRIST),
        SWORD(WEAPON,R_GRIP), BACK_CAPE_ROOT(CAPE_BACK,CAPE_ROOT),
        BACK_CAPE_MIDDLE(CAPE_BACK,CAPE_MID), BACK_CAPE_TIP(CAPE_BACK,CAPE_TIP),
        FRONT_CAPE(CAPE_FRONT,NECK);
        public final HybridModularRig.Region region; public final HybridModularRig.Joint driver;
        Part(HybridModularRig.Region r,HybridModularRig.Joint j){region=r;driver=j;}
    }
    public static List<Part> parts(HybridModularRig.Region region){
        List<Part> out=new ArrayList<>();for(Part p:Part.values())if(p.region==region)out.add(p);
        return Collections.unmodifiableList(out);
    }
    public static double[] map(Part part, Map<HybridModularRig.Joint,HybridModularRig.Transform> world,double x,double y){
        HybridModularRig.Transform t=Objects.requireNonNull(world.get(part.driver));
        if(!Double.isFinite(x)||!Double.isFinite(y))throw new IllegalArgumentException("bind point");
        double dx=x-part.driver.x,dy=y-part.driver.y,c=Math.cos(t.radians),s=Math.sin(t.radians);
        return new double[]{t.x+c*dx-s*dy,t.y+s*dx+c*dy};
    }
    private static void near(double a,double b){if(Math.abs(a-b)>1e-7)throw new AssertionError(a+" != "+b);}
    private static void seam(Part a,Part b,HybridModularRig.Joint j,Map<HybridModularRig.Joint,HybridModularRig.Transform> world){
        double[] p=map(a,world,j.x,j.y),q=map(b,world,j.x,j.y);near(p[0],q[0]);near(p[1],q[1]);
    }
    public static void main(String[] args){
        Map<HybridModularRig.Joint,HybridModularRig.Transform> rest=HybridModularRig.solve(Collections.emptyMap(),0,0);
        for(Part p:Part.values()){double[] q=map(p,rest,p.driver.x+13,p.driver.y-7);near(q[0],p.driver.x+13);near(q[1],p.driver.y-7);}
        for(HybridModularRig.Region r:HybridModularRig.Region.values())if(parts(r).isEmpty())throw new AssertionError("missing bindings");
        int poses=0,seams=0;
        for(HybridModularRig.Joint j:HybridModularRig.Joint.values())for(double a:new double[]{-.6,0,.6}){
            Map<HybridModularRig.Joint,HybridModularRig.Transform> w=HybridModularRig.solve(Collections.singletonMap(j,a),7,-9);
            seam(Part.RIGHT_UPPER_ARM,Part.RIGHT_FOREARM,R_ELBOW,w);seam(Part.LEFT_UPPER_ARM,Part.LEFT_FOREARM,L_ELBOW,w);
            seam(Part.RIGHT_FOREARM,Part.RIGHT_HAND,R_WRIST,w);seam(Part.LEFT_FOREARM,Part.LEFT_HAND,L_WRIST,w);
            seam(Part.RIGHT_THIGH,Part.RIGHT_SHIN,R_KNEE,w);seam(Part.LEFT_THIGH,Part.LEFT_SHIN,L_KNEE,w);
            seam(Part.RIGHT_SHIN,Part.RIGHT_FOOT,R_ANKLE,w);seam(Part.LEFT_SHIN,Part.LEFT_FOOT,L_ANKLE,w);
            seam(Part.RIGHT_HAND,Part.SWORD,R_GRIP,w);seam(Part.BACK_CAPE_ROOT,Part.BACK_CAPE_MIDDLE,CAPE_MID,w);
            seam(Part.BACK_CAPE_MIDDLE,Part.BACK_CAPE_TIP,CAPE_TIP,w);
            for(Part p:Part.values()){double[] v=map(p,w,p.driver.x+3,p.driver.y+4);HybridModularRig.Transform t=w.get(p.driver);near(Math.hypot(v[0]-t.x,v[1]-t.y),5);}
            poses++;seams+=11;
        }
        if(poses!=69||seams!=759||Part.values().length!=20||HybridModularRig.releaseReady())throw new AssertionError("coverage");
        System.out.println("Hybrid bind PASS parts=20 poses=69 seam_checks=759 release_ready=false");
    }
}
