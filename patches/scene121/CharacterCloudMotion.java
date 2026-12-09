package com.gemblade.skies;

/** Reference-space drifting mist, restricted to clear cloud banks below the bridge. */
public final class CharacterCloudMotion {
    private CharacterCloudMotion() {}
    public static final float LEFT_L=145, LEFT_T=562, LEFT_R=450, LEFT_B=634;
    public static final float RIGHT_L=455, RIGHT_T=618, RIGHT_R=746, RIGHT_B=664;
    public static final float LEFT_WIDTH=260, LEFT_HEIGHT=66, RIGHT_WIDTH=255, RIGHT_HEIGHT=46;
    public static float leftX(long ms){return 168f+18f*(float)Math.sin(ms/5500.0);}
    public static float rightX(long ms){return 472f-15f*(float)Math.sin(ms/6700.0);}
    public static float leftY(){return 566f;}
    public static float rightY(){return 618f;}
    private static void check(boolean b,String msg){if(!b)throw new AssertionError(msg);}
    public static void main(String[] args){
        int count=0;
        for(long phase=0;phase<180000;phase+=250){
            float x=leftX(phase),z=rightX(phase);
            check(x>=LEFT_L&&x+LEFT_WIDTH<=LEFT_R&&leftY()>=LEFT_T&&leftY()+LEFT_HEIGHT<=LEFT_B,"left bounds");
            check(z>=RIGHT_L&&z+RIGHT_WIDTH<=RIGHT_R&&rightY()>=RIGHT_T&&rightY()+RIGHT_HEIGHT<=RIGHT_B,"right bounds");
            check(LEFT_R<601&&RIGHT_T>610&&RIGHT_B<671,"waterfall or stage collision");
            check(LEFT_L>=145&&RIGHT_R<=746,"pillar safe margins");
            count++;
        }
        check(count==720&&leftX(0)!=leftX(5000)&&rightX(0)!=rightX(5000),"motion coverage");
        System.out.println("Cloud motion PASS phases=720 bounded=true waterfall_clear=true stage_clear=true");
    }
}
