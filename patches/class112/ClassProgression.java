package com.gemblade.skies;
import java.util.Arrays;

/** Class is derived only from level and an ordered unlock policy. No item slots. */
public final class ClassProgression {
    public enum HeroClass { BEGINNER, LEATHER, IRON, MITHRIL, DRAGON, CRYSTAL_KNIGHT, RED_DRAGON }
    // Only level 1 is agreed. Later unlock thresholds require user approval.
    public static final Policy ACTIVE=new Policy(1);
    public static final class Policy {
        private final int[] unlocks;
        public Policy(int... levels){
            if(levels==null||levels.length<1||levels.length>HeroClass.values().length||levels[0]!=1)throw new IllegalArgumentException("unlock policy");
            unlocks=levels.clone();
            for(int i=1;i<unlocks.length;i++)if(unlocks[i]<=unlocks[i-1])throw new IllegalArgumentException("unordered unlocks");
        }
        public HeroClass atLevel(int level){
            if(level<1)throw new IllegalArgumentException("level");
            int index=Arrays.binarySearch(unlocks,level);if(index<0)index=-index-2;
            return HeroClass.values()[index];
        }
        public int configuredClasses(){return unlocks.length;}
    }
    private static void check(boolean ok){if(!ok)throw new AssertionError("class progression");}
    public static void main(String[] args){
        // Test fixture only, never used by the player profile.
        Policy fixture=new Policy(1,10,20,30,40,50,60);
        for(int n=1;n<=100;n++)check(fixture.atLevel(n).ordinal()==Math.min(n/10,6));
        check(fixture.atLevel(Integer.MAX_VALUE)==HeroClass.RED_DRAGON);
        check(ACTIVE.configuredClasses()==1&&ACTIVE.atLevel(Integer.MAX_VALUE)==HeroClass.BEGINNER);
        int invalid=0;for(int[] p:new int[][]{{},{0},{1,1},{1,0},{1,9,8},{1,2,3,4,5,6,7,8}}){try{new Policy(p);}catch(IllegalArgumentException e){invalid++;}}
        check(invalid==6);try{fixture.atLevel(0);throw new AssertionError("invalid level");}catch(IllegalArgumentException expected){}
        System.out.println("Class progression PASS boundary_levels=101 invalid_policies=6 active_classes=1");
    }
}
