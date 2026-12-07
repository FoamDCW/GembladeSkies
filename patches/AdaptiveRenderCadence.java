package com.gemblade.skies;

/** Adaptive effect redraw governor. Cadence is not display FPS. */
final class RenderCadence {
    private static final int[] DELAYS={16,33,50,67};
    private int tier=1,minimumTier,slow,fast;
    private double ema,intervalEma;
    int delayMillis(){return DELAYS[tier];}
    void setPowerLimit(boolean constrained){
        int next=constrained?1:0;
        if(next!=minimumTier){minimumTier=next;tier=Math.max(tier,minimumTier);slow=fast=0;}
    }
    void resetSamples(){ema=intervalEma=0;slow=fast=0;}
    void observe(double drawMillis,double intervalMillis){
        if(!Double.isFinite(drawMillis)||drawMillis<0)return;
        ema=ema==0?drawMillis:ema*.90+drawMillis*.10;
        if(Double.isFinite(intervalMillis)&&intervalMillis>0&&intervalMillis<250){
            intervalEma=intervalEma==0?intervalMillis:intervalEma*.9+intervalMillis*.1;
        }
        int delay=delayMillis();
        if(ema>delay*.60||(intervalEma>delay*1.45&&ema>delay*.35)){slow++;fast=0;}
        else if(ema<delay*.30&&(intervalEma==0||intervalEma<delay*1.25)){fast++;slow=0;}
        else {slow=0;fast=0;}
        if(slow>=8&&tier<DELAYS.length-1){tier++;resetSamples();}
        if(fast>=150&&tier>minimumTier){tier--;resetSamples();}
    }
    public static void main(String[] args){
        RenderCadence c=new RenderCadence();
        if(c.delayMillis()!=33)throw new AssertionError("initial");
        for(int i=0;i<50;i++)c.observe(42,70);
        if(c.delayMillis()!=67)throw new AssertionError("fallback");
        for(int i=0;i<650;i++)c.observe(3,c.delayMillis());
        if(c.delayMillis()!=16)throw new AssertionError("fast path");
        c.setPowerLimit(true);
        if(c.delayMillis()!=33)throw new AssertionError("power limit");
        for(int i=0;i<400;i++)c.observe(2,33);
        if(c.delayMillis()!=33)throw new AssertionError("respect power limit");
        c.setPowerLimit(false);
        for(int i=0;i<200;i++)c.observe(3,33);
        if(c.delayMillis()!=16)throw new AssertionError("power recovery");
        c.observe(Double.NaN,0);c.observe(-1,0);
        if(c.delayMillis()!=16)throw new AssertionError("invalid sample");
        System.out.println("RENDER_CADENCE PASS: adaptive 16/33/50/67 ms, power cap and recovery");
    }
}
