package com.gemblade.skies;

/** Shared reference-space geometry for the illuminated stage surface. */
public final class CharacterStageMotion {
    private CharacterStageMotion() {}
    public static final float LEFT=100, TOP=679, RIGHT=764, BOTTOM=781;
    public static final float CX=432, CY=730, RX=276, RY=38;
    public static final float ARC_L=120, ARC_T=691, ARC_R=744, ARC_B=769;
    public static final int COUNT=9;
    private static double angle(long phase,int i){return phase*.00055+i*2*Math.PI/COUNT;}
    public static float x(long phase,int i){return CX+RX*(float)Math.cos(angle(phase,i));}
    public static float y(long phase,int i){return CY+RY*(float)Math.sin(angle(phase,i));}
    public static float radius(long phase,int i){return 2+3*(float)(.5+.5*Math.sin(phase/420.0+i));}
    public static int alpha(long phase,int i){return (int)(90+110*(.5+.5*Math.sin(phase/530.0+i)));}
    private static boolean inOval(float x,float y){double dx=(x-CX)/((RIGHT-LEFT)/2),dy=(y-CY)/((BOTTOM-TOP)/2);return dx*dx+dy*dy<=1;}
    public static void main(String[] args){
        int checks=0;
        for(long t=0;t<180000;t+=250)for(int i=0;i<COUNT;i++){
            float x=x(t,i),y=y(t,i),r=radius(t,i)+1;
            if(!inOval(x-r,y)||!inOval(x+r,y)||!inOval(x,y-r)||!inOval(x,y+r)||alpha(t,i)<90||alpha(t,i)>200)throw new AssertionError("stage glint outside face");
            checks++;
        }
        if(checks!=6480||BOTTOM>=814||TOP<671||x(0,0)==x(5000,0))throw new AssertionError("stage geometry");
        System.out.println("Stage motion PASS glints=6480 face_bounds=true panel_clear=true");
    }
}
