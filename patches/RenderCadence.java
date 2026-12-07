package com.gemblade.skies;

/** Conservative software-canvas cadence governor; draw times are not display FPS. */
final class RenderCadence {
    private int delay=33,slow,fast;
    private double ema;
    int delayMillis(){return delay;}
    void observe(double drawMillis){
        if(!Double.isFinite(drawMillis)||drawMillis<0)return;
        ema=ema==0?drawMillis:ema*.90+drawMillis*.10;
        if(ema>delay*.60){slow++;fast=0;}
        else if(ema<delay*.30){fast++;slow=0;}
        else {slow=0;fast=0;}
        if(slow>=8){delay=delay==33?50:67;slow=0;}
        if(fast>=90){delay=delay==67?50:33;fast=0;}
    }
    public static void main(String[] args){
        RenderCadence c=new RenderCadence();
        if(c.delayMillis()!=33)throw new AssertionError("initial");
        for(int i=0;i<50;i++)c.observe(42);
        if(c.delayMillis()!=67)throw new AssertionError("slow fallback");
        for(int i=0;i<400;i++)c.observe(4);
        if(c.delayMillis()!=33)throw new AssertionError("recovery");
        c.observe(Double.NaN);c.observe(-1);
        if(c.delayMillis()!=33)throw new AssertionError("invalid sample");
        System.out.println("RENDER_CADENCE PASS: bounded fallback and recovery");
    }
}
